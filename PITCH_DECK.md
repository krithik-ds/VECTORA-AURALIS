# Clash of Commits — Pitch Deck Submission
**Track:** PS-AI-02 — Build & Train a Custom AI Model From Complete Scratch  
**Project:** Vectora (Edge Acoustic Vector Surveillance)

---

## Slide 01 / 08: Title Slide

* **Project Title:** Vectora: Autonomous Acoustic Vector Biosurveillance at the Edge
* **One-Line Pitch:** Real-time edge classification of disease-vector mosquito species and sex using acoustic throat-funnel wingbeat signatures.
* **Track:** PS-AI-02 (Signal Processing Track)
* **Team:**
  * [Team Name]
  * [Member 1 Name] — [Email]
  * [Member 2 Name] — [Email]
  * [Member 3 Name] — [Email]
  * [Member 4 Name] — [Email]
  * [Member 5 Name] — [Email] (if applicable)

---

## Slide 02 / 08: Problem Definition

* **1. Who & How Often:**
  Municipal public health departments, vector-control task forces, and epidemiologists monitoring dengue, malaria, and Zika outbreaks on a daily and weekly basis across vulnerable communities.
* **2. Today's Workaround:**
  Passive mechanical traps (CDC light traps, BG-Sentinel) gather insects in collection nets. Field technicians periodically retrieve bags, freeze catches, and physically examine each specimen under an optical stereomicroscope.
* **3. Why It Falls Short:**
  The workflow creates a 7 to 14-day lag per surveillance cycle, depends entirely on scarce certified taxonomists, and delivers data too late to stop active transmission outbreaks with localized vector control.
* **4. Evidence:**
  Vector-borne diseases cause over 700,000 deaths annually (WHO). Public health agencies report severe backlogs and critical entomologist shortages, leaving high-risk zones without actionable, timely vector-density metrics.

---

## Slide 03 / 08: Proposed Solution

* **Product / System Name:** Vectora Entry-Throat Acoustic Monitor
* **Plain-Language Description:** An acoustic monitoring funnel attachment for traps that records mosquito wingbeats as they pass through a narrow 2–3 mm throat aperture to stream real-time species and sex data.
* **1. What a User Does:**
  Mounts the acoustic funnel onto any standard trap inlet or entry window, powers on the edge sensor unit, and accesses a real-time web dashboard showing live vector counts, female-density ratios, and risk alerts.
* **2. Why It Beats the Workaround:**
  Replaces a multi-week manual lab examination bottleneck with instantaneous, 24/7 continuous field telemetry requiring zero manual sorting.
* **3. What's Genuinely Different:**
  A physical 2–3 mm mechanical acoustic throat design that forces mosquitoes through a single-file corridor right next to a MEMS microphone, maximizing signal-to-noise ratio (SNR) and enabling clean bioacoustic capture at the entry boundary.

---

## Slide 04 / 08: System Architecture

* **Architecture Flow:**  
  `[Trap Entry Cone]` $\to$ `[2-3 mm Acoustic Throat + MEMS Mic]` $\to$ `[Hardware Event Trigger & Bandpass DSP]` $\to$ `[Edge Processing Unit]` $\to$ `[Telemetry / Cloud Gateway]` $\to$ `[Surveillance Dashboard]`

* **1. Key Technical Decision:**
  Physically funneling mosquito flight through a 2–3 mm constriction paired with analog/digital 200 Hz–3.5 kHz acoustic filtering, isolating insect wingbeat fundamentals ($f_0$) and overtones from surrounding ambient rumble and fan vibrations.
* **2. Hardest Part to Build:**
  Reliably detecting and isolating transient 0.2s–0.5s fly-by acoustic pulses from continuous environmental background sounds (wind gusts, rain, background motor noise) in real-time.
* **3. How You Know It Works:**
  Acoustic trigger bench testing measuring event capture rate under varying noise floors, alongside telemetry latency tests verifying instant alert dispatch upon specimen entry.

---

## Slide 05 / 08: Feasibility & Scope

* **1. Scope:**
  * **In Scope:** Mechanical throat acoustic funnel geometry, audio acquisition and signal conditioning pipeline, short-event burst extraction, telemetry transmission, and live surveillance dashboard.
  * **Out of Scope:** High-volume injection molding fabrication, active laser neutralizers, multi-year epidemiological climate forecasting models, or wide-area satellite tracking.
* **2. Running Cost:**
  * **Edge Hardware Unit:** ~$15–$25 per sensor node (entry cone + low-power MCU + I2S MEMS mic + basic power module).
  * **Compute & Storage:** Minimal serverless backend cost (< $1/month per cluster of traps) due to compact telemetry event payloads.
* **3. Risks & Fallback:**
  * *Risk:* Severe environmental noise spikes (heavy rain, nearby machinery) drowning out faint acoustic signals.
  * *Fallback:* Signal-to-Noise Ratio (SNR) threshold validation that marks low-confidence bursts as unverified acoustic events instead of sending erroneous alerts.
* **4. After the Hackathon:**
  Field pilot deployments in municipal parks and drainage sites, integration of solar harvesting with LoRaWAN for off-grid operations, and automated hardware self-cleaning for dust or debris.

---

## Slide 06 / 08: Impact Metrics

* **Headline Metric:** `[ 95% ]`
* **One Line:** 95% reduction in vector surveillance reporting latency (from 10+ days to under 5 seconds).
* **How It Was Measured:**
  Comparison between the traditional manual surveillance timeline (trap retrieval + cold transport + manual stereomicroscopy = 168 to 240+ hours) versus direct edge capture and automated telemetry transmission (< 5 seconds).
* **1. What Measurably Improves:**
  Surveillance turnaround drops from weeks to seconds, enabling public health teams to deploy targeted larval control and fogging before outbreaks turn into epidemics.
* **2. Who Else Could Use It:**
  Agricultural monitoring (early detection of crop pests like whiteflies or fruit flies), commercial greenhouse pollinators (bee health tracking), and urban quarantine ports of entry.
* **3. What Could Go Wrong / Be Misused:**
  False detection surges triggering unnecessary chemical fogging; throat blockage caused by dust accumulation, rain droplets, or spider webs.
* **4. How You'd Handle That:**
  Acoustic self-test calibration to detect throat obstruction, combined with multi-event thresholding rules before triggering automated pesticide sprays.

---

## Slide 07 / 08: References & Attribution

| Type | Source (Author, Title, Year) | What It Gave You | Borrowed / Yours | Licence |
| :--- | :--- | :--- | :--- | :--- |
| **Paper** | Fani et al., *"Acoustic Mosquito Species and Sex Identification Using Deep Learning,"* 2021 | Bioacoustic wingbeat frequency ranges ($f_0$ properties across mosquito species) | Borrowed (Domain biology reference) | Open Access / CC BY |
| **Paper** | Kiskin et al., *"HumBugDB: A Large-Scale Acoustic Mosquito Dataset,"* 2021 | Acoustic field recording standards and noise environment characteristics | Borrowed (Acoustic baseline reference) | CC BY 4.0 |
| **Documentation** | I2S MEMS Audio Interface & DSP Standards | Acoustic sampling and bandpass filtering methodologies | Borrowed | Public Standard |
| **Hardware Design** | 2–3 mm Throat Entry Funnel Geometry | Physical constriction concept and acoustic sensor placement at entry boundary | **Yours (Original Concept & Design)** | Team IP |
| **System Pipeline** | End-to-End Edge Event Trigger & Telemetry Architecture | Data capture pipeline, event windowing, and surveillance alerting workflow | **Yours (Custom Architecture)** | MIT |

---

## Slide 08 / 08: Extra Slide

* **Physical Funnel & Acoustic Boundary Concept:**
  * **Entry Geometry:** 50–80 mm wide mouth narrowing to a 2–3 mm throat aperture right at the trap opening plane.
  * **Microphone Placement:** Low-noise MEMS microphone positioned 5–20 mm from the throat on the outside wall of the cone, isolating direct fly-by audio without obstructing insect passage into the catch chamber.
* **Live System Demo Plan:**
  * End-to-end signal demonstration: Audio event trigger detecting mosquito fly-by burst $\to$ signal filtering $\to$ instant dashboard counter update.
* **Team Background:**
  * Interdisciplinary team with skills in IoT/embedded systems, digital signal processing, full-stack telemetry, and healthcare solutions.
