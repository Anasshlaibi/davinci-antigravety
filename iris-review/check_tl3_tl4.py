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
tl3 = p.GetTimelineByIndex(3)
tl4 = p.GetTimelineByIndex(4)

for tl in (tl3, tl4):
    print("===", tl.GetName(), "===")
    for vt in range(1, tl.GetTrackCount("video") + 1):
        print(f"  V{vt} ({tl.GetTrackName('video', vt)}) enabled={tl.GetIsTrackEnabled('video', vt)}")
    v1 = tl.GetItemListInTrack("video", 1) or []
    v5 = tl.GetItemListInTrack("video", 5) or []
    if v1:
        print("  V1[0] props:", v1[0].GetProperty())
        ng = v1[0].GetNodeGraph()
        print("  V1[0] numNodes:", ng.GetNumNodes() if ng else None)
    if v5:
        print("  V5[0] props:", v5[0].GetProperty())
        c = v5[0].GetFusionCompByIndex(1)
        if c:
            tools = c.GetToolList(False) or {}
            print("  V5[0] fusion tools:", {k: v.GetAttrs().get("TOOLS_RegID") for k, v in tools.items()})

