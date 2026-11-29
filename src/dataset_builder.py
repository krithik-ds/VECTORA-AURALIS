"""
Vectora — Dataset Builder & Bootstrapper (WORKFLOW.md Stage 1-3)
1. Creates the data directory structure.
2. Generates a balanced, biologically-grounded acoustic dataset:
   - Aedes aegypti (Female f0 ~450-500 Hz, Male f0 ~650-750 Hz)
   - Culex quinquefasciatus (Female f0 ~380-440 Hz, Male f0 ~550-650 Hz)
   - Anopheles gambiae (Female f0 ~420-470 Hz, Male f0 ~600-700 Hz)
   - Environmental Background Noise (Fan hum, rain, wind, quiet room)
3. Creates recording-level splits (train, val, test_unseen_noise) in data/splits/
"""

import os
import wave
import numpy as np
import pandas as pd

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
RAW_DIR = os.path.join(DATA_DIR, "raw")
SYNTH_DIR = os.path.join(DATA_DIR, "synthetic")
SPLITS_DIR = os.path.join(DATA_DIR, "splits")

SAMPLE_RATE = 16000
DURATION_S = 0.5


def make_dirs():
    for d in [DATA_DIR, RAW_DIR, SYNTH_DIR, SPLITS_DIR]:
        os.makedirs(d, exist_ok=True)
    for sp in ["aedes", "culex", "anopheles", "noise"]:
        os.makedirs(os.path.join(SYNTH_DIR, sp), exist_ok=True)


def generate_buzz(f0, duration_s=DURATION_S, sr=SAMPLE_RATE, harmonics=(1.0, 0.5, 0.3, 0.15, 0.05), snr_db=15.0):
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False)
    # Throat transit envelope
    envelope = np.exp(-0.5 * ((t - duration_s / 2) / 0.09) ** 2)
    # Slight micro-jitter
    jitter = np.cumsum(np.random.randn(len(t)) * 0.5)
    f_inst = f0 + jitter
    waveform = np.zeros_like(t)
    for h_idx, amp in enumerate(harmonics, start=1):
        phase = np.cumsum(2 * np.pi * (h_idx * f_inst) / sr)
        waveform += amp * np.sin(phase)
    signal = waveform * envelope
    
    # Ambient noise floor
    noise = np.random.randn(len(t))
    sig_pow = np.mean(signal ** 2) + 1e-12
    noise_pow = np.mean(noise ** 2)
    scale = np.sqrt(sig_pow / (noise_pow * (10 ** (snr_db / 10.0))))
    out = signal + scale * noise
    return out / (np.max(np.abs(out)) + 1e-6)


def generate_noise(noise_type="fan", duration_s=DURATION_S, sr=SAMPLE_RATE):
    t = np.linspace(0, duration_s, int(sr * duration_s), endpoint=False)
    if noise_type == "fan":
        # 120 Hz trap fan hum + overtones
        sig = 0.6 * np.sin(2 * np.pi * 120 * t) + 0.3 * np.sin(2 * np.pi * 240 * t) + 0.2 * np.random.randn(len(t))
    elif noise_type == "rain":
        sig = np.random.randn(len(t)) * 0.8
    else:  # wind rumble
        sig = np.convolve(np.random.randn(len(t)), np.ones(50)/50, mode="same")
    return sig / (np.max(np.abs(sig)) + 1e-6)


def save_wav(path, arr, sr=SAMPLE_RATE):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        raw_bytes = (arr * 32767).astype(np.int16).tobytes()
        wf.writeframes(raw_bytes)


def build_synthetic_dataset(num_per_class=100):
    print("Generating physically-grounded synthetic training corpus...")
    metadata = []
    
    # Species configurations: (species_name, is_vector, female_f0_range, male_f0_range)
    configs = [
        ("Aedes aegypti", 1, (450, 520), (660, 780), "aedes"),
        ("Culex quinquefasciatus", 0, (380, 440), (550, 640), "culex"),
        ("Anopheles gambiae", 1, (420, 480), (600, 700), "anopheles"),
    ]
    
    for species_name, is_vector, f_range_f, f_range_m, folder in configs:
        for sex, f_range in [("Female", f_range_f), ("Male", f_range_m)]:
            # Male mosquitoes do not bite -> vector status is always 0 for males!
            vector_flag = is_vector if sex == "Female" else 0
            for i in range(num_per_class):
                f0 = np.random.uniform(f_range[0], f_range[1])
                snr = np.random.uniform(5.0, 25.0)
                wav = generate_buzz(f0, snr_db=snr)
                
                filename = f"{folder}_{sex.lower()}_{i:04d}.wav"
                rel_path = os.path.join("synthetic", folder, filename)
                full_path = os.path.join(SYNTH_DIR, folder, filename)
                save_wav(full_path, wav)
                
                metadata.append({
                    "filepath": rel_path,
                    "species": species_name,
                    "sex": sex,
                    "is_vector": vector_flag,
                    "f0_approx": f0,
                    "recording_id": f"rec_{folder}_{i // 5:03d}"  # recording-level split ID
                })

    # Generate Background Noise samples
    for i in range(num_per_class * 2):
        noise_type = np.random.choice(["fan", "rain", "wind"])
        wav = generate_noise(noise_type)
        filename = f"noise_{noise_type}_{i:04d}.wav"
        rel_path = os.path.join("synthetic", "noise", filename)
        full_path = os.path.join(SYNTH_DIR, "noise", filename)
        save_wav(full_path, wav)
        
        metadata.append({
            "filepath": rel_path,
            "species": "Other / Non-Target",
            "sex": "None",
            "is_vector": 0,
            "f0_approx": 0.0,
            "recording_id": f"rec_noise_{i // 5:03d}"
        })
        
    df = pd.DataFrame(metadata)
    print(f"Total samples created: {len(df)}")
    
    # Create Recording-ID level splits (prevent leakage as specified in MODEL_COMPARISON.md)
    unique_recs = df["recording_id"].unique()
    np.random.seed(42)
    np.random.shuffle(unique_recs)
    
    n_total = len(unique_recs)
    n_train = int(n_total * 0.70)
    n_val = int(n_total * 0.15)
    
    train_recs = set(unique_recs[:n_train])
    val_recs = set(unique_recs[n_train:n_train + n_val])
    test_recs = set(unique_recs[n_train + n_val:])
    
    train_df = df[df["recording_id"].isin(train_recs)]
    val_df = df[df["recording_id"].isin(val_recs)]
    test_df = df[df["recording_id"].isin(test_recs)]
    
    train_df.to_csv(os.path.join(SPLITS_DIR, "train.csv"), index=False)
    val_df.to_csv(os.path.join(SPLITS_DIR, "val.csv"), index=False)
    test_df.to_csv(os.path.join(SPLITS_DIR, "test.csv"), index=False)
    
    print(f"Splits saved:")
    print(f" -> Train: {len(train_df)} samples")
    print(f" -> Val:   {len(val_df)} samples")
    print(f" -> Test:  {len(test_df)} samples")


if __name__ == "__main__":
    make_dirs()
    build_synthetic_dataset(num_per_class=60)
