#!/usr/bin/env python3

import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
import torch
from torch.utils.data import DataLoader, Dataset

print("Starting test training...")

# Simple dataset class for testing
class SimpleDataset(Dataset):
    def __init__(self, data, seq_len=10):
        self.data = torch.tensor(data, dtype=torch.float32)
        self.seq_len = seq_len
        
    def __len__(self):
        return max(0, len(self.data) - self.seq_len)
        
    def __getitem__(self, idx):
        x = self.data[idx:idx+self.seq_len]
        y = torch.randint(0, 50, (1,)).item()  # Random target for testing
        return x, y

# Load dataset
try:
    print("Loading dataset...")
    df = pd.read_csv('dataset/kubernetes_resource_allocation_dataset.csv')
    print(f"Dataset shape: {df.shape}")
    print(f"Columns: {df.columns.tolist()}")
    
    # Simple preprocessing
    feature_cols = ['cpu_request', 'memory_request', 'network_bandwidth_usage', 'cpu_usage', 'memory_usage']
    
    # Check if columns exist
    missing_cols = [col for col in feature_cols if col not in df.columns]
    if missing_cols:
        print(f"Missing columns: {missing_cols}")
        print(f"Available columns: {df.columns.tolist()}")
    else:
        print("All required columns found!")
        
        # Create simple data
        data = df[feature_cols].fillna(0).values[:1000]  # Use only first 1000 rows for testing
        scaler = MinMaxScaler()
        data_scaled = scaler.fit_transform(data)
        
        dataset = SimpleDataset(data_scaled)
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True)
        
        print(f"Dataset size: {len(dataset)}")
        print(f"Batch count: {len(dataloader)}")
        
        # Test one batch
        for xb, yb in dataloader:
            print(f"Batch shape: {xb.shape}, Target shape: {yb.shape if hasattr(yb, 'shape') else type(yb)}")
            break
            
        print("Test completed successfully!")
        
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()