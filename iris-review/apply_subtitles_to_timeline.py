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

SUB_DIR = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_subtitles"

SUBS = [
    ("Sub_01_Sahbi_Hot_Dakchi.mov", 1.05, 68),
    ("Sub_02A_Asbah_Hada.mov",       2.50, 57),
    ("Sub_02B_Aji_Nwerik.mov",       3.65, 98),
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

def main():
    resolve = dvr.scriptapp("Resolve")
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve.")
        sys.exit(1)
        
    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    mp = proj.GetMediaPool()
    root_bin = mp.GetRootFolder()
    
    tl = proj.GetCurrentTimeline()
    if not tl:
        print("No active timeline!")
        sys.exit(1)
        
    print(f"Active timeline: {tl.GetName()}")
    base = tl.GetStartFrame()
    fps = float(tl.GetSetting("timelineFrameRate") or 50.0)
    
    # Ensure Video Track 4 exists
    while tl.GetTrackCount("video") < 4:
        tl.AddTrack("video")
        
    tl.SetTrackName("video", 4, "SUBTITLES / Yellow")
    
    # Clear existing clips on V4
    existing = tl.GetItemListInTrack("video", 4) or []
    if existing:
        tl.DeleteClips(existing, False)
        print(f"Cleared {len(existing)} existing clips from V4")
        
    # Bin for subtitles
    sub_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Town-Subtitles":
            sub_bin = b
            break
    if not sub_bin:
        sub_bin = mp.AddSubFolder(root_bin, "Town-Subtitles")
        
    all_pool_items = find_all_pool_items(root_bin)
    
    def get_or_import(fname):
        fpath = os.path.join(SUB_DIR, fname)
        norm_target = os.path.normcase(os.path.abspath(fpath))
        found = None
        for it in all_pool_items:
            try:
                p = it.GetClipProperty("File Path") or ""
                n = (it.GetName() or "").lower()
                if (p and os.path.normcase(os.path.abspath(p)) == norm_target) or n == fname.lower():
                    it.ReplaceClip(fpath)
                    found = it
                    break
            except Exception:
                pass
        if not found:
            mp.SetCurrentFolder(sub_bin)
            imp = mp.ImportMedia([fpath])
            if imp and len(imp) > 0:
                found = imp[0]
                all_pool_items.append(found)
        return found

    placed = 0
    for fname, st_sec, dur_f in SUBS:
        pool_item = get_or_import(fname)
        if not pool_item:
            print(f"WARNING: Could not import {fname}")
            continue
            
        rec_frame = base + int(round(st_sec * fps))
        append_info = {
            "mediaPoolItem": pool_item,
            "startFrame": 0,
            "endFrame": dur_f - 1,
            "recordFrame": rec_frame,
            "mediaType": 1, # Video
            "trackIndex": 4, # Video Track 4
        }
        res = mp.AppendToTimeline([append_info])
        if res and len(res) > 0 and res[0]:
            tl_item = res[0]
            try:
                tl_item.SetClipColor("Yellow")
            except Exception:
                pass
            placed += 1
            print(f"Placed {fname} on V4 @ {rec_frame} ({st_sec:.2f}s, {dur_f} frames)")
        else:
            print(f"FAILED to place {fname} on V4 @ {rec_frame}")
            
    # Export verification stills directly from Resolve
    verify_times = [1.80, 3.10, 4.40]
    out_stills_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_subtitles"
    for t in verify_times:
        fnum = base + int(round(t * fps))
        tc = frames_to_tc(fnum, fps)
        tl.SetCurrentTimecode(tc)
        out_jpg = os.path.join(out_stills_dir, f"resolve_sub_verify_{t:.2f}s.jpg")
        if os.path.exists(out_jpg):
            os.remove(out_jpg)
        ok = proj.ExportCurrentFrameAsStill(out_jpg)
        print(f"Exported verification frame @ {t:.2f}s ({tc}): ok={ok}")

    pm.SaveProject()
    print(f"\nSUCCESS: Placed {placed} yellow subtitle clips on Video Track 4 and saved project!")

if __name__ == "__main__":
    main()

