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

import DaVinciResolveScript as dvr

def main():
    r = dvr.scriptapp("Resolve")
    pm = r.GetProjectManager()
    proj = pm.GetCurrentProject()

    tl1 = None
    tl_reel1 = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl.GetName() == "Timeline 1":
            tl1 = tl
        elif tl.GetName() == "Reel 1 - L'Expert Son":
            tl_reel1 = tl

    # Get clean ungraded reference clip from Timeline 1 (PAT_6345.MOV) and also fix any unrotated clips on Timeline 1
    ungraded_ref = None
    if tl1:
        proj.SetCurrentTimeline(tl1)
        v1_tl1 = tl1.GetItemListInTrack("video", 1) or []
        for c in v1_tl1:
            if c.GetProperty("RotationAngle") == 0.0:
                c.SetProperty("RotationAngle", 90.0)
                c.SetProperty("ZoomGang", True)
                c.SetProperty("ZoomX", 0.57)
                c.SetProperty("ZoomY", 0.57)
            if ungraded_ref is None and "PAT_6345" in (c.GetName() or ""):
                ungraded_ref = c

    if not tl_reel1:
        print("ERROR: 'Reel 1 - L'Expert Son' not found.")
        sys.exit(1)

    proj.SetCurrentTimeline(tl_reel1)
    r.OpenPage("edit")

    v1_clips = tl_reel1.GetItemListInTrack("video", 1) or []
    v2_clips = tl_reel1.GetItemListInTrack("video", 2) or []

    for idx, c in enumerate(v1_clips):
        zm = 0.60 if idx == 1 else 0.57  # slight punch-in on cut #2 (index 1)
        c.SetProperty("RotationAngle", 90.0)
        c.SetProperty("ZoomGang", True)
        c.SetProperty("ZoomX", zm)
        c.SetProperty("ZoomY", zm)
        print(f"V1[{idx}] {c.GetName()}: Rot={c.GetProperty('RotationAngle'):.1f}, ZoomX={c.GetProperty('ZoomX'):.2f}")

    for idx, c in enumerate(v2_clips):
        c.SetProperty("RotationAngle", 90.0)
        c.SetProperty("ZoomGang", True)
        c.SetProperty("ZoomX", 0.57)
        c.SetProperty("ZoomY", 0.57)
        print(f"V2[{idx}] {c.GetName()}: Rot={c.GetProperty('RotationAngle'):.1f}, ZoomX={c.GetProperty('ZoomX'):.2f}")

    all_cam_clips = v1_clips + v2_clips
    if ungraded_ref and all_cam_clips:
        ok_reset = ungraded_ref.CopyGrades(all_cam_clips)
        print(f"Reset color grade on {len(all_cam_clips)} clips using ungraded {ungraded_ref.GetName()}: ok={ok_reset}")

    pm.SaveProject()
    print("SUCCESS: All camera clips rotated 90° (Zoom=0.57) and color grade left clean for user grading.")

if __name__ == "__main__":
    main()

