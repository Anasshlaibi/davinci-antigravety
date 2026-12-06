"""
apply_clean_graphics_to_draft.py
================================
Replaces the old black-box overlays on 'Timeline 1 - Graphics Draft' (Video Track 3)
with the 7 new compact, zero-black, story-driven motion graphics + gain-staged SFX.
"""

import os
import sys
import time
import subprocess
from pathlib import Path
import numpy as np
from scipy.io import wavfile

# ── Resolve bootstrap ──────────────────────────────────────────────────────────
_ri = r"C:\Program Files\Blackmagic Design\DaVinci Resolve"
os.environ["RESOLVE_SCRIPT_LIB"] = os.path.join(_ri, "fusionscript.dll")
sys.path.insert(0, r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
if not os.environ.get("PYTHONHOME"):
    os.environ["PYTHONHOME"] = sys.base_prefix
_cp = os.environ.get("PATH", "")
if _ri.lower() not in _cp.lower():
    os.environ["PATH"] = _ri + os.pathsep + _cp
if hasattr(os, "add_dll_directory"):
    try:
        os.add_dll_directory(_ri)
    except OSError:
        pass

import DaVinciResolveScript as dvr

r = dvr.scriptapp("Resolve")
assert r, "DaVinci Resolve is not running!"
pm = r.GetProjectManager()
proj = pm.GetCurrentProject()
assert proj and proj.GetName() == "iris v2", f"Unexpected project: {proj.GetName() if proj else None}"

tl = proj.GetCurrentTimeline()
assert tl, "No active timeline!"
print(f"[OK] Connected to Project='{proj.GetName()}', Active Timeline='{tl.GetName()}'")

# Ensure we are on 'Timeline 1 - Graphics Draft'
if tl.GetName() != "Timeline 1 - Graphics Draft":
    for idx in range(1, proj.GetTimelineCount() + 1):
        cand = proj.GetTimelineByIndex(idx)
        if cand.GetName() == "Timeline 1 - Graphics Draft":
            proj.SetCurrentTimeline(cand)
            tl = cand
            print(f"[OK] Switched active timeline to '{tl.GetName()}'")
            break

assert tl.GetName() == "Timeline 1 - Graphics Draft", f"Expected 'Timeline 1 - Graphics Draft', got '{tl.GetName()}'"

fps = float(tl.GetSetting("timelineFrameRate"))
base = int(tl.GetStartFrame())
mp = proj.GetMediaPool()

# ── 1. Backup Project ──────────────────────────────────────────────────────────
ts = time.strftime("%Y%m%d_%H%M%S")
backup_path = rf"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\Before-Clean-Graphics-Draft-{ts}.drp"
pm.SaveProject()
pm.ExportProject(proj.GetName(), backup_path, False)
print(f"[OK] Exported safety backup → {backup_path}")

# ── 2. Clear old black-box overlays on V2 & V3 ─────────────────────────────────
for v_track in (2, 3):
    if v_track <= tl.GetTrackCount("video"):
        old_items = tl.GetItemListInTrack("video", v_track) or []
        if old_items:
            tl.DeleteClips(old_items, False)
            print(f"[OK] Removed {len(old_items)} old overlay clips from Video Track {v_track}")

while tl.GetTrackCount("video") < 3:
    tl.AddTrack("video")
tl.SetTrackName("video", 3, "GRAPHICS / Clean Story Pills")

# ── 3. Import & Place 7 New Zero-Black Story Graphics on Video Track 3 ─────────
V2_DIR = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\v2")
SCENES = [
    ("01_hook.mov",    4.35, 0.20),
    ("02_dates.mov",   1.70, 4.80),
    ("03_palier1.mov", 4.25, 6.55),
    ("04_palier2.mov", 4.40, 11.05),
    ("05_palier3.mov", 3.25, 15.75),
    ("06_tiers.mov",   4.35, 19.30),
    ("07_close.mov",   3.85, 24.00),
]

root_bin = mp.GetRootFolder()
gfx_bin = None
for sub in root_bin.GetSubFolderList() or []:
    if sub.GetName() == "Clean-Story-Graphics-v2":
        gfx_bin = sub
        break
if gfx_bin is None:
    gfx_bin = mp.AddSubFolder(root_bin, "Clean-Story-Graphics-v2")
mp.SetCurrentFolder(gfx_bin)

def find_all_pool_items(folder):
    res = list(folder.GetClipList() or [])
    for sub in folder.GetSubFolderList() or []:
        res.extend(find_all_pool_items(sub))
    return res

mov_paths = [str(V2_DIR / name) for name, _, _ in SCENES]
for p in mov_paths:
    assert os.path.exists(p), f"Missing rendered graphic: {p}"

# Try importing any not yet in the pool, and refresh existing ones via ReplaceClip
mp.ImportMedia(mov_paths)
all_items = find_all_pool_items(root_bin)
by_name = {}
for it in all_items:
    fn = it.GetClipProperty("File Name")
    fp = it.GetClipProperty("File Path")
    if fn in [n for n, _, _ in SCENES]:
        target_p = str(V2_DIR / fn)
        it.ReplaceClip(target_p)
        by_name[fn] = it

assert len(by_name) == len(SCENES), f"Found {len(by_name)}/{len(SCENES)} in pool: {list(by_name.keys())}"

placed_gfx = 0
for fname, dur, start_sec in SCENES:
    item = by_name.get(fname)
    assert item, f"Could not find {fname} in bin"
    n_frames = round(dur * fps)
    rec_frame = base + round(start_sec * fps)
    res = mp.AppendToTimeline([{
        "mediaPoolItem": item,
        "startFrame": 0,
        "endFrame": n_frames - 1,
        "mediaType": 1,
        "trackIndex": 3,
        "recordFrame": rec_frame,
    }])
    if res:
        res[0].SetClipColor("Orange")
        placed_gfx += 1
        print(f"  [OK] Placed {fname} at {start_sec:.2f}s–{start_sec+dur:.2f}s (frames {rec_frame-base}..{rec_frame-base+n_frames})")
    else:
        print(f"  [ERR] Failed to place {fname}")

assert placed_gfx == len(SCENES), f"Only placed {placed_gfx}/{len(SCENES)} graphics"

# ── 4. Build Gain-Staged, Trimmed SFX Cues on Audio Track 4 ────────────────────
SFX_OUT = V2_DIR / "sfx"
SFX_OUT.mkdir(parents=True, exist_ok=True)

SFX_SPECS = [
    # (time_sec, label, source_path, duration_sec, peak_level)
    (0.20,  "01_hook_in",      r"F:\SOOND\EssentialSFX_-_LandonBTW\Whooshes\WHOOSH 12.wav", 0.42, 0.060),
    (2.05,  "02_hook_flip",    r"F:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\ORGANIC\Stress\Stress_Pop_01.wav", 0.36, 0.075),
    (4.80,  "03_dates_card",   r"F:\SOOND\Paper Sound Effects.mp3", 0.45, 0.065),
    (6.55,  "04_palier1_tag",  r"F:\SOOND\RYANS SFX MASTER\RH-MOUSECLICK.wav", 0.18, 0.055),
    (7.25,  "05_earphones_pop",r"F:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\ORGANIC\Stress\Stress_Pop_01.wav", 0.38, 0.075),
    (11.05, "06_palier2_tag",  r"F:\SOOND\RYANS SFX MASTER\RH-MOUSECLICK.wav", 0.18, 0.055),
    (11.95, "07_backpack_in",  r"F:\SOOND\EssentialSFX_-_LandonBTW\Whooshes\WHOOSH 3.wav", 0.45, 0.065),
    (15.00, "08_whip_cut1",    r"F:\SOOND\EssentialSFX_-_LandonBTW\Transitions\TRANSITION 2.wav", 0.55, 0.065),
    (16.20, "09_speaker_pop",  r"F:\SOOND\EssentialSFX_-_LandonBTW\Hits\HIT 7.wav", 0.50, 0.070),
    (18.80, "10_whip_cut2",    r"F:\SOOND\EssentialSFX_-_LandonBTW\Whooshes\WHOOSH 12.wav", 0.45, 0.060),
    (19.60, "11_tier1_pop",    r"F:\SOOND\RYANS SFX MASTER\RH-MOUSECLICK.wav", 0.16, 0.055),
    (20.00, "12_tier2_pop",    r"F:\SOOND\RYANS SFX MASTER\RH-MOUSECLICK.wav", 0.16, 0.055),
    (20.40, "13_tier3_pop",    r"F:\SOOND\sfx 2025\SOUND DESIGN COLLECTION\ORGANIC\Stress\Stress_Pop_01.wav", 0.35, 0.070),
    (23.60, "14_zoom_cut3",    r"F:\SOOND\EssentialSFX_-_LandonBTW\Whooshes\WHOOSH 1 .wav", 0.48, 0.060),
    (24.10, "15_close_cta",    r"F:\SOOND\EssentialSFX_-_LandonBTW\Digital_Analog\DIGITAL ANALOG 11.wav", 0.32, 0.050),
]

while tl.GetTrackCount("audio") < 4:
    tl.AddTrack("audio", "stereo")
tl.SetTrackName("audio", 4, "SFX / Clean Story Accents")

old_sfx = tl.GetItemListInTrack("audio", 4) or []
if old_sfx:
    tl.DeleteClips(old_sfx, False)
    print(f"[OK] Cleared {len(old_sfx)} old raw SFX clips from Audio Track 4")

sfx_bin = None
for sub in root_bin.GetSubFolderList() or []:
    if sub.GetName() == "Clean-Story-SFX-v2":
        sfx_bin = sub
        break
if sfx_bin is None:
    sfx_bin = mp.AddSubFolder(root_bin, "Clean-Story-SFX-v2")
mp.SetCurrentFolder(sfx_bin)

sr = 48000
cache = {}
sfx_files_to_place = []

for t_sec, name, src_path, dur, peak in SFX_SPECS:
    if not os.path.exists(src_path):
        print(f"  [SKIP] Missing SFX source: {src_path}")
        continue
    if src_path not in cache:
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-i", src_path,
            "-vn", "-ar", str(sr), "-ac", "2", "-f", "f32le", "pipe:1"
        ])
        cache[src_path] = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    audio = cache[src_path]
    env = np.max(np.abs(audio), axis=1)
    hits = np.flatnonzero(env > max(env.max() * 0.14, 1e-4))
    start_idx = max(0, int(hits[0]) - 1200) if len(hits) else 0
    seg = audio[start_idx : start_idx + round(dur * sr)].copy()
    seg *= peak / max(float(np.max(np.abs(seg))), 1e-6)
    fade_out = min(3200, len(seg) // 4)
    if fade_out > 0:
        seg[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    fade_in = min(120, len(seg) // 4)
    if fade_in > 0:
        seg[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    out_wav = SFX_OUT / f"{name}.wav"
    wavfile.write(out_wav, sr, (np.clip(seg, -1.0, 1.0) * 32767).astype(np.int16))
    sfx_files_to_place.append((t_sec, name, str(out_wav), round(len(seg) / sr * fps)))

mp.ImportMedia([p for _, _, p, _ in sfx_files_to_place])
all_pool_after_sfx = find_all_pool_items(root_bin)
sfx_by_name = {it.GetClipProperty("File Name"): it for it in all_pool_after_sfx}

placed_sfx = 0
for t_sec, name, wav_path, dur_frames in sfx_files_to_place:
    fname = os.path.basename(wav_path)
    it = sfx_by_name.get(fname)
    if not it:
        continue
    res = mp.AppendToTimeline([{
        "mediaPoolItem": it,
        "startFrame": 0,
        "endFrame": max(1, dur_frames - 1),
        "mediaType": 2,
        "trackIndex": 4,
        "recordFrame": base + round(t_sec * fps),
    }])
    if res:
        placed_sfx += 1

print(f"[OK] Placed {placed_sfx}/{len(sfx_files_to_place)} gain-staged SFX cues on Audio Track 4")

# Set playhead to 01:00:08:20 (right where user took screenshot!) so they immediately see the fix
tl.SetCurrentTimecode("01:00:08:20")
r.OpenPage("edit")
pm.SaveProject()
print("[DONE] Saved project 'iris v2' with updated 'Timeline 1 - Graphics Draft'!")

