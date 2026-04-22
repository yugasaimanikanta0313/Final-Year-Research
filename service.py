import os
import json
from typing import Dict, List

import numpy as np
import torch
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from prometheus_client import Gauge, Counter, CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

from models.gpt2_spike_forecaster import GPT2ForSpikeForecasting
from llama_inference import explain_decision_with_llama
import joblib


from typing import Optional

class PredictRequest(BaseModel):
    cpu_request: float
    memory_request: float
    network_bandwidth_usage: float
    cpu_usage: float
    memory_usage: float
    cpu_limit: float
    memory_limit: float
    disk_read_iops: Optional[float] = 0.0
    disk_write_iops: Optional[float] = 0.0
    disk_read_bytes: Optional[float] = 0.0
    disk_write_bytes: Optional[float] = 0.0

class ServiceState:
    def __init__(self) -> None:
        artifacts_dir = os.path.join(os.path.dirname(__file__), 'artifacts')
        model_path = os.path.join(artifacts_dir, 'spike_forecaster.pt')
        scaler_path = os.path.join(artifacts_dir, 'scaler.pkl')
        meta_path = os.path.join(artifacts_dir, 'metadata.json')

        if not (os.path.exists(model_path) and os.path.exists(scaler_path) and os.path.exists(meta_path)):
            raise RuntimeError("Model artifacts not found. Run train_forecaster.py first.")

        with open(meta_path, 'r', encoding='utf-8') as f:
            self.meta = json.load(f)
        self.feature_cols: List[str] = self.meta["feature_cols"]
        self.sequence_length: int = int(self.meta["sequence_length"]) 
        self.forecast_horizon: int = int(self.meta["forecast_horizon"]) 

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = GPT2ForSpikeForecasting(
            feature_size=len(self.feature_cols),
            forecast_horizon=self.forecast_horizon,
            num_metrics=2,
            seq_len=self.sequence_length,
        ).to(self.device)
        state_dict = torch.load(model_path, map_location=self.device)
        self.model.load_state_dict(state_dict)
        self.model.eval()

        self.scaler = joblib.load(scaler_path)

        # Prometheus
        self.registry = CollectorRegistry()
        self.spike_gauge = Gauge(
            'predicted_spike_score',
            'Max of forecasted CPU/memory for next horizon (0-1 scale)',
            registry=self.registry,
        )
        self.cpu_gauge = Gauge('predicted_cpu_max', 'Max CPU forecast next horizon', registry=self.registry)
        self.mem_gauge = Gauge('predicted_mem_max', 'Max memory forecast next horizon', registry=self.registry)

        # Basic rate limit counters
        self.requests_total = Counter('api_requests_total', 'Total API requests', registry=self.registry)
        self.requests_limited = Counter('api_requests_limited_total', 'Requests rejected by rate limit', registry=self.registry)

        # Configurable limits/flags via env
        self.enable_llm = os.getenv('ENABLE_LLM_EXPLANATION', 'false').lower() == 'true'
        try:
            self.rate_limit_rps = float(os.getenv('RATE_LIMIT_RPS', '10'))
        except ValueError:
            self.rate_limit_rps = 10.0
        self._last_window_start = 0.0
        self._window_count = 0

        self.last_forecast: List[List[float]] = []

    def preprocess(self, data: Dict[str, float]) -> torch.Tensor:
        # Maintain min required columns order according to training feature_cols
        values = [data[c] for c in self.feature_cols]
        # Use scaler data_max_/min_ indirectly via transform; map into a DataFrame-like order
        # We built scaler over all numeric df columns with same names; for online predict
        # we will create a vector aligned to those selected columns and scale by min-max stats.
        # joblib MinMaxScaler has attributes data_min_ and data_max_, but we will use transform on 1-row
        import pandas as pd
        df_row = pd.DataFrame([data])
        # Ensure missing engineered cols present
        for extra in [
            'cpu_overprovisioned','mem_overprovisioned','cpu_underprovisioned','mem_underprovisioned'
        ]:
            if extra not in df_row.columns:
                if extra == 'cpu_overprovisioned':
                    df_row[extra] = max(0.0, data['cpu_limit'] - data['cpu_usage'])
                elif extra == 'mem_overprovisioned':
                    df_row[extra] = max(0.0, data['memory_limit'] - data['memory_usage'])
                elif extra == 'cpu_underprovisioned':
                    df_row[extra] = max(0.0, data['cpu_usage'] - data['cpu_request'])
                elif extra == 'mem_underprovisioned':
                    df_row[extra] = max(0.0, data['memory_usage'] - data['memory_request'])
        # Keep only columns the scaler knows
        # If scaler was fit on a specific column order (from training df.columns)
        all_cols = self.meta.get('df_columns', self.feature_cols)
        for col in all_cols:
            if col not in df_row.columns:
                df_row[col] = 0.0
        df_row = df_row[all_cols]
        scaled = self.scaler.transform(df_row)  # shape [1, D]

        # Build model input: repeat the feature_cols slice for sequence_length timesteps
        import pandas as pd  # re-import safe
        # Map from scaled vector back to dict by columns
        scaled_dict = {c: scaled[0, i] for i, c in enumerate(all_cols)}
        seq_vector = [scaled_dict[c] for c in self.feature_cols]
        input_seq = np.tile(seq_vector, (self.sequence_length, 1))
        tensor = torch.tensor(input_seq, dtype=torch.float32).unsqueeze(0).to(self.device)
        return tensor

    def forecast(self, tensor: torch.Tensor) -> np.ndarray:
        with torch.no_grad():
            out = self.model(tensor)[0].detach().cpu().numpy()  # [H, 2]
        self.last_forecast = out.tolist()
        cpu_max = float(out[:, 0].max())
        mem_max = float(out[:, 1].max())
        spike_score = float(max(cpu_max, mem_max))
        self.cpu_gauge.set(cpu_max)
        self.mem_gauge.set(mem_max)
        self.spike_gauge.set(spike_score)
        return out


state = ServiceState()
app = FastAPI(title="K8s Predictive Autoscaling Service")


def _rate_limited() -> bool:
    import time
    now = time.time()
    window = 1.0
    if now - state._last_window_start >= window:
        state._last_window_start = now
        state._window_count = 0
    state._window_count += 1
    allowed = state._window_count <= state.rate_limit_rps
    if not allowed:
        state.requests_limited.inc()
    return not allowed


@app.post("/predict")
def predict(req: PredictRequest):
    state.requests_total.inc()
    if _rate_limited():
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    try:
        tensor = state.preprocess(req.dict())
        forecast = state.forecast(tensor)
        return {
            "forecast": forecast.tolist(),
            "cpu_max": float(forecast[:, 0].max()),
            "mem_max": float(forecast[:, 1].max()),
            "spike_score": float(max(forecast[:, 0].max(), forecast[:, 1].max())),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/metrics")
def metrics():
    data = generate_latest(state.registry)
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)


@app.post("/explain")
def explain(req: PredictRequest):
    state.requests_total.inc()
    if _rate_limited():
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    tensor = state.preprocess(req.dict())
    forecast = state.forecast(tensor)
    explanation_input = {
        "historical_sequence": [],  # omitted; real system would stream last window
        "forecast": forecast.tolist(),
    }
    if not state.enable_llm:
        return {"explanation": None, "forecast": forecast.tolist(), "llm_enabled": False}
    explanation = explain_decision_with_llama(explanation_input)
    return {"explanation": explanation, "forecast": forecast.tolist(), "llm_enabled": True}


# For local dev: uvicorn ResearchProject.service:app --reload


