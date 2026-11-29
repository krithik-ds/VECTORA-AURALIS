# Vectora — End-to-End Workflow

**Project:** Vectora (Edge Acoustic Vector Surveillance) — PS-AI-02
**Model:** HAF-Net (see `ARCHITECTURE.md`)
**Comparison:** `MODEL_COMPARISON.md`

---

## 1. Pipeline at a glance (implemented)

```
[1] ACQUIRE      Raw wingbeat recordings (data/raw/wingbeats_real/)
        │
        ▼
[2] PREPROCESS   python src/prepare_real_data.py
                 slice → sex parse → vector label → stratified split
        │
        ▼
[3] DATASET      data/splits/train_real.csv / val_real.csv / test_real.csv
        │
        ▼
[4] TRAIN        python src/train.py
                 HAF-Net: dual branch → FiLM → gated fusion → 3 heads
        │
        ▼
[5] EVALUATE     python src/eval.py
                 macro-F1 · vector recall · SNR sweep · per-species
        │
        ▼
[6] DEMO         python3 test_buzz.py
                 live single-clip inference
```

---

## 2. Stage 1 — Data acquisition (done)

| Source | Files | Use |
|---|---|---|
| `data/raw/wingbeats_real/aedes_aegypti/` | 10 files | Dengue/Zika vector (Female=vector) |
| `data/raw/wingbeats_real/aedes_albopictus/` | 10 files | Dengue/Zika vector (Female=vector) |
| `data/raw/wingbeats_real/other_mosquitos_selected/` | 16 files | Culex/Anopheles + mixed (non-vector label) |
| `data/raw/wingbeats_real/noise/` | 13 files | Background (Other / Non-Target) |
| `data/synthetic/noise/` | fan/rain/wind clips | Eval noise injection |

**Labels derived:**
- **Species:** from folder name (`aedes_aegypti`, `aedes_albopictus`, `other_mosquitos_selected`, `noise`)
- **Sex:** parsed from filename (`AdF`/`10130f` → Female, `AdM` → Male, noise → None)
- **Vector:** `1` only if species is vector **AND** sex is Female; `0` otherwise (males don't bite)

---

## 3. Stage 2 — Preprocessing (done via `prepare_real_data.py`)

1. **Slice** each raw recording into 0.5 s clips (8000 samples @ 16 kHz), up to 35 clips per file.
2. **Skip** silent clips (`max(abs(clip)) < 0.01`).
3. **Normalize** each clip to peak amplitude.
4. **Parse sex** from filename conventions (`AdF`, `AdM`, `10130f`, etc.).
5. **Stratified split** per species: 70% train / 15% val / 15% test by recording ID.
6. **Save** clips to `data/processed_clips/` and CSVs to `data/splits/`.

**Resulting splits:**
| Split | Samples | Species coverage |
|---|---|---|
| train_real.csv | 744 | All 4 classes |
| val_real.csv | 158 | All 4 classes |
| test_real.csv | 164 | All 4 classes |

---

## 4. Stage 3 — Training (done via `src/train.py`)

**Command:** `python3 src/train.py`

| Setting | Value |
|---|---|
| Model | HAF-Net (`n_species=4`, `n_sex=3`, `use_film=True`) |
| Optimizer | AdamW, lr 3e-4, wd 1e-4 |
| Schedule | CosineAnnealingLR, T_max=12 |
| Batch size | 32 |
| Epochs | 12 |
| Loss species | CrossEntropy + class weights + label smoothing 0.05 |
| Loss sex | CrossEntropy + label smoothing 0.05 |
| Loss vector | CrossEntropy + class weights |
| Combined loss | `L_sp + 0.5·L_sex + 0.8·L_vec` |
| TEN | Energy-envelope crop on waveform (threshold 15%, margin 10%) |
| Augmentation | On-the-fly Gaussian noise (40% of training clips) |

**Training log (summary):**
- Best val composite score: **86.5%** (epoch 11)
- Weights saved: `weights/best_hafnet.pt`

---

## 5. Stage 4 — Evaluation (done via `src/eval.py`)

**Command:** `python3 src/eval.py`

| Metric | Test Result |
|---|---|
| Species accuracy | **83.54%** |
| Macro-F1 | **82.75%** |
| Sex accuracy | **92.68%** |
| Vector recall | **89.80%** |
| Vector precision | **93.62%** |

**Per-species F1:**
| Species | F1 | Support |
|---|---|---|
| Aedes aegypti | 0.938 | 46 |
| Aedes albopictus | 0.842 | 52 |
| Culex / Anopheles | 0.750 | 49 |
| Other / Non-Target | 0.780 | 17 |

**Noise stress test (fan noise, exact SNR):**
| Condition | Species F1 | Vector Recall |
|---|---|---|
| Clean | 82.8% | 89.8% |
| Fan @ 15 dB | 73.1% | 83.7% |
| Fan @ 10 dB | 59.0% | 71.4% |
| Fan @ 5 dB | 37.3% | 51.0% |

---

## 6. Stage 5 — Demo (done via `test_buzz.py`)

**Command:** `python3 test_buzz.py [wav_path]`

Generates a synthetic female Aedes aegypti buzz (480 Hz f0, harmonics to 5f0, 15 dB SNR) or loads a provided `.wav`, then runs end-to-end inference:
- Dual spectrogram extraction (log-mel + linear STFT)
- TEN normalization
- HAF-Net forward pass
- Prints species/sex/vector probabilities + gate balance

---

## 7. Planned but NOT yet implemented

| Component | Status | File |
|---|---|---|
| Cross-clip aggregation (trap-level report) | Planned | `ARCHITECTURE.md` §9 |
| Open-set unknown-species flag | Planned | `ARCHITECTURE.md` §10 |
| Noise-consistency training loss | Planned | `WORKFLOW.md` §6 |
| Temperature pitch augmentation | Planned | `WORKFLOW.md` §5 |
| Synthetic mixtures (multi-label) | Planned | `WORKFLOW.md` §4 |
| Ablation studies B0–B10 | Planned | `MODEL_COMPARISON.md` §7 |
| Knowledge distillation → int8 | Planned | `ARCHITECTURE.md` §11 |
| 3-seed mean ± std reporting | Planned | `WORKFLOW.md` §7 |

---

## 8. Repo structure (current)

```
Mosquito_Research/
├── ARCHITECTURE.md
├── WORKFLOW.md
├── MODEL_COMPARISON.md
├── PITCH_DECK_v2.md
├── data/
│   ├── raw/wingbeats_real/{aedes_aegypti, aedes_albopictus, other_mosquitos_selected, noise}/
│   ├── synthetic/noise/{fan, rain, wind}/
│   ├── processed_clips/{aedes_aegypti, aedes_albopictus, other_mosquitos_selected, noise}/
│   └── splits/{train_real, val_real, test_real}.csv
├── src/
│   ├── __init__.py
│   ├── model.py        # HAF-Net architecture
│   ├── train.py        # Training loop + TEN + class weights
│   ├── eval.py         # Evaluation + SNR noise sweep
│   ├── prepare_real_data.py  # Slicing + sex parse + stratified split
│   └── dataset_builder.py    # Synthetic data generator (not run)
├── test_buzz.py        # Single-clip inference demo
├── weights/
│   └── best_hafnet.pt  # Trained weights (12 epochs)
└── sample_buzz.wav     # Generated by test_buzz.py
```

---

## 9. Go/no-go checkpoints (met)

| Checkpoint | Status | Evidence |
|---|---|---|
| Pipeline runs end-to-end | ✅ | `train.py` + `eval.py` both complete |
| Macro-F1 reported | ✅ | 82.75% on test split |
| All 4 species in val/test | ✅ | Stratified split ensures coverage |
| Sex head trained | ✅ | 92.68% test accuracy |
| Vector head trained | ✅ | 89.80% recall, 93.62% precision |
| Noise stress test | ✅ | Fan noise at 15/10/5 dB SNR |
| Single-clip demo works | ✅ | `test_buzz.py` runs successfully |
