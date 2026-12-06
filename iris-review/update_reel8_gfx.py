"""
update_reel8_gfx.py
===================
Leaves Tracks V1, V2, A1, A2, A3 (the user's camera clips, B-roll, & voice) 100% untouched,
and places the 34 voice-synced 3D Spatial Glass animations onto Tracks V3..V6 (and SFX on A4)
on `Timeline 1` of `Untitled Project 159` (23.976fps).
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

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel8_spatial_clips"
SFX_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\sfx"

SPATIAL_CLIPS = [
    # V3: Dynamic Islands (synced to V1 Whip @ 4.59s & Smooth Cut @ 24.44s)
    ("Island_01_Nouveau_PC.mov",     4.45,  0.00, 3, "Blue"),
    ("Island_02_Cartable.mov",       7.91,  4.59, 3, "Blue"),
    ("Island_03_Hub_USB.mov",        6.28, 12.60, 3, "Blue"),
    ("Island_04_Support_PC.mov",     5.32, 18.98, 3, "Blue"),
    ("Island_05_Souris_Pro.mov",     4.53, 24.44, 3, "Blue"),
    ("Island_06_Casque_Audio.mov",   6.12, 29.07, 3, "Blue"),
    ("Island_07_Setup_Complet.mov",  7.38, 35.29, 3, "Blue"),
    # V4: Primary Left 3D Spatial Glass Cards (Face-Safe y=165)
    ("Card_00_Hook_PC.mov",               4.45,  0.00, 4, "Teal"),
    ("Card_01_Pochette_Risque.mov",       7.91,  4.59, 4, "Teal"),
    ("Card_02_Hub_Branchements.mov",      6.28, 12.60, 4, "Teal"),
    ("Card_03_Support_Ergonomie.mov",     5.32, 18.98, 4, "Teal"),
    ("Card_04_Souris_Indispensable.mov",  4.53, 24.44, 4, "Teal"),
    ("Card_05_Casque_Visio.mov",          6.12, 29.07, 4, "Teal"),
    ("Card_06_Checklist_5_Items.mov",     4.51, 35.29, 4, "Teal"),
    # V5: Companion Right Cards (Face-Safe y=165) + Iris.ma Brand Outro
    ("Card_01b_Cartable_Securite.mov",    4.00,  8.50, 5, "Apricot"),
    ("Card_02b_Hub_5_Appareils.mov",      2.95, 15.93, 5, "Apricot"),
    ("Card_03b_Support_Valeur.mov",       2.50, 21.80, 5, "Apricot"),
    ("Card_04b_Trackpad_Limite.mov",      2.27, 26.70, 5, "Apricot"),
    ("Card_05b_Last_Minute.mov",          3.89, 31.30, 5, "Apricot"),
    ("Card_06b_Conseil_Ami.mov",          2.20, 37.60, 5, "Apricot"),
    ("Card_07_Outro_Iris.mov",            2.87, 39.80, 5, "Apricot"),
    # V6: 2-Line Impact Titles (Lower Safe Zone y=1560)
    ("Title_00_Hook_A.mov",         2.20,  0.00, 6, "Orange"),
    ("Title_00_Hook_B.mov",         2.25,  2.20, 6, "Orange"),
    ("Title_01_A_Pochette.mov",     3.91,  4.59, 6, "Orange"),
    ("Title_01_B_Cartable.mov",     4.00,  8.50, 6, "Orange"),
    ("Title_02_A_Branchements.mov", 3.33, 12.60, 6, "Orange"),
    ("Title_02_B_Hub5.mov",         2.95, 15.93, 6, "Orange"),
    ("Title_03_A_Support.mov",      2.82, 18.98, 6, "Orange"),
    ("Title_03_B_Qimto.mov",        2.50, 21.80, 6, "Orange"),
    ("Title_04_A_Souris.mov",       2.26, 24.44, 6, "Orange"),
    ("Title_04_B_Trackpad.mov",     2.27, 26.70, 6, "Orange"),
    ("Title_05_A_Casque.mov",       2.23, 29.07, 6, "Orange"),
    ("Title_05_B_Reunions.mov",     3.89, 31.30, 6, "Orange"),
    ("Title_06_A_KounDki.mov",      2.31, 35.29, 6, "Orange"),
    ("Title_06_B_Nasi7a.mov",       2.20, 37.60, 6, "Orange"),
]

SFX_CUES = [
    ("02_whoosh_cut1.wav",         0.05),
    ("03_counter_click_ding.wav",  4.59),
    ("04_whoosh_cut2.wav",        12.60),
    ("06_whoosh_cut3.wav",        18.98),
    ("08_price_confirm.wav",      24.44),
    ("09_whoosh_cut4.wav",        29.07),
    ("13_exit_whoosh_hit.wav",    35.29),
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

    tl1 = proj.GetCurrentTimeline()
    if not tl1:
        print("ERROR: No active timeline!")
        sys.exit(1)

    base = tl1.GetStartFrame()
    fps = 24000.0 / 1001.0

    # Clear ONLY tracks V3..V6+ and A4+ (leaving V1, V2, A1, A2, A3 untouched!)
    for vt in range(3, tl1.GetTrackCount("video") + 1):
        items = tl1.GetItemListInTrack("video", vt) or []
        if items:
            tl1.DeleteClips(items, False)
    for at in range(4, tl1.GetTrackCount("audio") + 1):
        items = tl1.GetItemListInTrack("audio", at) or []
        if items:
            tl1.DeleteClips(items, False)

    while tl1.GetTrackCount("video") < 6:
        tl1.AddTrack("video")
    while tl1.GetTrackCount("audio") < 4:
        tl1.AddTrack("audio")

    tl1.SetTrackName("video", 3, "DYNAMIC ISLAND / Chapters")
    tl1.SetTrackName("video", 4, "SPATIAL CARDS A / Primary")
    tl1.SetTrackName("video", 5, "SPATIAL CARDS B / Companion")
    tl1.SetTrackName("video", 6, "IMPACT TITLES / Voice-Synced")
    tl1.SetTrackName("audio", 4, "SFX / VisionOS Cues")

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Reel8-Spatial-Glass":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Reel8-Spatial-Glass")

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
    for fname, dur_sec, st_sec, v_track, c_color in SPATIAL_CLIPS:
        fpath = os.path.join(OUT_DIR, fname)
        pool_item = get_or_import_clip(fpath)
        if not pool_item:
            print(f"WARNING: Could not import {fname}")
            continue
        dur_frames = int(round(dur_sec * fps))
        rec_frame = base + int(round(st_sec * fps))
        res = mp.AppendToTimeline([{
            "mediaPoolItem": pool_item,
            "startFrame": 0,
            "endFrame": dur_frames - 1,
            "recordFrame": rec_frame,
            "mediaType": 1,
            "trackIndex": v_track,
        }])
        if res and len(res) > 0 and res[0]:
            try:
                res[0].SetClipColor(c_color)
            except Exception:
                pass
            placed_gfx += 1
            print(f"  [V{v_track}] Placed {fname} @ {st_sec:5.2f}s .. {st_sec+dur_sec:5.2f}s")

    for sfx_name, st_sec in SFX_CUES:
        sfx_path = os.path.join(SFX_DIR, sfx_name)
        if not os.path.exists(sfx_path):
            continue
        sfx_item = get_or_import_clip(sfx_path)
        if not sfx_item:
            continue
        dur_f = int(round(float(sfx_item.GetClipProperty("Frames") or (1.48 * fps))))
        rec_f = base + int(round(st_sec * fps))
        mp.AppendToTimeline([{
            "mediaPoolItem": sfx_item,
            "startFrame": 0,
            "endFrame": dur_f - 1,
            "recordFrame": rec_f,
            "mediaType": 2,
            "trackIndex": 4,
        }])

    pm.SaveProject()
    print(f"\nSUCCESS: Placed {placed_gfx} voice-synced 3D Spatial Glass clips on V3-V6 (V1, V2, A1-A3 untouched).")


if __name__ == "__main__":
    main()

