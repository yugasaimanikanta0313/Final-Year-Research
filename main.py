# import json
# import numpy as np
# import torch
# from torch.utils.data import DataLoader
# from utils.preprocessing import preprocess_data, TransformerDataset
# from models.gpt2_transformer_scheduler import GPT2ForResourceClassification
#
# # Configuration
# sequence_length = 10
# feature_cols = ['cpu_request', 'memory_request', 'network_bandwidth_usage',
#                 'cpu_usage', 'memory_usage', 'cpu_overprovisioned',
#                 'mem_overprovisioned', 'cpu_underprovisioned', 'mem_underprovisioned']
# output_dim = 50
#
# # Load dataset
# df, scaler = preprocess_data('dataset/kubernetes_resource_allocation_dataset.csv')
# dataset = TransformerDataset(df, sequence_length, feature_cols)
# dataloader = DataLoader(dataset, batch_size=32, shuffle=True)
#
# # Model setup
# device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
# model = GPT2ForResourceClassification(len(feature_cols), output_dim, sequence_length).to(device)
# optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
# criterion = torch.nn.CrossEntropyLoss()
#
# # Training loop
# for epoch in range(5):
#     total_loss = 0
#     for xb, yb in dataloader:
#         xb, yb = xb.to(device), yb.to(device)
#         output = model(xb)
#         loss = criterion(output, yb)
#         optimizer.zero_grad()
#         loss.backward()
#         optimizer.step()
#         total_loss += loss.item()
#     print(f"Epoch {epoch+1}: Loss = {total_loss/len(dataloader):.4f}")
#
# # Inference from sample_pod.json
# with open('sample_input/sample_pod.json') as f:
#     sample_pod = json.load(f)
#
# sample_pod_normalized = {}
# for i, feature in enumerate(['cpu_request', 'memory_request', 'network_bandwidth_usage',
#                              'cpu_usage', 'memory_usage', 'cpu_limit', 'memory_limit']):
#     sample_pod_normalized[feature] = sample_pod[feature] / scaler.data_max_[i]
#
# sample_pod_normalized.update({
#     'cpu_overprovisioned': 0,
#     'mem_overprovisioned': 0,
#     'cpu_underprovisioned': 0,
#     'mem_underprovisioned': 0
# })
#
# input_seq = np.tile([sample_pod_normalized[f] for f in feature_cols], (sequence_length, 1))
# input_tensor = torch.tensor(input_seq, dtype=torch.float32).unsqueeze(0).to(device)
# model.eval()
# with torch.no_grad():
#     prediction = model(input_tensor)
#     predicted_node = torch.argmax(prediction, dim=-1).item()
#
# print(f"✅ Recommended node (from Transformer): node_{predicted_node}")
import json
import numpy as np
import torch
from torch.utils.data import DataLoader
from utils.preprocessing import preprocess_data, TransformerDataset
from models.gpt2_transformer_scheduler import GPT2ForResourceClassification
from llama_inference import explain_decision_with_llama  # NEW

# Configuration
sequence_length = 10
feature_cols = ['cpu_request', 'memory_request', 'network_bandwidth_usage',
                'cpu_usage', 'memory_usage', 'cpu_overprovisioned',
                'mem_overprovisioned', 'cpu_underprovisioned', 'mem_underprovisioned']
output_dim = 50

# Load and preprocess dataset
df, scaler = preprocess_data('dataset/kubernetes_resource_allocation_dataset.csv')
dataset = TransformerDataset(df, sequence_length, feature_cols)
dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

# Model setup
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = GPT2ForResourceClassification(len(feature_cols), output_dim, sequence_length).to(device)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
criterion = torch.nn.CrossEntropyLoss()

# Training loop
for epoch in range(5):
    total_loss = 0
    for xb, yb in dataloader:
        xb, yb = xb.to(device), yb.to(device)
        output = model(xb)
        loss = criterion(output, yb)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    print(f"Epoch {epoch+1}: Loss = {total_loss/len(dataloader):.4f}")

# Predict on sample pod
with open('sample_input/sample_pod.json') as f:
    sample_pod = json.load(f)

# Normalize sample input
sample_pod_normalized = {}
for i, feature in enumerate(['cpu_request', 'memory_request', 'network_bandwidth_usage',
                             'cpu_usage', 'memory_usage', 'cpu_limit', 'memory_limit']):
    sample_pod_normalized[feature] = sample_pod[feature] / scaler.data_max_[i]

sample_pod_normalized.update({
    'cpu_overprovisioned': 0,
    'mem_overprovisioned': 0,
    'cpu_underprovisioned': 0,
    'mem_underprovisioned': 0
})

# Prepare input for GPT2
input_seq = np.tile([sample_pod_normalized[f] for f in feature_cols], (sequence_length, 1))
input_tensor = torch.tensor(input_seq, dtype=torch.float32).unsqueeze(0).to(device)

model.eval()
with torch.no_grad():
    prediction = model(input_tensor)
    predicted_node = torch.argmax(prediction, dim=-1).item()

print(f"✅ Recommended node (from Transformer): node_{predicted_node}")

# 🔍 Use LLaMA to generate a reasoning explanation
explanation = explain_decision_with_llama(sample_pod, predicted_node)
print(f"🧠 LLaMA Explanation: {explanation}")
