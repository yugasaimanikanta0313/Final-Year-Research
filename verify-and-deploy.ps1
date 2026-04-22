# Kubernetes Setup Verification & Deployment Script
# Run this after enabling Kubernetes in Docker Desktop

Write-Host "🔍 Verifying Kubernetes Setup..." -ForegroundColor Yellow

# Step 1: Check if kubectl can connect
Write-Host "`n1️⃣ Checking Kubernetes cluster connection..." -ForegroundColor Cyan
try {
    $clusterInfo = kubectl cluster-info 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Kubernetes cluster is running!" -ForegroundColor Green
        Write-Host $clusterInfo[0] -ForegroundColor White
    }
    else {
        Write-Host "❌ Kubernetes cluster is not accessible." -ForegroundColor Red
        Write-Host "Please enable Kubernetes in Docker Desktop:" -ForegroundColor Yellow
        Write-Host "   1. Open Docker Desktop" -ForegroundColor White
        Write-Host "   2. Go to Settings (⚙️)" -ForegroundColor White  
        Write-Host "   3. Click 'Kubernetes' tab" -ForegroundColor White
        Write-Host "   4. Check 'Enable Kubernetes'" -ForegroundColor White
        Write-Host "   5. Click 'Apply & Restart'" -ForegroundColor White
        Write-Host "   6. Wait for green status" -ForegroundColor White
        exit 1
    }
}
catch {
    Write-Host "❌ kubectl not working. Error: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Step 2: Check Docker image
Write-Host "`n2️⃣ Checking ResearchProject Docker image..." -ForegroundColor Cyan
try {
    docker image inspect researchproject:latest | Out-Null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Docker image 'researchproject:latest' found!" -ForegroundColor Green
    }
    else {
        Write-Host "❌ Docker image 'researchproject:latest' not found!" -ForegroundColor Red
        Write-Host "Please build the image first:" -ForegroundColor Yellow
        Write-Host "   docker build -t researchproject:latest ." -ForegroundColor White
        exit 1
    }
}
catch {
    Write-Host "❌ Docker not accessible. Error: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Step 3: Set context to docker-desktop
Write-Host "`n3️⃣ Setting Kubernetes context..." -ForegroundColor Cyan
kubectl config use-context docker-desktop
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Context set to docker-desktop" -ForegroundColor Green
}

# Step 4: Check if metrics server is available (needed for HPA)
Write-Host "`n4️⃣ Checking metrics server..." -ForegroundColor Cyan
$metricsServer = kubectl get deployment metrics-server -n kube-system 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Metrics server is available" -ForegroundColor Green
}
else {
    Write-Host "⚠️ Metrics server not found - installing..." -ForegroundColor Yellow
    kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
}

Write-Host "`n🚀 Ready to deploy! Starting deployment..." -ForegroundColor Green
Write-Host "=" * 50 -ForegroundColor Gray

# Deploy the application
Write-Host "`n📦 Deploying ResearchProject to Kubernetes..." -ForegroundColor Yellow

Write-Host "`n1. Deploying application..." -ForegroundColor Cyan
kubectl apply -f k8s/deployment.yaml
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Deployment applied successfully" -ForegroundColor Green
}

Write-Host "`n2. Creating service..." -ForegroundColor Cyan  
kubectl apply -f k8s/service.yaml
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Service applied successfully" -ForegroundColor Green
}

Write-Host "`n3. Setting up HPA (Horizontal Pod Autoscaler)..." -ForegroundColor Cyan
kubectl apply -f k8s/hpa.yaml  
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ HPA applied successfully" -ForegroundColor Green
}

# Wait for deployment to be ready
Write-Host "`n⏳ Waiting for pods to be ready..." -ForegroundColor Yellow
kubectl wait --for=condition=available --timeout=300s deployment/my-app

# Show status
Write-Host "`n📊 Deployment Status:" -ForegroundColor Green
kubectl get all -l app=my-app

Write-Host "`n🎯 Service Information:" -ForegroundColor Green
kubectl get svc my-app-service

# Instructions for accessing the service
Write-Host "`n🌐 Access Your Service:" -ForegroundColor Cyan
Write-Host "Run this command in a new PowerShell window:" -ForegroundColor Yellow
Write-Host "   kubectl port-forward svc/my-app-service 8080:80" -ForegroundColor White
Write-Host ""
Write-Host "Then test your endpoints:" -ForegroundColor Yellow
Write-Host "   Health: Invoke-RestMethod -Uri 'http://localhost:8080/health'" -ForegroundColor White
Write-Host "   Metrics: Invoke-RestMethod -Uri 'http://localhost:8080/metrics'" -ForegroundColor White

Write-Host "`n📈 Monitor Autoscaling:" -ForegroundColor Cyan
Write-Host "   kubectl get hpa my-app-hpa -w" -ForegroundColor White

Write-Host "`n📋 View Logs:" -ForegroundColor Cyan
Write-Host "   kubectl logs -l app=my-app -f" -ForegroundColor White

Write-Host "`n✅ ResearchProject successfully deployed to Kubernetes!" -ForegroundColor Green