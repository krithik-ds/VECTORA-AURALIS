# Clash of Commits — Pitch Deck Submission
**Track:** PS-AI-02 — Build & Train a Custom AI Model From Complete Scratch (AI & ML track; signal-processing approach)
**Project:** Vectora (Edge Acoustic Vector Surveillance)

---

## Slide 01 / 09: Title Slide

* **Project Title:** Vectora: Autonomous Acoustic Vector Biosurveillance at the Edge
* **One-Line Pitch:** Real-time edge classification of disease-vector mosquito species and sex using acoustic throat-funnel wingbeat signatures and a from-scratch dual-branch model.
* **Track:** PS-AI-02 (AI & ML track; signal-processing approach)
* **Team:**
  * [Team Name]
  * [Member 1 Name] — [Email]
  * [Member 2 Name] — [Email]
  * [Member 3 Name] — [Email]
  * [Member 4 Name] — [Email]
  * [Member 5 Name] — [Email] (if applicable)

---

## Slide 02 / 09: Problem Definition

* **1. Who & How Often:**
  Municipal public health departments, vector-control task forces, and epidemiologists monitoring dengue, malaria, and Zika outbreaks on a daily and weekly basis across vulnerable communities.
* **2. Today's Workaround:**
  Passive mechanical traps (CDC light traps, BG-Sentinel) gather insects in collection nets. Field technicians periodically retrieve bags, freeze catches, and physically examine each specimen under an optical stereomicroscope.
* **3. Why It Falls Short:**
  The workflow creates a **7–14 day** lag per surveillance cycle, depends entirely on scarce certified taxonomists, and delivers data too late to stop active transmission outbreaks with localized vector control.
* **4. Evidence:**
  Vector-borne diseases cause over 700,000 deaths annually (WHO). Public health agencies report severe backlogs and critical entomologist shortages, leaving high-risk zones without actionable, timely vector-density metrics.

---

## Slide 03 / 09: Proposed Solution

* **Product / System Name:** Vectora Entry-Throat Acoustic Monitor
* **Plain-Language Description:** An acoustic monitoring funnel attachment for trap inlets that records mosquito wingbeats as they pass through a narrow 2–3 mm throat aperture. An on-device, from-scratch model classifies species, sex, and vector status in real time, streaming results to a dashboard. It reuses the host trap's existing lure (and fan, where present) to draw insects through, with a one-way flap retaining them in the catch chamber.
* **1. What a User Does:**
  Mounts the acoustic funnel onto common trap inlets (BG-Sentinel, CDC light trap) via an adapter, powers on the edge sensor unit, and accesses a real-time web dashboard showing live vector counts, female-density ratios, and risk alerts.
* **2. Why It Beats the Workaround:**
  Replaces a multi-week manual lab examination bottleneck with instantaneous, 24/7 continuous field telemetry requiring no per-specimen sorting and minimal manual intervention.
* **3. What's Genuinely Different:**
  A physical 2–3 mm mechanical acoustic throat that **guides mosquitoes into near-single-file passage** right next to a MEMS microphone, paired with a **physics-informed, from-scratch edge model** (harmonic + temporal branches) that classifies each pass — not just a generic CNN on a spectrogram.

---

## Slide 04 / 09: System Architecture

* **Architecture Flow:**
  `[Host-Trap Lure (CO₂/heat/light) + Gentle Fan Downdraft]` $\to$ `[Trap Entry Cone]` $\to$ `[2–3 mm Acoustic Throat + MEMS Mic]` $\to$ `[RMS Gate + Bandpass DSP]` $\to$ `[Edge Unit: TEN + HAF-Net (int8)]` $\to$ `[Telemetry / Cloud Gateway]` $\to$ `[Surveillance Dashboard]`

* **1. Key Technical Decision:**
  Guiding mosquito flight through a 2–3 mm constriction — using the host trap's lure (plus a gentle fan downdraft, where available), with a one-way flap for retention — paired with analog/digital 200 Hz–3.5 kHz acoustic filtering to isolate insect wingbeat fundamentals ($f_0$) and overtones from surrounding ambient rumble and fan vibration.
* **2. Hardest Part to Build:**
  Reliably detecting and isolating transient fly-by pulses (**~10–50 ms for a fast throat passage; up to 0.2–0.5 s when the insect hovers/queues at the aperture**) from continuous environmental background (wind gusts, rain, motor noise) in real-time.
* **3. How You Know It Works:**
  Acoustic trigger bench testing measuring event capture rate under varying noise floors, plus model accuracy (macro-F1, vector recall) under an **unseen-noise SNR sweep**, alongside telemetry latency tests.

---

## Slide 05 / 09: Model & Training (HAF-Net, from scratch)

* **No pretrained weights.** HAF-Net is designed and trained from scratch on acoustic wingbeat data (HumBugDB + field recordings).
* **Dual representation:**
  * **Log-mel spectrogram** → CNN trunk (texture / harmonic stack).
  * **Linear STFT** → harmonic branch (learnable comb over $2f_0 \dots 5f_0$).
* **Temporal Event Normalization (TEN):** energy-envelope pulse crop on waveform, then resample time axis to canonical length (pitch preserved) — removes speed/distance nuisance.
* **Gated fusion + Noise FiLM:** learnable gate balances CNN vs harmonic branch; FiLM adapts features to current noise floor (identity-initialized).
* **Three heads:** species (4 classes), sex (3 classes: Female/Male/None), vector (2 classes: Vector/Non-vector).
* **Class-weighted loss:** inverse frequency weights for species + vector imbalance; label smoothing 0.05.
* **Evaluation:** macro-F1, per-species F1, vector recall/precision, **unseen-noise SNR sweep** (clean / 15 / 10 / 5 dB with real fan noise).
* **Edge-ready:** ~0.5–1.5 M params; distilled and int8-quantized for the trap node (planned).

---

## Slide 06 / 09: Feasibility & Scope

* **1. Scope:**
  * **In Scope:** Mechanical throat acoustic funnel geometry, audio acquisition and signal conditioning pipeline, from-scratch HAF-Net training + evaluation, short-event burst extraction, telemetry transmission, and live surveillance dashboard.
  * **Out of Scope:** High-volume injection molding fabrication, active laser neutralizers, multi-year epidemiological climate forecasting models, or wide-area satellite tracking.
* **2. Running Cost:**
  * **Edge Hardware Unit:** ~$15–$25 per sensor node (entry cone + low-power MCU + I2S MEMS mic with preamp/ADC + basic power module).
  * **Compute & Storage:** Minimal serverless backend cost (< $1/month per cluster of traps) due to compact telemetry event payloads.
* **3. Risks & Fallback:**
  * *Risk:* Severe environmental noise spikes (heavy rain, nearby machinery) drowning out faint acoustic signals.
  * *Fallback:* SNR threshold validation marks low-confidence bursts as unverified acoustic events instead of sending erroneous alerts.
* **4. After the Hackathon:**
  Field pilot deployments in municipal parks and drainage sites, integration of solar harvesting with LoRaWAN for off-grid operations, and automated hardware self-cleaning for dust or debris.

---

## Slide 07 / 09: Impact Metrics

* **Headline Metric:** `[ >99.9% ]`
* **One Line:** >99.9% reduction in vector surveillance reporting latency (from **7–14 days** to under 5 seconds).
* **How It Was Measured:**
  Comparison between the traditional manual surveillance timeline (trap retrieval + cold transport + manual stereomicroscopy = **168–336 hours**) versus direct edge capture and automated telemetry transmission (< 5 seconds).
* **Secondary Metric (Model — actual, measured on held-out test split):**
  * Species accuracy: **83.54%**
  * Macro-F1: **82.75%**
  * Sex classification accuracy: **92.68%**
  * Vector recall: **89.80%**
  * Vector precision: **93.62%**
* **Per-species F1 (test set):**
  * Aedes aegypti: **0.938** | Aedes albopictus: **0.842** | Culex/Anopheles: **0.750** | Other/Noise: **0.780**
* **Unseen-noise stress test (fan noise, exact SNR):**
  * Clean: 82.8% F1 | 15 dB: 73.1% F1 | 10 dB: 59.0% F1 | 5 dB: 37.3% F1
* **1. What Measurably Improves:**
  Surveillance turnaround drops from weeks to seconds, enabling public health teams to deploy targeted larval control and fogging before outbreaks turn into epidemics.
* **2. Who Else Could Use It:**
  Agricultural monitoring (early detection of crop pests like whiteflies or fruit flies), commercial greenhouse pollinators (bee health tracking), and urban quarantine ports of entry.
* **3. What Could Go Wrong / Be Misused:**
  False detection surges triggering unnecessary chemical fogging; throat blockage caused by dust accumulation, rain droplets, insect/debris buildup, or spider webs.
* **4. How You'd Handle That:**
  Acoustic self-test calibration to detect throat obstruction, combined with multi-event thresholding rules before triggering any automated pesticide spray.

---

## Slide 08 / 09: References & Attribution

| Type | Source (Author, Title, Year) | What It Gave You | Borrowed / Yours | Licence |
| :--- | :--- | :--- | :--- | :--- |
| **Paper** | Yin et al., *"A Lightweight Deep Learning Approach to Mosquito Classification from Wingbeat Sounds,"* ACM GoodIT, 2021 | Wingbeat-based species/sex classification baseline and lightweight-model precedent | Borrowed (Domain/ML reference) | ACM DL |
| **Paper** | Kiskin et al., *"HumBugDB: A Large-Scale Acoustic Mosquito Dataset,"* NeurIPS Datasets & Benchmarks, 2021 | Acoustic field recording standards, dataset, and noise environment characteristics | Borrowed (Acoustic baseline reference) | CC BY 4.0 |
| **Documentation** | I2S MEMS Audio Interface & DSP Standards | Acoustic sampling and bandpass filtering methodologies | Borrowed | Public Standard |
| **Hardware Design** | 2–3 mm Throat Entry Funnel Geometry | Physical constriction concept and acoustic sensor placement at entry boundary | **Yours (Original Concept & Design)** | Team IP |
| **Model Architecture** | HAF-Net: harmonic-aware dual-branch fusion + Temporal Event Normalization | Physics-informed harmonic branch, temporal normalization, gated fusion, noise FiLM | **Yours (Original Model)** | MIT |
| **System Pipeline** | End-to-End Edge Event Trigger & Telemetry Architecture | Data capture pipeline, event windowing, and surveillance alerting workflow | **Yours (Custom Architecture)** | MIT |

---

## Slide 09 / 09: Extra Slide

* **Physical Funnel & Acoustic Boundary Concept:**
  * **Entry Geometry:** 50–80 mm wide mouth narrowing to a 2–3 mm (body-width) throat aperture right at the trap opening plane; mosquitoes fold their wings to pass single-file.
  * **Microphone Placement:** Low-noise MEMS microphone positioned 5–20 mm from the throat behind a small **acoustic port aligned with the aperture** (not a solid wall), isolating direct fly-by audio without obstructing insect passage into the catch chamber.
* **Live System Demo Plan:**
  * End-to-end: audio event trigger detects fly-by burst → TEN + bandpass → **HAF-Net classifies species / sex / vector** → dashboard updates live.
  * Run `python3 test_buzz.py` for single-clip inference demo (species / sex / vector probabilities + gate balance).
  * Show **unseen-noise clip** still correctly flagged (tested at 15/10/5 dB fan noise).
  * **Session-level aggregation** ("vector present") and **unknown-species flag** — planned post-hackathon.
* **Team Background:**
  * Interdisciplinary team with skills in IoT/embedded systems, digital signal processing, from-scratch ML training, full-stack telemetry, and healthcare solutions.

---

<!--
REVISION NOTES — remove this block before submission.
v1 fixes:
1. Metric: 95% -> >99.9%; durations aligned to 7-14 days / 168-336 h.
2. Added lure + fan downdraft + one-way flap.
3. "forces single-file" -> "guides near-single-file".
4. Pulse duration: ~10-50 ms fast pass; 0.2-0.5 s hover/queue.
5. "any standard trap" -> "common trap inlets via adapter".
6. "zero manual sorting" -> "no per-specimen sorting, minimal manual intervention".
7. Track label -> AI & ML track.
8. Citation: Fani -> Yin et al. 2021 (verified).
9. Mic behind acoustic port (not solid wall).
10. Cost includes mic preamp/ADC.

v2 additions (current):
11. Added Slide 05: Model & Training (HAF-Net) — dual representation, TEN, harmonic branch, gated fusion, noise FiLM, three heads, from-scratch, edge.
12. Slide 04 flow now includes edge model (TEN + HAF-Net int8) and model metrics in "how you know it works".
13. Slide 03 now states the on-device from-scratch model.
14. Slide 07 adds secondary model metric (macro-F1, vector recall, SNR sweep).
15. Slide 08 adds "Model Architecture — Yours" attribution row.
16. Slide 09 demo now includes classification + aggregation + open-set.
-->
