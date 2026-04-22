# ResearchProject Kubernetes Deployment Script (PowerShell)
# This script deploys the ResearchProject service to a Kubernetes cluster

Write-Host "🚀 Starting ResearchProject Kubernetes Deployment..." -ForegroundColor Green

# Function to check if command exists
function Test-Command($Command) {
    try {
        Get-Command $Command -ErrorAction Stop
        return $true
    }
    catch {
        return $false
    }
}

# Check prerequisites
Write-Host "📋 Checking prerequisites..." -ForegroundColor Yellow

if (-not (Test-Command "kubectl")) {
    Write-Host "❌ kubectl is not installed. Please install kubectl first." -ForegroundColor Red
    exit 1
}

if (-not (Test-Command "docker")) {
    Write-Host "❌ Docker is not installed. Please install Docker first." -ForegroundColor Red
    exit 1
}

# Check if kubectl can connect to cluster
Write-Host "🔍 Checking Kubernetes cluster connection..." -ForegroundColor Yellow
try {
    kubectl cluster-info | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot connect to cluster"
    }
}
catch {
    Write-Host "❌ Cannot connect to Kubernetes cluster. Please check your kubectl configuration." -ForegroundColor Red
    Write-Host "💡 Make sure you have:" -ForegroundColor Cyan
    Write-Host "   - A running Kubernetes cluster (minikube, kind, or cloud cluster)" -ForegroundColor Cyan
    Write-Host "   - Proper kubectl context configured" -ForegroundColor Cyan
    exit 1
}

Write-Host "✅ Connected to Kubernetes cluster:" -ForegroundColor Green
kubectl cluster-info | Select-Object -First 1

# Check if Docker image exists locally
Write-Host "🔍 Checking for ResearchProject Docker image..." -ForegroundColor Yellow
try {
    docker image inspect researchproject:latest | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Image not found"
    }
}
catch {
    Write-Host "❌ Docker image 'researchproject:latest' not found locally." -ForegroundColor Red
    Write-Host "💡 Please build the Docker image first:" -ForegroundColor Cyan
    Write-Host "   docker build -t researchproject:latest ." -ForegroundColor Cyan
    exit 1
}

Write-Host "✅ Docker image 'researchproject:latest' found" -ForegroundColor Green

# Load image to cluster (for kind/minikube)
$ClusterType = kubectl config current-context
if ($ClusterType -like "*kind*") {
    Write-Host "📦 Loading image to kind cluster..." -ForegroundColor Yellow
    kind load docker-image researchproject:latest
}
elseif ($ClusterType -like "*minikube*") {
    Write-Host "📦 Loading image to minikube..." -ForegroundColor Yellow
    minikube image load researchproject:latest
}
else {
    Write-Host "🌐 Assuming cloud cluster - image should be available" -ForegroundColor Cyan
}

# Deploy to Kubernetes
Write-Host "🚀 Deploying ResearchProject to Kubernetes..." -ForegroundColor Green

# Apply the individual k8s files
Write-Host "📄 Applying deployment..." -ForegroundColor Yellow
kubectl apply -f k8s/deployment.yaml

Write-Host "📄 Applying service..." -ForegroundColor Yellow
kubectl apply -f k8s/service.yaml

Write-Host "📄 Applying HPA..." -ForegroundColor Yellow
kubectl apply -f k8s/hpa.yaml

# Wait for deployment to be ready
Write-Host "⏳ Waiting for deployment to be ready..." -ForegroundColor Yellow
kubectl wait --for=condition=available --timeout=300s deployment/my-app

# Get service information
Write-Host "📊 Deployment Status:" -ForegroundColor Green
kubectl get all -l app=my-app

Write-Host ""
Write-Host "🎯 Service Endpoints:" -ForegroundColor Green
kubectl get svc my-app-service

# Check if LoadBalancer has external IP
$ExternalIP = kubectl get svc my-app-service -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
if ([string]::IsNullOrEmpty($ExternalIP)) {
    $ExternalIP = kubectl get svc my-app-service -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'
}

Write-Host ""
if ([string]::IsNullOrEmpty($ExternalIP)) {
    Write-Host "📝 To access your service:" -ForegroundColor Cyan
    Write-Host "   kubectl port-forward svc/my-app-service 8080:80" -ForegroundColor White
    Write-Host "   Then access: http://localhost:8080" -ForegroundColor White
}
else {
    Write-Host "🌐 Service accessible at: http://$ExternalIP" -ForegroundColor Green
}

Write-Host ""
Write-Host "📈 Monitor HPA status:" -ForegroundColor Cyan
Write-Host "   kubectl get hpa my-app-hpa" -ForegroundColor White
Write-Host ""
Write-Host "📊 View logs:" -ForegroundColor Cyan
Write-Host "   kubectl logs -l app=my-app -f" -ForegroundColor White
Write-Host ""
Write-Host "🧪 Test endpoints:" -ForegroundColor Cyan
Write-Host "   # Health check" -ForegroundColor Gray
Write-Host "   Invoke-RestMethod -Uri 'http://localhost:8080/health'" -ForegroundColor White
Write-Host "   # Prediction" -ForegroundColor Gray
Write-Host "   `$body = @{cpu_request=0.5; memory_request=512; cpu_usage=0.7; memory_usage=480; cpu_limit=1.0; memory_limit=1024} | ConvertTo-Json" -ForegroundColor White
Write-Host "   Invoke-RestMethod -Uri 'http://localhost:8080/predict' -Method POST -Body `$body -ContentType 'application/json'" -ForegroundColor White
Write-Host "   # Metrics" -ForegroundColor Gray
Write-Host "   Invoke-RestMethod -Uri 'http://localhost:8080/metrics'" -ForegroundColor White

Write-Host ""
Write-Host "✅ ResearchProject deployment completed successfully!" -ForegroundColor Green