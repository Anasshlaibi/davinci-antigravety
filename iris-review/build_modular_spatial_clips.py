"""
build_modular_spatial_clips.py
==============================
Generates 24 separate, modular QuickTime Animation (qtrle RGBA) clips for
'Timeline 1 - Spatial Glass Style':
  - Track V2: 6 Dynamic Island chapter clips
  - Track V3: 12 individual Spatial Glass Cards (1 card at a time -> no clutter, fully draggable!)
  - Track V4: 6 individual 2-Line Impact Titles (independently movable/toggleable)
  - Track V5: Duplicated camera clips with Color Grade + Transform + Subject Face/Head Mask
"""

import os
import sys
import math
import time
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

# Import helpers from build_spatial_glass_style
sys.path.insert(0, r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review")
from build_spatial_glass_style import (
    W, H, FPS,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT, WHITE_MUTED,
    fnt, clamp, ease_out, ease_in_out,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
    draw_dynamic_island, draw_center_impact_text, draw_icon_badge
)

MOD_DIR = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\spatial_modular")
MOD_DIR.mkdir(parents=True, exist_ok=True)


def render_clip_to_mov(filename, duration, frame_fn):
    out_path = MOD_DIR / filename
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", f"{W}x{H}", "-framerate", str(FPS),
        "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
        str(out_path)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_frames = max(10, round(duration * FPS))
    try:
        for i in range(n_frames):
            t_sec = i / FPS
            im = frame_fn(t_sec, duration)
            proc.stdin.write(im.tobytes())
    finally:
        proc.stdin.close()
    rc = proc.wait()
    assert rc == 0, f"ffmpeg failed on {filename}"
    print(f"[OK] Rendered {filename} ({duration:.2f}s, {n_frames}f)")
    return str(out_path), n_frames


# ── 1. Build Static Warped Card Templates (so per-frame animation is ultra-fast) ──
def build_card_templates():
    cards = {}

    # Card 01: Pas en vente flash ? Ma fihch remise ? (0.20s - 2.15s)
    c = make_glass_base(365, 195, radius=36)
    d = ImageDraw.Draw(c)
    d.ellipse((28, 32, 42, 46), fill=IRIS_ORANGE)
    d.text((54, 39), "PAS EN VENTE FLASH ?", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((28, 92), "Ma fihch remise ?", font=fnt(34, True), fill=WHITE, anchor="lm")
    d.text((28, 144), "Aucun souci · Chez Iris.ma", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
    cards["c01"] = warp_card_3d(c, tilt="left", amount=0.06)

    # Card 02: IRIS.MA Cadeau garanti (2.20s - 4.55s)
    c = make_glass_base(330, 215, radius=36)
    d = ImageDraw.Draw(c)
    d.text((28, 36), "OFFRE CADEAUX", font=fnt(17, True), fill=WHITE_MUTED, anchor="lm")
    d.rounded_rectangle((26, 60, 196, 108), radius=24, fill=IRIS_ORANGE)
    d.text((111, 84), "IRIS.MA", font=fnt(25, True), fill=WHITE, anchor="mm")
    d.text((28, 142), "Cadeau garanti", font=fnt(28, True), fill=WHITE, anchor="lm")
    d.text((28, 180), "On n'oublie personne", font=fnt(20, False), fill=IRIS_ORANGE_LT, anchor="lm")
    cards["c02"] = warp_card_3d(c, tilt="right", amount=0.065)

    # Card 03: Du 15 au 30 Novembre (4.80s - 6.25s)
    c = make_glass_base(365, 160, radius=34)
    d = ImageDraw.Draw(c)
    draw_icon_badge(d, 58, 80, "calendar", bg_col=IRIS_ORANGE, fg_col=WHITE, r=34)
    d.text((110, 54), "DU 15 AU 30 NOV", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((110, 98), "Offre Cadeaux", font=fnt(31, True), fill=WHITE, anchor="lm")
    cards["c03"] = warp_card_3d(c, tilt="left", amount=0.06)

    # Card 04: Palier 01 > 3 000 DH (6.30s - 7.95s)
    c = make_glass_base(330, 205, radius=34)
    d = ImageDraw.Draw(c)
    d.text((28, 34), "PALIER 01 · COMMANDE", font=fnt(16, True), fill=WHITE_MUTED, anchor="lm")
    d.text((28, 76), "Dès 3 000 DH", font=fnt(31, True), fill=WHITE, anchor="lm")
    d.text((28, 116), "d'achats sur iris.ma", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
    draw_icon_badge(d, 48, 164, "earphones", bg_col=IRIS_ORANGE, fg_col=WHITE, r=19)
    draw_icon_badge(d, 92, 164, "gift", bg_col=IRIS_ORANGE, fg_col=WHITE, r=19)
    d.text((126, 164), "FABOUR", font=fnt(26, True), fill=IRIS_ORANGE_LT, anchor="lm")
    cards["c04"] = warp_card_3d(c, tilt="right", amount=0.065)

    # Card 05: Écouteurs Energy Sistem (8.00s - 10.80s)
    c = make_glass_base(325, 200, radius=34)
    d = ImageDraw.Draw(c)
    d.ellipse((28, 32, 42, 46), fill=IRIS_ORANGE)
    d.text((52, 39), "Cadeau #1 Fabour", font=fnt(20, True), fill=WHITE, anchor="lm")
    d.text((28, 86), "Écouteurs", font=fnt(35, True), fill=WHITE, anchor="lm")
    d.text((28, 132), "Energy Sistem", font=fnt(26, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((28, 168), "Son & Micro intégrés", font=fnt(19, False), fill=WHITE_SOFT, anchor="lm")
    cards["c05"] = warp_card_3d(c, tilt="right", amount=0.055)

    # Card 06: Palier 02 > 7 000 DH (11.00s - 12.55s)
    c = make_glass_base(370, 160, radius=34)
    d = ImageDraw.Draw(c)
    draw_icon_badge(d, 58, 80, "bag", bg_col=IRIS_ORANGE, fg_col=WHITE, r=34)
    d.text((110, 54), "PALIER 02 · ACHATS", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((110, 98), "Plus de 7 000 DH", font=fnt(30, True), fill=WHITE, anchor="lm")
    cards["c06"] = warp_card_3d(c, tilt="left", amount=0.06)

    # Card 07: Sac Lenovo 16" (12.60s - 15.50s)
    c = make_glass_base(325, 210, radius=34)
    d = ImageDraw.Draw(c)
    d.ellipse((28, 34, 42, 48), fill=IRIS_ORANGE)
    d.text((52, 41), "Cadeau #2 Offert", font=fnt(20, True), fill=WHITE, anchor="lm")
    d.text((28, 90), "Sac Lenovo", font=fnt(35, True), fill=WHITE, anchor="lm")
    d.text((28, 138), "Format 16\"", font=fnt(30, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((28, 178), "2 bretelles · Confort", font=fnt(19, False), fill=WHITE_SOFT, anchor="lm")
    cards["c07"] = warp_card_3d(c, tilt="right", amount=0.065)

    # Card 09: Soundbliss Enceinte BT (17.40s - 19.05s)
    c = make_glass_base(325, 210, radius=34)
    d = ImageDraw.Draw(c)
    d.text((28, 36), "CADEAU #3 · OFFERT", font=fnt(17, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.rounded_rectangle((26, 60, 220, 108), radius=24, fill=IRIS_ORANGE)
    d.text((123, 84), "SOUNDBLISS", font=fnt(23, True), fill=WHITE, anchor="mm")
    d.text((28, 142), "Enceinte BT", font=fnt(32, True), fill=WHITE, anchor="lm")
    d.text((28, 180), "Mebrouk 3lik !", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
    cards["c09"] = warp_card_3d(c, tilt="right", amount=0.06)

    # Card 11: Stock Limité Kono Lwelin (23.95s - 25.75s)
    c = make_glass_base(335, 185, radius=34)
    d = ImageDraw.Draw(c)
    draw_icon_badge(d, 56, 76, "bolt", bg_col=IRIS_ORANGE, fg_col=WHITE, r=32)
    d.text((104, 48), "STOCK LIMITÉ", font=fnt(17, True), fill=IRIS_ORANGE_LT, anchor="lm")
    d.text((104, 88), "Kono lwelin", font=fnt(30, True), fill=WHITE, anchor="lm")
    d.text((104, 128), "Bali qbel ma ysali !", font=fnt(20, True), fill=IRIS_ORANGE_LT, anchor="lm")
    cards["c11"] = warp_card_3d(c, tilt="right", amount=0.065)

    return cards


def make_single_card_anim(card_img, x, y, tilt_dir="left"):
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        enter = ease_out(t_sec / 0.28)
        exit_a = ease_out((dur - t_sec) / 0.24)
        a = clamp(enter * exit_a)
        dx = (-28 if tilt_dir == "left" else 28) * (1.0 - enter)
        dy = 18 * (1.0 - enter) + math.sin(t_sec * 3.0) * 4.0
        paste_card_with_shadow(im, card_img, x + dx, y + dy, alpha=a)
        return im
    return _fn


def make_gauge_card_anim(x, y):
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        enter = ease_out(t_sec / 0.28)
        exit_a = ease_out((dur - t_sec) / 0.22)
        a = clamp(enter * exit_a)
        c1 = make_glass_base(310, 380, radius=38)
        d1 = ImageDraw.Draw(c1)
        rcx, rcy, rr = 155, 135, 78
        d1.ellipse((rcx - rr, rcy - rr, rcx + rr, rcy + rr), outline=(255, 255, 255, 55), width=11)
        ring_p = ease_out(min(1.0, t_sec / 0.95))
        end_ang = -90 + int(360 * ring_p)
        if end_ang > -88:
            d1.arc((rcx - rr, rcy - rr, rcx + rr, rcy + rr), -90, end_ang, fill=IRIS_ORANGE, width=11)
        draw_icon_badge(d1, rcx, rcy, "speaker", bg_col=IRIS_ORANGE, fg_col=WHITE, r=38)
        val_k = round(15 * ring_p)
        d1.text((rcx, 270), f">{val_k} 000 DH", font=fnt(36, True), fill=WHITE, anchor="mm")
        d1.text((rcx, 320), "Palier 03 · Cadeau Max", font=fnt(19, False), fill=WHITE_SOFT, anchor="mm")
        w1 = warp_card_3d(c1, tilt="left", amount=0.065)
        paste_card_with_shadow(im, w1, x - (1 - enter) * 24, y + (1 - enter) * 20, alpha=a)
        return im
    return _fn


def make_carousel_anim():
    items = [
        ("earphones", "> 3 000 DH",  "Écouteurs"),
        ("bag",       "> 7 000 DH",  "Sac 16\""),
        ("speaker",   "> 15 000 DH", "Enceinte"),
    ]
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        enter = ease_out(t_sec / 0.28)
        exit_a = ease_out((dur - t_sec) / 0.24)
        master_a = clamp(enter * exit_a)
        hover = math.sin(t_sec * 2.8) * 4.0

        if t_sec < 1.30:
            focus = 0.0
        elif t_sec < 1.70:
            focus = ease_in_out((t_sec - 1.30) / 0.40)
        elif t_sec < 2.70:
            focus = 1.0
        elif t_sec < 3.10:
            focus = 1.0 + ease_in_out((t_sec - 2.70) / 0.40)
        else:
            focus = 2.0

        order = sorted(range(3), key=lambda idx: -abs(idx - focus))
        for idx in order:
            icon_k, thresh_txt, title_txt = items[idx]
            rel = idx - focus
            if rel < -1.5: rel += 3.0
            if rel > 1.5:  rel -= 3.0
            closeness = clamp(1.0 - abs(rel))
            is_active = closeness > 0.65

            cw = round(250 + 80 * closeness)
            ch = round(250 + 80 * closeness)
            cx = round(W // 2 + rel * 330)
            cy = round(1475 - 35 * closeness + hover * (0.5 if is_active else -0.5))

            card = make_glass_base(cw, ch, radius=42, orange_mode=is_active)
            cd = ImageDraw.Draw(card)
            ir = round(40 + 12 * closeness)
            icx, icy = cw // 2, round(ch * 0.36)
            if is_active:
                draw_icon_badge(cd, icx, icy, icon_k, bg_col=WHITE, fg_col=IRIS_ORANGE, r=ir)
            else:
                draw_icon_badge(cd, icx, icy, icon_k, bg_col=(255, 255, 255, 45), fg_col=WHITE, r=ir)
            cd.text((cw // 2, round(ch * 0.68)), title_txt, font=fnt(round(27 + 11 * closeness), True), fill=WHITE, anchor="mm")
            cd.text((cw // 2, round(ch * 0.85)), thresh_txt, font=fnt(round(19 + 6 * closeness), True), fill=WHITE if is_active else IRIS_ORANGE_LT, anchor="mm")
            paste_card_with_shadow(im, card, cx - cw // 2, cy - ch // 2, alpha=master_a)
        return im
    return _fn


def make_bento_anim():
    cols = [
        ("earphones", "> 3 000 DH",  "Écouteurs Energy"),
        ("bag",       "> 7 000 DH",  "Sac Lenovo 16\""),
        ("speaker",   "> 15 000 DH", "Enceinte BT"),
    ]
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        enter = ease_out(t_sec / 0.28)
        exit_a = ease_out((dur - t_sec) / 0.22)
        a = clamp(enter * exit_a)
        bento_w, bento_h = 996, 350
        bento = make_glass_base(bento_w, bento_h, radius=42)
        bd = ImageDraw.Draw(bento)
        bd.text((42, 46), "iris.ma · Vos 3 paliers cadeaux", font=fnt(30, True), fill=WHITE, anchor="lm")
        bd.rounded_rectangle((720, 22, 956, 70), radius=24, fill=(255, 138, 22, 65), outline=IRIS_ORANGE, width=2)
        bd.ellipse((744, 39, 758, 53), fill=IRIS_ORANGE)
        bd.text((850, 46), "15 - 30 Nov", font=fnt(21, True), fill=WHITE, anchor="mm")

        for idx, (ic, th, nm) in enumerate(cols):
            tx = 30 + idx * 318
            ty = 90
            tw, th_box = 300, 232
            bd.rounded_rectangle((tx, ty, tx + tw, ty + th_box), radius=28, fill=(255, 255, 255, 28), outline=(255, 255, 255, 70), width=2)
            draw_icon_badge(bd, tx + 46, ty + 50, ic, bg_col=IRIS_ORANGE, fg_col=WHITE, r=25)
            bd.text((tx + 86, ty + 50), "OFFERT", font=fnt(19, True), fill=IRIS_ORANGE_LT, anchor="lm")
            bd.text((tx + 26, ty + 120), th, font=fnt(33, True), fill=WHITE, anchor="lm")
            bd.text((tx + 26, ty + 164), nm, font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
            bx1, by, bx2 = tx + 26, ty + 202, tx + tw - 26
            bd.rounded_rectangle((bx1, by - 5, bx2, by + 5), radius=5, fill=(255, 255, 255, 55))
            bar_p = ease_out((t_sec - 0.15 - idx * 0.12) / 0.55)
            if bar_p > 0.02:
                bd.rounded_rectangle((bx1, by - 5, bx1 + round((bx2 - bx1) * bar_p), by + 5), radius=5, fill=IRIS_ORANGE)

        paste_card_with_shadow(im, bento, (W - bento_w) // 2, 1400 + (1 - enter) * 28, alpha=a)
        return im
    return _fn


def make_island_anim(title, num, t0_global):
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_dynamic_island(im, title, num, t0_global + t_sec)
        return im
    return _fn


def make_title_anim(line1, line2, y_center):
    def _fn(t_sec, dur):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        enter = ease_out(t_sec / 0.25)
        exit_a = ease_out((dur - t_sec) / 0.22)
        draw_center_impact_text(im, line1, line2, y_center, enter * exit_a)
        return im
    return _fn


def main():
    cards = build_card_templates()

    # ── Track V2: 6 Separate Dynamic Island Clips ─────────────────────────────
    ISLAND_CLIPS = [
        ("Island_01_Black_November.mov", 4.45, 0.15,  make_island_anim("Black November",    "01", 0.15)),
        ("Island_02_Palier_3000DH.mov",  6.10, 4.75,  make_island_anim("Palier 3 000 DH",   "02", 4.75)),
        ("Island_03_Palier_7000DH.mov",  4.55, 11.00, make_island_anim("Palier 7 000 DH",   "03", 11.00)),
        ("Island_04_Palier_15000DH.mov", 3.30, 15.75, make_island_anim("Palier 15 000 DH",  "04", 15.75)),
        ("Island_05_Trois_Paliers.mov",  4.50, 19.20, make_island_anim("3 Paliers Cadeaux", "05", 19.20)),
        ("Island_06_Offre_Limitee.mov",  3.90, 23.95, make_island_anim("Offre Limitée",     "06", 23.95)),
    ]

    # ── Track V3: 11 Separate Spatial Glass Card Clips (1 Card at a time!) ────
    CARD_CLIPS = [
        ("Card_01_Pas_De_Remise.mov",      1.95, 0.20,  make_single_card_anim(cards["c01"], 24,  210, "left")),
        ("Card_02_Cadeau_Garanti.mov",     2.35, 2.20,  make_single_card_anim(cards["c02"], 700, 490, "right")),
        ("Card_03_Dates_15_30_Nov.mov",    1.45, 4.80,  make_single_card_anim(cards["c03"], 24,  210, "left")),
        ("Card_04_Palier1_3000DH.mov",     1.65, 6.30,  make_single_card_anim(cards["c04"], 695, 460, "right")),
        ("Card_05_Ecouteurs_Energy.mov",   2.80, 8.00,  make_single_card_anim(cards["c05"], 695, 760, "right")),
        ("Card_06_Palier2_7000DH.mov",     1.55, 11.00, make_single_card_anim(cards["c06"], 24,  210, "left")),
        ("Card_07_Sac_Lenovo_16.mov",      2.90, 12.60, make_single_card_anim(cards["c07"], 695, 470, "right")),
        ("Card_08_Gauge_15000DH.mov",      1.60, 15.75, make_gauge_card_anim(24, 860)),
        ("Card_09_Speaker_Soundbliss.mov", 1.65, 17.40, make_single_card_anim(cards["c09"], 695, 470, "right")),
        ("Card_10_Carousel_3_Paliers.mov", 4.40, 19.25, make_carousel_anim()),
        ("Card_11_Stock_Limite.mov",       1.80, 23.95, make_single_card_anim(cards["c11"], 690, 470, "right")),
        ("Card_12_Bento_3_Paliers.mov",    2.05, 25.80, make_bento_anim()),
    ]

    # ── Track V4: 6 Separate 2-Line Impact Title Clips ────────────────────────
    TITLE_CLIPS = [
        ("Title_01_On_Noublie_Personne.mov", 2.25, 2.25,  make_title_anim("ON N'OUBLIE",     "PERSONNE",      1380)),
        ("Title_02_Ecouteurs_Fabour.mov",    2.70, 8.05,  make_title_anim("ÉCOUTEURS",       "FABOUR",        1370)),
        ("Title_03_Sac_Lenovo_16.mov",       2.75, 12.65, make_title_anim("SAC LENOVO 16\"", "AYWELLI DYALK", 1420)),
        ("Title_04_Enceinte_Bluetooth.mov",  2.65, 16.30, make_title_anim("ENCEINTE",        "BLUETOOTH",     1330)),
        ("Title_05_3_Paliers_3_Cadeaux.mov", 3.10, 19.35, make_title_anim("3 PALIERS",       "3 CADEAUX",     1090)),
        ("Title_06_Offre_Limitee.mov",       1.75, 24.00, make_title_anim("DU 15 AU 30 NOV", "OFFRE LIMITÉE", 1215)),
    ]

    for fname, dur, st, fn in ISLAND_CLIPS + CARD_CLIPS + TITLE_CLIPS:
        render_clip_to_mov(fname, dur, fn)

    print("[ALL RENDERED] 24 modular clips ready!")

if __name__ == "__main__":
    main()

