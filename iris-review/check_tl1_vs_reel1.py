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

r = dvr.scriptapp("Resolve")
p = r.GetProjectManager().GetCurrentProject()
for i in range(1, p.GetTimelineCount() + 1):
    tl = p.GetTimelineByIndex(i)
    print(f"=== {i}. {tl.GetName()} (useCustom={tl.GetSetting('useCustomSettings')}, science={tl.GetSetting('colorScienceMode')}, autoColor={tl.GetSetting('isAutoColorManage')}, mismatch={tl.GetSetting('timelineInputResMismatchBehavior')}) ===")
    v1 = tl.GetItemListInTrack("video", 1) or []
    for idx, c in enumerate(v1[:6]):
        mpi = c.GetMediaPoolItem()
        print(f"  V1[{idx}] {c.GetName()} | Rot={c.GetProperty('RotationAngle')} ZoomX={c.GetProperty('ZoomX')} ZoomY={c.GetProperty('ZoomY')} Scaling={c.GetProperty('Scaling')} | mpi_id={mpi.GetUniqueId() if mpi else None}")

