# Vectora — Current Architecture (HAF-Net)

**Version:** 1.1 (implemented & trained)
**Model:** HAF-Net — **H**armonic-**A**ware **F**usion Network
**Track:** PS-AI-02 — Build & Train a Custom AI Model From Complete Scratch
**Related:** `MODEL_COMPARISON.md` (vs research), `WORKFLOW.md` (end-to-end process)

---

## 1. System overview

```
Raw WAV (16 kHz, mono)
      │
      ▼
┌─────────────────────────────┐
│ Stage 1: TEN Crop           │  Energy-envelope pulse crop on waveform
│ (apply_ten_crop)            │  Crops to fly-by pulse, pads/resizes to 8000
└──────────────┬──────────────┘
               │
      ┌────────┴─────────┐
      ▼                  ▼
   log-mel (64×128)   linear STFT (257×128)
      │                  │
      └────────┬─────────┘
               ▼
┌─────────────────────────────┐
│ Stage 2: Dual-Branch Net    │
│ ├─ CNN Trunk (log-mel)      │  256-d output
│ ├─ Harmonic Branch (linear) │  comb 2f0..5f0, 64-d output
│ ├─ Noise FiLM (both branches)│ identity-init, noise-adaptive
│ └─ Gated Fusion             │  learnable gate between branches
└──────────────┬──────────────┘
               │
      ┌────────┴─────────────────────┐
      ▼                              ▼
 Species head (4)              Sex head (3)   Vector head (2)
 Aedes aegypti                 Female         Non-vector
 Aedes albopictus              Male           Vector
 Culex / Anopheles             None/Noise
 Other / Non-Target
```

---

## 2. Inputs and representations

Both derived from the **same waveform** after TEN crop:

| Representation | Shape | Used by | Parameters |
|---|---|---|---|
| Log-mel spectrogram | `(B, 1, 64, 128)` | CNN trunk | `n_fft=512`, `hop=128`, `n_mels=64`, `f_min=100`, `f_max=4000`, `log1p` |
| Linear STFT magnitude | `(B, 1, 257, 128)` | Harmonic branch | `n_fft=512`, `hop=128`, `power=1.0` |

**Critical:** the harmonic branch **must** receive the **linear** STFT, because the `Fq // k` downsampling alignment is only valid on a linear frequency axis. Mel is log-spaced and would break harmonic alignment.

---

## 3. Temporal Event Normalization (TEN)

**File:** `src/train.py`, function `apply_ten_crop()`

**Purpose:** Remove speed/distance nuisance variation; center the fly-by pulse; give every clip a canonical length.

**Algorithm**
1. Compute frame energy envelope (frame_size=256, hop=64).
2. Threshold at **15% of peak energy** → first/last active frame.
3. Add **10% margin** on each side; crop the waveform.
4. Pad or truncate to **target_len=8000** (0.5 s @ 16 kHz).

**Do not** resample the waveform (that shifts pitch). Resample only the spectrogram time axis afterward.

---

## 4. CNN Trunk (texture expert)

Input: `(B, 1, 64, 128)` → Output: `f_cnn` `(B, 256)`

| Block | Layers |
|---|---|
| 1 | Conv2d(1→32, 3×3) + BN + ReLU ×2, MaxPool2d, Dropout2d(0.1) |
| 2 | Conv2d(32→64, 3×3) + BN + ReLU ×2, MaxPool2d, Dropout2d(0.1) |
| 3 | Conv2d(64→128, 3×3) + BN + ReLU ×2, MaxPool2d, Dropout2d(0.1) |
| 4 | Conv2d(128→256, 3×3) + BN + ReLU ×2, MaxPool2d, Dropout2d(0.1) |
| Pool | AdaptiveAvgPool2d(1) + flatten |

File: `src/model.py`, class `CNNTrunk`.

---

## 5. Harmonic Branch (physics prior)

Input: `(B, 1, 257, 128)` linear STFT → Output: `f_harm` `(B, 64)`

**Idea:** Downsampling the frequency axis by `k` maps the k-th harmonic (`k × f₀`) back onto `f₀`. Learnable comb filters measure harmonic presence/energy.

```
for k in 1..5:
    xk = interpolate(spec, size=(Fq//k, T))      # compress freq by k
    xk = interpolate(xk, size=(Fq, T))           # back to Fq
    feat_k = Conv2d(1, 1, 3x1)(xk)
h = Conv2d(5, 64, 1)(cat(feat_k))
out = AdaptiveAvgPool2d(1)(h)                    # (B, 64)
```

- `n_harm = 5` (covers 2f0…5f0)
- Learnable comb filters, BN + ReLU

File: `src/model.py`, class `HarmonicBranch`.

---

## 6. Noise FiLM (Feature-wise Linear Modulation)

**Applied to BOTH branches** (`film_trunk` and `film_harm`).

```
noise_stats = log1p([floor, std])        # (B, 2), from lowest-energy 10% frames
gamma, beta = MLP(noise_stats).chunk(2)  # each (B, dim)
f_branch = f_branch * (1 + gamma) + beta
```

- MLP: `2 → 32 → 2 × dim`, ReLU
- **Last layer zero-initialized** → FiLM starts as identity (safe at step 0)
- Applied after branch encoding, before fusion

File: `src/model.py`, class `NoiseFiLM` + `estimate_noise_stats()`.

---

## 7. Gated Fusion

```
combined = cat([f_cnn ; f_harm], dim=-1)   # (B, 320)
g = sigmoid( MLP(combined) )               # (B, 256)
fused = g * proj_cnn(f_cnn) + (1 - g) * proj_harm(f_harm)
```

- `proj_cnn`: 256 → 256
- `proj_harm`: 64 → 256
- Gate adaptively weights the two branches per sample.

File: `src/model.py`, inside `HAFNet.forward`.

---

## 8. Task Heads (three answers)

All heads use **CrossEntropyLoss** with class weights + label smoothing (0.05).

| Head | Output Shape | Classes | Loss Weight |
|---|---|---|---|
| Species | `(B, 4)` | Aedes aegypti, Aedes albopictus, Culex/Anopheles, Other/Non-Target | `1.0 × L_sp` |
| Sex | `(B, 3)` | Female, Male, None/Noise | `0.5 × L_sex` |
| Vector | `(B, 2)` | Non-vector, Vector | `0.8 × L_vec` |

**Combined loss:** `L = L_sp + 0.5·L_sex + 0.8·L_vec`

File: `src/model.py` (heads) + `src/train.py` (loss block).

---

## 9. Training configuration (as implemented)

| Setting | Value |
|---|---|
| Optimizer | AdamW, lr 3e-4, weight_decay 1e-4 |
| Schedule | CosineAnnealingLR, T_max=12 |
| Batch size | 32 |
| Epochs | 12 |
| Class weights | Inverse frequency for species + vector |
| Label smoothing | 0.05 |
| Device | CUDA / MPS / CPU (auto) |
| Weights saved | `weights/best_hafnet.pt` |

File: `src/train.py`, function `train_model()`.

---

## 10. Evaluation configuration (as implemented)

| Setting | Value |
|---|---|
| Test split | `data/splits/test_real.csv` (stratified by species) |
| Noise injection | Real fan/rain/wind clips from `data/synthetic/noise/` |
| SNR sweep | Clean / 15 dB / 10 dB / 5 dB (exact SNR scaling, no post-mix norm) |
| Metrics | Species accuracy, macro-F1, sex accuracy, vector recall, vector precision |
| Per-class report | `classification_report` with `labels=[0,1,2,3]` |

File: `src/eval.py`, function `run_evaluation()`.

---

## 11. Component → ablation row (planned)

| Component | Row | Status |
|---|---|---|
| Harmonic branch | B1 | Implemented, not ablated |
| Gated fusion | B2 | Implemented, not ablated |
| TEN | B3 | Implemented, not ablated |
| Noise FiLM | B4 | Implemented, not ablated |
| Noise-consistency | B5 | Not implemented |
| Temperature aug | B6 | Not implemented |
| Mixture multi-label | B7 | Not implemented |
| Cross-clip aggregation | B8 | Not implemented |
| Open-set | B9 | Not implemented |
| Distill/int8 | B10 | Not implemented |

---

## 12. Observed results (from actual training run)

| Metric | Value |
|---|---|
| Best val composite score | 86.5% (epoch 11) |
| Test species accuracy | **83.54%** |
| Test macro-F1 | **82.75%** |
| Test sex accuracy | **92.68%** |
| Test vector recall | **89.80%** |
| Test vector precision | **93.62%** |
| Params (teacher) | ~0.5–1.5 M |
| Inference clip | 0.5 s @ 16 kHz (8000 samples) |

Per-species F1 on test set:
- Aedes aegypti: **0.938**
- Aedes albopictus: **0.842**
- Culex / Anopheles: **0.750**
- Other / Non-Target: **0.780**

Noise stress test (fan noise):
- Clean: 82.8% F1
- 15 dB SNR: 73.1% F1
- 10 dB SNR: 59.0% F1
- 5 dB SNR: 37.3% F1

---

## 13. Design rationale

- **Dual axis:** harmonic branch = frequency axis; TEN = time axis.
- **Adaptive:** gated fusion + FiLM handle noise.
- **Deployable:** small parameter count, edge-friendly.
- **Honest:** backbone (log-mel CNN) is borrowed; dual-branch fusion + training scheme + system is ours.
