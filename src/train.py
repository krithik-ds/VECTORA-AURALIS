"""
Vectora — Rigorous Training Pipeline
Fixes:
1. Trains ALL 3 heads: Species + Sex + Vector status.
2. Incorporates inverse class-frequency weights for Species and Vector to handle class imbalance.
3. Implements actual TEN (Temporal Event Normalization) with energy-envelope thresholding.
4. Consistent CrossEntropyLoss across all classification heads.
"""

import os
import wave
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import torchaudio

from model import HAFNet

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu")
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
os.makedirs(WEIGHTS_DIR, exist_ok=True)

SPECIES_MAP = {
    "Aedes aegypti": 0,
    "Aedes albopictus": 1,
    "Culex / Anopheles": 2,
    "Other / Non-Target": 3
}

SEX_MAP = {
    "Female": 0,
    "Male": 1,
    "None": 2
}


def apply_ten_crop(waveform, target_len=8000, threshold_pct=0.15):
    """
    Temporal Event Normalization (TEN):
    1. Finds the active fly-by pulse using energy thresholding (15% of peak energy).
    2. Crops with a 10% margin.
    3. Resizes to target length while preserving pitch.
    """
    frame_size = 256
    hop = 64
    if waveform.shape[-1] <= target_len:
        # Pad if short
        pad_amount = target_len - waveform.shape[-1]
        return nn.functional.pad(waveform, (0, pad_amount))
    
    # Calculate energy envelope
    unfolded = waveform.unfold(dimension=-1, size=frame_size, step=hop)
    energy = unfolded.pow(2).mean(dim=-1).squeeze(0)  # (N_frames,)
    
    peak_e = energy.max()
    active_frames = torch.where(energy >= threshold_pct * peak_e)[0]
    
    if len(active_frames) > 0:
        start_frame = max(0, active_frames[0].item() - int(0.1 * len(energy)))
        end_frame = min(len(energy), active_frames[-1].item() + int(0.1 * len(energy)))
        start_sample = start_frame * hop
        end_sample = min(waveform.shape[-1], end_frame * hop + frame_size)
        crop = waveform[:, start_sample:end_sample]
    else:
        crop = waveform[:, :target_len]
        
    if crop.shape[-1] < target_len:
        crop = nn.functional.pad(crop, (0, target_len - crop.shape[-1]))
    else:
        crop = crop[:, :target_len]
        
    return crop


class MosquitoDataset(Dataset):
    def __init__(self, csv_file, target_T=128, augment=False):
        self.df = pd.read_csv(csv_file)
        self.target_T = target_T
        self.augment = augment
        
        self.stft = torchaudio.transforms.Spectrogram(n_fft=512, hop_length=128, power=1.0)
        self.mel = torchaudio.transforms.MelSpectrogram(
            sample_rate=16000, n_fft=512, hop_length=128, n_mels=64, f_min=100.0, f_max=4000.0
        )

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        wav_path = os.path.join(BASE_DIR, "data", row["filepath"])
        
        with wave.open(wav_path, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            
        waveform = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
        
        # Apply TEN (Temporal Event Normalization) pulse crop
        waveform = apply_ten_crop(waveform, target_len=8000)

        # On-the-fly noise mixing
        if self.augment and np.random.rand() > 0.4:
            noise = torch.randn_like(waveform) * np.random.uniform(0.01, 0.08)
            waveform = waveform + noise

        lin_spec = self.stft(waveform).unsqueeze(0)
        mel_spec = self.mel(waveform).unsqueeze(0)
        log_mel = torch.log1p(mel_spec)

        Fq = lin_spec.shape[2]
        lin_ten = nn.functional.interpolate(lin_spec, size=(Fq, self.target_T), mode="bilinear", align_corners=False).squeeze(0)
        mel_ten = nn.functional.interpolate(log_mel, size=(64, self.target_T), mode="bilinear", align_corners=False).squeeze(0)

        y_species = torch.tensor(SPECIES_MAP[row["species"]], dtype=torch.long)
        raw_sex = str(row["sex"]) if pd.notna(row["sex"]) else "None"
        sex_idx = SEX_MAP.get(raw_sex, 2)
        y_sex = torch.tensor(sex_idx, dtype=torch.long)
        y_vector = torch.tensor(int(row["is_vector"]), dtype=torch.long)

        return mel_ten, lin_ten, y_species, y_sex, y_vector


def train_model(epochs=12, batch_size=32, lr=3e-4):
    print("=" * 70)
    print("🚀 TRAINING HAF-NET WITH COMPLETE MULTI-TASK & IMBALANCE WEIGHTING")
    print("=" * 70)

    train_csv = os.path.join(BASE_DIR, "data", "splits", "train_real.csv")
    val_csv = os.path.join(BASE_DIR, "data", "splits", "val_real.csv")

    train_df = pd.read_csv(train_csv)
    
    # Calculate inverse class weights for imbalance handling
    sp_counts = train_df["species"].value_counts()
    sp_weights = torch.tensor([1.0 / sp_counts.get(k, 1) for k in SPECIES_MAP.keys()], dtype=torch.float32)
    sp_weights = sp_weights / sp_weights.sum() * len(SPECIES_MAP)

    vec_counts = train_df["is_vector"].value_counts()
    vec_weights = torch.tensor([1.0 / vec_counts.get(0, 1), 1.0 / vec_counts.get(1, 1)], dtype=torch.float32)
    vec_weights = vec_weights / vec_weights.sum() * 2.0

    print("Computed Class Weights:")
    print(f" -> Species weights: {sp_weights.numpy().round(3)}")
    print(f" -> Vector weights:  {vec_weights.numpy().round(3)}")

    train_ds = MosquitoDataset(train_csv, augment=True)
    val_ds = MosquitoDataset(val_csv, augment=False)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    model = HAFNet(n_species=4, n_sex=3, use_film=True).to(DEVICE)
    
    crit_species = nn.CrossEntropyLoss(weight=sp_weights.to(DEVICE), label_smoothing=0.05)
    crit_sex = nn.CrossEntropyLoss(label_smoothing=0.05)
    crit_vector = nn.CrossEntropyLoss(weight=vec_weights.to(DEVICE))
    
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_val_score = 0.0
    best_weights_path = os.path.join(WEIGHTS_DIR, "best_hafnet.pt")

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss, tr_sp_corr, tr_vec_corr, tr_sex_corr, total_samples = 0.0, 0, 0, 0, 0

        for mel, lin, y_sp, y_sex, y_vec in train_loader:
            mel, lin = mel.to(DEVICE), lin.to(DEVICE)
            y_sp, y_sex, y_vec = y_sp.to(DEVICE), y_sex.to(DEVICE), y_vec.to(DEVICE)

            optimizer.zero_grad()
            preds = model(mel, lin)

            loss_sp = crit_species(preds["species"], y_sp)
            loss_sex = crit_sex(preds["sex"], y_sex)
            loss_vec = crit_vector(preds["vector"], y_vec)
            
            # Multi-Task Combined Loss
            loss = loss_sp + 0.5 * loss_sex + 0.8 * loss_vec

            loss.backward()
            optimizer.step()

            bs = mel.size(0)
            total_loss += loss.item() * bs
            tr_sp_corr += (preds["species"].argmax(dim=-1) == y_sp).sum().item()
            tr_sex_corr += (preds["sex"].argmax(dim=-1) == y_sex).sum().item()
            tr_vec_corr += (preds["vector"].argmax(dim=-1) == y_vec).sum().item()
            total_samples += bs

        scheduler.step()
        train_sp_acc = tr_sp_corr / total_samples
        train_sex_acc = tr_sex_corr / total_samples
        train_vec_acc = tr_vec_corr / total_samples

        # Validation
        model.eval()
        val_sp_corr, val_vec_corr, val_sex_corr, val_samples = 0, 0, 0, 0

        with torch.no_grad():
            for mel, lin, y_sp, y_sex, y_vec in val_loader:
                mel, lin = mel.to(DEVICE), lin.to(DEVICE)
                y_sp, y_sex, y_vec = y_sp.to(DEVICE), y_sex.to(DEVICE), y_vec.to(DEVICE)

                preds = model(mel, lin)
                bs = mel.size(0)
                val_sp_corr += (preds["species"].argmax(dim=-1) == y_sp).sum().item()
                val_sex_corr += (preds["sex"].argmax(dim=-1) == y_sex).sum().item()
                val_vec_corr += (preds["vector"].argmax(dim=-1) == y_vec).sum().item()
                val_samples += bs

        val_sp_acc = val_sp_corr / val_samples
        val_sex_acc = val_sex_corr / val_samples
        val_vec_acc = val_vec_corr / val_samples
        
        # Composite score: species + vector + sex
        val_score = 0.5 * val_sp_acc + 0.3 * val_vec_acc + 0.2 * val_sex_acc

        print(f"Epoch [{epoch:02d}/{epochs:02d}] "
              f"Train Acc [Sp: {train_sp_acc*100:4.1f}% | Sex: {train_sex_acc*100:4.1f}% | Vec: {train_vec_acc*100:4.1f}%] || "
              f"Val Acc [Sp: {val_sp_acc*100:4.1f}% | Sex: {val_sex_acc*100:4.1f}% | Vec: {val_vec_acc*100:4.1f}%]")

        if val_score > best_val_score:
            best_val_score = val_score
            torch.save(model.state_dict(), best_weights_path)
            print(f"  -> ⭐ Saved new best model (Composite Val Score: {best_val_score*100:.1f}%)")

    print("\n" + "=" * 70)
    print(f"✅ Training Complete! Weights saved at: {best_weights_path}")
    print("=" * 70)


if __name__ == "__main__":
    train_model(epochs=12, batch_size=32, lr=3e-4)
