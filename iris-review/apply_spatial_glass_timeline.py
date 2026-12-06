"""
apply_spatial_glass_timeline.py
===============================
Creates a new timeline 'Timeline 1 - Spatial Glass Style' (leaving 'Timeline 1 - Graphics Draft'
untouched), places the 6 VisionOS / UGREEN-style Spatial Glass animations on Video Track 3,
and exports color-graded upright still frames directly from Resolve for visual verification.
"""

import os
import sys
import time
from pathlib import Path
from PIL import Image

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

NEW_TL_NAME = "Timeline 1 - Spatial Glass Style"
SRC_TL_NAME = "Timeline 1 - Graphics Draft"

# Check if 'Timeline 1 - Spatial Glass Style' already exists; otherwise duplicate from 'Timeline 1 - Graphics Draft'
target_tl = None
src_tl = None
for idx in range(1, proj.GetTimelineCount() + 1):
    t = proj.GetTimelineByIndex(idx)
    if t.GetName() == NEW_TL_NAME:
        target_tl = t
    elif t.GetName() == SRC_TL_NAME:
        src_tl = t

if target_tl is None:
    assert src_tl is not None, f"Could not find '{SRC_TL_NAME}' to duplicate!"
    proj.SetCurrentTimeline(src_tl)
    target_tl = src_tl.DuplicateTimeline(NEW_TL_NAME)
    assert target_tl, f"Failed to duplicate '{SRC_TL_NAME}' as '{NEW_TL_NAME}'"
    print(f"[OK] Created new timeline: '{NEW_TL_NAME}'")
else:
    print(f"[OK] Found existing timeline: '{NEW_TL_NAME}'")

proj.SetCurrentTimeline(target_tl)
tl = proj.GetCurrentTimeline()
assert tl.GetName() == NEW_TL_NAME

fps = float(tl.GetSetting("timelineFrameRate"))
base = int(tl.GetStartFrame())
mp = proj.GetMediaPool()

# Clear Video Track 3 on the new timeline only
while tl.GetTrackCount("video") < 3:
    tl.AddTrack("video")
tl.SetTrackName("video", 3, "GRAPHICS / Spatial Glass UI")

old_v3 = tl.GetItemListInTrack("video", 3) or []
if old_v3:
    tl.DeleteClips(old_v3, False)
    print(f"[OK] Cleared {len(old_v3)} previous clips from Video Track 3 on '{NEW_TL_NAME}'")

SPATIAL_DIR = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\spatial_v1")
SCENES = [
    ("spatial_01_hook.mov",     4.45, 0.15),
    ("spatial_02_palier1.mov",  6.10, 4.75),
    ("spatial_03_palier2.mov",  4.55, 11.00),
    ("spatial_04_palier3.mov",  3.30, 15.75),
    ("spatial_05_carousel.mov", 4.50, 19.20),
    ("spatial_06_close.mov",    3.90, 23.95),
]

root_bin = mp.GetRootFolder()
sp_bin = None
for sub in root_bin.GetSubFolderList() or []:
    if sub.GetName() == "Spatial-Glass-Graphics":
        sp_bin = sub
        break
if sp_bin is None:
    sp_bin = mp.AddSubFolder(root_bin, "Spatial-Glass-Graphics")
mp.SetCurrentFolder(sp_bin)

def find_all_pool_items(folder):
    res = list(folder.GetClipList() or [])
    for sub in folder.GetSubFolderList() or []:
        res.extend(find_all_pool_items(sub))
    return res

mov_paths = [str(SPATIAL_DIR / n) for n, _, _ in SCENES]
for p in mov_paths:
    assert os.path.exists(p), f"Missing: {p}"

mp.ImportMedia(mov_paths)
all_items = find_all_pool_items(root_bin)
by_name = {}
for it in all_items:
    fn = it.GetClipProperty("File Name")
    if fn in [n for n, _, _ in SCENES]:
        it.ReplaceClip(str(SPATIAL_DIR / fn))
        by_name[fn] = it

placed = 0
for fname, dur, st_sec in SCENES:
    it = by_name.get(fname)
    assert it, f"Missing {fname} in Media Pool"
    n_frames = round(dur * fps)
    rec_frame = base + round(st_sec * fps)
    res = mp.AppendToTimeline([{
        "mediaPoolItem": it,
        "startFrame": 0,
        "endFrame": n_frames - 1,
        "mediaType": 1,
        "trackIndex": 3,
        "recordFrame": rec_frame,
    }])
    if res:
        res[0].SetClipColor("Apricot")
        placed += 1
        print(f"  [OK] Placed {fname} at {st_sec:.2f}s–{st_sec+dur:.2f}s")

assert placed == len(SCENES), f"Placed {placed}/{len(SCENES)}"

# Export 6 color-graded upright still frames directly from Resolve's timeline viewer!
def sec_to_tc(sec):
    f = base + round(sec * fps)
    hh = f // (3600 * int(fps)); f %= (3600 * int(fps))
    mm = f // (60 * int(fps));   f %= (60 * int(fps))
    ss = f // int(fps);          fr = f % int(fps)
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{fr:02d}"

sample_secs = [2.8, 8.2, 13.2, 17.5, 21.3, 25.8]
thumbs = []
r.OpenPage("edit")
for idx, s in enumerate(sample_secs):
    tc = sec_to_tc(s)
    tl.SetCurrentTimecode(tc)
    time.sleep(0.15)
    still_path = str(SPATIAL_DIR / f"graded_scene_{idx+1:02d}.jpg")
    ok = proj.ExportCurrentFrameAsStill(still_path)
    print(f"  [{'OK' if ok else 'WARN'}] Exported graded still at {s:.1f}s ({tc}) -> {os.path.basename(still_path)}")
    if ok and os.path.exists(still_path):
        im = Image.open(still_path).convert("RGB")
        thumbs.append(im.resize((420, 746), Image.Resampling.LANCZOS))

if thumbs:
    sheet = Image.new("RGB", (420 * 3, 746 * 2), (245, 240, 232))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % 3) * 420, (i // 3) * 746))
    contact_path = SPATIAL_DIR / "spatial-glass-graded-contact.jpg"
    sheet.save(contact_path, quality=92)
    print(f"[OK] Saved color-graded QC contact sheet -> {contact_path}")

tl.SetCurrentTimecode("01:00:08:10")
pm.SaveProject()
print(f"[DONE] Saved project 'iris v2' with active timeline '{NEW_TL_NAME}'!")

