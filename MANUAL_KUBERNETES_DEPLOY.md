# 🚀 MANUAL KUBERNETES DEPLOYMENT GUIDE

## Your Kubernetes cluster is running! Let's deploy step by step.

### Step 1: Check current status
Run these commands in PowerShell:

```powershell
# Change to project directory
cd "d:\ResearchProject"

# Check cluster is working
kubectl cluster-info

# See what's currently deployed
kubectl get all
```

### Step 2: Deploy ResearchProject
```powershell
# Deploy the application
kubectl apply -f k8s/deployment-fixed.yaml
kubectl apply -f k8s/service.yaml

# Check deployment status
kubectl get all -l app=my-app
```

### Step 3: Wait for pods to be ready
```powershell
# Watch pods starting (press Ctrl+C when ready)
kubectl get pods -l app=my-app -w

# Check detailed pod status if needed
kubectl describe pods -l app=my-app
```

### Step 4: Access your service
```powershell
# Port forward to access locally
kubectl port-forward svc/my-app-service 8080:80

# Keep this running and open NEW PowerShell window to test:
```

### Step 5: Test your deployed service
In a NEW PowerShell window:
```powershell
# Health check
Invoke-RestMethod -Uri "http://localhost:8080/health"

# Make a prediction
$body = @{
    cpu_request = 0.5
    memory_request = 512
    cpu_usage = 0.7
    memory_usage = 480
    cpu_limit = 1.0
    memory_limit = 1024
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8080/predict" -Method POST -Body $body -ContentType "application/json"

# Check metrics
Invoke-RestMethod -Uri "http://localhost:8080/metrics"
```

### Step 6: Set up autoscaling (optional)
```powershell
# Wait for metrics-server to be ready (may take 2-3 minutes)
kubectl get pods -n kube-system -l k8s-app=metrics-server

# Apply HPA when metrics-server is ready
kubectl apply -f k8s/hpa.yaml

# Check HPA status
kubectl get hpa my-app-hpa
```

### 🔍 Troubleshooting Commands:

If pods are not starting:
```powershell
kubectl describe pods -l app=my-app
kubectl logs -l app=my-app
```

If you get "ErrImageNeverPull" or "ImagePullBackOff":
```powershell
# Check if image exists locally
docker images researchproject:latest

# If needed, rebuild the image
docker build -t researchproject:latest .
```

### 🎯 Expected Results:

When everything is working:
- ✅ 2 pods running with status "Running"
- ✅ LoadBalancer service with CLUSTER-IP assigned
- ✅ Health endpoint returns `{"status": "healthy", "service": "prediction"}`
- ✅ Prediction endpoint returns spike scores
- ✅ Metrics endpoint returns Prometheus metrics
- ✅ HPA shows current CPU/memory usage

### 🚨 If Something Goes Wrong:

1. **Pods stuck in "Pending"**: Check `kubectl describe pods`
2. **Pods "ErrImagePull"**: Run `docker images` to verify image exists
3. **Service not accessible**: Make sure port-forward is running
4. **HPA not working**: Wait for metrics-server to be ready

---

## 📞 Let me know what you see when you run these commands!

Tell me:
1. What does `kubectl get all -l app=my-app` show?
2. Are the pods "Running" or do you see any errors?
3. Can you access the health endpoint?

Then I can help you troubleshoot any issues! 🚀