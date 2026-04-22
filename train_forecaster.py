import json
import os
import numpy as np
import torch
from torch.utils.data import DataLoader
from models.gpt2_spike_forecaster import GPT2ForSpikeForecasting
from utils.preprocessing import preprocess_data, TransformerDataset
from llama_inference import explain_decision_with_llama
import joblib

# Configuration
sequence_length = 10
forecast_horizon = 5
# Extend features to include I/O metrics if present (preprocessing will add 0.0 if missing)
feature_cols = ['cpu_request', 'memory_request', 'network_bandwidth_usage',
                'cpu_usage', 'memory_usage', 'cpu_limit', 'memory_limit',
                'disk_read_iops', 'disk_write_iops', 'disk_read_bytes', 'disk_write_bytes']
num_metrics = 2  # CPU and memory
batch_size = 32
epochs = 5

# Load data
dataset_path = os.path.join(os.path.dirname(__file__), 'dataset', 'kubernetes_resource_allocation_dataset.csv')
df, scaler = preprocess_data(dataset_path)
dataset = TransformerDataset(df, sequence_length, feature_cols, forecast_horizon)
dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

# Setup model
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = GPT2ForSpikeForecasting(len(feature_cols), forecast_horizon, num_metrics, sequence_length).to(device)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
criterion = torch.nn.MSELoss()

# Training
for epoch in range(epochs):
    model.train()
    total_loss = 0
    for xb, yb in dataloader:
        xb, yb = xb.to(device), yb.to(device)
        pred = model(xb)
        loss = criterion(pred, yb)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    print(f"Epoch {epoch+1} | Loss: {total_loss/len(dataloader):.4f}")

# Save artifacts
artifacts_dir = os.path.join(os.path.dirname(__file__), 'artifacts')
os.makedirs(artifacts_dir, exist_ok=True)
model_path = os.path.join(artifacts_dir, 'spike_forecaster.pt')
scaler_path = os.path.join(artifacts_dir, 'scaler.pkl')
meta_path = os.path.join(artifacts_dir, 'metadata.json')

torch.save(model.state_dict(), model_path)
joblib.dump(scaler, scaler_path)

metadata = {
    "feature_cols": feature_cols,
    "sequence_length": sequence_length,
    "forecast_horizon": forecast_horizon,
    "df_columns": df.columns.tolist(),
}
with open(meta_path, 'w', encoding='utf-8') as f:
    json.dump(metadata, f, indent=2)
print(f"✅ Saved model to {model_path} and scaler to {scaler_path}")

# Inference on sample
sample_input_path = os.path.join(os.path.dirname(__file__), 'sample_input', 'sample_pod.json')
with open(sample_input_path) as f:
    sample = json.load(f)

sample_normalized = {}
for i, feat in enumerate(feature_cols):
    sample_normalized[feat] = sample[feat] / scaler.data_max_[i]

input_seq = np.tile([sample_normalized[f] for f in feature_cols], (sequence_length, 1))
input_tensor = torch.tensor(input_seq, dtype=torch.float32).unsqueeze(0).to(device)

model.eval()
with torch.no_grad():
    forecast = model(input_tensor)[0].cpu().numpy()  # shape [5, 2]

# Check for spikes
cpu_forecast = forecast[:, 0]
mem_forecast = forecast[:, 1]

print("📈 CPU Forecast:", cpu_forecast)
print("📊 Memory Forecast:", mem_forecast)

if (cpu_forecast > 0.85).any():
    print("⚠️ CPU spike likely!")
if (mem_forecast > 0.85).any():
    print("⚠️ Memory spike likely!")

# Get explanation from LLaMA
explanation_input = {
    "historical_sequence": input_seq.tolist(),
    "forecast": forecast.tolist()
}
explanation = explain_decision_with_llama(explanation_input)
print(f"🧠 LLaMA Explanation: {explanation}")
