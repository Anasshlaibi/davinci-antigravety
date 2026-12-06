import wave
import struct
import numpy as np

def main():
    wav_path = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills\timeline_audio.wav"
    with wave.open(wav_path, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()
        data = wf.readframes(n_frames)
        
    print(f"Channels: {n_channels}, SampWidth: {sampwidth}, FrameRate: {framerate}, Duration: {n_frames / framerate:.2f}s")
    
    # 16-bit mono
    samples = np.frombuffer(data, dtype=np.int16)
    
    # Calculate RMS every 0.5 seconds
    step = int(framerate * 0.5)
    for i in range(0, len(samples), step):
        chunk = samples[i:i+step]
        if len(chunk) == 0:
            continue
        rms = np.sqrt(np.mean(chunk.astype(float)**2))
        max_val = np.max(np.abs(chunk))
        sec = i / framerate
        bars = "#" * int(min(50, rms / 100))
        print(f"{sec:04.1f}s | RMS: {rms:6.1f} | Max: {max_val:5d} | {bars}")

if __name__ == "__main__":
    main()

