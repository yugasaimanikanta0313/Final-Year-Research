# 🚀 ResearchProject - Kubernetes Setup & Deployment Guide

## Quick Start Options for Kubernetes

### Option 1: Enable Kubernetes in Docker Desktop (Recommended for Windows) ⭐

1. **Open Docker Desktop**
2. **Go to Settings** (gear icon)
3. **Navigate to Kubernetes tab**
4. **Check "Enable Kubernetes"**
5. **Click "Apply & Restart"**
6. **Wait for Kubernetes to start** (green light in Docker Desktop)

After enabling:
```powershell
# Verify cluster is running
kubectl cluster-info

# Set context to docker-desktop (if not automatic)
kubectl config use-context docker-desktop
```

### Option 2: Install minikube (Alternative)

```powershell
# Install via Chocolatey
choco install minikube

# Or download from: https://minikube.sigs.k8s.io/docs/start/
```

### Option 3: Install kind (Kubernetes in Docker)

```powershell
# Install via Chocolatey  
choco install kind

# Or download from: https://kind.sigs.k8s.io/docs/user/quick-start/
```

## 🚀 Deploy ResearchProject to Kubernetes

Once you have Kubernetes running:

### Step 1: Verify Setup
```powershell
# Check cluster
kubectl cluster-info

# Check our Docker image exists
docker images researchproject:latest
```

### Step 2: Deploy using our PowerShell script
```powershell
# Make script executable and run
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
./deploy-k8s.ps1
```

### Step 3: Manual deployment (if script doesn't work)
```powershell
# Apply individual files
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml  
kubectl apply -f k8s/hpa.yaml

# Check deployment status
kubectl get all -l app=my-app
```

### Step 4: Access the Service
```powershell
# Port forward to access locally
kubectl port-forward svc/my-app-service 8080:80

# Then test in another terminal:
Invoke-RestMethod -Uri "http://localhost:8080/health"
```

## 🧪 Testing Your Deployment

### Health Check
```powershell
Invoke-RestMethod -Uri "http://localhost:8080/health"
```

### Make a Prediction
```powershell
$body = @{
    cpu_request = 0.5
    memory_request = 512
    network_bandwidth_usage = 120
    cpu_usage = 0.7
    memory_usage = 480
    cpu_limit = 1.0
    memory_limit = 1024
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8080/predict" -Method POST -Body $body -ContentType "application/json"
```

### Check Metrics
```powershell
Invoke-RestMethod -Uri "http://localhost:8080/metrics"
```

### Monitor HPA (Horizontal Pod Autoscaler)
```powershell
# Watch HPA status
kubectl get hpa my-app-hpa -w

# Generate load to trigger scaling
# Run multiple prediction requests to increase CPU/memory usage
```

## 📊 Monitoring & Debugging

### View Logs
```powershell
kubectl logs -l app=my-app -f
```

### Check Pod Status
```powershell
kubectl get pods -l app=my-app
kubectl describe pod <pod-name>
```

### HPA Status
```powershell
kubectl describe hpa my-app-hpa
```

## 🔧 Troubleshooting

### If pods are not starting:
```powershell
kubectl describe pod <pod-name>
kubectl logs <pod-name>
```

### If service is not accessible:
```powershell
kubectl get svc my-app-service
kubectl port-forward svc/my-app-service 8080:80
```

### If HPA is not working:
```powershell
# Check metrics server is installed
kubectl get deployment metrics-server -n kube-system

# Install metrics server if needed (for Docker Desktop)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

## 🎯 What You'll See

When everything is working:
- ✅ **2 pods** running your ResearchProject service
- ✅ **LoadBalancer service** exposing port 80→8080
- ✅ **HPA** monitoring CPU, memory, and custom metrics
- ✅ **Health checks** keeping pods healthy
- ✅ **Prometheus metrics** available at /metrics

The HPA will automatically scale your service from 1-10 replicas based on:
- CPU utilization > 70%
- Memory utilization > 80%  
- Custom metric: predicted_spike_score > 0.7

## 🚀 Production Considerations

For production deployments, consider:
- Using a proper container registry
- Setting up Ingress controllers
- Configuring TLS/SSL
- Adding resource limits and requests
- Setting up monitoring with Prometheus + Grafana
- Implementing proper logging and observability