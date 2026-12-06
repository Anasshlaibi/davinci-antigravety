"""
update_reel4_tl5_gfx.py
=======================
Leaves Tracks V1, V2, A1, A2 (the user's color-graded video, B-roll, & voice) 100% untouched,
and places the 29 dynamic individual VisionOS clips onto V3..V6 + 19 tactile SFX cues onto A3..A4
on `Timeline 5` of `iris v2` (50.0fps).
"""

import os
import sys
import wave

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

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel4_tl5_clips"
SFX_DIR = os.path.join(OUT_DIR, "sfx")

SPATIAL_CLIPS = [
    # V3: Dynamic Islands (Island_04 on V5 during Invoice Hero so it shines bright above spotlight!)
    ("Island_01_Originalite.mov",  8.32,  0.00, 3, "Blue"),
    ("Island_02_Preuve1.mov",      6.84,  8.50, 3, "Blue"),
    ("Island_03_Preuve2.mov",      5.16, 15.44, 3, "Blue"),
    ("Island_04_Preuve3.mov",      5.16, 20.70, 5, "Blue"),
    ("Island_05_Preuve4.mov",      9.86, 25.86, 3, "Blue"),
    # V4: Primary Left Dynamic Cards & Ring Gauge + Hero 3D Invoice on V4
    ("Card_00_Hook_Checklist.mov", 8.32,  0.00, 4, "Teal"),
    ("Card_01_Carton_Scelle.mov",  6.84,  8.50, 4, "Teal"),
    ("Card_02_Ring_Gauge_100.mov", 5.16, 15.44, 4, "Teal"),
    ("Card_03_Invoice_3D.mov",     5.16, 20.70, 4, "Apricot"),
    ("Card_04_Garantie.mov",       6.94, 25.86, 4, "Teal"),
    # V5: Companion Right Cards + 4-Tile Bento Dashboard (ends cleanly @ 35.72s!)
    ("Card_00b_Zero_Blabla.mov",      4.77,  3.55, 5, "Apricot"),
    ("Card_01b_Serial_Scan.mov",      3.24, 12.10, 5, "Apricot"),
    ("Card_02b_Usine_Origin.mov",     2.15, 18.45, 5, "Apricot"),
    ("Card_04_Bento_4_Preuves.mov",   9.86, 25.86, 5, "Apricot"),
    # V6: Dynamic Word-Reveal Impact Titles (synced to 35.72s cut!)
    ("Title_00_Hook_A.mov",        3.55,  0.00, 6, "Orange"),
    ("Title_00_Hook_B.mov",        4.77,  3.55, 6, "Orange"),
    ("Title_01_A_Scelle.mov",      3.60,  8.50, 6, "Orange"),
    ("Title_01_B_Serie.mov",       3.24, 12.10, 6, "Orange"),
    ("Title_02_A_Etiquette.mov",   3.01, 15.44, 6, "Orange"),
    ("Title_02_B_Usine.mov",       2.15, 18.45, 6, "Orange"),
    ("Title_03_A_Facture.mov",     2.20, 20.70, 6, "Orange"),
    ("Title_03_B_Colis.mov",       2.96, 22.90, 6, "Orange"),
    ("Title_04_A_Garantie.mov",    2.44, 25.86, 6, "Orange"),
    ("Title_04_B_Iris.mov",        2.76, 28.30, 6, "Orange"),
    ("Title_04_C_Wadhin.mov",      2.44, 31.06, 6, "Orange"),
]

# (filename, start_sec, audio_track_index) — User's Premium SFX + Tactile Accents
SFX_CUES = [
    # Track A3: Cinematic Transition Whooshes & Hits
    ("sfx_u10_whoosh_smooth.wav",  8.30, 3),
    ("sfx_u06_zip.wav",           15.32, 3),
    ("sfx_u04_whoosh_hit.wav",    20.58, 3),
    ("sfx_u10_whoosh_smooth.wav", 25.76, 3),
    # Track A4: Tactile UI Pops, Ticks, Typing, Double-Pop & Confirms
    ("sfx_u02_pop.wav",            0.02, 4),
    ("sfx_u05_typing.wav",         0.55, 4),
    ("sfx_u08_double_pop.wav",     3.55, 4),
    ("sfx_u02_pop.wav",            8.55, 4),
    ("sfx_u01_ticks.wav",         12.10, 4),
    ("sfx_u03_pop2.wav",          15.48, 4),
    ("confirm_ding.wav",          17.40, 4),
    ("sfx_u07_click.wav",         18.45, 4),
    ("paper_unfold.wav",          20.72, 4),
    ("sfx_u02_pop.wav",           20.92, 4),
    ("sfx_u08_double_pop.wav",    21.28, 4),
    ("sfx_u05_typing.wav",        21.85, 4),
    ("sfx_u09_impact.wav",        22.75, 4),
    ("sfx_u07_click.wav",         23.40, 4),
    ("sfx_u02_pop.wav",           23.90, 4),
    ("sfx_u08_double_pop.wav",    24.40, 4),
    ("sfx_u03_pop2.wav",          25.92, 4),
    ("sfx_u01_ticks.wav",         26.35, 4),
    ("sfx_u07_click.wav",         28.30, 4),
    ("sfx_u02_pop.wav",           31.06, 4),
    ("confirm_ding.wav",          32.45, 4),
]


def find_all_pool_items(folder, results=None):
    if results is None:
        results = []
    for item in (folder.GetClipList() or []):
        results.append(item)
    for sub in (folder.GetSubFolderList() or []):
        find_all_pool_items(sub, results)
    return results


def wav_dur_sec(path):
    with wave.open(path, "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def main():
    resolve = dvr_script.scriptapp("Resolve")
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve.")
        sys.exit(1)

    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    mp = proj.GetMediaPool()
    root_bin = mp.GetRootFolder()

    tl = proj.GetCurrentTimeline()
    if not tl or tl.GetName() != "Timeline 5":
        for i in range(1, proj.GetTimelineCount() + 1):
            cand = proj.GetTimelineByIndex(i)
            if cand and cand.GetName() == "Timeline 5":
                tl = cand
                proj.SetCurrentTimeline(tl)
                break
    if not tl:
        print("ERROR: Timeline 5 not found!")
        sys.exit(1)

    base = tl.GetStartFrame()
    fps = float(tl.GetSetting("timelineFrameRate") or 50.0)

    # Clear ONLY V3..V6+ and A3..A4+ (leaving V1, V2, A1, A2 100% untouched!)
    for vt in range(3, tl.GetTrackCount("video") + 1):
        items = tl.GetItemListInTrack("video", vt) or []
        if items:
            tl.DeleteClips(items, False)
    for at in range(3, tl.GetTrackCount("audio") + 1):
        items = tl.GetItemListInTrack("audio", at) or []
        if items:
            tl.DeleteClips(items, False)

    while tl.GetTrackCount("video") < 6:
        tl.AddTrack("video")
    while tl.GetTrackCount("audio") < 4:
        tl.AddTrack("audio")

    tl.SetTrackName("video", 3, "DYNAMIC ISLAND / Chapters")
    tl.SetTrackName("video", 4, "SPATIAL CARDS A / Primary + Ring")
    tl.SetTrackName("video", 5, "SPATIAL CARDS B / Carousel + Bento")
    tl.SetTrackName("video", 6, "IMPACT TITLES / Voice-Synced")
    tl.SetTrackName("audio", 3, "SFX / Transition Whooshes")
    tl.SetTrackName("audio", 4, "SFX / UI Pops & Chimes")

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Reel4-TL5-FinalSync-v9":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Reel4-TL5-FinalSync-v9")

    existing = { (it.GetName() or "").lower(): it for it in (gfx_bin.GetClipList() or []) }
    missing_paths = []
    for fname, _, _, _, _ in SPATIAL_CLIPS:
        if fname.lower() not in existing:
            p = os.path.join(OUT_DIR, fname)
            if os.path.exists(p):
                missing_paths.append(p)
    for sfx_name, _, _ in SFX_CUES:
        if sfx_name.lower() not in existing:
            p = os.path.join(SFX_DIR, sfx_name)
            if os.path.exists(p):
                missing_paths.append(p)

    if missing_paths:
        mp.SetCurrentFolder(gfx_bin)
        print(f"Batch importing {len(missing_paths)} clips into {gfx_bin.GetName()}...", flush=True)
        imp = mp.ImportMedia(missing_paths) or []
        for it in imp:
            existing[(it.GetName() or "").lower()] = it

    placed_gfx = 0
    for fname, dur_sec, st_sec, v_track, c_color in SPATIAL_CLIPS:
        pool_item = existing.get(fname.lower())
        if not pool_item:
            print(f"WARNING: Could not find {fname}", flush=True)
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
            print(f"  [V{v_track}] Placed {fname} @ {st_sec:5.2f}s .. {st_sec+dur_sec:5.2f}s", flush=True)

    placed_sfx = 0
    for sfx_name, st_sec, a_track in SFX_CUES:
        sfx_path = os.path.join(SFX_DIR, sfx_name)
        sfx_item = existing.get(sfx_name.lower())
        if not sfx_item or not os.path.exists(sfx_path):
            print(f"WARNING: Missing SFX {sfx_name}", flush=True)
            continue
        dur_s = wav_dur_sec(sfx_path)
        dur_f = max(4, int(round(dur_s * fps)))
        rec_f = base + int(round(st_sec * fps))
        res = mp.AppendToTimeline([{
            "mediaPoolItem": sfx_item,
            "startFrame": 0,
            "endFrame": dur_f - 1,
            "recordFrame": rec_f,
            "mediaType": 2,
            "trackIndex": a_track,
        }])
        if res and len(res) > 0 and res[0]:
            try:
                res[0].SetClipColor("Yellow" if a_track == 3 else "Lime")
            except Exception:
                pass
            placed_sfx += 1
            print(f"  [A{a_track}] Placed {sfx_name} @ {st_sec:5.2f}s ({dur_s:.2f}s)", flush=True)

    pm.SaveProject()
    print(f"\nSUCCESS: Placed {placed_gfx} dynamic VisionOS clips (V3-V6) + {placed_sfx} SFX cues (A3-A4). V1, V2, A1, A2 untouched.")


if __name__ == "__main__":
    main()
