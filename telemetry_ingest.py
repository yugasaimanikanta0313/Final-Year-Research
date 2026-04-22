import requests
import time

PROMETHEUS_URL = "http://localhost:9090/api/v1/query"
QUERY = 'sum(rate(container_cpu_usage_seconds_total[1m])) by (pod)'

def fetch_metrics():
    response = requests.get(PROMETHEUS_URL, params={'query': QUERY})
    data = response.json()
    # Parse and transform data as needed for your model
    return data

def run_ingestion_loop(interval=60):
    while True:
        metrics = fetch_metrics()
        # Call your model or save metrics for batch processing
        print(metrics)
        time.sleep(interval)

if __name__ == "__main__":
    run_ingestion_loop()