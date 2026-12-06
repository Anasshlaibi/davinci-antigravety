"""
update_tl1_gfx_only.py
======================
Leaves Track V1 and Track A1 (the user's adjusted camera clips & audio) 100% untouched,
and updates Tracks V2, V3, V4, V5 (and A2) on `Timeline 1` with the 31 voice-synced
3D Spatial Glass animations.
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

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel1_spatial_clips"
SFX_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_sfx"

# 31 Voice-Synced 3D Spatial Glass Clips across V2, V3, V4, V5
SPATIAL_CLIPS = [
    # Track V2: 6 Separate Dynamic Island Chapter Clips
    ("Island_01_Qualite_Audio.mov",     6.80,  0.00, 2, "Teal"),
    ("Island_02_Setups_Iris.mov",       5.16,  6.80, 2, "Teal"),
    ("Island_03_Niveau1_Debutant.mov",  7.08, 11.96, 2, "Teal"),
    ("Island_04_Niveau2_Podcast.mov",   5.82, 19.04, 2, "Teal"),
    ("Island_05_Niveau3_StudioPro.mov", 5.88, 24.86, 2, "Teal"),
    ("Island_06_Votre_Setup.mov",       5.28, 30.74, 2, "Teal"),

    # Track V3: 7 Primary 3D Spatial Glass Cards (Synced to speech start of each section)
    ("Card_00_Podcasteur.mov",          2.20,  0.00, 3, "Apricot"),
    ("Card_01_Hook_4K_Audio.mov",       4.60,  2.20, 3, "Apricot"),
    ("Card_03_Iris_Installation.mov",   5.16,  6.80, 3, "Apricot"),
    ("Card_04_Niveau1_Micro.mov",       7.08, 11.96, 3, "Apricot"),
    ("Card_06_Niveau2_Podcast.mov",     5.82, 19.04, 3, "Apricot"),
    ("Card_08_Niveau3_StudioPro.mov",   5.88, 24.86, 3, "Apricot"),
    ("Card_10_Carousel_3_Setups.mov",   5.28, 30.74, 3, "Apricot"),

    # Track V4: 5 Companion 3D Spatial Glass Cards (Synced to second clause of each sentence)
    ("Card_02_Gauge_2_Secondes.mov",    1.82,  4.98, 4, "Yellow"),
    ("Card_03b_Sur_Mesure.mov",         2.86,  9.10, 4, "Yellow"),
    ("Card_05_Niveau1_PlugPlay.mov",    3.09, 15.95, 4, "Yellow"),
    ("Card_07_Niveau2_ZeroBruit.mov",   2.86, 22.00, 4, "Yellow"),
    ("Card_09_Niveau3_Durable.mov",     2.69, 28.05, 4, "Yellow"),

    # Track V5: 13 Separate 2-Line Impact Title Clips (Synced 1-to-1 with every spoken phrase!)
    ("Title_00_Podcasteur.mov",         2.20,  0.00, 5, "Orange"),
    ("Title_01_Sot_3eyan.mov",          2.78,  2.20, 5, "Orange"),
    ("Title_01b_Zappi_2Sec.mov",        1.82,  4.98, 5, "Orange"),
    ("Title_02_Machi_Ghir_Micro.mov",   2.30,  6.80, 5, "Orange"),
    ("Title_02b_Installation.mov",      2.86,  9.10, 5, "Orange"),
    ("Title_03_Niveau1.mov",            3.99, 11.96, 5, "Orange"),
    ("Title_03b_Zero_Reglage.mov",      3.09, 15.95, 5, "Orange"),
    ("Title_04_Niveau2.mov",            2.96, 19.04, 5, "Orange"),
    ("Title_04b_Ghir_Sotek.mov",        2.86, 22.00, 5, "Orange"),
    ("Title_05_Niveau3.mov",            3.19, 24.86, 5, "Orange"),
    ("Title_05b_Kaybqa_Dima.mov",       2.69, 28.05, 5, "Orange"),
    ("Title_06_Image_W_Sot.mov",        3.71, 30.74, 5, "Orange"),
    ("Title_06b_Ina_Setup.mov",         1.57, 34.45, 5, "Orange"),
]

SFX_CUES = [
    ("02_whoosh_cut1.wav",        0.05),
    ("03_counter_click_ding.wav", 4.98),
    ("04_whoosh_cut2.wav",        6.80),
    ("06_whoosh_cut3.wav",       11.96),
    ("08_price_confirm.wav",     19.04),
    ("13_exit_whoosh_hit.wav",   24.86),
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

    tl1 = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == "Timeline 1":
            tl1 = tl
            break

    if not tl1:
        print("ERROR: Timeline 1 not found!")
        sys.exit(1)

    proj.SetCurrentTimeline(tl1)
    base = tl1.GetStartFrame()
    fps = float(tl1.GetSetting("timelineFrameRate") or "50")

    print(f"Inspecting V1 clips on {tl1.GetName()} (leaving V1 & A1 untouched!):")
    for idx, c in enumerate(tl1.GetItemListInTrack("video", 1) or []):
        st_tl = (c.GetStart() - base) / fps
        en_tl = (c.GetEnd() - base) / fps
        print(
            f"  V1[{idx:02d}] {c.GetName()} ({st_tl:5.2f}s..{en_tl:5.2f}s) | "
            f"Rot={c.GetProperty('RotationAngle')} | ZoomX={c.GetProperty('ZoomX')}"
        )

    # Clear ONLY tracks V2..V5 and A2 (leaving V1 and A1 untouched!)
    for vt in range(2, tl1.GetTrackCount("video") + 1):
        items = tl1.GetItemListInTrack("video", vt) or []
        if items:
            tl1.DeleteClips(items, False)
    for at in range(2, tl1.GetTrackCount("audio") + 1):
        items = tl1.GetItemListInTrack("audio", at) or []
        if items:
            tl1.DeleteClips(items, False)

    while tl1.GetTrackCount("video") < 5:
        tl1.AddTrack("video")
    while tl1.GetTrackCount("audio") < 2:
        tl1.AddTrack("audio")

    tl1.SetTrackName("video", 2, "DYNAMIC ISLAND / Chapters")
    tl1.SetTrackName("video", 3, "SPATIAL CARDS A / Primary")
    tl1.SetTrackName("video", 4, "SPATIAL CARDS B / Companion")
    tl1.SetTrackName("video", 5, "IMPACT TITLES / Voice-Synced")
    tl1.SetTrackName("audio", 2, "SFX / VisionOS Cues")

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Reel1-Spatial-Glass":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Reel1-Spatial-Glass")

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
            "trackIndex": 2,
        }])

    pm.SaveProject()
    print(f"\nSUCCESS: Placed {placed_gfx} voice-synced 3D Spatial Glass clips on V2-V5 (V1 & A1 untouched).")


if __name__ == "__main__":
    main()

