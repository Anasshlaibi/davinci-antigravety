"""
apply_reel1_to_resolve.py
=========================
Builds the complete edit for `REEL 1 : L'Expert Son` in DaVinci Resolve (`iris v2`):
  - Track V1 + A1: 8 frame-accurate A-roll cuts from best takes (`PAT_6336`, `PAT_6339`, `PAT_6343`, `PAT_6345`, `PAT_6346`, `PAT_6347`)
  - Track V2: 3 B-roll product close-up cutaways (`PAT_6348` Lavalier, `PAT_6349` Podcast Mic, `PAT_6350` Studio Pro Stack)
  - Track V3: 6 Separate Dynamic Island Chapter Clips
  - Track V4: 6 Primary 3D Spatial Glass Cards / 3D Carousel
  - Track V5: 4 Companion 3D Spatial Glass Cards / Circular Gauge
  - Track V6: 6 Separate Clean 2-Line Impact Title Clips
  - Track A2: 6 VisionOS SFX Cues
  - Copies the warm Iris Color Grade onto all V1 & V2 camera clips.
  - Does NOT export any video or stills.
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
TARGET_TIMELINE_NAME = "Reel 1 - L'Expert Son"
SRC_FPS = 24000.0 / 1001.0  # 23.976 fps

# 8 A-Roll Cuts: (clip_name, start_sec_src, end_sec_src, zoom, clip_color)
AROLL_CUTS = [
    ("PAT_6336.MOV",  2.95,  5.20, 1.00, "Blue"),   # 0.00s - 2.25s: "Nta podcasteur wla créateur de contenu ?"
    ("PAT_6336.MOV",  5.55,  8.38, 1.06, "Blue"),   # 2.25s - 5.08s: "Tqder tfilmi b 4K, walakin ila kan sot 3eyan..."
    ("PAT_6336.MOV",  8.92, 10.80, 1.00, "Blue"),   # 5.08s - 6.96s: "...l'public yqder yzappi en 2 secondes !"
    ("PAT_6339.MOV",  9.95, 15.20, 1.00, "Cyan"),   # 6.96s - 12.21s: "3nd Iris ma kanbi3ouch lik ghir l'micro..."
    ("PAT_6343.MOV",  3.15, 10.30, 1.00, "Green"),  # 12.21s - 19.36s: "Yallah ghadi tbda : micro USB wla micro-cravate..."
    ("PAT_6345.MOV",  9.55, 15.45, 1.00, "Green"),  # 19.36s - 25.26s: "Bghiti tle3 l'level : le vrai son du podcast..."
    ("PAT_6346.MOV", 52.95, 58.90, 1.00, "Green"),  # 25.26s - 31.21s: "Ama pour les pros : l'boîtier, l'casque w l'enceinte..."
    ("PAT_6347.MOV", 23.60, 28.95, 1.00, "Blue"),   # 31.21s - 36.56s: "L'image zwina, w sot hta houwa mouhim..."
]

# 3 B-Roll Product Cutaways on Track V2 (Video only): (clip_name, start_sec_src, end_sec_src, timeline_start_sec)
BROLL_CUTS = [
    ("PAT_6348.MOV", 3.10, 6.30, 15.80),  # Lavalier mic box close-up during Niveau 1
    ("PAT_6349.MOV", 1.50, 4.60, 21.90),  # Audio-Technica AT2040USB podcast mic close-up during Niveau 2
    ("PAT_6350.MOV", 1.20, 4.50, 27.60),  # Universal Audio Volt + Studio Monitor + Condenser Mic stack during Niveau 3
]

# 22 Slow, Smooth 3D Spatial Glass Clips across V3, V4, V5, V6
SPATIAL_CLIPS = [
    # Track V3: 6 Separate Dynamic Island Chapter Clips
    ("Island_01_Qualite_Audio.mov",     6.70,  0.15, 3, "Teal"),
    ("Island_02_Setups_Iris.mov",       5.05,  7.05, 3, "Teal"),
    ("Island_03_Niveau1_Debutant.mov",  6.95, 12.30, 3, "Teal"),
    ("Island_04_Niveau2_Podcast.mov",   5.70, 19.45, 3, "Teal"),
    ("Island_05_Niveau3_StudioPro.mov", 5.75, 25.35, 3, "Teal"),
    ("Island_06_Votre_Setup.mov",       5.15, 31.30, 3, "Teal"),

    # Track V4: 6 Primary 3D Spatial Glass Cards
    ("Card_01_Hook_4K_Audio.mov",       6.60,  0.20, 4, "Apricot"),
    ("Card_03_Iris_Installation.mov",   5.05,  7.05, 4, "Apricot"),
    ("Card_04_Niveau1_Micro.mov",       6.90, 12.30, 4, "Apricot"),
    ("Card_06_Niveau2_Podcast.mov",     5.70, 19.45, 4, "Apricot"),
    ("Card_08_Niveau3_StudioPro.mov",   5.75, 25.35, 4, "Apricot"),
    ("Card_10_Carousel_3_Setups.mov",   5.15, 31.30, 4, "Apricot"),

    # Track V5: 4 Companion 3D Spatial Glass Cards
    ("Card_02_Gauge_2_Secondes.mov",    4.40,  2.40, 5, "Yellow"),
    ("Card_05_Niveau1_PlugPlay.mov",    5.00, 14.20, 5, "Yellow"),
    ("Card_07_Niveau2_ZeroBruit.mov",   4.05, 21.10, 5, "Yellow"),
    ("Card_09_Niveau3_Durable.mov",     4.10, 27.00, 5, "Yellow"),

    # Track V6: 6 Separate Clean 2-Line Impact Title Clips
    ("Title_01_Sot_3eyan.mov",          4.40,  2.35, 6, "Orange"),
    ("Title_02_Installation.mov",       4.75,  7.25, 6, "Orange"),
    ("Title_03_Niveau1.mov",            6.60, 12.50, 6, "Orange"),
    ("Title_04_Niveau2.mov",            5.45, 19.60, 6, "Orange"),
    ("Title_05_Niveau3.mov",            5.50, 25.50, 6, "Orange"),
    ("Title_06_Ina_Setup.mov",          4.90, 31.45, 6, "Orange"),
]

SFX_CUES = [
    ("02_whoosh_cut1.wav",        0.25),
    ("03_counter_click_ding.wav", 2.40),
    ("04_whoosh_cut2.wav",        7.05),
    ("06_whoosh_cut3.wav",       12.30),
    ("08_price_confirm.wav",     19.45),
    ("13_exit_whoosh_hit.wav",   25.35),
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

    # Find graded reference clip from Timeline 1 - Spatial Glass Style
    graded_ref = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == "Timeline 1 - Spatial Glass Style":
            v1_ref = [c for c in (tl.GetItemListInTrack("video", 1) or []) if c.GetMediaPoolItem() is not None]
            if v1_ref:
                graded_ref = v1_ref[0]
            break

    # Find or create target timeline "Reel 1 - L'Expert Son"
    target_tl = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == TARGET_TIMELINE_NAME:
            target_tl = tl
            break

    if target_tl:
        proj.SetCurrentTimeline(target_tl)
        for vt in range(1, target_tl.GetTrackCount("video") + 1):
            items = target_tl.GetItemListInTrack("video", vt) or []
            if items:
                target_tl.DeleteClips(items, False)
        for at in range(1, target_tl.GetTrackCount("audio") + 1):
            items = target_tl.GetItemListInTrack("audio", at) or []
            if items:
                target_tl.DeleteClips(items, False)
    else:
        mp.SetCurrentFolder(root_bin)
        target_tl = mp.CreateEmptyTimeline(TARGET_TIMELINE_NAME)
        proj.SetCurrentTimeline(target_tl)
        target_tl.SetSetting("useCustomSettings", "1")
        target_tl.SetSetting("timelineResolutionWidth", "1080")
        target_tl.SetSetting("timelineResolutionHeight", "1920")
        target_tl.SetSetting("timelineFrameRate", "50")

    resolve.OpenPage("edit")

    base = target_tl.GetStartFrame()
    fps = float(target_tl.GetSetting("timelineFrameRate") or "50")
    print(f"Active timeline: {target_tl.GetName()} | startFrame={base} | fps={fps}")

    while target_tl.GetTrackCount("video") < 6:
        target_tl.AddTrack("video")
    while target_tl.GetTrackCount("audio") < 2:
        target_tl.AddTrack("audio")

    target_tl.SetTrackName("video", 1, "A-ROLL / L'Expert Son")
    target_tl.SetTrackName("video", 2, "B-ROLL / Plans de Coupe")
    target_tl.SetTrackName("video", 3, "DYNAMIC ISLAND / Chapters")
    target_tl.SetTrackName("video", 4, "SPATIAL CARDS A / Primary")
    target_tl.SetTrackName("video", 5, "SPATIAL CARDS B / Companion")
    target_tl.SetTrackName("video", 6, "IMPACT TITLES / Separate Movable")
    target_tl.SetTrackName("audio", 2, "SFX / VisionOS Cues")

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Reel1-Spatial-Glass":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Reel1-Spatial-Glass")

    all_pool_items = find_all_pool_items(root_bin)

    def find_pool_clip_by_name(name):
        nl = name.lower()
        for it in all_pool_items:
            if (it.GetName() or "").lower() == nl:
                return it
        return None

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

    # 1. Append 8 A-Roll Cuts sequentially on V1 + A1
    aroll_tl_items = []
    for cname, st_s, en_s, zm, col in AROLL_CUTS:
        mpi = find_pool_clip_by_name(cname)
        if not mpi:
            print(f"ERROR: MediaPoolItem {cname} not found!")
            continue
        sf = int(round(st_s * SRC_FPS))
        ef = int(round(en_s * SRC_FPS)) - 1
        res = mp.AppendToTimeline([{
            "mediaPoolItem": mpi,
            "startFrame": sf,
            "endFrame": ef,
        }])
        if res and len(res) > 0 and res[0]:
            tl_it = res[0]
            if zm != 1.0:
                tl_it.SetProperty("ZoomX", zm)
                tl_it.SetProperty("ZoomY", zm)
            try:
                tl_it.SetClipColor(col)
            except Exception:
                pass
            aroll_tl_items.append(tl_it)
            st_tl = (tl_it.GetStart() - base) / fps
            dur_tl = tl_it.GetDuration() / fps
            print(f"  [V1+A1] Appended {cname} ({st_s:.2f}s..{en_s:.2f}s) -> {st_tl:.2f}s..{st_tl+dur_tl:.2f}s (zoom={zm})")

    # 2. Place 3 B-Roll Product Cutaways on V2 (Video only)
    broll_tl_items = []
    for cname, st_s, en_s, tl_sec in BROLL_CUTS:
        mpi = find_pool_clip_by_name(cname)
        if not mpi:
            continue
        sf = int(round(st_s * SRC_FPS))
        ef = int(round(en_s * SRC_FPS)) - 1
        rec_f = base + int(round(tl_sec * fps))
        res = mp.AppendToTimeline([{
            "mediaPoolItem": mpi,
            "startFrame": sf,
            "endFrame": ef,
            "recordFrame": rec_f,
            "mediaType": 1,
            "trackIndex": 2,
        }])
        if res and len(res) > 0 and res[0]:
            tl_it = res[0]
            try:
                tl_it.SetClipColor("Violet")
            except Exception:
                pass
            broll_tl_items.append(tl_it)
            print(f"  [V2 B-Roll] Placed {cname} @ {tl_sec:.2f}s")

    # 3. Copy Color Grade onto all A-Roll & B-Roll clips
    if graded_ref:
        targets = aroll_tl_items + broll_tl_items
        if targets:
            ok_g = graded_ref.CopyGrades(targets)
            print(f"  Copied warm Iris color grade to {len(targets)} camera clips: ok={ok_g}")

    # 4. Place 22 Slow, Smooth 3D Spatial Glass Clips on V3, V4, V5, V6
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
            print(f"  [V{v_track}] Placed {fname} @ {st_sec:.2f}s - {st_sec+dur_sec:.2f}s")

    # 5. Place 6 SFX Cues on A2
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
    print(f"SUCCESS: Assembled '{TARGET_TIMELINE_NAME}' with {len(aroll_tl_items)} A-roll cuts, {len(broll_tl_items)} B-roll cutaways, and {placed_gfx} 3D Spatial Glass clips (no export performed).")


if __name__ == "__main__":
    main()

