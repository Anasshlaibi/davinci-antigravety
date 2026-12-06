"""
apply_timeline4_spatial_to_resolve.py
=====================================
Applies the 19 Slower, Ultra-Smooth, Individually Movable Apple VisionOS Spatial Glass Clips
onto `Timeline 4` in DaVinci Resolve (`iris v2`):
  - Track V2: 4 Separate Dynamic Island Clips
  - Track V3: 6 Primary 3D Spatial Glass Card Clips (long 2.9s - 5.15s holds)
  - Track V4: 4 Companion 3D Spatial Glass Card Clips (overlapping smoothly like the UGREEN video)
  - Track V5: 5 Separate Clean 2-Line Impact Title Clips (long 1.85s - 3.75s holds)
Does NOT export any stills or video.
"""

import os
import sys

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

import DaVinciResolveScript as dvr_script

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\timeline4_spatial_smooth_clips"
TARGET_TIMELINE_NAME = "Timeline 4"

MODULAR_CLIPS = [
    # Track V2: 4 Separate Dynamic Island Clips
    ("Island_01_Wach_En_Stock.mov",    2.95, 0.10,  2, "Teal"),
    ("Island_02_Stock_99.mov",         7.05, 3.15,  2, "Teal"),
    ("Island_03_Controle_Qualite.mov", 8.60, 10.35, 2, "Teal"),
    ("Island_04_Commandez.mov",        3.95, 19.05, 2, "Teal"),

    # Track V3: 6 Primary 3D Spatial Glass Cards (Long, smooth 2.9s - 5.15s holds!)
    ("Card_01_Wach_En_Stock.mov",      2.90, 0.15,  3, "Apricot"),
    ("Card_03_Gauge_99_Stock.mov",     3.45, 3.20,  3, "Apricot"),
    ("Card_04_Kayn_Fl_Wa9i3.mov",      3.50, 6.70,  3, "Apricot"),
    ("Card_06_Dik_1_Pourcent.mov",     5.15, 10.40, 3, "Apricot"),
    ("Card_08_Carousel_Jdid_Nqa.mov",  3.25, 15.70, 3, "Apricot"),
    ("Card_09_Dowz_Commande.mov",      3.90, 19.10, 3, "Apricot"),

    # Track V4: 4 Companion 3D Spatial Glass Cards (Glide in smoothly alongside V3 like the UGREEN video!)
    ("Card_02_Hna_Moujouda.mov",       1.95, 1.10,  4, "Yellow"),
    ("Card_05_Maw9i3_Wa9i3.mov",       2.55, 7.65,  4, "Yellow"),
    ("Card_07_Emballage_Controle.mov", 3.00, 12.60, 4, "Yellow"),
    ("Card_10_Bento_Engagement.mov",   3.35, 19.65, 4, "Yellow"),

    # Track V5: 5 Separate Clean 2-Line Impact Title Clips
    ("Title_01_Wach_En_Stock.mov",     1.85, 1.15,  5, "Orange"),
    ("Title_02_99_En_Stock.mov",       3.15, 3.40,  5, "Orange"),
    ("Title_03_Fl_Wa9i3.mov",          3.15, 7.00,  5, "Orange"),
    ("Title_04_Ghir_Jdid.mov",         3.05, 15.85, 5, "Orange"),
    ("Title_05_Dowz_Commande.mov",     3.75, 19.20, 5, "Orange"),
]


def find_all_pool_items(folder, results=None):
    if results is None:
        results = []
    for item in (folder.GetClipList() or []):
        results.append(item)
    for sub in (folder.GetSubFolderList() or []):
        find_all_pool_items(sub, results)
    return results


def main():
    resolve = dvr_script.scriptapp("Resolve")
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve.")
        sys.exit(1)

    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    mp = proj.GetMediaPool()
    root_bin = mp.GetRootFolder()

    target_tl = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == TARGET_TIMELINE_NAME:
            target_tl = tl
            break

    if not target_tl:
        print(f"ERROR: Timeline '{TARGET_TIMELINE_NAME}' not found.")
        sys.exit(1)

    proj.SetCurrentTimeline(target_tl)
    resolve.OpenPage("edit")

    base = target_tl.GetStartFrame()
    fps_str = str(target_tl.GetSetting("timelineFrameRate") or "50")
    fps = float(fps_str)
    print(f"Active timeline: {target_tl.GetName()} | startFrame={base} | fps={fps}")

    while target_tl.GetTrackCount("video") < 5:
        target_tl.AddTrack("video")

    target_tl.SetTrackName("video", 2, "DYNAMIC ISLAND / Chapters")
    target_tl.SetTrackName("video", 3, "SPATIAL CARDS A / Primary")
    target_tl.SetTrackName("video", 4, "SPATIAL CARDS B / Companion")
    target_tl.SetTrackName("video", 5, "IMPACT TITLES / Separate Movable")

    for v_track in range(2, target_tl.GetTrackCount("video") + 1):
        existing = target_tl.GetItemListInTrack("video", v_track) or []
        if existing:
            print(f"Clearing {len(existing)} clips from V{v_track}...")
            target_tl.DeleteClips(existing, False)

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Timeline4-Smooth-Spatial":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Timeline4-Smooth-Spatial")

    all_pool_items = find_all_pool_items(root_bin)

    def get_or_import_clip(path):
        fname = os.path.basename(path).lower()
        norm_target = os.path.normcase(os.path.abspath(path))
        found = None
        for it in all_pool_items:
            try:
                p = it.GetClipProperty("File Path") or ""
                n = (it.GetName() or "").lower()
                if (p and os.path.normcase(os.path.abspath(p)) == norm_target) or n == fname:
                    it.ReplaceClip(path)
                    found = it
                    break
            except Exception:
                pass
        if not found:
            mp.SetCurrentFolder(gfx_bin)
            imp = mp.ImportMedia([path])
            if imp and len(imp) > 0:
                found = imp[0]
                all_pool_items.append(found)
        return found

    placed_gfx = 0
    for fname, dur_sec, st_sec, v_track, c_color in MODULAR_CLIPS:
        fpath = os.path.join(OUT_DIR, fname)
        pool_item = get_or_import_clip(fpath)
        if not pool_item:
            print(f"WARNING: Could not import {fname}")
            continue

        dur_frames = int(round(dur_sec * fps))
        rec_frame = base + int(round(st_sec * fps))

        append_info = {
            "mediaPoolItem": pool_item,
            "startFrame": 0,
            "endFrame": dur_frames - 1,
            "recordFrame": rec_frame,
            "mediaType": 1,
            "trackIndex": v_track,
        }
        res = mp.AppendToTimeline([append_info])
        if res and len(res) > 0 and res[0]:
            tl_item = res[0]
            try:
                tl_item.SetClipColor(c_color)
            except Exception:
                pass
            placed_gfx += 1
            print(f"Placed {fname} on V{v_track} @ {rec_frame} ({st_sec:.2f}s - {st_sec+dur_sec:.2f}s)")
        else:
            print(f"WARNING: Failed to append {fname} on V{v_track} @ {rec_frame}")

    pm.SaveProject()
    print(f"SUCCESS: Placed {placed_gfx} slow, smooth, separate clips on '{TARGET_TIMELINE_NAME}' (no export performed).")


if __name__ == "__main__":
    main()
