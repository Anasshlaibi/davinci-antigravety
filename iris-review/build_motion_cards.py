from pathlib import Path
import subprocess


ROOT = Path(__file__).parent / "current-timeline-graphics"
CARDS = [
    ("01_hook", 3.6),
    ("02_sleeve", 3.8),
    ("03_mouse", 3.6),
    ("04_setup", 3.7),
    ("05_tiers", 3.2),
    ("06_dates", 4.6),
    ("07_speaker", 4.0),
]

for stem, seconds in CARDS:
    still = ROOT / f"{stem}.png"
    movie = ROOT / f"{stem}_animated.mov"
    fade_out = seconds - 0.2
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", "50", "-i", str(still),
        "-vf", f"fps=50,fade=t=in:st=0:d=0.2:alpha=1,fade=t=out:st={fade_out}:d=0.2:alpha=1",
        "-t", str(seconds), "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(movie),
    ]
    subprocess.run(cmd, check=True)
    print(f"{movie.name}: {seconds:.1f}s")
