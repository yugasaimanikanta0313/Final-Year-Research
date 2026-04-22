import subprocess

def preheat_instance():
    subprocess.run(["kubectl", "scale", "deployment/my-app", "--replicas=3"])