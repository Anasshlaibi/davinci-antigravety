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
    p.SetCurrentTimeline(tl)
    print(f"=== Timeline {i}: {tl.GetName()} ===")
    tl_ng = tl.GetNodeGraph()
    print("  Timeline NodeGraph nodes:", tl_ng.GetNumNodes() if tl_ng else None)
    for vt in range(1, tl.GetTrackCount("video") + 1):
        items = tl.GetItemListInTrack("video", vt) or []
        print(f"  Track V{vt} ('{tl.GetTrackName('video', vt)}'): {len(items)} items")
        for idx, it in enumerate(items[:4]):
            ng = it.GetNodeGraph()
            n_nodes = ng.GetNumNodes() if ng else 0
            tools = []
            for n in range(1, n_nodes + 1):
                tools.append(ng.GetToolsInNode(n))
            print(f"    item[{idx}] {it.GetName()} nodes={n_nodes} tools={tools} lut={ng.GetLUT(1) if ng and n_nodes>=1 else None}")

