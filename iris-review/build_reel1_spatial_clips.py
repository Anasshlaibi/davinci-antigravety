"""
build_reel1_spatial_clips.py
============================
Generates 31 Voice-Synced, Smooth, Individually Movable Apple VisionOS Spatial Glass clips
for `REEL 1 : L'Expert Son` (`Timeline 1`) in DaVinci Resolve (`iris v2`), with ALL text,
3D perspective glass cards, Dynamic Islands, and auto-fitted 2-Line Impact Titles rendered
directly so every text element is 100% visible and never clipped or zoomed!
"""

from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H, FPS,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT, WHITE_MUTED,
    ISLAND_BG, GLASS_RIM_ORANGE,
    fnt, fit_fnt_width, clamp,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
    draw_center_impact_text, draw_icon_badge,
)

OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel1_spatial_clips")
OUT.mkdir(parents=True, exist_ok=True)


def ease_out_quart(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 4


def ease_in_out_sine(x):
    x = clamp(x)
    return 0.5 * (1.0 - math.cos(math.pi * x))


def render_clip(name, duration, start_sec, track_idx, draw_fn):
    out_path = OUT / f"{name}.mov"
    n_frames = max(1, round(duration * FPS))
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", f"{W}x{H}", "-framerate", str(FPS),
        "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
        str(out_path),
    ]
    print(f"[V{track_idx}] Rendering {name}.mov ({n_frames}f / {duration:.2f}s @ {start_sec:.2f}s)...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    enter_dur = min(0.50, duration * 0.28)
    exit_dur = min(0.35, duration * 0.22)
    for f in range(n_frames):
        t_sec = f / FPS
        t_glob = start_sec + t_sec
        enter = ease_out_quart(t_sec / enter_dur)
        exit_a = ease_in_out_sine((duration - t_sec) / exit_dur)
        alpha = clamp(enter * exit_a)
        hover = math.sin(t_glob * 1.40) * 4.0

        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_fn(im, t_sec, duration, t_glob, enter, exit_a, alpha, hover)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {name}")
    return (f"{name}.mov", duration, start_sec, track_idx)


# ── Track V2: Slow, Smooth Dynamic Island Builder ─────────────────────────────
def draw_smooth_dynamic_island(frame, chapter_title, chapter_num, t_global):
    iw, ih = 450, 68
    ix = (W - iw) // 2
    iy = 72
    island = Image.new("RGBA", (iw * 2, ih * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(island)
    d.rounded_rectangle((2, 2, iw * 2 - 3, ih * 2 - 3), radius=ih, fill=ISLAND_BG, outline=GLASS_RIM_ORANGE, width=3)

    cx, cy, cr = 68, ih, 42
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=IRIS_ORANGE)
    for k, bh in enumerate((16, 28, 20, 26, 14)):
        bx = cx - 16 + k * 8
        d.rounded_rectangle((bx - 2, cy - bh // 2, bx + 2, cy + bh // 2), radius=2, fill=WHITE)

    f_title = fit_fnt_width(d, chapter_title, 40, 520, True, 28)
    d.text((132, cy), chapter_title, font=f_title, fill=WHITE, anchor="lm")
    tw = d.textbbox((0, 0), chapter_title, font=f_title)[2]
    d.text((132 + tw + 16, cy + 2), chapter_num, font=fnt(34, False), fill=IRIS_ORANGE_LT, anchor="lm")

    eq_x0 = iw * 2 - 118
    for b in range(6):
        phase = t_global * 5.0 + b * 0.95
        amp = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(phase) * math.cos(phase * 0.65))
        bh = round(14 + 32 * amp)
        bx = eq_x0 + b * 15
        d.rounded_rectangle((bx, cy - bh // 2, bx + 8, cy + bh // 2), radius=4, fill=IRIS_ORANGE)

    island_1x = island.resize((iw, ih), Image.Resampling.LANCZOS)
    paste_card_with_shadow(frame, island_1x, ix, iy, alpha=1.0)


def make_island_anim(title, num):
    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_smooth_dynamic_island(tmp, title, num, t_glob)
        if a < 0.999:
            tmp.putalpha(tmp.getchannel("A").point(lambda v: round(v * a)))
        dy = round((1.0 - enter) * -22)
        im.alpha_composite(tmp, (0, dy))
    return _fn


# ── Tracks V3 & V4: Slow, Smooth 3D-Warped Glass Card Builders ────────────────
def make_card_anim(build_card_fn, x, y, tilt="left", amount=0.06):
    warped = warp_card_3d(build_card_fn(), tilt=tilt, amount=amount)

    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        dx = (1.0 - enter) * (-18 if tilt == "left" else 18)
        dy = (1.0 - enter) * 34 + (1.0 - exit_a) * -14 + (hover if tilt == "left" else -hover)
        paste_card_with_shadow(im, warped, x + dx, y + dy, alpha=a)
    return _fn


def build_std_card(tag, title, sub, icon=None, pill_text=None, orange_mode=False):
    def _builder():
        c = make_glass_base(365, 200, radius=36, orange_mode=orange_mode)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange_mode else IRIS_ORANGE_LT
        sub_col = WHITE if orange_mode else WHITE_SOFT
        if pill_text:
            d.text((28, 34), tag, font=fit_fnt_width(d, tag, 16, 310, True, 12), fill=WHITE_MUTED, anchor="lm")
            d.rounded_rectangle((26, 56, 196, 100), radius=22, fill=WHITE if orange_mode else IRIS_ORANGE)
            d.text((111, 78), pill_text, font=fit_fnt_width(d, pill_text, 21, 150, True, 14), fill=IRIS_ORANGE if orange_mode else WHITE, anchor="mm")
            d.text((28, 134), title, font=fit_fnt_width(d, title, 27, 310, True, 18), fill=WHITE, anchor="lm")
            d.text((28, 170), sub, font=fit_fnt_width(d, sub, 19, 310, False, 14), fill=tag_col, anchor="lm")
        elif icon:
            draw_icon_badge(
                d, 56, 64, icon,
                bg_col=WHITE if orange_mode else IRIS_ORANGE,
                fg_col=IRIS_ORANGE if orange_mode else WHITE,
                r=28,
            )
            d.text((98, 46), tag, font=fit_fnt_width(d, tag, 17, 240, True, 12), fill=tag_col, anchor="lm")
            d.text((98, 82), title, font=fit_fnt_width(d, title, 27, 240, True, 18), fill=WHITE, anchor="lm")
            d.text((28, 148), sub, font=fit_fnt_width(d, sub, 19, 310, False, 14), fill=sub_col, anchor="lm")
        else:
            d.ellipse((28, 32, 42, 46), fill=WHITE if orange_mode else IRIS_ORANGE)
            d.text((54, 39), tag, font=fit_fnt_width(d, tag, 18, 285, True, 12), fill=tag_col, anchor="lm")
            d.text((28, 92), title, font=fit_fnt_width(d, title, 31, 310, True, 18), fill=WHITE, anchor="lm")
            d.text((28, 146), sub, font=fit_fnt_width(d, sub, 19, 310, False, 14), fill=sub_col, anchor="lm")
        return c
    return _builder


def make_gauge_2sec_anim(x, y):
    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        c1 = make_glass_base(325, 295, radius=36)
        d1 = ImageDraw.Draw(c1)
        cx, cy, cr = 162, 110, 62
        d1.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), outline=(255, 255, 255, 55), width=10)
        prog = ease_out_quart(min(1.0, t_sec / 0.95))
        d1.arc((cx - cr, cy - cr, cx + cr, cy + cr), -90, -90 + int(340 * prog), fill=IRIS_ORANGE, width=11)
        draw_icon_badge(d1, cx, cy, "bolt", bg_col=IRIS_ORANGE, fg_col=WHITE, r=28)
        d1.text((162, 206), "En 2 Secondes", font=fnt(29, True), fill=WHITE, anchor="mm")
        d1.text((162, 248), "L'public yqder yzappi !", font=fnt(20, False), fill=IRIS_ORANGE_LT, anchor="mm")
        w1 = warp_card_3d(c1, tilt="right", amount=0.065)
        dx = (1.0 - enter) * 18
        dy = (1.0 - enter) * 34 - hover
        paste_card_with_shadow(im, w1, x + dx, y + dy, alpha=a)
    return _fn


def make_carousel_setups_anim():
    items = [
        ("bolt",      "Niveau 1", "Micro Sans Fil"),
        ("earphones", "Niveau 2", "Son Podcast"),
        ("speaker",   "Niveau 3", "Studio Pro"),
    ]

    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        active_pos = 1.0 + 0.14 * math.sin(t_sec * 1.25)
        slots = []
        for idx, (icon_kind, title_txt, sub_txt) in enumerate(items):
            rel = idx - active_pos
            dist = abs(rel)
            scale = clamp(1.06 - 0.20 * dist, 0.78, 1.06)
            slots.append((dist, idx, rel, scale, icon_kind, title_txt, sub_txt))
        slots.sort(reverse=True)

        for dist, idx, rel, scale, icon_kind, title_txt, sub_txt in slots:
            is_center = dist < 0.45
            cw = round(265 * scale)
            ch = round(290 * scale)
            card = make_glass_base(cw, ch, radius=round(38 * scale), orange_mode=is_center)
            cd = ImageDraw.Draw(card)

            ib_r = round(40 * scale)
            if is_center:
                draw_icon_badge(cd, cw // 2, round(84 * scale), icon_kind, bg_col=WHITE, fg_col=IRIS_ORANGE, r=ib_r)
                cd.text((cw // 2, round(178 * scale)), title_txt, font=fnt(31 * scale, True), fill=WHITE, anchor="mm")
                cd.text((cw // 2, round(226 * scale)), sub_txt, font=fnt(22 * scale, True), fill=WHITE_SOFT, anchor="mm")
            else:
                draw_icon_badge(cd, cw // 2, round(84 * scale), icon_kind, bg_col=(255, 255, 255, 42), fg_col=WHITE, r=ib_r)
                cd.text((cw // 2, round(178 * scale)), title_txt, font=fnt(28 * scale, True), fill=WHITE, anchor="mm")
                cd.text((cw // 2, round(226 * scale)), sub_txt, font=fnt(20 * scale, False), fill=IRIS_ORANGE_LT, anchor="mm")

            cx = round(W // 2 + rel * 285 - cw // 2)
            cy = round(1475 + dist * 34 - ch // 2 + (1 - enter) * 42)
            paste_card_with_shadow(im, card, cx, cy, alpha=a * clamp(1.0 - dist * 0.15))
    return _fn


# ── Track V5: Auto-Fitted 2-Line Impact Title Builder ─────────────────────────
def make_title_anim(line1, line2, y_center=1370):
    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        draw_center_impact_text(im, line1, line2, y_center, a)
    return _fn


def main():
    jobs = [
        # ── TRACK V2: 6 Separate Dynamic Island Chapter Clips ──
        ("Island_01_Qualite_Audio",     6.80,  0.00, 2, make_island_anim("Qualité Audio",      "01")),
        ("Island_02_Setups_Iris",       5.16,  6.80, 2, make_island_anim("Chez Iris.ma",       "02")),
        ("Island_03_Niveau1_Debutant",  7.08, 11.96, 2, make_island_anim("Niveau 1 · Sans Fil","03")),
        ("Island_04_Niveau2_Podcast",   5.82, 19.04, 2, make_island_anim("Niveau 2 · Podcast", "04")),
        ("Island_05_Niveau3_StudioPro", 5.88, 24.86, 2, make_island_anim("Niveau 3 · Studio",  "05")),
        ("Island_06_Votre_Setup",       5.28, 30.74, 2, make_island_anim("L'Expert Son",       "06")),

        # ── TRACK V3: 7 Primary 3D Spatial Glass Cards (Synced to speech start!) ──
        ("Card_00_Podcasteur",          2.20,  0.00, 3, make_card_anim(build_std_card("POUR QUI ?", "Podcasteur ?", "Ou Créateur de contenu", icon="earphones"), 24, 200, "left", 0.06)),
        ("Card_01_Hook_4K_Audio",       4.60,  2.20, 3, make_card_anim(build_std_card("IMAGE 4K vs AUDIO", "Tfilmi b 4K ?", "Walakin ila kan l'sot 3eyan..."), 24, 200, "left", 0.06)),
        ("Card_03_Iris_Installation",   5.16,  6.80, 3, make_card_anim(build_std_card("CONSEIL & SETUP", "Machi Ghir L'Micro", "On prépare toute l'installation", pill_text="IRIS.MA"), 24, 210, "left", 0.06)),
        ("Card_04_Niveau1_Micro",       7.08, 11.96, 3, make_card_anim(build_std_card("YALLAH GHADI TBDA", "Micro USB / Cravate", "Sans fil · Niveau 1 Débutant", icon="bolt"), 24, 210, "left", 0.06)),
        ("Card_06_Niveau2_Podcast",     5.82, 19.04, 3, make_card_anim(build_std_card("TLE3 L'LEVEL", "Vrai Son Podcast", "Audio-Technica · Niveau 2", icon="earphones"), 24, 210, "left", 0.06)),
        ("Card_08_Niveau3_StudioPro",   5.88, 24.86, 3, make_card_anim(build_std_card("POUR LES PROS", "Pack Studio Pro", "Boîtier · Casque · Enceinte", icon="speaker", orange_mode=True), 24, 210, "left", 0.06)),
        ("Card_10_Carousel_3_Setups",   5.28, 30.74, 3, make_carousel_setups_anim()),

        # ── TRACK V4: 5 Companion 3D Spatial Glass Cards ──
        ("Card_02_Gauge_2_Secondes",    1.82,  4.98, 4, make_gauge_2sec_anim(715, 420)),
        ("Card_03b_Sur_Mesure",         2.86,  9.10, 4, make_card_anim(build_std_card("SUR MESURE", "L'Installation", "3la hsab le besoin dialek", icon="check"), 675, 470, "right", 0.065)),
        ("Card_05_Niveau1_PlugPlay",    3.09, 15.95, 4, make_card_anim(build_std_card("PLUG & PLAY", "Branchi & Parle", "Ghadi nsem3ouk mzyan", pill_text="ZÉRO RÉGLAGE"), 675, 470, "right", 0.065)),
        ("Card_07_Niveau2_ZeroBruit",   2.86, 22.00, 4, make_card_anim(build_std_card("ISOLATION VOCALE", "Ghir Sotek Nta", "Ma kaycapti hta chi haja", icon="check"), 675, 470, "right", 0.065)),
        ("Card_09_Niveau3_Durable",     2.69, 28.05, 4, make_card_anim(build_std_card("INVESTISSEMENT PRO", "Ghir Mera Wehda", "W kaybqa m3ak dima !", pill_text="STUDIO"), 675, 470, "right", 0.065)),

        # ── TRACK V5: 13 Separate Auto-Fitted 2-Line Impact Titles ──
        ("Title_00_Podcasteur",         2.20,  0.00, 5, make_title_anim("NTA PODCASTEUR ?",      "CRÉATEUR DE CONTENU",         1370)),
        ("Title_01_Sot_3eyan",          2.78,  2.20, 5, make_title_anim("TFILMI B 4K ?",         "WALAKIN SOT 3EYAN",           1370)),
        ("Title_01b_Zappi_2Sec",        1.82,  4.98, 5, make_title_anim("L'PUBLIC YQDER YZAPPI", "EN 2 SECONDES !",             1370)),
        ("Title_02_Machi_Ghir_Micro",   2.30,  6.80, 5, make_title_anim("3ND IRIS.MA",           "MACHI GHIR L'MICRO",          1370)),
        ("Title_02b_Installation",      2.86,  9.10, 5, make_title_anim("KAN9ADO L'INSTALLATION","3LA HSAB LE BESOIN",          1370)),
        ("Title_03_Niveau1",            3.99, 11.96, 5, make_title_anim("YALLAH GHADI TBDA",     "MICRO USB OU CRAVATE",        1370)),
        ("Title_03b_Zero_Reglage",      3.09, 15.95, 5, make_title_anim("ZÉRO RÉGLAGE",          "BRANCHI W NSEM3OUK",          1370)),
        ("Title_04_Niveau2",            2.96, 19.04, 5, make_title_anim("BGHITI TLE3 L'LEVEL",   "VRAI SON DU PODCAST",         1370)),
        ("Title_04b_Ghir_Sotek",        2.86, 22.00, 5, make_title_anim("MA KAYCAPTI WALOU",     "MN GHIR SOTEK !",             1370)),
        ("Title_05_Niveau3",            3.19, 24.86, 5, make_title_anim("AMA POUR LES PROS",     "BOÎTIER · CASQUE · ENCEINTE", 1370)),
        ("Title_05b_Kaybqa_Dima",       2.69, 28.05, 5, make_title_anim("GHIR MERA WEHDA",       "W KAYBQA M3AK DIMA",          1370)),
        ("Title_06_Image_W_Sot",        3.71, 30.74, 5, make_title_anim("L'IMAGE ZWINA",         "W L'SOT HTA HOUWA MOUHIM",    1090)),
        ("Title_06b_Ina_Setup",         1.57, 34.45, 5, make_title_anim("M3A INA SETUP",         "GHADI TMCHI ?",               1090)),
    ]

    for name, dur, st, trk, fn in jobs:
        render_clip(name, dur, st, trk, fn)
    print(f"All {len(jobs)} complete voice-synced Spatial Glass clips rendered to {OUT}!")


if __name__ == "__main__":
    main()
