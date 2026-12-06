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

SFX_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_sfx"

SFX_CUES = [
    ("02_whoosh_cut1.wav",        0.40),
    ("03_counter_click_ding.wav", 3.30),
    ("04_whoosh_cut2.wav",        6.70),
    ("06_whoosh_cut3.wav",        10.50),
    ("08_price_confirm.wav",      14.60),
    ("13_exit_whoosh_hit.wav",    19.10),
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
    resolve = dvr.scriptapp("Resolve")
    p = resolve.GetProjectManager().GetCurrentProject()
    mp = p.GetMediaPool()
    root_bin = mp.GetRootFolder()
    tl = p.GetCurrentTimeline()
    base = tl.GetStartFrame()
    fps = 50.0

    while tl.GetTrackCount("audio") < 2:
        tl.AddTrack("audio")

    tl.SetTrackName("audio", 2, "SFX / VisionOS Cues")

    # Clear A2
    existing = tl.GetItemListInTrack("audio", 2) or []
    if existing:
        tl.DeleteClips(existing, False)

    sfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Timeline-4-SFX":
            sfx_bin = b
            break
    if not sfx_bin:
        sfx_bin = mp.AddSubFolder(root_bin, "Timeline-4-SFX")

    all_pool_items = find_all_pool_items(root_bin)

    def get_or_import(fname):
        fpath = os.path.join(SFX_DIR, fname)
        norm_target = os.path.normcase(os.path.abspath(fpath))
        found = None
        for it in all_pool_items:
            try:
                p_clip = it.GetClipProperty("File Path") or ""
                n = (it.GetName() or "").lower()
                if (p_clip and os.path.normcase(os.path.abspath(p_clip)) == norm_target) or n == fname.lower():
                    found = it
                    break
            except Exception:
                pass
        if not found:
            mp.SetCurrentFolder(sfx_bin)
            imp = mp.ImportMedia([fpath])
            if imp and len(imp) > 0:
                found = imp[0]
                all_pool_items.append(found)
        return found

    for fname, st_sec in SFX_CUES:
        pool_item = get_or_import(fname)
        if not pool_item:
            continue
        dur_f = int(round(float(pool_item.GetClipProperty("Frames") or (1.5 * fps))))
        rec_f = base + int(round(st_sec * fps))
        append_info = {
            "mediaPoolItem": pool_item,
            "startFrame": 0,
            "endFrame": dur_f - 1,
            "recordFrame": rec_f,
            "mediaType": 2,
            "trackIndex": 2,
        }
        res = mp.AppendToTimeline([append_info])
        if res and len(res) > 0 and res[0]:
            try:
                res[0].SetClipColor("Teal")
            except Exception:
                pass
            print(f"Placed SFX {fname} on A2 @ {rec_f} ({st_sec}s)")

    p.GetProjectManager().SaveProject()
    print("Added SFX cues to A2 on Timeline 4!")

if __name__ == "__main__":
    main()

