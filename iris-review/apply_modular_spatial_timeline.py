import os
import sys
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

import DaVinciResolveScript as dvr_script

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\spatial_modular"
TARGET_TIMELINE_NAME = "Timeline 1 - Spatial Glass Style"

# 24 Separate Movable Clips: (filename, duration_sec, start_sec, track_index, clip_color)
MODULAR_CLIPS = [
    # Track V2: 6 Separate Dynamic Island Clips
    ("Island_01_Black_November.mov", 4.45, 0.15,  2, "Teal"),
    ("Island_02_Palier_3000DH.mov",  6.10, 4.75,  2, "Teal"),
    ("Island_03_Palier_7000DH.mov",  4.55, 11.00, 2, "Teal"),
    ("Island_04_Palier_15000DH.mov", 3.30, 15.75, 2, "Teal"),
    ("Island_05_Trois_Paliers.mov",  4.50, 19.20, 2, "Teal"),
    ("Island_06_Offre_Limitee.mov",  3.90, 23.95, 2, "Teal"),

    # Track V3: 12 Separate Spatial Glass Card Clips (1 Card at a time, zero overlap!)
    ("Card_01_Pas_De_Remise.mov",      1.95, 0.20,  3, "Apricot"),
    ("Card_02_Cadeau_Garanti.mov",     2.35, 2.20,  3, "Apricot"),
    ("Card_03_Dates_15_30_Nov.mov",    1.45, 4.80,  3, "Apricot"),
    ("Card_04_Palier1_3000DH.mov",     1.65, 6.30,  3, "Apricot"),
    ("Card_05_Ecouteurs_Energy.mov",   2.80, 8.00,  3, "Apricot"),
    ("Card_06_Palier2_7000DH.mov",     1.55, 11.00, 3, "Apricot"),
    ("Card_07_Sac_Lenovo_16.mov",      2.90, 12.60, 3, "Apricot"),
    ("Card_08_Gauge_15000DH.mov",      1.60, 15.75, 3, "Apricot"),
    ("Card_09_Speaker_Soundbliss.mov", 1.65, 17.40, 3, "Apricot"),
    ("Card_10_Carousel_3_Paliers.mov", 4.40, 19.25, 3, "Apricot"),
    ("Card_11_Stock_Limite.mov",       1.80, 23.95, 3, "Apricot"),
    ("Card_12_Bento_3_Paliers.mov",    2.05, 25.80, 3, "Apricot"),

    # Track V4: 6 Separate 2-Line Impact Title Clips
    ("Title_01_On_Noublie_Personne.mov", 2.25, 2.25,  4, "Orange"),
    ("Title_02_Ecouteurs_Fabour.mov",    2.70, 8.05,  4, "Orange"),
    ("Title_03_Sac_Lenovo_16.mov",       2.75, 12.65, 4, "Orange"),
    ("Title_04_Enceinte_Bluetooth.mov",  2.65, 16.30, 4, "Orange"),
    ("Title_05_3_Paliers_3_Cadeaux.mov", 3.10, 19.35, 4, "Orange"),
    ("Title_06_Offre_Limitee.mov",       1.75, 24.00, 4, "Orange"),
]

def find_all_pool_items(folder, results=None):
    if results is None:
        results = []
    for item in (folder.GetClipList() or []):
        results.append(item)
    for sub in (folder.GetSubFolderList() or []):
        find_all_pool_items(sub, results)
    return results

def frames_to_tc(frame_num, fps=50):
    fps = int(round(fps))
    h = frame_num // (3600 * fps)
    rem = frame_num % (3600 * fps)
    m = rem // (60 * fps)
    rem = rem % (60 * fps)
    s = rem // fps
    f = rem % fps
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"

def attach_head_ellipse_mask(tl_item):
    """
    Attaches a soft-feathered Fusion EllipseMask around the presenter's head/face
    without altering Edit-page Crop (which would shift the 90-degree rotation pivot).
    In the 1920x1080 source frame (rotated 90 deg CCW to upright 1080x1920):
      - X in source (0.0 left -> 1.0 right) maps to Y in upright viewer (0.0 top -> 1.0 bottom)
      - Y in source (0.0 bottom -> 1.0 top) maps to X in upright viewer (0.0 left -> 1.0 right)
    Presenter's head/face in upright viewer is centered horizontally (Y_src ~ 0.50)
    and near the upper third vertically (X_src ~ 0.28).
    """
    comp = tl_item.GetFusionCompByIndex(1)
    if not comp:
        comp = tl_item.AddFusionComp()
    if not comp:
        return False

    comp.Lock()
    try:
        tools = comp.GetToolList(False) or {}
        media_in = None
        media_out = None
        for _, t in tools.items():
            reg_id = t.GetAttrs().get("TOOLS_RegID", "")
            if reg_id == "MediaIn":
                media_in = t
            elif reg_id == "MediaOut":
                media_out = t
            elif reg_id == "EllipseMask":
                t.Delete()

        if not media_in or not media_out:
            return False

        mask = comp.AddTool("EllipseMask", -32768, -32768)
        mask.SetInput("Center", {1: 0.28, 2: 0.50, 3: 0.0})
        mask.SetInput("Width", 0.22)
        mask.SetInput("Height", 0.28)
        mask.SetInput("SoftEdge", 0.04)
        media_in.SetInput("EffectMask", mask)
        return True
    finally:
        comp.Unlock()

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
    target_tl.SetTrackName("video", 3, "SPATIAL CARDS / Separate Movable")
    target_tl.SetTrackName("video", 4, "IMPACT TITLES / Separate Movable")
    target_tl.SetTrackName("video", 5, "SUBJECT MASK / Face Foreground")

    for v_track in (2, 3, 4, 5):
        existing = target_tl.GetItemListInTrack("video", v_track) or []
        if existing:
            print(f"Clearing {len(existing)} clips from V{v_track}...")
            target_tl.DeleteClips(existing, False)

    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Spatial-Modular-Clips-v2":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Spatial-Modular-Clips-v2")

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

    # Build Track V5: SUBJECT MASK / Face Foreground
    v1_clips = [c for c in (target_tl.GetItemListInTrack("video", 1) or []) if c.GetMediaPoolItem() is not None]
    print(f"Duplicating {len(v1_clips)} camera clips from V1 onto V5 (SUBJECT MASK / Face Foreground)...")

    transform_keys = ["Pan", "Tilt", "ZoomX", "ZoomY", "ZoomGang", "RotationAngle", "AnchorPointX", "AnchorPointY", "Pitch", "Yaw", "FlipX", "FlipY"]

    for idx, v1_clip in enumerate(v1_clips):
        mpi = v1_clip.GetMediaPoolItem()
        left_off = v1_clip.GetLeftOffset()
        dur = v1_clip.GetDuration()
        rec_start = v1_clip.GetStart()
        clip_fps = float(mpi.GetClipProperty("FPS") or fps)

        # Convert timeline frame offset/duration (50fps) to source media frames (23.976fps)
        src_start = int(round(left_off * (clip_fps / fps)))
        src_end = int(round((left_off + dur) * (clip_fps / fps))) - 1

        append_v5 = {
            "mediaPoolItem": mpi,
            "startFrame": src_start,
            "endFrame": src_end,
            "recordFrame": rec_start,
            "mediaType": 1,
            "trackIndex": 5,
        }
        res = mp.AppendToTimeline([append_v5])
        if res and len(res) > 0 and res[0]:
            v5_clip = res[0]
            for k in transform_keys:
                try:
                    val = v1_clip.GetProperty(k)
                    if val is not None:
                        v5_clip.SetProperty(k, val)
                except Exception:
                    pass
            # Copy Color Grade from V1 clip to V5 clip
            try:
                ok_grade = v1_clip.CopyGrades([v5_clip])
            except Exception:
                ok_grade = False

            # Attach Fusion EllipseMask around head/face (zero pivot shift!)
            ok_mask = attach_head_ellipse_mask(v5_clip)

            try:
                v5_clip.SetClipColor("Violet")
            except Exception:
                pass
            print(
                f"  Duplicated V1 #{idx+1} ({v1_clip.GetName()}) -> V5 @ {v5_clip.GetStart()}..{v5_clip.GetEnd()} "
                f"(v1 leftOff={left_off}, v5 leftOff={v5_clip.GetLeftOffset()}, grade={ok_grade}, mask={ok_mask})"
            )

    # Export 6 color-graded upright verification stills directly from Resolve
    sample_times = [
        ("mod_01_card1_hook.jpg",     1.10),
        ("mod_02_card2_title1.jpg",   3.20),
        ("mod_03_card5_earbuds.jpg",  9.20),
        ("mod_04_card7_backpack.jpg", 13.80),
        ("mod_05_card10_carousel.jpg",21.20),
        ("mod_06_card12_bento.jpg",   26.60),
    ]
    exported_imgs = []
    for sname, t_sec in sample_times:
        fnum = base + int(round(t_sec * fps))
        tc = frames_to_tc(fnum, fps)
        target_tl.SetCurrentTimecode(tc)
        out_jpg = os.path.join(OUT_DIR, sname)
        if os.path.exists(out_jpg):
            try:
                os.remove(out_jpg)
            except OSError:
                pass
        ok = proj.ExportCurrentFrameAsStill(out_jpg)
        print(f"Exported graded still @ {t_sec:.2f}s ({tc}) -> {sname} (ok={ok})")
        if ok and os.path.exists(out_jpg):
            exported_imgs.append(out_jpg)

    if len(exported_imgs) == 6:
        cols, rows = 3, 2
        tw, th = 540, 960
        sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
        for i, p in enumerate(exported_imgs):
            im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            c = i % cols
            r_idx = i // cols
            sheet.paste(im, (c * tw, r_idx * th))
        sheet_path = os.path.join(OUT_DIR, "modular-spatial-graded-contact.jpg")
        sheet.save(sheet_path, quality=92)
        print(f"Saved contact sheet -> {sheet_path}")

    pm.SaveProject()
    print(f"COMPLETE: Placed {placed_gfx} separate movable graphics clips + {len(v1_clips)} V5 subject mask clips.")

if __name__ == "__main__":
    main()
