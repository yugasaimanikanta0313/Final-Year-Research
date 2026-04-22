# 🚀 KUBERNETES SETUP - STEP BY STEP

## Current Status: ❌ Kubernetes is NOT enabled

Please follow these exact steps:

### Step 1: Enable Kubernetes in Docker Desktop

1. **Right-click Docker Desktop icon** in your system tray (bottom-right corner)
2. **Click "Dashboard"** or just **open Docker Desktop**
3. **Look for the gear/settings icon** (⚙️) in the top-right corner and **click it**
4. **In the left sidebar, click "Kubernetes"**
5. **You'll see a checkbox labeled "Enable Kubernetes" - CHECK IT ☑️**
6. **Click the "Apply & Restart" button**
7. **Wait patiently** - this takes 3-5 minutes to download and start Kubernetes

### What you'll see:
- Docker Desktop will show "Kubernetes is starting..." 
- Eventually it will show "Kubernetes is running" with a green circle
- The Docker Desktop dashboard will show both Docker and Kubernetes as running

### Step 2: After Kubernetes is enabled, return here and run:

```powershell
kubectl cluster-info
```

If it shows cluster information instead of errors, then run:

```powershell
./verify-and-deploy.ps1
```

## 📞 Need Help?

If you're having trouble finding the Kubernetes option:
- Make sure Docker Desktop is updated to the latest version
- On some versions, Kubernetes might be under "Settings" → "Kubernetes"
- You might need to restart Docker Desktop completely

## 🎯 What happens next?

Once Kubernetes is enabled:
1. ✅ Our script will verify everything is working
2. ✅ Deploy your ResearchProject service (2 pods)
3. ✅ Set up auto-scaling (HPA)  
4. ✅ Create LoadBalancer service
5. ✅ You'll be able to access your API at http://localhost:8080

---
**WAITING FOR YOU TO ENABLE KUBERNETES IN DOCKER DESKTOP...**