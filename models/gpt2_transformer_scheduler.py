import torch
from torch import nn
from transformers import GPT2Model, GPT2Config

class GPT2ForResourceClassification(nn.Module):
    def __init__(self, feature_size, output_dim, seq_len):
        super().__init__()
        self.config = GPT2Config(
            n_embd=128,
            n_layer=4,
            n_head=4,
            n_positions=seq_len,
            n_ctx=seq_len,
            vocab_size=1
        )
        self.gpt2 = GPT2Model(self.config)
        self.feature_proj = nn.Linear(feature_size, self.config.n_embd)
        self.head = nn.Linear(self.config.n_embd, output_dim)

    def forward(self, x):
        x = self.feature_proj(x)
        x = self.gpt2(inputs_embeds=x).last_hidden_state[:, -1, :]
        return self.head(x)
#
# import torch
# from torch import nn
# from transformers import GPT2Model, GPT2Config
#
#
# class GPT2ForSpikeForecasting(nn.Module):
#     def __init__(self, feature_size, forecast_horizon, num_metrics, seq_len):
#         super().__init__()
#         self.config = GPT2Config(
#             n_embd=128,
#             n_layer=4,
#             n_head=4,
#             n_positions=seq_len,
#             n_ctx=seq_len,
#             vocab_size=1
#         )
#         self.gpt2 = GPT2Model(self.config)
#         self.feature_proj = nn.Linear(feature_size, self.config.n_embd)
#
#         # 🔁 Forecast horizon × metrics to predict (e.g., 5 timesteps × 2 metrics)
#         self.forecast_horizon = forecast_horizon
#         self.num_metrics = num_metrics
#
#         self.head = nn.Linear(self.config.n_embd, forecast_horizon * num_metrics)
#
#     def forward(self, x):
#         x = self.feature_proj(x)  # → [batch_size, seq_len, n_embd]
#         x = self.gpt2(inputs_embeds=x).last_hidden_state[:, -1, :]  # → [batch_size, n_embd]
#         x = self.head(x)  # → [batch_size, forecast_horizon * num_metrics]
#         return x.view(-1, self.forecast_horizon, self.num_metrics)  # → [batch_size, horizon, metrics]
