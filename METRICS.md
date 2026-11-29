# Vectora — Measured Metrics (HAF-Net)

**Project:** Vectora (Edge Acoustic Vector Surveillance) — PS-AI-02
**Model:** HAF-Net (Harmonic-Aware Fusion Network)
**Dataset:** Real wingbeat recordings (`data/raw/wingbeats_real/`) sliced to 0.5 s clips
**Split:** Stratified by species, recording-ID level (no leakage)
**Test set:** 164 clips, all 4 classes present
**Weights:** `weights/best_hafnet.pt` (12 epochs, best val composite score epoch 11)

---

## 1. Headline Results (Test Set)

| Metric | Value | Target | Status |
|---|---|---|---|
| Species Accuracy | **83.54%** | ≥ 85% | Close |
| Macro-F1 | **0.8275** | ≥ 0.85 | Close |
| Sex Accuracy | **92.68%** | ≥ 90% | ✅ Met |
| Vector Recall | **89.80%** | ≥ 90% | Close |
| Vector Precision | **93.62%** | — | ✅ Good |

---

## 2. Per-Species Breakdown (Test Set, n=164)

| Species | Precision | Recall | F1-Score | Support |
|---|---|---|---|---|
| Aedes aegypti | 0.900 | 0.978 | **0.938** | 46 |
| Aedes albopictus | 0.930 | 0.769 | **0.842** | 52 |
| Culex / Anopheles | 0.766 | 0.735 | **0.750** | 49 |
| Other / Non-Target | 0.667 | 0.941 | **0.780** | 17 |

**Macro avg:** P=0.816, R=0.856, F1=0.828  
**Weighted avg:** P=0.845, R=0.835, F1=0.835

---

## 3. Sex Classification (3 classes)

| Metric | Value |
|---|---|
| Accuracy | **92.68%** |
| Classes | Female (biting), Male (harmless), None/Noise |

---

## 4. Vector Status (2 classes)

| Metric | Value |
|---|---|
| Recall (Sensitivity) | **89.80%** |
| Precision | **93.62%** |

> Vector = disease-carrying species AND female (males don't bite/transmit).

---

## 5. Unseen-Noise Stress Test (Real Fan Noise, Exact SNR)

| Condition | Species F1 | Vector Recall |
|---|---|---|
| Clean (no added noise) | **82.8%** | **89.8%** |
| Fan @ 15 dB SNR | **73.1%** | **83.7%** |
| Fan @ 10 dB SNR | **59.0%** | **71.4%** |
| Fan @ 5 dB SNR | **37.3%** | **51.0%** |

> Noise clips sourced from `data/synthetic/noise/noise_fan_*.wav`. SNR calculated exactly (no destructive post-mix normalization).

---

## 6. Training Log (12 Epochs)

| Epoch | Train Sp Acc | Train Sex Acc | Train Vec Acc | Val Sp Acc | Val Sex Acc | Val Vec Acc | Best? |
|---|---|---|---|---|---|---|---|
| 01 | 32.3% | 84.2% | 61.0% | 17.1% | 88.6% | 51.9% | ⭐ (41.8%) |
| 02 | 41.7% | 90.2% | 67.8% | 48.7% | 92.4% | 75.9% | ⭐ (65.6%) |
| 03 | 53.1% | 91.4% | 79.1% | 44.9% | 88.6% | 74.1% | |
| 04 | 65.6% | 93.5% | 83.6% | 65.2% | 91.8% | 81.0% | ⭐ (75.3%) |
| 05 | 70.2% | 94.7% | 86.0% | 72.2% | 93.0% | 81.6% | ⭐ (79.2%) |
| 06 | 76.6% | 94.7% | 89.3% | 74.7% | 94.9% | 82.9% | ⭐ (81.2%) |
| 07 | 78.3% | 96.1% | 88.6% | 75.9% | 93.7% | 85.4% | ⭐ (82.3%) |
| 08 | 78.0% | 95.8% | 89.8% | 79.7% | 93.7% | 87.3% | ⭐ (84.8%) |
| 09 | 83.0% | 96.9% | 90.1% | 80.4% | 94.9% | 86.7% | ⭐ (85.2%) |
| 10 | 83.3% | 97.1% | 92.3% | 79.1% | 94.9% | 88.6% | |
| 11 | 84.2% | 97.6% | 91.0% | 81.6% | 95.6% | 88.6% | ⭐ (86.5%) |
| 12 | 86.4% | 96.7% | 92.0% | 80.4% | 96.2% | 88.6% | |

**Composite val score** = 0.5 × Sp + 0.3 × Vec + 0.2 × Sex  
**Best model saved at epoch 11** → `weights/best_hafnet.pt`

---

## 7. Class Weights (Computed from training split)

| Class | Weight |
|---|---|
| Aedes aegypti | 0.711 |
| Aedes albopictus | 0.614 |
| Culex / Anopheles | 0.657 |
| Other / Non-Target | 2.017 |
| Vector = 0 | 1.202 |
| Vector = 1 | 0.798 |

> Inverse frequency weighting to handle imbalance; "Other/Non-Target" is rarest in species, so it gets the highest weight.

---

## 8. Data Distribution

### Splits (stratified by species, recording-ID level)

| Split | Clips | Species Coverage |
|---|---|---|
| train_real.csv | 744 | All 4 classes |
| val_real.csv | 158 | All 4 classes |
| test_real.csv | 164 | All 4 classes |

### Species (test set)
| Species | Clips | Is Vector? |
|---|---|---|
| Aedes aegypti | 46 | Yes (Female) |
| Aedes albopictus | 52 | Yes (Female) |
| Culex / Anopheles | 49 | No (mixed label) |
| Other / Non-Target | 17 | No |

### Sex (test set)
| Sex | Clips |
|---|---|
| Female | 147 |
| Male | 0 |
| None/Noise | 17 |

> Real wingbeat recordings are overwhelmingly female (lure-based capture). Male samples are rare in this dataset.

---

## 9. Model Size & Inference

| Item | Value |
|---|---|
| Parameters (teacher) | ~0.5–1.5 M |
| Input clip | 0.5 s @ 16 kHz (8000 samples) |
| Dual representation | Log-mel (64×128) + Linear STFT (257×128) |
| Inference device | CPU / MPS / CUDA (auto) |
| Weights file | `weights/best_hafnet.pt` (~5 MB float32) |

---

## 10. Limitations (Honest)

| Issue | Detail |
|---|---|
| Male samples scarce | Real recordings are >90% female; sex head may overfit to female |
| Culex/Anopheles merged | Blanket non-vector label; Anopheles is actually a malaria vector |
| No ablation run | B0–B10 planned but not executed |
| No distillation/int8 | Planned for post-hackathon |
| Single noise type | Stress test uses fan only; rain/wind not yet tested |
| 3-seed mean ± std | Not yet done; single seed reported |

---

## 11. How to Reproduce

```bash
cd /Users/krithik6607gmail.com/Downloads/Mosquito_Research

# 1. Generate processed clips + splits (if not already done)
python3 src/prepare_real_data.py

# 2. Train (fresh weights will overwrite)
python3 src/train.py

# 3. Evaluate (noise stress test + per-class report)
python3 src/eval.py

# 4. Single-clip demo
python3 test_buzz.py
```

---

## 12. References

1. Yin et al., *A Lightweight Deep Learning Approach to Mosquito Classification from Wingbeat Sounds*, ACM GoodIT, 2021.
2. Kiskin et al., *HumBugDB: A Large-Scale Acoustic Mosquito Dataset*, NeurIPS Datasets & Benchmarks, 2021.
3. WHO, *Vector-borne diseases* — global burden (>700,000 deaths/year).
