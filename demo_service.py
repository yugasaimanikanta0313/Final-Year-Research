#!/usr/bin/env python3

import os
import json
import random
from typing import Dict, Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from prometheus_client import Gauge, Counter, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
from sqlalchemy.orm import Session
from database import init_db, get_db, PredictionLog

app = FastAPI(title="ResearchProject Prediction Service", version="1.0.0")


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

# Prometheus metrics
predicted_spike_score = Gauge('predicted_spike_score', 'Predicted spike score from ML model')
prediction_requests = Counter('prediction_requests_total', 'Total prediction requests')
explanation_requests = Counter('explanation_requests_total', 'Total explanation requests')

@app.get("/")
async def root():
    return {
        "message": "ResearchProject Prediction Service", 
        "status": "running",
        "endpoints": ["/predict", "/metrics", "/explain", "/health"]
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "prediction"}

@app.post("/predict")
async def predict(request: PredictRequest, db: Session = Depends(get_db)):
    """
    Predict CPU/Memory spikes and return spike score.
    In demo mode, returns mock predictions.
    """
    try:
        prediction_requests.inc()

        # Basic input validation
        key_fields = [
            "cpu_request",
            "memory_request",
            "network_bandwidth_usage",
            "cpu_usage",
            "memory_usage",
        ]
        zeros = sum(1 for f in key_fields if getattr(request, f, 0) == 0)

        # Reject clearly invalid inputs where limits are non-positive
        if request.cpu_limit <= 0 or request.memory_limit <= 0:
            raise HTTPException(status_code=400, detail="Invalid input: cpu_limit and memory_limit must be > 0")

        suspicious = zeros >= 4  # configurable threshold for many-zero values

        # Mock prediction logic (replace with actual model when available)
        cpu_ratio = request.cpu_usage / max(request.cpu_limit, 1e-6)
        memory_ratio = request.memory_usage / max(request.memory_limit, 1e-6)

        # Simple spike prediction based on resource utilization (deterministic)
        spike_score = min(1.0, max(0.0, (cpu_ratio + memory_ratio) / 2))

        # Update Prometheus metric
        predicted_spike_score.set(spike_score)

        # ✅ Save this prediction to the MySQL Database
        try:
            new_log = PredictionLog(
                cpu_usage=request.cpu_usage,
                memory_usage=request.memory_usage,
                spike_score=float(spike_score)
            )
            db.add(new_log)
            db.commit()
            print("💾 Successfully saved prediction to MySQL!")
        except Exception as db_err:
            print(f"⚠️ Warning: Could not log to DB: {db_err}")

        response = {
            "spike_score": round(spike_score, 4),
            "cpu_utilization": round(cpu_ratio, 4),
            "memory_utilization": round(memory_ratio, 4),
            "prediction_confidence": 0.75,  # Mock confidence
            "recommended_action": "scale_up" if spike_score > 0.7 else "maintain" if spike_score > 0.3 else "scale_down",
            "model_version": "demo-1.0",
            "timestamp": json.loads(json.dumps({}))  # Current timestamp placeholder
        }

        # Add a soft warning flag for suspicious inputs
        if suspicious:
            response["input_quality"] = "many_zero_values"
            response["warning"] = "Suspicious input: many key metrics are zero — values may be missing or invalid."

        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

from llama_inference import explain_decision_with_llama

@app.post("/explain")
async def explain(request: PredictRequest):
    """
    Provide explanation for the prediction using Ollama.
    """
    try:
        explanation_requests.inc()

        # Basic input validation (same rules as predict)
        if request.cpu_limit <= 0 or request.memory_limit <= 0:
            raise HTTPException(status_code=400, detail="Invalid input: cpu_limit and memory_limit must be > 0")

        # Convert simple PredictRequest dict or logic if using real Ollama logic
        input_data = request.dict()
        
        # Use our Llama inference to get explanation
        explanation = explain_decision_with_llama(input_data)

        result = {
            "explanation": explanation.strip(),
            "key_factors": [
                "CPU utilization",
                "Memory utilization",
                "Historical usage patterns",
                "Resource request vs limits ratio"
            ],
            "confidence": "high",
            "model_type": "ollama-qwen2.5"
        }

        if suspicious:
            result["input_quality"] = "many_zero_values"
            result["warning"] = "Suspicious input: many key metrics are zero — values may be missing or invalid."

        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explanation failed: {str(e)}")

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.on_event("startup")
async def startup_event():
    print("🚀 ResearchProject Prediction Service started!")
    print("📊 Available endpoints:")
    print("   POST /predict - Get spike predictions")
    print("   POST /explain - Get prediction explanations") 
    print("   GET /metrics - Prometheus metrics")
    print("   GET /health - Health check")
    print("🐳 Running in Docker container on port 8080")
    print("🔄 Initializing MySQL Connection...")
    init_db()

if __name__ == "__main__":
    import uvicorn
    import os
    
    # Get port from environment or default to 8080
    port = int(os.getenv("PORT", 8080))
    host = "0.0.0.0"  # Listen on all interfaces for Docker
    
    print(f"Starting ResearchProject Prediction Service on {host}:{port}...")
    uvicorn.run(app, host=host, port=port, log_level="info")