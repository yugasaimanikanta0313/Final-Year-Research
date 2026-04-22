# Quick Kubernetes Status Check and Deploy
Write-Host "🔍 Checking Kubernetes status..." -ForegroundColor Cyan

# Check cluster
Write-Host "Cluster info:"
kubectl cluster-info

# Check current deployments
Write-Host "`nCurrent resources:"
kubectl get all

# Check our specific app
Write-Host "`nOur app status:"
kubectl get all -l app=my-app

# If deployment exists, let's check pod details
Write-Host "`nPod details:"
kubectl describe pods -l app=my-app

# Check if we need to redeploy
Write-Host "`nRedeploying application..."
kubectl delete deployment my-app --ignore-not-found=true
kubectl apply -f k8s/deployment-fixed.yaml

# Wait and check status
Write-Host "`nWaiting for deployment..."
Start-Sleep 10
kubectl get pods -l app=my-app

Write-Host "`nService status:"
kubectl get svc my-app-service