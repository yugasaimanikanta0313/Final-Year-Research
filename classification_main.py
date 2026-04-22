#!/usr/bin/env python3

import json
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset
from sklearn.preprocessing import MinMaxScaler
from models.gpt2_transformer_scheduler import GPT2ForResourceClassification

print("Starting classification training with proper dataset...")

# Simple classification dataset
class ClassificationDataset(Dataset):
    def __init__(self, df, seq_len, feature_cols):
        self.seq_len = seq_len
        self.features = df[feature_cols].values
        self.labels = df['node_id'].values  # Use node_id as classification target
        
    def __len__(self):
        return len(self.features) - self.seq_len
        
    def __getitem__(self, idx):
        x = self.features[idx:idx+self.seq_len]
        y = self.labels[idx+self.seq_len-1]  # Predict the next node
        return torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.long)

def preprocess_classification_data(csv_path):
    df = pd.read_csv(csv_path)
    
    # Add derived features
    df['cpu_overprovisioned'] = (df['cpu_limit'] - df['cpu_usage']).clip(lower=0)
    df['mem_overprovisioned'] = (df['memory_limit'] - df['memory_usage']).clip(lower=0)
    df['cpu_underprovisioned'] = (df['cpu_usage'] - df['cpu_request']).clip(lower=0)
    df['mem_underprovisioned'] = (df['memory_usage'] - df['memory_request']).clip(lower=0)
    
    # Create node_id from node_name if it exists, otherwise create random ones
    if 'node_name' in df.columns:
        unique_nodes = df['node_name'].unique()
        node_mapping = {node: i for i, node in enumerate(unique_nodes)}
        df['node_id'] = df['node_name'].map(node_mapping)
        print(f"Created node mapping from {len(unique_nodes)} unique nodes")
    else:
        # Create random node IDs for demonstration
        df['node_id'] = np.random.randint(0, 50, size=len(df))
        print("Created random node IDs")
    
    # Normalize features
    feature_cols = ['cpu_request', 'memory_request', 'network_bandwidth_usage',
                    'cpu_usage', 'memory_usage', 'cpu_overprovisioned',
                    'mem_overprovisioned', 'cpu_underprovisioned', 'mem_underprovisioned']
    
    scaler = MinMaxScaler()
    df[feature_cols] = scaler.fit_transform(df[feature_cols])
    
    return df, scaler, feature_cols

# Configuration
sequence_length = 10
output_dim = 50

try:
    print("Loading and preprocessing dataset...")
    df, scaler, feature_cols = preprocess_classification_data('dataset/kubernetes_resource_allocation_dataset.csv')
    print(f"Dataset shape: {df.shape}")
    print(f"Node ID range: {df['node_id'].min()} - {df['node_id'].max()}")
    
    # Use only a subset for faster training
    df_subset = df.head(5000)  # Use first 5000 rows
    
    dataset = ClassificationDataset(df_subset, sequence_length, feature_cols)
    print(f"Dataset size: {len(dataset)}")
    
    dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

    # Model setup
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    model = GPT2ForResourceClassification(len(feature_cols), output_dim, sequence_length).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
    criterion = torch.nn.CrossEntropyLoss()
    
    print("Starting training...")
    
    # Training loop
    for epoch in range(3):  # Reduced epochs for testing
        total_loss = 0
        batch_count = 0
        for xb, yb in dataloader:
            xb, yb = xb.to(device), yb.to(device)
            output = model(xb)
            loss = criterion(output, yb)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            batch_count += 1
            
            if batch_count % 20 == 0:
                print(f"  Batch {batch_count}/{len(dataloader)}, Loss: {loss.item():.4f}")
                
        avg_loss = total_loss/len(dataloader)
        print(f"Epoch {epoch+1}: Average Loss = {avg_loss:.4f}")

    # Simple prediction
    print("Making prediction on sample data...")
    with open('sample_input/sample_pod.json') as f:
        sample_pod = json.load(f)

    # Normalize sample input
    sample_pod_normalized = {}
    feature_mapping = ['cpu_request', 'memory_request', 'network_bandwidth_usage',
                      'cpu_usage', 'memory_usage', 'cpu_limit', 'memory_limit']
    
    for i, feature in enumerate(feature_mapping):
        if feature in sample_pod:
            # Use the scaler's scale and min values
            val = sample_pod[feature]
            if hasattr(scaler, 'data_max_') and i < len(scaler.data_max_):
                val = val / max(scaler.data_max_[i], 1e-8)
            sample_pod_normalized[feature] = val
        else:
            sample_pod_normalized[feature] = 0.0

    sample_pod_normalized.update({
        'cpu_overprovisioned': 0,
        'mem_overprovisioned': 0,
        'cpu_underprovisioned': 0,
        'mem_underprovisioned': 0
    })

    # Prepare input for model
    input_seq = np.tile([sample_pod_normalized[f] for f in feature_cols], (sequence_length, 1))
    input_tensor = torch.tensor(input_seq, dtype=torch.float32).unsqueeze(0).to(device)

    model.eval()
    with torch.no_grad():
        prediction = model(input_tensor)
        predicted_node = torch.argmax(prediction, dim=-1).item()

    print(f"✅ Recommended node (from Transformer): node_{predicted_node}")
    print("Training completed successfully!")

except Exception as e:
    print(f"Error during training: {e}")
    import traceback
    traceback.print_exc()