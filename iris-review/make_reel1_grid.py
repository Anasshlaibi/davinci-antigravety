import os
import subprocess
from PIL import Image

SRC_DIR = r"D:\editing\iris"
OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel1_analysis"
os.makedirs(OUT_DIR, exist_ok=True)

samples = [
    ("PAT_6336.MOV", 5.0),
    ("PAT_6339.MOV", 12.0),
    ("PAT_6343.MOV", 5.0),
    ("PAT_6345.MOV", 12.0),
    ("PAT_6346.MOV", 55.0),
    ("PAT_6347.MOV", 25.0),
    ("PAT_6348.MOV", 1.5),
    ("PAT_6348.MOV", 4.5),
    ("PAT_6349.MOV", 2.0),
    ("PAT_6349.MOV", 8.0),
    ("PAT_6350.MOV", 2.0),
    ("PAT_6350.MOV", 9.0),
]

imgs = []
for idx, (fname, t) in enumerate(samples):
    out_jpg = os.path.join(OUT_DIR, f"thumb_{idx:02d}_{fname[:-4]}.jpg")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", str(t), "-i", os.path.join(SRC_DIR, fname),
        "-frames:v", "1", "-vf", "scale=360:-1", out_jpg
    ], check=True)
    im = Image.open(out_jpg).convert("RGB")
    imgs.append((f"{fname}@{t}s", im))

w, h = imgs[0][1].size
sheet = Image.new("RGB", (w * 4, h * 3), (20, 20, 20))
for i, (lbl, im) in enumerate(imgs):
    sheet.paste(im, ((i % 4) * w, (i // 4) * h))
sheet.save(os.path.join(OUT_DIR, "reel1_shots_grid.jpg"), quality=88)
print("Saved grid:", w, h)

