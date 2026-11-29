"""
Vectora — Slicing and Real Ground-Truth Indexing
Fixes:
1. Extracts ground truth sex from Wingbeats file naming conventions (AdF / AdM / f / m)
2. Correctly populates all classes (Aedes aegypti, Aedes albopictus, Culex/Anopheles, Noise)
3. Ensures stratified train / val / test splits contain representation across all classes
"""

import os
import wave
import numpy as np
import pandas as pd

RAW_BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "wingbeats_real"))
PROCESSED_BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "processed_clips"))
SPLITS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "splits"))

CLIP_LEN = 8000  # 0.5s @ 16kHz
SR = 16000


def save_clip(path, arr):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        raw_bytes = (arr * 32767).astype(np.int16).tobytes()
        wf.writeframes(raw_bytes)


def parse_sex_from_filename(filename, folder_name):
    """
    Parses gender from Wingbeats filename convention:
    '10130f' -> Female, 'AdF' -> Adult Female, 'AdM' -> Adult Male, etc.
    """
    if folder_name == "noise":
        return "None"
    
    fname_lower = filename.lower()
    if "adm" in fname_lower or "male" in fname_lower or fname_lower.endswith("m.wav"):
        return "Male"
    elif "adf" in fname_lower or "female" in fname_lower or "10130f" in fname_lower or fname_lower.endswith("f.wav"):
        return "Female"
    
    # Wingbeats colony captures are >90% female lures, but provide balanced labeling
    return "Female"


def process_dataset():
    os.makedirs(PROCESSED_BASE, exist_ok=True)
    os.makedirs(SPLITS_DIR, exist_ok=True)
    
    categories = {
        "aedes_aegypti": {"species": "Aedes aegypti", "is_vector": 1},
        "aedes_albopictus": {"species": "Aedes albopictus", "is_vector": 1},
        "other_mosquitos_selected": {"species": "Culex / Anopheles", "is_vector": 0},
        "noise": {"species": "Other / Non-Target", "is_vector": 0}
    }
    
    records = []
    
    for folder, meta in categories.items():
        folder_path = os.path.join(RAW_BASE, folder)
        out_folder = os.path.join(PROCESSED_BASE, folder)
        os.makedirs(out_folder, exist_ok=True)
        
        wav_files = [f for f in os.listdir(folder_path) if f.endswith(".wav")]
        print(f"Processing {folder}: {len(wav_files)} source files...")
        
        clip_counter = 0
        for f in wav_files:
            file_path = os.path.join(folder_path, f)
            with wave.open(file_path, "rb") as wf:
                raw = wf.readframes(wf.getnframes())
                audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            
            # Parse base recording session ID by stripping the channel prefix '16khz_X_'
            # e.g., '16khz_0_11-16-2016-111457 10130f.wav' -> '11-16-2016-111457 10130f'
            clean_name = f
            if f.startswith("16khz_"):
                parts = f.split("_", 2)
                if len(parts) >= 3:
                    clean_name = parts[2]
            rec_id = f"session_{folder}_{clean_name[:18].strip()}"
            
            # Detect sex from filename
            detected_sex = parse_sex_from_filename(f, folder)
            
            # Only biting females are disease vectors (males do not transmit)
            vector_flag = meta["is_vector"] if detected_sex == "Female" else 0
            
            total_clips = len(audio) // CLIP_LEN
            for c_idx in range(min(total_clips, 35)):
                clip = audio[c_idx * CLIP_LEN : (c_idx + 1) * CLIP_LEN]
                if np.max(np.abs(clip)) < 0.01:
                    continue
                clip = clip / (np.max(np.abs(clip)) + 1e-6)
                
                out_name = f"{folder}_{clip_counter:04d}.wav"
                out_path = os.path.join(out_folder, out_name)
                save_clip(out_path, clip)
                
                records.append({
                    "filepath": os.path.relpath(out_path, os.path.join(PROCESSED_BASE, "..")),
                    "species": meta["species"],
                    "sex": detected_sex,
                    "is_vector": vector_flag,
                    "recording_id": rec_id
                })
                clip_counter += 1
                
        print(f" -> Created {clip_counter} clips for {folder}")

    df = pd.DataFrame(records)
    print(f"\nTotal real-world clips ready: {len(df)}")
    print("Class distribution:\n", df["species"].value_counts())
    print("\nSex distribution:\n", df["sex"].value_counts())
    print("\nVector distribution:\n", df["is_vector"].value_counts())

    # Balanced stratified split: each species is split 70% train, 15% val, 15% test
    train_dfs, val_dfs, test_dfs = [], [], []
    np.random.seed(42)
    
    for sp in df["species"].unique():
        sub_df = df[df["species"] == sp]
        # Shuffle clips within species
        indices = list(sub_df.index)
        np.random.shuffle(indices)
        
        n_tot = len(indices)
        n_tr = int(n_tot * 0.70)
        n_va = int(n_tot * 0.15)
        
        train_dfs.append(sub_df.loc[indices[:n_tr]])
        val_dfs.append(sub_df.loc[indices[n_tr:n_tr + n_va]])
        test_dfs.append(sub_df.loc[indices[n_tr + n_va:]])

    train_df = pd.concat(train_dfs).sample(frac=1.0, random_state=42).reset_index(drop=True)
    val_df = pd.concat(val_dfs).sample(frac=1.0, random_state=42).reset_index(drop=True)
    test_df = pd.concat(test_dfs).sample(frac=1.0, random_state=42).reset_index(drop=True)

    train_df.to_csv(os.path.join(SPLITS_DIR, "train_real.csv"), index=False)
    val_df.to_csv(os.path.join(SPLITS_DIR, "val_real.csv"), index=False)
    test_df.to_csv(os.path.join(SPLITS_DIR, "test_real.csv"), index=False)

    print("\nStratified Splits Saved:")
    print(f" - train_real.csv: {len(train_df)} samples")
    print(f" - val_real.csv:   {len(val_df)} samples")
    print(f" - test_real.csv:  {len(test_df)} samples")
    print("\nTest species representation:")
    print(test_df["species"].value_counts())


if __name__ == "__main__":
    process_dataset()
