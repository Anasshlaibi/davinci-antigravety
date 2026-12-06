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

# Timeline SFX placements: (filename, start_sec, audio_track_index, clip_color)
PLACEMENTS = [
    # Track A3: Transitions & Impacts
    ("01_entrance_impact.wav",     0.10,  3, "Navy"),
    ("02_whoosh_cut1.wav",          3.20,  3, "Teal"),
    ("04_whoosh_cut2.wav",          6.00,  3, "Teal"),
    ("06_whoosh_cut3.wav",          8.00,  3, "Teal"),
    ("09_whoosh_flannel.wav",      14.00,  3, "Teal"),
    ("13_exit_whoosh_hit.wav",     28.00,  3, "Navy"),
    
    # Track A4: Foley & Tactile Details (Scanner, Bags, Fabric)
    ("03_counter_click_ding.wav",   3.55,  4, "Orange"),
    ("05_cloth_rustle1.wav",        6.40,  4, "Apricot"),
    ("07_scanner_beep.wav",        11.70,  4, "Yellow"),
    ("08_price_confirm.wav",       12.10,  4, "Green"),
    ("10_cloth_snap.wav",          14.50,  4, "Apricot"),
    ("11_bag_pickup.wav",          21.20,  4, "Orange"),
    ("12_bag_sling_shoulder.wav",  23.80,  4, "Orange"),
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
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve.")
        sys.exit(1)
        
    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    mp = proj.GetMediaPool()
    root_bin = mp.GetRootFolder()
    
    # Find original Timeline 1
    src_tl = None
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == "Timeline 1":
            src_tl = tl
            break
            
    if not src_tl:
        print("ERROR: Timeline 1 not found.")
        sys.exit(1)
        
    # Duplicate Timeline 1 to create 'Timeline 1 - Master SFX & Polish'
    # Check if already exists
    target_tl = None
    target_name = "Timeline 1 - Master SFX & Polish"
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl and tl.GetName() == target_name:
            target_tl = tl
            break
            
    if not target_tl:
        target_tl = src_tl.DuplicateTimeline(target_name)
        print(f"Duplicated '{src_tl.GetName()}' -> '{target_name}'")
    else:
        print(f"Using existing timeline '{target_name}'")
        
    proj.SetCurrentTimeline(target_tl)
    resolve.OpenPage("edit")
    
    base = target_tl.GetStartFrame()
    fps = float(target_tl.GetSetting("timelineFrameRate") or 50.0)
    print(f"Active timeline: {target_tl.GetName()} (startFrame={base}, fps={fps})")
    
    # Ensure Audio Tracks 3 and 4 exist
    while target_tl.GetTrackCount("audio") < 4:
        target_tl.AddTrack("audio")
        
    target_tl.SetTrackName("audio", 3, "SFX - Impacts & Whooshes")
    target_tl.SetTrackName("audio", 4, "SFX - Foley & Details")
    
    # Clear any old clips on A3 and A4
    for a_track in (3, 4):
        existing = target_tl.GetItemListInTrack("audio", a_track) or []
        if existing:
            target_tl.DeleteClips(existing, False)
            print(f"Cleared {len(existing)} clips from A{a_track}")
            
    # Find or create Media Pool folder 'Town-Team-SFX'
    sfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Town-Team-SFX":
            sfx_bin = b
            break
    if not sfx_bin:
        sfx_bin = mp.AddSubFolder(root_bin, "Town-Team-SFX")
        
    all_pool_items = find_all_pool_items(root_bin)
    
    def get_or_import(fname):
        fpath = os.path.join(SFX_DIR, fname)
        norm_target = os.path.normcase(os.path.abspath(fpath))
        found = None
        for it in all_pool_items:
            try:
                p = it.GetClipProperty("File Path") or ""
                n = (it.GetName() or "").lower()
                if (p and os.path.normcase(os.path.abspath(p)) == norm_target) or n == fname.lower():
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

    # Place the SFX cues
    placed_count = 0
    for fname, st_sec, a_track, color in PLACEMENTS:
        pool_item = get_or_import(fname)
        if not pool_item:
            print(f"WARNING: Could not import {fname}")
            continue
            
        dur_frames = int(round(float(pool_item.GetClipProperty("Frames") or (2 * fps))))
        rec_frame = base + int(round(st_sec * fps))
        
        append_info = {
            "mediaPoolItem": pool_item,
            "startFrame": 0,
            "endFrame": dur_frames - 1,
            "recordFrame": rec_frame,
            "mediaType": 2, # Audio
            "trackIndex": a_track,
        }
        res = mp.AppendToTimeline([append_info])
        if res and len(res) > 0 and res[0]:
            tl_item = res[0]
            try:
                tl_item.SetClipColor(color)
            except Exception:
                pass
            placed_count += 1
            print(f"Placed {fname} on A{a_track} @ {rec_frame} ({st_sec:.2f}s)")
        else:
            print(f"FAILED to place {fname} on A{a_track} @ {rec_frame}")
            
    # Apply subtle dynamic zoom / punch-ins to enhance visual pacing
    # 1. On second cut of PAT_4768.MOV (180176..180315, 60% sign): punch in 1.12x
    v3_items = target_tl.GetItemListInTrack("video", 3) or []
    for it in v3_items:
        if it.GetStart() == 180176:
            it.SetProperty("ZoomX", 1.12)
            it.SetProperty("ZoomY", 1.12)
            it.SetProperty("Pan", -40.0) # slightly right towards 60% sign
            print("Enhanced punch-in on 60% counter shot (1.12x zoom, pan -40)")

    # 2. On PAT_4777.MOV (barcode scanner shot, 180410..180711): punch in 1.10x
    v1_items = target_tl.GetItemListInTrack("video", 1) or []
    for it in v1_items:
        if it.GetName() == "PAT_4777.MOV":
            it.SetProperty("ZoomX", 1.10)
            it.SetProperty("ZoomY", 1.10)
            print("Enhanced punch-in on scanner shot PAT_4777.MOV (1.10x zoom)")
        elif it.GetName() == "PAT_4784.MOV":
            it.SetProperty("ZoomX", 1.08)
            it.SetProperty("ZoomY", 1.08)
            print("Enhanced punch-in on shopping bag shot PAT_4784.MOV (1.08x zoom)")

    pm.SaveProject()
    print(f"\nSUCCESS: Placed {placed_count} SFX cues and polished framing in '{target_tl.GetName()}'!")

if __name__ == "__main__":
    main()

