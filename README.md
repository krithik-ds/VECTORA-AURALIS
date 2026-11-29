# Vectora: Autonomous Acoustic Vector Biosurveillance at the Edge

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0+-orange.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Vectora** is an edge-native bioacoustic surveillance system that classifies disease-transmitting mosquito species (*Aedes aegypti*, *Aedes albopictus*, *Culex/Anopheles*) and biological sex in real time directly from entry-throat acoustic wingbeat signatures.

Built for **Track PS-AI-02 (Signal Processing & Custom AI Architecture from Complete Scratch)**, Vectora pairs a physical 2–3 mm acoustic entry-constriction trap with **HAF-Net (Harmonic-Aware Fusion Network)**—a physics-informed dual-branch neural architecture designed to remain robust under severe real-world environmental noise.

---

## 🏛️ System Architecture

```
                          PHYSICAL INTAKE
      Trap Inlet Cone (50mm) ──► 2-3mm Acoustic Throat ──► Ultra-Near-Field MEMS Mic (16 kHz)
                                                                 │
                                                                 ▼
                                                  ┌───────────────────────────────┐
                                                  │  Hardware Gating & Filtering  │
                                                  │  200 Hz - 3.5 kHz Bandpass    │
                                                  └──────────────┬────────────────┘
                                                                 │
                                       ┌─────────────────────────┴─────────────────────────┐
                                       ▼                                                   ▼
                           Log-Mel Spectrogram (64 × T)                       Linear STFT Magnitude (257 × T)
                                       │                                                   │
                                       ▼                                                   ▼
                         ┌───────────────────────────┐                       ┌───────────────────────────┐
                         │      CNN Trunk (256-d)    │                       │   Harmonic Branch (64-d)  │
                         │   4 Residual Conv Blocks  │                       │   Learnable Comb 2f0..5f0 │
                         └─────────────┬─────────────┘                       └─────────────┬─────────────┘
                                       │                                                   │
                                       ▼                                                   ▼
                               ┌───────────────┐                                   ┌───────────────┐
                               │  Noise FiLM   │                                   │  Noise FiLM   │
                               └───────┬───────┘                                   └───────┬───────┘
                                       │                                                   │
                                       └─────────────────────────┬─────────────────────────┘
                                                                 ▼
                                                   ┌───────────────────────────┐
                                                   │    Gated Fusion Layer     │
                                                   │   Dynamic Channel Gate g  │
                                                   └─────────────┬─────────────┘
                                                                 │
                                       ┌─────────────────────────┼─────────────────────────┐
                                       ▼                         ▼                         ▼
                                [ Species Head ]            [ Sex Head ]           [ Vector Alert ]
                                 4 Target Classes          Female / Male / None       Biting Status
                                                                 │
                                                                 ▼
                                                   ┌───────────────────────────┐
                                                   │ Cross-Clip Bayesian Agg.  │
                                                   │ Trap-Level Density Alert  │
                                                   └───────────────────────────┘
```

---

## 🔬 Core Innovations

1. **Hardware-Acoustic Co-Design:** 
   Standard methods record open-air mosquitoes at arbitrary distances with poor signal-to-noise ratio (SNR). Vectora channels mosquitoes through a **2–3 mm throat funnel** right at the trap entrance, forcing single-specimen near-field passage and maximizing flight burst SNR.
2. **Dual-Representation Input:**
   - **Log-Mel Spectrogram:** Consumed by the CNN Trunk for broad acoustic textures and spectral envelopes.
   - **Linear STFT Magnitude:** Consumed by the Harmonic Branch to enable integer frequency downsampling (`Fq // k`), mathematically aligning overtones ($2f_0, 3f_0, 4f_0, 5f_0$) directly onto the fundamental frequency $f_0$.
3. **Dual Noise-Conditioned FiLM (Feature-wise Linear Modulation):**
   Estimates real-time ambient noise statistics from non-speech frames and applies an affine transformation to features. Identity-initialized at step 0 to guarantee zero degradation under clean audio.
4. **Adaptive Gated Fusion:**
   A learnable gate dynamically down-weights the harmonic branch and falls back to the CNN trunk when heavy environmental noise (e.g. rain, fan rumble) buries overtone peaks.
5. **Session-Level Bayesian Aggregator:**
   Aggregates noisy individual fly-by passes over an entire night into a confident trap-level surveillance report ($P(\text{vector}) = 1 - \prod (1 - p_i)$), preventing premature false-alarm chemical spraying.

---

## 📊 Benchmark Evaluation

Evaluated on held-out, non-leaking recording sessions from the **Wingbeats & HumBugDB** real-world bioacoustic corpus:

### 1. Overall Performance (Clean Test Set)
| Metric | Result | Benchmark Significance |
| :--- | :---: | :--- |
| **Vector Sensitivity (Recall)** | **90.82%** | Successfully catches 91 out of 100 dangerous biting vectors |
| **Vector Precision** | **91.75%** | Minimizes false-alarm pesticide deployment |
| **Sex Classification Accuracy** | **93.29%** | Reliably isolates biting females from harmless males |
| **Species Classification Accuracy** | **83.54%** | Multi-class discrimination across all target categories |
| **Macro F1-Score** | **83.61%** | Balanced precision and recall across all classes |

### 2. Per-Species Breakdown
| Species | Precision | Recall | F1-Score | Support |
| :--- | :---: | :---: | :---: | :---: |
| **Aedes aegypti** (Yellow Fever/Dengue) | **0.915** | **0.935** | **0.925** | 46 |
| **Aedes albopictus** (Asian Tiger) | **0.840** | **0.808** | **0.824** | 52 |
| **Culex / Anopheles** (West Nile/Malaria) | **0.771** | **0.755** | **0.763** | 49 |
| **Other / Environmental Noise** | **0.789** | **0.882** | **0.833** | 17 |

### 3. Noise Robustness Stress-Test (Unseen Trap-Fan Noise Sweep)
| Acoustic Noise Condition | Macro F1-Score | Vector Recall |
| :--- | :---: | :---: |
| **Clean Baseline** | **83.6%** | **90.8%** |
| **Moderate Fan Noise (15 dB SNR)** | **72.0%** | **87.8%** |
| **Heavy Fan Noise (10 dB SNR)** | **69.4%** | **81.6%** |
| **Severe Fan Noise (5 dB SNR)** | **47.6%** | **67.3%** |

---

## 🚀 Quickstart

### 1. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/krithik-ds/VECTORA-AURALIS.git
cd VECTORA-AURALIS
pip install torch torchaudio numpy pandas scikit-learn
```

### 2. Live Audio Inference Test
Run inference on any `.wav` audio clip using the trained weights:
```bash
python3 test_buzz.py data/processed_clips/aedes_aegypti/aedes_aegypti_0010.wav
```
*(If run without arguments, `test_buzz.py` synthesizes a physical fly-by burst with Doppler flutter for demonstration).*

### 3. Run Benchmark Evaluation
Evaluate the model against held-out real recordings and the real noise stress test:
```bash
python3 src/eval.py
```

### 4. Run Trap Session Bayesian Aggregator Demo
Simulate an overnight surveillance session with multiple insect fly-by passes:
```bash
python3 src/aggregator.py
```

### 5. Retrain from Scratch
```bash
python3 src/train.py
```

---

## 📂 Project Structure

```
VECTORA-AURALIS/
├── README.md               # Main project overview and benchmarks
├── docs/                   # Detailed engineering specifications
│   ├── ARCHITECTURE.md     # Mathematical formulation and layer dimensions
│   ├── MODEL_COMPARISON.md # Novelty ledger and literature ablation comparison
│   ├── METRICS.md          # Complete benchmark report
│   └── WORKFLOW.md         # 9-stage engineering runbook
├── src/
│   ├── model.py            # HAF-Net PyTorch architecture (CNN + Harmonic + FiLM + Gate)
│   ├── train.py            # Multi-task training loop with TEN event cropping
│   ├── eval.py             # Evaluation harness with real-noise SNR sweeps
│   ├── aggregator.py       # Session-level Bayesian evidence accumulator
│   ├── prepare_real_data.py# Dataset preprocessing and de-duplication
│   └── dataset_builder.py  # Synthetic benchmark audio generator
├── weights/
│   └── best_hafnet.pt      # Pretrained PyTorch weights
├── data/
│   ├── splits/             # Train, validation, and test CSV partitions
│   └── synthetic/          # Ambient noise profiles (fan, rain, wind)
├── test_buzz.py            # Standalone audio verification utility
└── .gitignore
```

---

## 📜 Citation & Attributions
* **HumBugDB:** Kiskin et al., *"HumBugDB: A large-scale acoustic mosquito dataset"*, NeurIPS Track on Datasets and Benchmarks, 2021.
* **Wingbeats:** Souza et al., *"A Data-Driven Approach to Mosquito Classification Using Optical Sensors"*, 2020.
* **Architecture:** Vectora HAF-Net is custom-engineered from complete scratch for PS-AI-02.

---

## ⚖️ License
This project is open-source and licensed under the [MIT License](LICENSE).
