import os
import subprocess
import json
import numpy as np

CLIPS = [
    "PAT_6336.MOV",
    "PAT_6337.MOV",
    "PAT_6338.MOV",
    "PAT_6339.MOV",
    "PAT_6343.MOV",
    "PAT_6345.MOV",
    "PAT_6346.MOV",
    "PAT_6347.MOV",
    "PAT_6348.MOV",
    "PAT_6349.MOV",
    "PAT_6350.MOV",
]

SRC_DIR = r"D:\editing\iris"
OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel1_analysis"
os.makedirs(OUT_DIR, exist_ok=True)

for c in CLIPS:
    p = os.path.join(SRC_DIR, c)
    # Get ffprobe duration & fps
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=r_frame_rate,nb_frames,duration,width,height",
        "-of", "json", p
    ]
    res = json.loads(subprocess.check_output(cmd).decode("utf-8"))
    st = res["streams"][0]
    print(f"{c}: {st.get('width')}x{st.get('height')} | fps={st.get('r_frame_rate')} | dur={float(st.get('duration', 0)):.2f}s | frames={st.get('nb_frames')}")

    # Extract 16kHz mono PCM to find exact speech energy envelope (50ms windows)
    raw_pcm = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", p,
        "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"
    ])
    arr = np.frombuffer(raw_pcm, dtype=np.int16).astype(np.float32)
    win = 800  # 0.05s at 16kHz
    rms = [float(np.sqrt(np.mean(arr[i:i+win]**2))) for i in range(0, len(arr) - win, win)]
    mx = max(rms) if rms else 1.0
    print(f"  Envelope for {c} (max={mx:.0f}):")
    line = []
    for idx, val in enumerate(rms):
        t = idx * 0.05
        lvl = int(9 * val / max(mx, 1.0))
        line.append(f"{t:04.1f}:{lvl}" if idx % 4 == 0 else str(lvl))
    print("   ", " ".join(line))

