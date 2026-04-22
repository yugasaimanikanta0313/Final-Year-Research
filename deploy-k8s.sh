#!/bin/bash

# ResearchProject Kubernetes Deployment Script
# This script deploys the ResearchProject service to a Kubernetes cluster

echo "🚀 Starting ResearchProject Kubernetes Deployment..."

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "📋 Checking prerequisites..."

if ! command_exists kubectl; then
    echo "❌ kubectl is not installed. Please install kubectl first."
    exit 1
fi

if ! command_exists docker; then
    echo "❌ Docker is not installed. Please install Docker first."  
    exit 1
fi

# Check if kubectl can connect to cluster
echo "🔍 Checking Kubernetes cluster connection..."
if ! kubectl cluster-info >/dev/null 2>&1; then
    echo "❌ Cannot connect to Kubernetes cluster. Please check your kubectl configuration."
    echo "💡 Make sure you have:"
    echo "   - A running Kubernetes cluster (minikube, kind, or cloud cluster)"
    echo "   - Proper kubectl context configured"
    exit 1
fi

echo "✅ Connected to Kubernetes cluster:"
kubectl cluster-info | head -n 1

# Check if Docker image exists locally
echo "🔍 Checking for ResearchProject Docker image..."
if ! docker image inspect researchproject:latest >/dev/null 2>&1; then
    echo "❌ Docker image 'researchproject:latest' not found locally."
    echo "💡 Please build the Docker image first:"
    echo "   docker build -t researchproject:latest ."
    exit 1
fi

echo "✅ Docker image 'researchproject:latest' found"

# Load image to cluster (for kind/minikube)
CLUSTER_TYPE=$(kubectl config current-context)
if [[ $CLUSTER_TYPE == *"kind"* ]]; then
    echo "📦 Loading image to kind cluster..."
    kind load docker-image researchproject:latest
elif [[ $CLUSTER_TYPE == *"minikube"* ]]; then
    echo "📦 Loading image to minikube..."
    minikube image load researchproject:latest
else
    echo "🌐 Assuming cloud cluster - image should be available"
fi

# Deploy to Kubernetes
echo "🚀 Deploying ResearchProject to Kubernetes..."

# Apply the individual k8s files
echo "📄 Applying deployment..."
kubectl apply -f k8s/deployment.yaml

echo "📄 Applying service..."  
kubectl apply -f k8s/service.yaml

echo "📄 Applying HPA..."
kubectl apply -f k8s/hpa.yaml

# Wait for deployment to be ready
echo "⏳ Waiting for deployment to be ready..."
kubectl wait --for=condition=available --timeout=300s deployment/my-app

# Get service information
echo "📊 Deployment Status:"
kubectl get all -l app=my-app

echo ""
echo "🎯 Service Endpoints:"
kubectl get svc my-app-service

# Check if LoadBalancer has external IP
EXTERNAL_IP=$(kubectl get svc my-app-service -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
if [ -z "$EXTERNAL_IP" ]; then
    EXTERNAL_IP=$(kubectl get svc my-app-service -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
fi

if [ -z "$EXTERNAL_IP" ]; then
    echo ""
    echo "📝 To access your service:"
    echo "   kubectl port-forward svc/my-app-service 8080:80"
    echo "   Then access: http://localhost:8080"
else
    echo ""
    echo "🌐 Service accessible at: http://$EXTERNAL_IP"
fi

echo ""
echo "📈 Monitor HPA status:"
echo "   kubectl get hpa my-app-hpa"
echo ""
echo "📊 View logs:"
echo "   kubectl logs -l app=my-app -f"
echo ""
echo "🧪 Test endpoints:"
echo "   # Health check"
echo "   curl http://localhost:8080/health"
echo "   # Prediction"
echo "   curl -X POST http://localhost:8080/predict -H 'Content-Type: application/json' -d '{\"cpu_request\":0.5,\"memory_request\":512,\"cpu_usage\":0.7,\"memory_usage\":480,\"cpu_limit\":1.0,\"memory_limit\":1024}'"
echo "   # Metrics"
echo "   curl http://localhost:8080/metrics"

echo ""
echo "✅ ResearchProject deployment completed successfully!"