"""
Vectora — HAF-Net (Harmonic-Aware Fusion Network)
Refinements:
1. Multi-Task Heads: Species, Sex, and Vector status are all explicitly output.
2. FiLM Modulation: Applied to both CNN Trunk and Harmonic branch features.
3. Clean gating and projection paths for zero dead ends.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


# ============================================================================
# 1. CNN Trunk (Log-Mel input)
# ============================================================================
class ConvBlock(nn.Module):
    def __init__(self, in_ch, out_ch, dropout=0.1):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2),
            nn.Dropout2d(p=dropout),
        )

    def forward(self, x):
        return self.block(x)


class CNNTrunk(nn.Module):
    def __init__(self, in_channels=1, out_dim=256):
        super().__init__()
        self.net = nn.Sequential(
            ConvBlock(in_channels, 32),
            ConvBlock(32, 64),
            ConvBlock(64, 128),
            ConvBlock(128, out_dim),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)

    def forward(self, mel):
        x = self.net(mel)
        return self.pool(x).flatten(1)  # (B, out_dim)


# ============================================================================
# 2. Harmonic Branch (LINEAR STFT input)
# ============================================================================
class HarmonicBranch(nn.Module):
    def __init__(self, n_harm=5, out_dim=64):
        super().__init__()
        self.n_harm = n_harm
        self.combs = nn.ModuleList([
            nn.Conv2d(1, 1, kernel_size=(3, 1), padding=(1, 0))
            for _ in range(n_harm)
        ])
        self.proj = nn.Sequential(
            nn.Conv2d(n_harm, out_dim, kernel_size=1, bias=False),
            nn.BatchNorm2d(out_dim),
            nn.ReLU(inplace=True),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)

    def forward(self, lin_spec):
        B, C, Fq, T = lin_spec.shape
        feats = []
        for k, conv in enumerate(self.combs, start=1):
            target_f = max(2, Fq // k)
            xk = F.interpolate(lin_spec, size=(target_f, T), mode="bilinear", align_corners=False)
            xk = F.interpolate(xk, size=(Fq, T), mode="bilinear", align_corners=False)
            feats.append(conv(xk))
        
        cat_feats = torch.cat(feats, dim=1)
        h = self.proj(cat_feats)
        return self.pool(h).flatten(1)  # (B, out_dim)


# ============================================================================
# 3. Noise FiLM (Feature-wise Linear Modulation)
# ============================================================================
class NoiseFiLM(nn.Module):
    def __init__(self, in_features=256, hidden=32):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(2, hidden),
            nn.ReLU(inplace=True),
            nn.Linear(hidden, in_features * 2),
        )
        # Identity initialization: output starts at exactly zero
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, x, noise_stats):
        gamma_beta = self.net(noise_stats)
        gamma, beta = gamma_beta.chunk(2, dim=-1)
        return x * (1.0 + gamma) + beta


@torch.no_grad()
def estimate_noise_stats(lin_spec, low_pct=10):
    frame_energy = lin_spec.pow(2).mean(dim=(1, 2))  # (B, T)
    num_frames = frame_energy.shape[1]
    k = max(1, int(num_frames * low_pct / 100))
    floor = torch.sort(frame_energy, dim=1).values[:, :k].mean(dim=1)
    std = frame_energy.std(dim=1)
    stats = torch.stack([floor, std], dim=1)
    return torch.log1p(stats)


# ============================================================================
# 4. Full HAF-Net Architecture
# ============================================================================
class HAFNet(nn.Module):
    def __init__(
        self,
        n_species=4,       # Aedes aegypti, Aedes albopictus, Culex/Anopheles, Noise
        n_sex=3,           # Female (0), Male (1), None/Noise (2)
        trunk_dim=256,
        harm_dim=64,
        use_film=True
    ):
        super().__init__()
        self.trunk = CNNTrunk(out_dim=trunk_dim)
        self.harm = HarmonicBranch(n_harm=5, out_dim=harm_dim)
        self.use_film = use_film
        
        if use_film:
            self.film_trunk = NoiseFiLM(in_features=trunk_dim)
            self.film_harm = NoiseFiLM(in_features=harm_dim)

        self.proj_cnn = nn.Linear(trunk_dim, trunk_dim)
        self.proj_harm = nn.Linear(harm_dim, trunk_dim)
        
        self.gate = nn.Sequential(
            nn.Linear(trunk_dim + harm_dim, trunk_dim),
            nn.Sigmoid()
        )

        # Multi-task classification heads
        self.head_species = nn.Linear(trunk_dim, n_species)
        self.head_sex = nn.Linear(trunk_dim, n_sex)
        self.head_vector = nn.Linear(trunk_dim, 2)

    def forward(self, mel, lin_spec, noise_stats=None):
        f_cnn = self.trunk(mel)
        f_harm = self.harm(lin_spec)
        
        if self.use_film:
            if noise_stats is None:
                noise_stats = estimate_noise_stats(lin_spec)
            f_cnn = self.film_trunk(f_cnn, noise_stats)
            f_harm = self.film_harm(f_harm, noise_stats)

        # Gated fusion
        combined = torch.cat([f_cnn, f_harm], dim=-1)
        g = self.gate(combined)
        fused = g * self.proj_cnn(f_cnn) + (1.0 - g) * self.proj_harm(f_harm)

        # Task heads
        logits_species = self.head_species(fused)
        logits_sex = self.head_sex(fused)
        logits_vector = self.head_vector(fused)

        return {
            "species": logits_species,
            "sex": logits_sex,
            "vector": logits_vector,
            "gate": g,
            "fused_features": fused
        }
