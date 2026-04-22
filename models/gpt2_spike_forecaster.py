import torch
from torch import nn
from transformers import GPT2Model, GPT2Config

class GPT2ForSpikeForecasting(nn.Module):
    def __init__(self, feature_size, forecast_horizon, num_metrics, seq_len):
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
        self.head = nn.Linear(self.config.n_embd, forecast_horizon * num_metrics)

    def forward(self, x):
        x = self.feature_proj(x)  # [B, T, F] → [B, T, E]
        x = self.gpt2(inputs_embeds=x).last_hidden_state[:, -1, :]  # [B, E]
        x = self.head(x)  # [B, H * M]
        return x.view(-1, self.head.out_features // 2, 2)  # [B, H, 2]
