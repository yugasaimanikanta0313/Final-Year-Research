#!/usr/bin/env python3

import requests
import json

# Test the demo service
base_url = "http://127.0.0.1:8080"

def test_service():
    try:
        # Test root endpoint
        print("Testing root endpoint...")
        response = requests.get(f"{base_url}/")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        print()
        
        # Test health endpoint
        print("Testing health endpoint...")
        response = requests.get(f"{base_url}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        print()
        
        # Test prediction endpoint
        print("Testing prediction endpoint...")
        test_data = {
            "cpu_request": 0.5,
            "memory_request": 1024,
            "network_bandwidth_usage": 100,
            "cpu_usage": 0.7,
            "memory_usage": 800,
            "cpu_limit": 1.0,
            "memory_limit": 2048
        }
        
        response = requests.post(f"{base_url}/predict", json=test_data)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        print()
        
        # Test explanation endpoint
        print("Testing explanation endpoint...")
        response = requests.post(f"{base_url}/explain", json=test_data)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        print()
        
        # Test metrics endpoint
        print("Testing metrics endpoint...")
        response = requests.get(f"{base_url}/metrics")
        print(f"Status: {response.status_code}")
        print(f"Metrics (first 500 chars): {response.text[:500]}...")
        
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to service. Make sure it's running on http://127.0.0.1:8080")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_service()