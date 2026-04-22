# import subprocess
# import json
# def explain_decision_with_llama(pod_features, predicted_node):
#     prompt = (
#         f"A Kubernetes scheduler using AI Transformers has selected node {predicted_node} "
#         f"for a pod with the following specs:\n\n"
#         f"{json.dumps(pod_features, indent=2)}\n\n"
#         f"Explain why this node may have been selected based on resource optimization, "
#         f"under/over-provisioning, and load balancing."
#     )
#
#     try:
#         result = subprocess.run(
#             ['ollama', 'run', 'llama3.2', prompt],
#             stdout=subprocess.PIPE,
#             stderr=subprocess.PIPE,
#             encoding='utf-8',  # 💥 fix encoding issue
#             timeout=60
#         )
#         return result.stdout.strip()
#     except subprocess.TimeoutExpired:
#         return "⚠️ LLaMA model timed out."
#     except Exception as e:
#         return f"⚠️ Error during LLaMA inference: {e}"
# import subprocess
# import json
# import sys
#
# def explain_decision_with_llama(input_data):
#     """
#     Sends a prompt to the LLaMA 3 model via Ollama with resource forecasting data and returns an explanation.
#     Only asks LLaMA to analyze anomalies without suggesting preventive actions.
#     """
#     historical = input_data.get("historical_sequence", [])
#     forecast = input_data.get("forecast", [])
#
#     prompt = (
#         "You are an AI assistant for Kubernetes resource management. "
#         "Analyze the resource behavior from the historical CPU and memory metrics and a forecast for the next 5 time steps.\n\n"
#         f"Historical Data (last {len(historical)} timesteps):\n{json.dumps(historical)}\n\n"
#         f"Forecast (next 5 timesteps):\n{json.dumps(forecast)}\n\n"
#         "Do you observe any anomalies or spikes in CPU or memory usage?\n"
#         "Strictly do NOT provide any preventive or optimization suggestions. Just explain the behavior and point out any anomalies."
#     )
#
#     try:
#         result = subprocess.run(
#             ["ollama", "run", "qwen2.5:1.5b", prompt],
#             capture_output=True,
#             text=True,
#             encoding='utf-8',
#             timeout=180
#         )
#
#         if result.returncode != 0:
#             return f"❌ LLaMA error: {result.stderr.strip()}"
#
#         return result.stdout.strip()
#
#     except FileNotFoundError:
#         return "❌ Ollama is not installed or not in PATH."
#     except subprocess.TimeoutExpired:
#         return "❌ LLaMA inference timed out."
#     except UnicodeDecodeError as e:
#         return f"❌ Unicode decode error: {str(e)}"
import requests
import json
import sys
import os

def explain_decision_with_llama(input_data):
    """
    Uses the Qwen 0.5B model via Ollama to analyze anomalies in resource forecast.
    """
    historical = input_data.get("historical_sequence", [])
    forecast = input_data.get("forecast", [])

    prompt = (
        "You are an AI assistant for Kubernetes resource management. "
        "Analyze the resource behavior from the historical CPU and memory metrics and a forecast for the next 5 time steps.\n\n"
        f"Historical Data (last {len(historical)} timesteps):\n{json.dumps(historical)}\n\n"
        f"Forecast (next 5 timesteps):\n{json.dumps(forecast)}\n\n"
        "Do you observe any anomalies or spikes in CPU or memory usage?\n"
        "Strictly do NOT provide any preventive or optimization suggestions. Just explain the behavior and point out any anomalies."
    )

    # Fallback to localhost if host.docker.internal isn't resolving 
    # (like when running py script directly on Windows outside Docker)
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    url = f"{ollama_host}/api/generate"

    try:
        response = requests.post(
            url,
            json={
                "model": "qwen2.5:0.5b",
                "prompt": prompt,
                "stream": False
            },
            timeout=180
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()

    except requests.exceptions.ConnectionError:
        return f"❌ Cannot connect to Ollama at {ollama_host}. Is it running?"
    except requests.exceptions.Timeout:
        return "❌ Qwen inference timed out."
    except Exception as e:
        return f"❌ Qwen error: {str(e)}"


def activate_heater_if_needed(llm_output):
    """
    Checks LLM output and activates heater if anomaly is detected.
    """
    keywords = ["anomaly", "spike", "surge", "unusual", "high usage"]
    if any(kw in llm_output.lower() for kw in keywords):
        print("🔥 Heater activated: Resource spike detected based on Qwen analysis.")
    else:
        print("✅ No heater activation needed.")


# Example use case (from train_forecaster.py or wherever):
if __name__ == "__main__":
    # Example dummy input
    input_data = {
        "historical_sequence": [[0.2, 0.3], [0.4, 0.5], [0.6, 0.7]],
        "forecast": [[0.8, 0.85], [0.9, 0.95], [0.7, 0.75], [0.6, 0.65], [0.9, 0.95]]
    }

    explanation = explain_decision_with_llama(input_data)
    print("🧠 Qwen Analysis:\n", explanation)
    activate_heater_if_needed(explanation)
