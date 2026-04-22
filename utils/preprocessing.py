# import pandas as pd
# import numpy as np
# from sklearn.preprocessing import MinMaxScaler
# import torch
# from torch.utils.data import Dataset
#
# class TransformerDataset(Dataset):
#     def __init__(self, df, seq_len, feature_cols):
#         self.seq_len = seq_len
#         self.features = df[feature_cols].values
#         self.labels = df['node_id'].values
#
#     def __len__(self):
#         return len(self.features) - self.seq_len
#
#     def __getitem__(self, idx):
#         x = self.features[idx:idx+self.seq_len]
#         y = self.labels[idx+self.seq_len-1]
#         return torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.long)
#
# def preprocess_data(csv_path):
#     df = pd.read_csv(csv_path)
#     df['cpu_overprovisioned'] = (df['cpu_limit'] - df['cpu_usage']).clip(lower=0)
#     df['mem_overprovisioned'] = (df['memory_limit'] - df['memory_usage']).clip(lower=0)
#     df['cpu_underprovisioned'] = (df['cpu_usage'] - df['cpu_request']).clip(lower=0)
#     df['mem_underprovisioned'] = (df['memory_usage'] - df['memory_request']).clip(lower=0)
#
#     features = ['cpu_request', 'cpu_limit', 'memory_request', 'memory_limit',
#                 'cpu_usage', 'memory_usage', 'network_bandwidth_usage']
#     scaler = MinMaxScaler()
#     df[features] = scaler.fit_transform(df[features])
#     df['node_id'] = np.random.randint(0, 50, size=len(df))
#
#     return df, scaler
import pandas as pd
import numpy as np
import torch
from sklearn.preprocessing import MinMaxScaler
from torch.utils.data import Dataset
# def preprocess_data(path):
#     df = pd.read_csv(path)
#
#     # Drop non-numeric/categorical columns
#     drop_cols = ['pod_id', 'timestamp', 'target_node']
#     for col in drop_cols:
#         if col in df.columns:
#             df = df.drop(columns=[col])
#
#     # Keep only numeric columns
#     df = df.select_dtypes(include=[np.number])
#
#     scaler = MinMaxScaler()
#     scaled = scaler.fit_transform(df)
#     df_scaled = pd.DataFrame(scaled, columns=df.columns)
#
#     return df_scaled, scaler
def preprocess_data(path):
    df = pd.read_csv(path)

    # Drop non-numeric/categorical columns
    drop_cols = ['pod_id', 'timestamp', 'target_node']
    for col in drop_cols:
        if col in df.columns:
            df = df.drop(columns=[col])

    # Add derived columns (these are needed!)
    df['cpu_overprovisioned'] = (df['cpu_limit'] - df['cpu_usage']).clip(lower=0)
    df['mem_overprovisioned'] = (df['memory_limit'] - df['memory_usage']).clip(lower=0)
    df['cpu_underprovisioned'] = (df['cpu_usage'] - df['cpu_request']).clip(lower=0)
    df['mem_underprovisioned'] = (df['memory_usage'] - df['memory_request']).clip(lower=0)

    # Optional I/O metrics if present
    for col in ['disk_read_iops', 'disk_write_iops', 'disk_read_bytes', 'disk_write_bytes']:
        if col not in df.columns:
            df[col] = 0.0

    # Keep only numeric columns
    df = df.select_dtypes(include=[np.number])

    # Normalize numeric features
    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(df)
    df_scaled = pd.DataFrame(scaled, columns=df.columns)

    return df_scaled, scaler


class TransformerDataset(Dataset):
    def __init__(self, df, sequence_length, feature_cols, forecast_horizon=5):
        self.sequence_length = sequence_length
        self.forecast_horizon = forecast_horizon
        self.feature_cols = feature_cols
        self.df = df

    def __len__(self):
        return len(self.df) - self.sequence_length - self.forecast_horizon

    def __getitem__(self, idx):
        x = self.df[self.feature_cols].iloc[idx : idx + self.sequence_length].values
        y = self.df[['cpu_usage', 'memory_usage']].iloc[
            idx + self.sequence_length : idx + self.sequence_length + self.forecast_horizon
        ].values
        return torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.float32)
