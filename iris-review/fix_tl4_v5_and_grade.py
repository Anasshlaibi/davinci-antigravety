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

import DaVinciResolveScript as dvr

OUT_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\timeline4_spatial_clips"

def frames_to_tc(frame_num, fps=50):
    fps = int(round(fps))
    h = frame_num // (3600 * fps)
    rem = frame_num % (3600 * fps)
    m = rem // (60 * fps)
    rem = rem % (60 * fps)
    s = rem // fps
    f = rem % fps
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"

def main():
    r = dvr.scriptapp("Resolve")
    pm = r.GetProjectManager()
    proj = pm.GetCurrentProject()

    tl1 = None
    tl4 = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl.GetName() == "Timeline 1 - Spatial Glass Style":
            tl1 = tl
        elif tl.GetName() == "Timeline 4":
            tl4 = tl

    # Get graded reference clip from Timeline 1 - Spatial Glass Style
    graded_ref = None
    if tl1:
        v1_tl1 = [c for c in (tl1.GetItemListInTrack("video", 1) or []) if c.GetMediaPoolItem() is not None]
        if v1_tl1:
            graded_ref = v1_tl1[0]
            print("Found graded reference clip on Timeline 1:", graded_ref.GetName())

    proj.SetCurrentTimeline(tl4)
    r.OpenPage("edit")

    # 1. Remove V5 full-frame clips that were blocking V2/V3/V4!
    v5_items = tl4.GetItemListInTrack("video", 5) or []
    if v5_items:
        print(f"Deleting {len(v5_items)} blocking clips on V5...")
        tl4.DeleteClips(v5_items, False)

    # 2. Copy color grade from Timeline 1 onto Timeline 4 V1 clips
    v1_tl4 = [c for c in (tl4.GetItemListInTrack("video", 1) or []) if c.GetMediaPoolItem() is not None]
    if graded_ref and v1_tl4:
        ok_g = graded_ref.CopyGrades(v1_tl4)
        print(f"Copied color grade from {graded_ref.GetName()} to {len(v1_tl4)} clips on Timeline 4 V1: ok={ok_g}")

    pm.SaveProject()

    base = tl4.GetStartFrame()
    fps = float(tl4.GetSetting("timelineFrameRate") or 50.0)

    sample_times = [
        ("tl4_mod_01_hook.jpg",     1.40),
        ("tl4_mod_02_gauge99.jpg",  4.80),
        ("tl4_mod_03_wa9i3.jpg",    8.20),
        ("tl4_mod_04_controle.jpg", 14.50),
        ("tl4_mod_05_carousel.jpg", 17.60),
        ("tl4_mod_06_bento.jpg",    21.80),
    ]
    exported_imgs = []
    for sname, t_sec in sample_times:
        fnum = base + int(round(t_sec * fps))
        tc = frames_to_tc(fnum, fps)
        tl4.SetCurrentTimecode(tc)
        out_jpg = os.path.join(OUT_DIR, sname)
        if os.path.exists(out_jpg):
            try:
                os.remove(out_jpg)
            except OSError:
                pass
        ok = proj.ExportCurrentFrameAsStill(out_jpg)
        print(f"Exported graded still @ {t_sec:.2f}s ({tc}) -> {sname} (ok={ok})")
        if ok and os.path.exists(out_jpg):
            exported_imgs.append(Image.open(out_jpg).convert("RGB"))

    if len(exported_imgs) == 6:
        pw, ph = 540, 960
        sheet = Image.new("RGB", (pw * 3, ph * 2), (18, 18, 18))
        for i, im in enumerate(exported_imgs):
            im_r = im.resize((pw, ph), Image.Resampling.LANCZOS)
            col = i % 3
            row = i // 3
            sheet.paste(im_r, (col * pw, row * ph))
        sheet_path = os.path.join(OUT_DIR, "timeline4_spatial_contact.jpg")
        sheet.save(sheet_path, quality=92)
        print(f"Saved 6-panel graded contact sheet -> {sheet_path}")

    tl4.SetCurrentTimecode(frames_to_tc(base + int(round(4.80 * fps)), fps))

if __name__ == "__main__":
    main()

