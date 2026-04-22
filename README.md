Predictive Autoscaling with Transformer Forecasting

This project provides a FastAPI service that forecasts near-future CPU and memory usage from pod-level telemetry using a GPT-2–based model, exports a custom Prometheus metric `predicted_spike_score`, and integrates with Kubernetes HPA via the Custom Metrics API.

1) Train

```bash
python -m ResearchProject.train_forecaster
```

Artifacts saved to `ResearchProject/artifacts/`.

2) Run locally

```bash
pip install -r ResearchProject/requirements.txt
uvicorn ResearchProject.service:app --reload
```

- POST `/predict` with features
- GET `/metrics` for Prometheus
- POST `/explain` (set `ENABLE_LLM_EXPLANATION=true` and ensure Ollama with `qwen2.5:1.5b`)

3) Build image

```bash
cd ResearchProject
docker build -t <your-repo>/researchproject:latest .
docker push <your-repo>/researchproject:latest
```

Update `image:` in `k8s.yaml` accordingly.

4) Kubernetes deploy

Apply namespace, deployment, service, HPA, ServiceMonitor, and adapter ConfigMap:

```bash
kubectl apply -f ResearchProject/k8s.yaml
```

Requirements:
- Prometheus Operator to scrape `/metrics` (ServiceMonitor provided)
- Prometheus Adapter configured to expose `predicted_spike_score` (ConfigMap snippet included)

HPA scales on `predicted_spike_score` (average over pods) with tuned behavior.

5) Environment variables

- `ENABLE_LLM_EXPLANATION` (default `false`)
- `RATE_LIMIT_RPS` (default `10`)

6) Optional GPU scheduling

In `k8s.yaml`, uncomment `nodeSelector` and `tolerations` for GPU nodes (NVIDIA device plugin required). The model uses CPU by default.

7) Dataset schema

Expected columns include:
- cpu_request, memory_request, network_bandwidth_usage, cpu_usage, memory_usage, cpu_limit, memory_limit
- Optional I/O metrics: disk_read_iops, disk_write_iops, disk_read_bytes, disk_write_bytes

`preprocess_data` will add engineered columns and default missing I/O columns to 0.0.

8) Validating HPA end-to-end

1. Ensure Prometheus is scraping the service and the metric appears in Prometheus UI.
2. Ensure Prometheus Adapter publishes the custom metric (e.g., `kubectl get --raw "/apis/custom.metrics.k8s.io/v1beta1/namespaces/predictive-autoscale/pods/*/predicted_spike_score"`).
3. Verify `kubectl describe hpa autoscale-service -n predictive-autoscale` shows metrics and scaling events.

9) Roadmap

- Add automated experiments comparing baseline HPA vs predictive HPA
- Helm chart and CI/CD



