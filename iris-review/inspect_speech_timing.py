import wave
import numpy as np

wav_path = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills\timeline_audio.wav"
with wave.open(wav_path, "rb") as wf:
    sr = wf.getframerate()
    n_frames = wf.getnframes()
    data = wf.readframes(n_frames)

samples = np.frombuffer(data, dtype=np.int16)

# Look at 0.0s to 7.0s with 0.1s resolution
step = int(sr * 0.1)
print(f"Sample Rate: {sr}, Analyzing 0s to 7s in 100ms steps:")
for i in range(0, min(len(samples), int(sr * 7.0)), step):
    chunk = samples[i:i+step]
    rms = np.sqrt(np.mean(chunk.astype(float)**2))
    max_val = np.max(np.abs(chunk))
    t = i / sr
    bar = "|" * int(min(40, rms / 150))
    print(f"{t:04.2f}s | RMS: {rms:6.1f} | Max: {max_val:5d} {bar}")

