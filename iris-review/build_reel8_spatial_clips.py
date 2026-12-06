"""
build_reel8_spatial_clips.py
============================
Generates 35 Voice-Synced, Butter-Smooth, Face-Safe Apple VisionOS Spatial Glass clips
for `REEL 8 : 5 choses qu'on oublie (PC Portable)` (`Untitled Project 159` -> `Timeline 1` @ 23.976fps).
- Face-safe upper corners (y=165) & lower-desk titles (y=1560)
- Silky quintic/cubic easing + subtle 96%->100% scale-in + gentle hover
- Synced to V1 Whip & Smooth Cut transitions
- Ends with a centered Iris.ma VisionOS Brand Outro Card
"""

from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT, WHITE_MUTED,
    ISLAND_BG, GLASS_RIM_ORANGE,
    fnt, fit_fnt_width, clamp,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
    draw_center_impact_text, draw_icon_badge,
)

FPS = 24000.0 / 1001.0
OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel8_spatial_clips")
OUT.mkdir(parents=True, exist_ok=True)


def ease_out_quint(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 5


def ease_in_out_cubic(x):
    x = clamp(x)
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def render_clip(name, duration, start_sec, track_idx, draw_fn):
    out_path = OUT / f"{name}.mov"
    n_frames = max(1, round(duration * FPS))
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", f"{W}x{H}", "-framerate", "24000/1001",
        "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
        str(out_path),
    ]
    print(f"[V{track_idx}] Rendering {name}.mov ({n_frames}f / {duration:.2f}s @ {start_sec:.2f}s)...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    enter_dur = min(0.68, duration * 0.32)
    exit_dur = min(0.46, duration * 0.24)
    for f in range(n_frames):
        t_sec = f / FPS
        t_glob = start_sec + t_sec
        enter = ease_out_quint(t_sec / enter_dur)
        exit_a = ease_in_out_cubic((duration - t_sec) / exit_dur)
        alpha = clamp(enter * exit_a)
        hover = math.sin(t_glob * 1.15) * 2.5

        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_fn(im, t_sec, duration, t_glob, enter, exit_a, alpha, hover)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {name}")
    return (f"{name}.mov", duration, start_sec, track_idx)


def draw_smooth_dynamic_island(frame, chapter_title, chapter_num, t_global):
    iw, ih = 440, 64
    ix = (W - iw) // 2
    iy = 68
    island = Image.new("RGBA", (iw * 2, ih * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(island)
    d.rounded_rectangle((2, 2, iw * 2 - 3, ih * 2 - 3), radius=ih, fill=ISLAND_BG, outline=GLASS_RIM_ORANGE, width=3)

    cx, cy, cr = 66, ih, 40
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=IRIS_ORANGE)
    for k, bh in enumerate((16, 28, 20, 26, 14)):
        bx = cx - 16 + k * 8
        d.rounded_rectangle((bx - 2, cy - bh // 2, bx + 2, cy + bh // 2), radius=2, fill=WHITE)

    f_title = fit_fnt_width(d, chapter_title, 38, 500, True, 26)
    d.text((126, cy), chapter_title, font=f_title, fill=WHITE, anchor="lm")
    tw = d.textbbox((0, 0), chapter_title, font=f_title)[2]
    d.text((126 + tw + 16, cy + 2), chapter_num, font=fnt(32, False), fill=IRIS_ORANGE_LT, anchor="lm")

    eq_x0 = iw * 2 - 116
    for k in range(6):
        bh = int(16 + 22 * abs(math.sin(t_global * 4.0 + k * 0.8)))
        bx = eq_x0 + k * 14
        d.rounded_rectangle((bx, cy - bh // 2, bx + 6, cy + bh // 2), radius=3, fill=IRIS_ORANGE_LT)

    island_sm = island.resize((iw, ih), Image.Resampling.LANCZOS)
    frame.alpha_composite(island_sm, (ix, iy))


def paste_scaled_card(im, warped, x, y, enter, exit_a, alpha, hover, tilt):
    # Subtle 96% -> 100% scale-in + gentle 12px glide for butter-smooth VisionOS feel
    scale = 0.96 + 0.04 * enter
    if scale < 0.999:
        nw = max(1, round(warped.width * scale))
        nh = max(1, round(warped.height * scale))
        c_img = warped.resize((nw, nh), Image.Resampling.LANCZOS)
        ox = x + (warped.width - nw) * 0.5
        oy = y + (warped.height - nh) * 0.5
    else:
        c_img = warped
        ox, oy = x, y
    dx = (1.0 - enter) * (-12 if tilt == "left" else 12)
    dy = (1.0 - enter) * 14 + (1.0 - exit_a) * -8 + (hover if tilt == "left" else -hover)
    paste_card_with_shadow(im, c_img, ox + dx, oy + dy, alpha=alpha)


def make_card_anim(build_card_fn, x, y, tilt="left", amount=0.055):
    warped = warp_card_3d(build_card_fn(), tilt=tilt, amount=amount)

    def _fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        paste_scaled_card(im, warped, x, y, enter, exit_a, alpha, hover, tilt)
    return _fn


def make_left_card_fn(eyebrow, title, sub, badge="bolt", orange=False):
    cw, ch = 325, 176
    def _builder():
        c = make_glass_base(cw, ch, radius=32, orange_mode=orange)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange else IRIS_ORANGE_LT
        sub_col = WHITE if orange else WHITE_SOFT
        draw_icon_badge(
            d, 48, 56, badge,
            bg_col=WHITE if orange else IRIS_ORANGE,
            fg_col=IRIS_ORANGE if orange else WHITE,
            r=24,
        )
        d.text((84, 40), eyebrow, font=fit_fnt_width(d, eyebrow, 15, 215, True, 11), fill=tag_col, anchor="lm")
        d.text((84, 72), title, font=fit_fnt_width(d, title, 24, 215, True, 16), fill=WHITE, anchor="lm")
        d.text((24, 130), sub, font=fit_fnt_width(d, sub, 17, 276, False, 13), fill=sub_col, anchor="lm")
        return c
    return make_card_anim(_builder, x=28, y=165, tilt="left", amount=0.055)


def make_right_card_fn(pill, title, sub, orange=False, progress=None):
    cw, ch = 325, 176
    if progress is None:
        def _builder():
            c = make_glass_base(cw, ch, radius=32, orange_mode=orange)
            d = ImageDraw.Draw(c)
            tag_col = WHITE_SOFT if orange else IRIS_ORANGE_LT
            d.rounded_rectangle((22, 22, 184, 54), radius=16, fill=WHITE if orange else IRIS_ORANGE)
            d.text((103, 38), pill, font=fit_fnt_width(d, pill, 16, 142, True, 12), fill=IRIS_ORANGE if orange else WHITE, anchor="mm")
            d.text((24, 94), title, font=fit_fnt_width(d, title, 25, 276, True, 17), fill=WHITE, anchor="lm")
            d.text((24, 134), sub, font=fit_fnt_width(d, sub, 17, 276, False, 13), fill=tag_col, anchor="lm")
            return c
        return make_card_anim(_builder, x=W - cw - 28, y=165, tilt="right", amount=0.055)

    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        c = make_glass_base(cw, ch, radius=32, orange_mode=orange)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange else IRIS_ORANGE_LT
        d.rounded_rectangle((22, 18, 184, 48), radius=15, fill=WHITE if orange else IRIS_ORANGE)
        d.text((103, 33), pill, font=fit_fnt_width(d, pill, 15, 142, True, 12), fill=IRIS_ORANGE if orange else WHITE, anchor="mm")
        d.text((24, 80), title, font=fit_fnt_width(d, title, 25, 276, True, 17), fill=WHITE, anchor="lm")
        d.text((24, 114), sub, font=fit_fnt_width(d, sub, 17, 276, False, 13), fill=tag_col, anchor="lm")
        bx0, by0, bw, bh = 24, 144, 276, 10
        d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=5, fill=(255, 255, 255, 45))
        fill_w = max(10, int(bw * clamp(progress * ease_out_quint(t_sec / min(1.0, dur * 0.65)))))
        d.rounded_rectangle((bx0, by0, bx0 + fill_w, by0 + bh), radius=5, fill=IRIS_ORANGE_LT)
        warped = warp_card_3d(c, tilt="right", amount=0.055)
        paste_scaled_card(im, warped, W - cw - 28, 165, enter, exit_a, alpha, hover, "right")
    return draw_fn


def make_outro_card_fn():
    cw, ch = 700, 210
    def _builder():
        c = make_glass_base(cw, ch, radius=38, orange_mode=False)
        d = ImageDraw.Draw(c)
        draw_icon_badge(d, 74, 72, "check", bg_col=IRIS_ORANGE, fg_col=WHITE, r=30)
        d.text((124, 52), "IRIS.MA · L'EXPERT TECH", font=fnt(20, True), fill=IRIS_ORANGE_LT, anchor="lm")
        d.text((124, 90), "Complète ton setup dès le Jour 1", font=fit_fnt_width(d, "Complète ton setup dès le Jour 1", 32, 540, True, 22), fill=WHITE, anchor="lm")
        d.rounded_rectangle((44, 134, cw - 44, 184), radius=25, fill=IRIS_ORANGE)
        d.text((cw // 2, 159), "DISPONIBLE EN MAGASIN & SUR IRIS.MA", font=fit_fnt_width(d, "DISPONIBLE EN MAGASIN & SUR IRIS.MA", 21, 560, True, 16), fill=WHITE, anchor="mm")
        return c

    card = _builder()
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        scale = 0.94 + 0.06 * enter
        nw = max(1, round(card.width * scale))
        nh = max(1, round(card.height * scale))
        c_img = card.resize((nw, nh), Image.Resampling.LANCZOS)
        x = (W - nw) // 2
        y = int(1460 + (1.0 - enter) * 20 + hover * 0.6)
        paste_card_with_shadow(im, c_img, x, y, alpha=alpha)
    return draw_fn


def make_title_fn(line1, line2, y=1560):
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        slide_y = int(y + (1.0 - enter) * 16)
        draw_center_impact_text(im, line1, line2, slide_y, alpha)
    return draw_fn


def main():
    clips = []

    # ── Track V3: 7 Dynamic Islands (aligned to V1 Whip @ 4.59s & Smooth Cut @ 24.44s) ──
    islands = [
        ("Island_01_Nouveau_PC",    0.00,  4.45, "Nouveau PC",      "01"),
        ("Island_02_Cartable",      4.59, 12.50, "01 · Cartable",   "02"),
        ("Island_03_Hub_USB",      12.60, 18.88, "02 · Hub USB-C",  "03"),
        ("Island_04_Support_PC",   18.98, 24.30, "03 · Support PC", "04"),
        ("Island_05_Souris_Pro",   24.44, 28.97, "04 · Souris Pro", "05"),
        ("Island_06_Casque_Audio", 29.07, 35.19, "05 · Casque",     "06"),
        ("Island_07_Setup_Complet",35.29, 42.67, "Setup Complet",   "07"),
    ]
    for name, s, e, title, num in islands:
        def _isl(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover, _t=title, _n=num):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_smooth_dynamic_island(lay, _t, _n, t_glob)
            if alpha < 0.999:
                r, g, b, a = lay.split()
                a = a.point(lambda p: int(p * alpha))
                lay = Image.merge("RGBA", (r, g, b, a))
            im.alpha_composite(lay)
        clips.append(render_clip(name, e - s, s, 3, _isl))

    # ── Track V4: 7 Primary Left 3D Spatial Glass Cards (Face-Safe Top-Left y=165) ──
    left_cards = [
        ("Card_00_Hook_PC",              0.00,  4.45, "NOUVEAU PC PORTABLE",    "5 Choses Oubliées",  "L'essentiel dès le 1er jour",             "bolt",      False),
        ("Card_01_Pochette_Risque",      4.59, 12.50, "CHOSE N°1 · PROTECTION", "Pochette = Risque",  "PC à 5 chiffres à protéger",              "bag",       False),
        ("Card_02_Hub_Branchements",    12.60, 18.88, "CHOSE N°2 · CONNECTIQUE","Hub USB-C Pro",      "Fini le manque de ports",                 "bolt",      False),
        ("Card_03_Support_Ergonomie",   18.98, 24.30, "CHOSE N°3 · ERGONOMIE",  "Support PC",         "Semble simple au début",                  "bolt",      False),
        ("Card_04_Souris_Indispensable",24.44, 28.97, "CHOSE N°4 · PRODUCTIVITÉ","Vraie Souris",      "Indispensable au quotidien",              "bolt",      False),
        ("Card_05_Casque_Visio",        29.07, 35.19, "CHOSE N°5 · AUDIO",      "Casque Pro",         "Incontournable en visio",                 "earphones", True),
        ("Card_06_Checklist_5_Items",   35.29, 39.80, "IRIS.MA · SETUP COMPLET","5/5 Équipements",    "Cartable · Hub · Support · Souris · Casque","check",   True),
    ]
    for name, s, e, eye, tit, sub, bdg, org in left_cards:
        clips.append(render_clip(name, e - s, s, 4, make_left_card_fn(eye, tit, sub, bdg, org)))

    # ── Track V5: 6 Companion Right Cards (Top-Right y=165) + 1 Brand Outro Card ──
    right_cards = [
        ("Card_01b_Cartable_Securite",  8.50, 12.50, "SOLUTION N°1",  "Vrai Cartable",    "Zéro stress, esprit tranquille", True,  None),
        ("Card_02b_Hub_5_Appareils",   15.93, 18.88, "5 APPAREILS",   "Charge & Data",    "En un seul branchement",         True,  None),
        ("Card_03b_Support_Valeur",    21.80, 24.30, "CONFORT +100%", "Tu vas l'adorer",  "Dès le premier essai",           False, 0.95),
        ("Card_04b_Trackpad_Limite",   26.70, 28.97, "TRACKPAD",      "Juste pour Excel", "Passe à la vraie souris",        False, None),
        ("Card_05b_Last_Minute",       31.30, 35.19, "LAST MINUTE",   "Réunions Express", "Toujours prêt à parler",         False, None),
        ("Card_06b_Conseil_Ami",       37.60, 39.80, "CONSEIL D'AMI", "Dès le Jour 1",    "Tu t'en souviendras",            False, 1.00),
    ]
    for name, s, e, pill, tit, sub, org, prog in right_cards:
        clips.append(render_clip(name, e - s, s, 5, make_right_card_fn(pill, tit, sub, org, prog)))

    # Brand Outro End-Card (39.80s .. 42.67s on V5)
    clips.append(render_clip("Card_07_Outro_Iris", 42.67 - 39.80, 39.80, 5, make_outro_card_fn()))

    # ── Track V6: 14 Voice-Synced 2-Line Impact Titles (Lower Safe Zone y=1560) ──
    titles = [
        ("Title_00_Hook_A",        0.00,  2.20, "KHDITI PC PORTABLE",  "JDID ?"),
        ("Title_00_Hook_B",        2.20,  4.45, "AJI NGOULEK",         "L'HAQIQA"),
        ("Title_01_A_Pochette",    4.59,  8.50, "PC B 5 D L'ARQAM",    "F POCHETTE ?"),
        ("Title_01_B_Cartable",    8.50, 12.50, "KHOUD CARTABLE",      "BAL HANI"),
        ("Title_02_A_Branchements",12.60, 15.93, "QOWAT LES",           "BRANCHEMENTS"),
        ("Title_02_B_Hub5",       15.93, 18.88, "HUB USB-C",           "5 APPAREILS F DEQQA"),
        ("Title_03_A_Support",    18.98, 21.80, "SUPPORT PC",          "GHIR ACCESSOIRE ?"),
        ("Title_03_B_Qimto",      21.80, 24.30, "NHAR TJRBO",          "T3REF QIMTO"),
        ("Title_04_A_Souris",     24.44, 26.70, "LA SOURIS",           "WALA BODDA MENHA"),
        ("Title_04_B_Trackpad",   26.70, 28.97, "TRACKPAD GHIR",       "L'QRAYA W L'EXCEL"),
        ("Title_05_A_Casque",     29.07, 31.30, "L'CASQUE",            "INCONTOURNABLE"),
        ("Title_05_B_Reunions",   31.30, 35.19, "LES RÉUNIONS",        "MA KAY3ELMOUCH"),
        ("Title_06_A_KounDki",    35.29, 37.60, "KOUN DKI",            "KMMEL L'SETUP"),
        ("Title_06_B_Nasi7a",     37.60, 39.80, "NASI7A D SADI9",      "MEN NHAR LOWEL"),
    ]
    for name, s, e, l1, l2 in titles:
        clips.append(render_clip(name, e - s, s, 6, make_title_fn(l1, l2)))

    print(f"All {len(clips)} face-safe, silky-smooth Spatial Glass clips rendered to {OUT}!")


if __name__ == "__main__":
    main()
