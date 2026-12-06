"""
apply_reel1_directly_to_timeline1.py
====================================
Places the entire edited `REEL 1 : L'Expert Son` directly onto `Timeline 1`
(which has `useCustomSettings = "0"`, inheriting Project Settings -> Color Management
`davinciYRGBColorManagedv2` / `SDR` automatically!).

Every 3D Spatial Glass Card (V3/V4), Dynamic Island (V2), Impact Title (V5), and
inline B-Roll cutaway (V1) is locked to the exact millisecond of the presenter's speech!
Does NOT export any video or stills.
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
SRC_FPS = 24000.0 / 1001.0  # 23.976 fps

# 8 Continuous A-Roll Cuts: (clip_name, start_sec_src, end_sec_src, zoom_scale, clip_color, broll_insert)
# broll_insert = None or (broll_clip_name, broll_src_start_s, broll_src_end_s, offset_into_aroll_s)
AROLL_CUTS = [
    ("PAT_6336.MOV",  2.95,  5.20, 0.57, "Blue",  None),                                   #  0.00s -  2.20s: "Nta podcasteur wla créateur de contenu ?"
    ("PAT_6336.MOV",  5.55,  8.38, 0.60, "Blue",  None),                                   #  2.20s -  4.98s: "Tqder tfilmi b 4K, walakin ila kan l'sot 3eyan..."
    ("PAT_6336.MOV",  8.92, 10.80, 0.57, "Blue",  None),                                   #  4.98s -  6.80s: "...l'public yqder yzappi en 2 secondes !"
    ("PAT_6339.MOV",  9.95, 15.20, 0.57, "Cyan",  None),                                   #  6.80s - 11.96s: "3nd Iris, ma kanbi3ouch lik ghir l'micro, kan9ado lik l'installation..."
    ("PAT_6343.MOV",  3.15, 10.30, 0.57, "Green", ("PAT_6348.MOV", 3.10, 6.30, 4.00)),     # 11.96s - 19.04s (B-roll @ 15.95s: "...zéro réglage, branchi w ghadi nsem3ouk mzyan !")
    ("PAT_6345.MOV",  9.55, 15.45, 0.57, "Green", ("PAT_6349.MOV", 1.50, 4.60, 2.96)),     # 19.04s - 24.86s (B-roll @ 22.00s: "Had l'micro ma kaycapti hta chi haja mn ghir sotek !")
    ("PAT_6346.MOV", 52.95, 58.90, 0.57, "Green", ("PAT_6350.MOV", 1.20, 4.50, 3.19)),     # 24.86s - 30.74s (B-roll @ 28.05s: "...l'investissement kaddiro ghir mera wehda w kaybqa m3ak dima !")
    ("PAT_6347.MOV", 23.60, 28.95, 0.57, "Blue",  None),                                   # 30.74s - 36.02s: "L'image zwina, w l'sot hta houwa mouhim. M3a ina setup ghadi tmchi ?"
]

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
    tl1.SetSetting("useCustomSettings", "0")

    # Clear existing clips on Timeline 1
    for vt in range(1, tl1.GetTrackCount("video") + 1):
        items = tl1.GetItemListInTrack("video", vt) or []
        if items:
            tl1.DeleteClips(items, False)
    for at in range(1, tl1.GetTrackCount("audio") + 1):
        items = tl1.GetItemListInTrack("audio", at) or []
        if items:
            tl1.DeleteClips(items, False)

    resolve.OpenPage("edit")

    base = tl1.GetStartFrame()
    fps = float(tl1.GetSetting("timelineFrameRate") or "50")
    print(f"Active timeline: {tl1.GetName()} | startFrame={base} | fps={fps}")

    while tl1.GetTrackCount("video") < 5:
        tl1.AddTrack("video")
    while tl1.GetTrackCount("audio") < 2:
        tl1.AddTrack("audio")

    tl1.SetTrackName("video", 1, "CAMERA / A-Roll + B-Roll")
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

    # 1. Place all camera video clips (A-Roll + B-Roll inline!) on Track V1 and continuous A-Roll voice on Track A1
    cur_rec_frame = base
    for cname, st_s, en_s, zm, col, broll_info in AROLL_CUTS:
        mpi = find_pool_clip_by_name(cname)
        if not mpi:
            print(f"ERROR: MediaPoolItem {cname} not found!")
            continue
        sf = int(round(st_s * SRC_FPS))
        ef = int(round(en_s * SRC_FPS)) - 1

        if broll_info is None:
            res = mp.AppendToTimeline([{
                "mediaPoolItem": mpi,
                "startFrame": sf,
                "endFrame": ef,
                "recordFrame": cur_rec_frame,
                "trackIndex": 1,
            }])
            if res and len(res) > 0 and res[0]:
                tl_it = res[0]
                try:
                    tl_it.SetClipColor(col)
                except Exception:
                    pass
                cur_rec_frame = tl_it.GetEnd()
        else:
            res_a = mp.AppendToTimeline([{
                "mediaPoolItem": mpi,
                "startFrame": sf,
                "endFrame": ef,
                "recordFrame": cur_rec_frame,
                "mediaType": 2,
                "trackIndex": 1,
            }])
            a_end_frame = res_a[0].GetEnd() if (res_a and res_a[0]) else (cur_rec_frame + int(round((en_s - st_s) * fps)))

            b_cname, b_st_s, b_en_s, offset_s = broll_info
            b_mpi = find_pool_clip_by_name(b_cname)
            part1_src_frames = int(round(offset_s * SRC_FPS))

            # Part 1 Video on V1 (Speaker introducing the level)
            res_v1 = mp.AppendToTimeline([{
                "mediaPoolItem": mpi,
                "startFrame": sf,
                "endFrame": sf + part1_src_frames - 1,
                "recordFrame": cur_rec_frame,
                "mediaType": 1,
                "trackIndex": 1,
            }])
            v1_mid_frame = res_v1[0].GetEnd() if (res_v1 and res_v1[0]) else (cur_rec_frame + int(round(offset_s * fps)))
            if res_v1 and res_v1[0]:
                try:
                    res_v1[0].SetClipColor(col)
                except Exception:
                    pass

            # Part 2 Video on V1 (B-Roll product cutaway directly inline on V1!)
            rem_tl_frames = a_end_frame - v1_mid_frame
            b_src_frames = max(1, int(round(rem_tl_frames * SRC_FPS / fps)) + 1)
            b_sf = int(round(b_st_s * SRC_FPS))
            b_ef = b_sf + b_src_frames - 1
            res_v2 = mp.AppendToTimeline([{
                "mediaPoolItem": b_mpi,
                "startFrame": b_sf,
                "endFrame": b_ef,
                "recordFrame": v1_mid_frame,
                "mediaType": 1,
                "trackIndex": 1,
            }])
            if res_v2 and res_v2[0]:
                try:
                    res_v2[0].SetClipColor("Violet")
                except Exception:
                    pass
            cur_rec_frame = a_end_frame

    # 2. Rotate and fit EVERY camera clip on V1 (both A-Roll and B-Roll!)
    v1_clips = tl1.GetItemListInTrack("video", 1) or []
    print(f"\nConfiguring RotationAngle=90.0 and Zoom=0.57 on all {len(v1_clips)} clips on V1:")
    for idx, c in enumerate(v1_clips):
        st_tl = (c.GetStart() - base) / fps
        en_tl = (c.GetEnd() - base) / fps
        target_zoom = 0.60 if (idx == 1) else 0.57
        c.SetProperty("RotationAngle", 90.0)
        c.SetProperty("ZoomGang", True)
        c.SetProperty("ZoomX", target_zoom)
        c.SetProperty("ZoomY", target_zoom)
        c.SetProperty("Pan", 0.0)
        c.SetProperty("Tilt", 0.0)
        print(
            f"  V1[{idx:02d}] {c.GetName()} ({st_tl:5.2f}s..{en_tl:5.2f}s) | "
            f"Rot={c.GetProperty('RotationAngle')} | ZoomX={c.GetProperty('ZoomX')} | ZoomY={c.GetProperty('ZoomY')}"
        )

    # 3. Place 31 Voice-Synced 3D Spatial Glass Clips on V2, V3, V4, V5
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

    # 4. Place 6 SFX Cues on A2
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
    print(
        f"\nSUCCESS: Built complete voice-synced edit directly on 'Timeline 1' "
        f"({len(v1_clips)} camera clips inline on V1, {placed_gfx} voice-synced 3D Spatial Glass clips on V2-V5, "
        f"useCustomSettings={tl1.GetSetting('useCustomSettings')}, "
        f"colorScienceMode={tl1.GetSetting('colorScienceMode')})."
    )


if __name__ == "__main__":
    main()
