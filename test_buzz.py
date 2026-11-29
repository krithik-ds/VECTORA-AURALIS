"""
Vectora — Test Run Script with Mosquito Buzz Input
Tests HAF-Net end-to-end:
1. Synthesizes a physically-accurate mosquito wingbeat (or loads a .wav file)
2. Extracts Dual Spectrograms (Log-Mel for CNN Trunk + Linear STFT for Harmonic Branch)
3. Runs HAF-Net inference
4. Outputs species, sex, vector status, and gate balance
"""

import os
import sys
import torch
import torchaudio
import numpy as np

# Import our HAF-Net architecture
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.model import HAFNet


def generate_synthetic_buzz(
    duration_s=0.5,
    sample_rate=16000,
    f0=480.0,           # Fundamental: ~450-500 Hz for female Aedes aegypti
    harmonics=(1.0, 0.6, 0.35, 0.15, 0.08),  # Relative overtone energies (f0, 2f0, 3f0, 4f0, 5f0)
    noise_snr_db=15.0
):
    """
    Generates a realistic mosquito wingbeat flight transient (fly-by inside the 2-3mm throat).
    Includes:
    - Micro-Doppler / flight flutter frequency modulation (f0 fluctuates by ±15 Hz)
    - Amplitude envelope (bell curve matching entry -> throat -> exit)
    - Realistic integer overtones
    - Background ambient noise
    """
    t = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    
    # Fly-by transit envelope (bell curve: closest to mic in the throat at t = 0.25s)
    envelope = np.exp(-0.5 * ((t - duration_s / 2) / 0.08) ** 2)
    
    # Slight frequency modulation (wing stroke acceleration)
    f_mod = f0 + 15.0 * np.sin(2 * np.pi * 5.0 * t)
    
    # Accumulate harmonic series
    waveform = np.zeros_like(t)
    for harmonic_idx, amp in enumerate(harmonics, start=1):
        phase = np.cumsum(2 * np.pi * (harmonic_idx * f_mod) / sample_rate)
        waveform += amp * np.sin(phase)
        
    # Apply fly-by transit amplitude envelope
    signal = waveform * envelope
    
    # Add ambient background noise
    sig_power = np.mean(signal ** 2) + 1e-12
    noise = np.random.randn(len(t))
    noise_power = np.mean(noise ** 2)
    snr_linear = 10 ** (noise_snr_db / 10.0)
    scale = np.sqrt(sig_power / (noise_power * snr_linear))
    noisy_signal = signal + scale * noise
    
    # Normalize to [-1.0, 1.0]
    noisy_signal = noisy_signal / (np.max(np.abs(noisy_signal)) + 1e-6)
    return torch.tensor(noisy_signal, dtype=torch.float32).unsqueeze(0)  # (1, T)


def compute_dual_spectrograms(waveform, sample_rate=16000, target_T=128):
    """
    Extracts the two required representations according to ARCHITECTURE.md:
    1. Log-Mel (64 bins) for CNN Trunk
    2. Linear STFT magnitude (257 bins) for Harmonic Branch
    Interpolates time dimension to target_T = 128 (Temporal Event Normalization - TEN)
    """
    n_fft = 512
    hop_length = 128
    
    # 1. Linear STFT Magnitude
    stft_transform = torchaudio.transforms.Spectrogram(
        n_fft=n_fft,
        hop_length=hop_length,
        power=1.0  # magnitude
    )
    lin_spec = stft_transform(waveform).unsqueeze(0)  # (1, 1, Fq, T)
    
    # 2. Log-Mel Spectrogram
    mel_transform = torchaudio.transforms.MelSpectrogram(
        sample_rate=sample_rate,
        n_fft=n_fft,
        hop_length=hop_length,
        n_mels=64,
        f_min=100.0,
        f_max=4000.0
    )
    mel_spec = mel_transform(waveform).unsqueeze(0)  # (1, 1, 64, T)
    log_mel = torch.log1p(mel_spec)
    
    # Apply TEN (Temporal Event Normalization: align time frames to target_T)
    Fq = lin_spec.shape[2]
    lin_spec_ten = torch.nn.functional.interpolate(
        lin_spec, size=(Fq, target_T), mode="bilinear", align_corners=False
    )
    log_mel_ten = torch.nn.functional.interpolate(
        log_mel, size=(64, target_T), mode="bilinear", align_corners=False
    )
    
    return log_mel_ten, lin_spec_ten


def load_wav_safely(path, target_sr=16000):
    """Loads a WAV file safely using Python's standard library wave + numpy (no ffmpeg/torchcodec needed)."""
    import wave
    with wave.open(path, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()
        raw_bytes = wf.readframes(n_frames)
        
        if sampwidth == 2:
            dtype = np.int16
            max_val = 32768.0
        elif sampwidth == 4:
            dtype = np.int32
            max_val = 2147483648.0
        else:
            dtype = np.uint8
            max_val = 255.0

        audio = np.frombuffer(raw_bytes, dtype=dtype).astype(np.float32) / max_val
        if n_channels > 1:
            audio = audio.reshape(-1, n_channels).mean(axis=1)
            
        waveform = torch.tensor(audio, dtype=torch.float32).unsqueeze(0)
        if framerate != target_sr:
            waveform = torchaudio.transforms.Resample(framerate, target_sr)(waveform)
        return waveform, target_sr


def run_test(wav_path=None):
    device = torch.device("cpu")
    print("=" * 65)
    print("🦟 VECTORA (HAF-NET) INFERENCE TEST RUN")
    print("=" * 65)
    
    sample_rate = 16000
    if wav_path and os.path.exists(wav_path):
        print(f"Loading external audio clip from: {wav_path}")
        waveform, sr = load_wav_safely(wav_path, target_sr=sample_rate)
    else:
        print("No external wav provided. Generating synthetic female Aedes aegypti buzz:")
        print(" -> Fundamental frequency: ~480 Hz (Female)")
        print(" -> Harmonic overtones: [2f0, 3f0, 4f0, 5f0] (960, 1440, 1920, 2400 Hz)")
        print(" -> Transit envelope: 2-3mm throat fly-by with SNR = 15 dB")
        waveform = generate_synthetic_buzz(f0=480.0, noise_snr_db=15.0)
        # Save sample buzz to disk using python's built-in wave module (no external ffmpeg/torchcodec needed)
        import wave
        with wave.open("sample_buzz.wav", "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            raw_pcm = (waveform.squeeze().numpy() * 32767).astype(np.int16).tobytes()
            wf.writeframes(raw_pcm)
        print(" -> Saved audio to 'sample_buzz.wav' (16-bit PCM)")
        
    print(f"Waveform shape: {waveform.shape} ({waveform.shape[1]/sample_rate:.2f} seconds)")

    # 1. Preprocessing: Dual Representations (TEN normalized)
    print("\n[Stage 1 & 2] Extracting Dual Spectrograms (TEN Normalized)...")
    log_mel, lin_spec = compute_dual_spectrograms(waveform, sample_rate=sample_rate, target_T=128)
    print(f" -> Log-Mel (CNN Trunk):         {log_mel.shape}  [64 mel bins, 128 frames]")
    print(f" -> Linear STFT (Harmonic Comb): {lin_spec.shape} [257 freq bins, 128 frames]")

    # 2. Model Initialization & Load Trained Weights
    species_labels = ["Aedes aegypti", "Aedes albopictus", "Culex / Anopheles", "Other / Non-Target"]
    model = HAFNet(n_species=len(species_labels), n_sex=3, use_film=True)
    
    weights_path = os.path.join(os.path.dirname(__file__), "weights", "best_hafnet.pt")
    if os.path.exists(weights_path):
        print(f"\n[Stage 3] Loading trained weights from: {weights_path}")
        model.load_state_dict(torch.load(weights_path, map_location=device))
    else:
        print("\n[Stage 3] Using freshly initialized weights (untrained)")
    model.eval()

    # 3. Forward Pass
    print(" -> Running HAF-Net Forward Pass (CNN + Harmonic + FiLM + Gate)...")
    with torch.no_grad():
        out = model(log_mel, lin_spec)

    species_probs = torch.softmax(out["species"], dim=-1)[0].numpy()
    sex_probs = torch.softmax(out["sex"], dim=-1)[0].numpy()  # [Female, Male, None]
    vector_probs = torch.softmax(out["vector"], dim=-1)[0].numpy()  # [Non-vector, Vector]
    gate_val = out["gate"].mean().item()

    # 4. Display Results
    print("\n" + "=" * 65)
    print("🎯 PREDICTION RESULTS")
    print("=" * 65)
    print(f"Dynamic Gate Weight (g): {gate_val:.3f}")
    if gate_val > 0.5:
        print(f" -> Balance: {gate_val*100:.1f}% CNN Trunk / {(1-gate_val)*100:.1f}% Harmonic Branch")
    else:
        print(f" -> Balance: {(1-gate_val)*100:.1f}% Harmonic Branch / {gate_val*100:.1f}% CNN Trunk (Physics dominant)")

    print("\nSpecies Classification:")
    for sp_name, prob in zip(species_labels, species_probs):
        bar = "█" * int(prob * 30)
        print(f"  {sp_name:<28} : {prob*100:5.1f}% | {bar}")

    print("\nSex Classification:")
    print(f"  Female (Biting): {sex_probs[0]*100:5.1f}%")
    print(f"  Male (Harmless): {sex_probs[1]*100:5.1f}%")
    print(f"  Ambient / None : {sex_probs[2]*100:5.1f}%")
    print(f"  Male (Harmless): {sex_probs[1]*100:5.1f}%")

    print("\nPublic Health Vector Alert:")
    is_vector = vector_probs[1] > 0.5
    if is_vector:
        print("  🚨 [ALERT] DISEASE VECTOR DETECTED (High Transmission Risk)")
    else:
        print("  🟢 [CLEAR] Non-Vector / Low Risk Specimen")
    print("=" * 65)


if __name__ == "__main__":
    wav_file = sys.argv[1] if len(sys.argv) > 1 else None
    run_test(wav_file)
