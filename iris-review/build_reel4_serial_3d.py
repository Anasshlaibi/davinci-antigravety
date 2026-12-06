"""
build_reel4_serial_3d.py
========================
Renders a 3D Floating Serial Number Hologram Popup (`Card_01b_Serial_3D_Popup.mov`, 12.96s..15.34s @ 50fps)
anchored directly to the presenter's fingertip pointing at the MacBook Neo box barcode (425, 1085).
Background stays 100% transparent (unchanged). Places clip onto Track V7 of Timeline 5.
"""

import os
import sys
import math
from pathlib import Path
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT,
    fnt, fit_fnt_width, clamp,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
)
import build_reel4_tl5_clips as tl5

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

tl5.REBUILD_ONLY.add("Card_01b_Serial_3D_Popup")


def make_serial_3d_popup_fn():
    cw, ch = 460, 232
    # Fingertip & barcode position on PAT_6295.MOV in 1080x1920 frame
    ax, ay = 425, 1085
    card_x, card_y = 330, 660

    # Deterministic crisp barcode pattern
    bars = [3, 1, 2, 1, 4, 2, 1, 3, 1, 1, 2, 4, 1, 2, 1, 3, 2, 1, 1, 3, 1, 2, 3, 1, 2, 1, 4, 1, 2, 2, 1, 3]

    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        if alpha <= 0.01:
            return

        # 1. Animated Anchor Target Dot + Leader Line from fingertip/barcode (425, 1085) up to card (495, 895)
        p_line = tl5.ease_out_quint(t_sec / 0.28)
        lx0, ly0 = ax, ay
        lx1, ly1 = 495, 892
        cur_x = round(lx0 + (lx1 - lx0) * p_line)
        cur_y = round(ly0 + (ly1 - ly0) * p_line)

        ld = ImageDraw.Draw(im)
        # Pulsing ring around the serial barcode at fingertip
        pulse_r = round(14 + 6 * math.sin(t_sec * 8.0))
        ld.ellipse((lx0 - pulse_r, ly0 - pulse_r, lx0 + pulse_r, ly0 + pulse_r), outline=(255, 134, 13, round(190 * alpha)), width=3)
        ld.ellipse((lx0 - 7, ly0 - 7, lx0 + 7, ly0 + 7), fill=(255, 134, 13, round(255 * alpha)), outline=(255, 255, 255, round(240 * alpha)), width=2)
        if p_line > 0.05:
            ld.line((lx0, ly0, cur_x, cur_y), fill=(255, 154, 48, round(235 * alpha)), width=4)
            ld.ellipse((cur_x - 5, cur_y - 5, cur_x + 5, cur_y + 5), fill=(255, 255, 255, round(240 * alpha)))

        # 2. 3D Frosted Glass Card lifting off the MacBook box
        pop_t = max(0.0, t_sec - 0.10)
        p_card = tl5.ease_out_back(pop_t / 0.36)
        c_alpha = clamp(pop_t / 0.18) * exit_a
        if c_alpha <= 0.01:
            return

        card = make_glass_base(cw, ch, radius=30, orange_mode=False)
        d = ImageDraw.Draw(card)

        # Header pill: (S) SERIAL NO. + VÉRIFIÉ status
        d.rounded_rectangle((22, 20, 224, 50), radius=15, fill=IRIS_ORANGE)
        d.text((123, 35), "(S) SERIAL NO.", font=fnt(15, True), fill=WHITE, anchor="mm")

        is_verified = t_sec > 1.05
        d.rounded_rectangle((246, 20, cw - 22, 50), radius=15, fill=(34, 197, 94, 230) if is_verified else (255, 255, 255, 45))
        d.text((342, 35), "AUTHENTIQUE · OK" if is_verified else "SCAN EN COURS...", font=fnt(14, True), fill=WHITE, anchor="mm")

        # Product subtitle
        d.text((24, 72), "13-inch MacBook Neo · 8GB / 512GB", font=fit_fnt_width(d, "13-inch MacBook Neo · 8GB / 512GB", 17, cw - 48, False, 13), fill=WHITE_SOFT, anchor="lm")

        # Monospace crisp Serial Number
        d.text((24, 108), "S/N : C02ZK4M8MD6R", font=fit_fnt_width(d, "S/N : C02ZK4M8MD6R", 30, cw - 48, True, 20), fill=WHITE, anchor="lm")

        # Drawn Barcode Plate + Laser Scan Beam
        bx0, by0, bx1, by1 = 24, 142, cw - 24, 204
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=12, fill=(250, 249, 246, 245))
        cur_bx = bx0 + 18
        for idx, bw in enumerate(bars):
            w_px = bw * 3
            if cur_bx + w_px > bx1 - 18:
                break
            if idx % 2 == 0:
                d.rectangle((cur_bx, by0 + 10, cur_bx + w_px, by1 - 10), fill=(24, 24, 28, 255))
            cur_bx += w_px + 3

        # Sweeping orange laser scan beam (0.30s..1.15s)
        if 0.25 <= t_sec <= 1.25:
            scan_x = round((bx0 + 14) + (bx1 - bx0 - 28) * clamp((t_sec - 0.25) / 0.85))
            d.line((scan_x, by0 + 4, scan_x, by1 - 4), fill=IRIS_ORANGE, width=5)

        warped = warp_card_3d(card, tilt="right", amount=0.06)
        sc = 0.72 + 0.28 * p_card
        w_s = tl5.scale_img(warped, sc)
        # Subtle lift from anchor point up into 3D position
        px = round(card_x + (1.0 - clamp(p_card)) * 40 + (warped.width - w_s.width) * 0.5)
        py = round(card_y + (1.0 - clamp(p_card)) * 90 + hover * 0.9 + (warped.height - w_s.height) * 0.5)
        paste_card_with_shadow(im, w_s, px, py, alpha=c_alpha)

    return draw_fn


def main():
    clip_info = tl5.render_clip("Card_01b_Serial_3D_Popup", 2.38, 12.96, 7, make_serial_3d_popup_fn())
    fpath = str(tl5.OUT / clip_info[0])

    resolve = dvr_script.scriptapp("Resolve")
    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    mp = proj.GetMediaPool()
    tl = proj.GetCurrentTimeline()
    base = tl.GetStartFrame()
    fps = float(tl.GetSetting("timelineFrameRate") or 50.0)

    while tl.GetTrackCount("video") < 7:
        tl.AddTrack("video")
    tl.SetTrackName("video", 7, "3D SERIAL POPUP / Box Tracking")

    # Clear V7 only
    v7_items = tl.GetItemListInTrack("video", 7) or []
    if v7_items:
        tl.DeleteClips(v7_items, False)

    root_bin = mp.GetRootFolder()
    gfx_bin = None
    for b in (root_bin.GetSubFolderList() or []):
        if b.GetName() == "Reel4-TL5-Serial3D-v1":
            gfx_bin = b
            break
    if not gfx_bin:
        gfx_bin = mp.AddSubFolder(root_bin, "Reel4-TL5-Serial3D-v1")

    mp.SetCurrentFolder(gfx_bin)
    imp = mp.ImportMedia([fpath])
    pool_item = imp[0]

    dur_frames = int(round(2.38 * fps))
    rec_frame = base + int(round(12.96 * fps))
    res = mp.AppendToTimeline([{
        "mediaPoolItem": pool_item,
        "startFrame": 0,
        "endFrame": dur_frames - 1,
        "recordFrame": rec_frame,
        "mediaType": 1,
        "trackIndex": 7,
    }])
    if res and res[0]:
        res[0].SetClipColor("Orange")

    # Add confirm chime right when barcode scans verified at 14.02s on A5 (no collision with A4!)
    while tl.GetTrackCount("audio") < 5:
        tl.AddTrack("audio")
    tl.SetTrackName("audio", 5, "SFX / Serial Scan Accents")
    a5_items = tl.GetItemListInTrack("audio", 5) or []
    if a5_items:
        tl.DeleteClips(a5_items, False)

    sfx_pop = str(tl5.SFX_OUT / "sfx_u02_pop.wav")
    sfx_ding = str(tl5.SFX_OUT / "confirm_ding.wav")
    pop_imp = mp.ImportMedia([sfx_pop]) or []
    ding_imp = mp.ImportMedia([sfx_ding]) or []
    if pop_imp and ding_imp:
        mp.AppendToTimeline([
            {"mediaPoolItem": pop_imp[0], "startFrame": 0, "endFrame": 16, "recordFrame": base + int(round(13.00 * fps)), "mediaType": 2, "trackIndex": 5},
            {"mediaPoolItem": ding_imp[0], "startFrame": 0, "endFrame": 38, "recordFrame": base + int(round(14.02 * fps)), "mediaType": 2, "trackIndex": 5},
        ])

    tl.SetCurrentTimecode("01:00:14:15")
    pm.SaveProject()
    print("SUCCESS: Added 3D Serial Number Popup onto V7 (12.96s..15.34s) + SFX on A5!")


if __name__ == "__main__":
    main()
