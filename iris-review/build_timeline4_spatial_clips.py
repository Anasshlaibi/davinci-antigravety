"""
build_timeline4_spatial_clips.py
================================
Generates 19 Slower, Ultra-Smooth, Individually Movable Apple VisionOS Spatial Glass clips
for `Timeline 4` in DaVinci Resolve (`iris v2`):
  - Track V2: 4 Separate Dynamic Island Chapter Clips
  - Track V3: 6 Primary 3D-Warped Spatial Glass Cards / Gauge / Carousel (long 2.9s - 5.15s durations)
  - Track V4: 4 Companion 3D-Warped Spatial Glass Cards / Bento (overlapping smoothly like the UGREEN video, separate track!)
  - Track V5: 5 Separate Clean 2-Line Impact Title Clips (long 1.8s - 3.75s durations)
Uses slow 0.60s quartic ease-out entrances, 0.45s smooth exits, and gentle weightless floating hover.
"""

from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H, FPS,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT, WHITE_MUTED,
    ISLAND_BG, GLASS_RIM_ORANGE,
    fnt, clamp,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
    draw_center_impact_text, draw_icon_badge,
)

OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\timeline4_spatial_smooth_clips")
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
    for f in range(n_frames):
        t_sec = f / FPS
        t_glob = start_sec + t_sec
        # Slow, luxurious 0.60s entrance and 0.45s exit
        enter = ease_out_quart(t_sec / 0.60)
        exit_a = ease_in_out_sine((duration - t_sec) / 0.45)
        alpha = clamp(enter * exit_a)
        # Slow, calm weightless floating hover
        hover = math.sin(t_glob * 1.45) * 4.0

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
    iw, ih = 410, 68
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

    d.text((132, cy), chapter_title, font=fnt(44, True), fill=WHITE, anchor="lm")
    tw = d.textbbox((0, 0), chapter_title, font=fnt(44, True))[2]
    d.text((132 + tw + 18, cy + 2), chapter_num, font=fnt(38, False), fill=IRIS_ORANGE_LT, anchor="lm")

    # Slower, smoother equalizer bars
    eq_x0 = iw * 2 - 118
    for b in range(6):
        phase = t_global * 5.2 + b * 0.95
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
        # Smooth 34px vertical glide + 18px horizontal slide from outer edge
        dx = (1.0 - enter) * (-18 if tilt == "left" else 18)
        dy = (1.0 - enter) * 34 + (1.0 - exit_a) * -14 + (hover if tilt == "left" else -hover)
        paste_card_with_shadow(im, warped, x + dx, y + dy, alpha=a)
    return _fn


def build_std_card(tag, title, sub, icon=None, pill_text=None, orange_mode=False):
    def _builder():
        c = make_glass_base(360, 198, radius=36, orange_mode=orange_mode)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange_mode else IRIS_ORANGE_LT
        sub_col = WHITE if orange_mode else WHITE_SOFT
        if pill_text:
            d.text((28, 34), tag, font=fnt(16, True), fill=WHITE_MUTED, anchor="lm")
            d.rounded_rectangle((26, 56, 186, 100), radius=22, fill=WHITE if orange_mode else IRIS_ORANGE)
            d.text((106, 78), pill_text, font=fnt(23, True), fill=IRIS_ORANGE if orange_mode else WHITE, anchor="mm")
            d.text((28, 134), title, font=fnt(28, True), fill=WHITE, anchor="lm")
            d.text((28, 170), sub, font=fnt(19, False), fill=tag_col, anchor="lm")
        elif icon:
            draw_icon_badge(
                d, 56, 64, icon,
                bg_col=WHITE if orange_mode else IRIS_ORANGE,
                fg_col=IRIS_ORANGE if orange_mode else WHITE,
                r=28,
            )
            d.text((98, 46), tag, font=fnt(17, True), fill=tag_col, anchor="lm")
            d.text((98, 82), title, font=fnt(28, True), fill=WHITE, anchor="lm")
            d.text((28, 148), sub, font=fnt(20, False), fill=sub_col, anchor="lm")
        else:
            d.ellipse((28, 32, 42, 46), fill=WHITE if orange_mode else IRIS_ORANGE)
            d.text((54, 39), tag, font=fnt(18, True), fill=tag_col, anchor="lm")
            d.text((28, 92), title, font=fnt(33, True), fill=WHITE, anchor="lm")
            d.text((28, 146), sub, font=fnt(20, False), fill=sub_col, anchor="lm")
        return c
    return _builder


def make_gauge_card_anim(x, y):
    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        c1 = make_glass_base(325, 295, radius=36)
        d1 = ImageDraw.Draw(c1)
        cx, cy, cr = 162, 110, 62
        d1.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), outline=(255, 255, 255, 55), width=10)
        # Slow, smooth 1.40s ring sweep
        prog = ease_out_quart(min(1.0, t_sec / 1.40))
        d1.arc((cx - cr, cy - cr, cx + cr, cy + cr), -90, -90 + int(356 * prog), fill=IRIS_ORANGE, width=11)
        draw_icon_badge(d1, cx, cy, "check", bg_col=IRIS_ORANGE, fg_col=WHITE, r=28)
        d1.text((162, 206), "99% En Stock", font=fnt(31, True), fill=WHITE, anchor="mm")
        d1.text((162, 248), "Site mlinki en temps réel", font=fnt(20, False), fill=IRIS_ORANGE_LT, anchor="mm")
        w1 = warp_card_3d(c1, tilt="right", amount=0.065)
        dx = (1.0 - enter) * 18
        dy = (1.0 - enter) * 34 - hover
        paste_card_with_shadow(im, w1, x + dx, y + dy, alpha=a)
    return _fn


def make_carousel_anim():
    items = [
        ("check", "99% Réel",  "En Stock"),
        ("gift",  "100% Neuf", "Jdid & Nqa"),
        ("bolt",  "Garanti",   "Zéro Défaut"),
    ]

    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        # Slow, gentle 3D sway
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
            cw = round(270 * scale)
            ch = round(295 * scale)
            card = make_glass_base(cw, ch, radius=round(38 * scale), orange_mode=is_center)
            cd = ImageDraw.Draw(card)

            ib_r = round(42 * scale)
            if is_center:
                draw_icon_badge(cd, cw // 2, round(86 * scale), icon_kind, bg_col=WHITE, fg_col=IRIS_ORANGE, r=ib_r)
                cd.text((cw // 2, round(182 * scale)), title_txt, font=fnt(33 * scale, True), fill=WHITE, anchor="mm")
                cd.text((cw // 2, round(232 * scale)), sub_txt, font=fnt(24 * scale, True), fill=WHITE_SOFT, anchor="mm")
            else:
                draw_icon_badge(cd, cw // 2, round(86 * scale), icon_kind, bg_col=(255, 255, 255, 42), fg_col=WHITE, r=ib_r)
                cd.text((cw // 2, round(182 * scale)), title_txt, font=fnt(30 * scale, True), fill=WHITE, anchor="mm")
                cd.text((cw // 2, round(232 * scale)), sub_txt, font=fnt(22 * scale, False), fill=IRIS_ORANGE_LT, anchor="mm")

            cx = round(W // 2 + rel * 290 - cw // 2)
            cy = round(1475 + dist * 34 - ch // 2 + (1 - enter) * 42)
            paste_card_with_shadow(im, card, cx, cy, alpha=a * clamp(1.0 - dist * 0.15))
    return _fn


def make_bento_anim():
    cols = [
        ("check", "TEMPS RÉEL", "99% Stock",  "Maw9i3 = Wa9i3"),
        ("gift",  "CONTRÔLE",   "Jdid & Nqa", "Emballage vérifié"),
        ("bag",   "LIVRAISON",  "24h / 48h",  "Partout au Maroc"),
    ]

    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        bw, bh = 984, 340
        bento = make_glass_base(bw, bh, radius=42)
        bd = ImageDraw.Draw(bento)

        bd.text((38, 42), "iris.ma · Notre engagement stock & qualité", font=fnt(24, True), fill=WHITE, anchor="lm")
        bd.rounded_rectangle((bw - 245, 22, bw - 34, 64), radius=21, fill=(255, 142, 25, 68), outline=IRIS_ORANGE_LT, width=2)
        bd.text((bw - 139, 43), "99% Dispo", font=fnt(19, True), fill=WHITE, anchor="mm")

        col_w = 292
        for idx, (ic, tag_txt, tier_txt, gift_txt) in enumerate(cols):
            cx0 = 34 + idx * (col_w + 20)
            cy0 = 84
            sub = make_glass_base(col_w, 224, radius=28)
            sd = ImageDraw.Draw(sub)
            draw_icon_badge(sd, 44, 46, ic, bg_col=IRIS_ORANGE, fg_col=WHITE, r=24)
            sd.text((82, 46), tag_txt, font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
            sd.text((24, 108), tier_txt, font=fnt(30, True), fill=WHITE, anchor="lm")
            sd.text((24, 150), gift_txt, font=fnt(20, False), fill=WHITE_SOFT, anchor="lm")
            sd.rounded_rectangle((24, 184, col_w - 24, 196), radius=6, fill=(255, 255, 255, 45))
            # Slow, smooth 1.15s bar fill
            bar_p = ease_out_quart((t_sec - 0.25 - idx * 0.22) / 1.15)
            bar_w = max(14, round((col_w - 48) * bar_p))
            sd.rounded_rectangle((24, 184, 24 + bar_w, 196), radius=6, fill=IRIS_ORANGE)
            bento.alpha_composite(sub, (cx0, cy0))

        paste_card_with_shadow(im, bento, (W - bw) // 2, 1430 + (1 - enter) * 42, alpha=a)
    return _fn


# ── Track V5: Slow, Smooth 2-Line Impact Title Builder ────────────────────────
def make_title_anim(line1, line2, y_center=1370):
    def _fn(im, t_sec, dur, t_glob, enter, exit_a, a, hover):
        draw_center_impact_text(im, line1, line2, y_center, a)
    return _fn


def main():
    jobs = [
        # ── TRACK V2: 4 Separate Dynamic Island Chapter Clips ──
        ("Island_01_Wach_En_Stock",    2.95, 0.10,  2, make_island_anim("Wach En Stock ?",   "01")),
        ("Island_02_Stock_99",         7.05, 3.15,  2, make_island_anim("Stock Synchronisé", "02")),
        ("Island_03_Controle_Qualite", 8.60, 10.35, 2, make_island_anim("Contrôle Qualité",  "03")),
        ("Island_04_Commandez",        3.95, 19.05, 2, make_island_anim("Commandez · Iris",  "04")),

        # ── TRACK V3: Primary 3D Spatial Glass Cards (Long, smooth 2.9s - 5.15s holds!) ──
        ("Card_01_Wach_En_Stock",      2.90, 0.15,  3, make_card_anim(build_std_card("SO2AL LOWEL · STOCK", "Wach en stock ?", "Machi f diwana · Disponible"), 24, 200, "left", 0.06)),
        ("Card_03_Gauge_99_Stock",     3.45, 3.20,  3, make_gauge_card_anim(715, 410)),
        ("Card_04_Kayn_Fl_Wa9i3",      3.50, 6.70,  3, make_card_anim(build_std_card("STOCK PHYSIQUE", "Kayn F Lwa9i3", "Vérifié en magasin", icon="check"), 24, 430, "left", 0.06)),
        ("Card_06_Dik_1_Pourcent",     5.15, 10.40, 3, make_card_anim(build_std_card("DAK 1% LI BQAT ?", "Tba3 F Lahdha", "Vendu à la seconde", icon="bolt"), 24, 220, "left", 0.06)),
        ("Card_08_Carousel_Jdid_Nqa",  3.25, 15.70, 3, make_carousel_anim()),
        ("Card_09_Dowz_Commande",      3.90, 19.10, 3, make_card_anim(build_std_card("COMMANDEZ EN LIGNE", "Dowz Commande", "W khli lba9i 3lina !", icon="bag"), 680, 440, "right", 0.065)),

        # ── TRACK V4: Companion 3D Spatial Glass Cards (Glide in smoothly alongside V3 like the UGREEN video!) ──
        ("Card_02_Hna_Moujouda",       1.95, 1.10,  4, make_card_anim(build_std_card("DISPONIBILITÉ", "Hna Moujouda", "Prêt à expédier", pill_text="IRIS.MA"), 680, 520, "right", 0.065)),
        ("Card_05_Maw9i3_Wa9i3",       2.55, 7.65,  4, make_card_anim(build_std_card("EN TEMPS RÉEL", "Maw9i3 = Wa9i3", "Stock 100% synchronisé", pill_text="IRIS.MA"), 680, 500, "right", 0.065)),
        ("Card_07_Emballage_Controle", 3.00, 12.60, 4, make_card_anim(build_std_card("CONTRÔLE QUALITÉ", "Emballage", "Carton mqiyoss = Non expédié"), 680, 470, "right", 0.065)),
        ("Card_10_Bento_Engagement",   3.35, 19.65, 4, make_bento_anim()),

        # ── TRACK V5: 5 Separate Clean 2-Line Impact Titles (Long, calm 1.8s - 3.75s holds!) ──
        ("Title_01_Wach_En_Stock",     1.85, 1.15,  5, make_title_anim("WACH EN STOCK ?", "HNA MOUJOUDA",     1160)),
        ("Title_02_99_En_Stock",       3.15, 3.40,  5, make_title_anim("99% EN STOCK",    "EN TEMPS RÉEL",    1370)),
        ("Title_03_Fl_Wa9i3",          3.15, 7.00,  5, make_title_anim("FL WA9I3",        "W FL MAW9I3",      1370)),
        ("Title_04_Ghir_Jdid",         3.05, 15.85, 5, make_title_anim("GHIR JDID",       "W NQA",            1090)),
        ("Title_05_Dowz_Commande",     3.75, 19.20, 5, make_title_anim("DOWEZ COMMANDE",  "KHLI LBA9I 3LINA", 1130)),
    ]

    for name, dur, st, trk, fn in jobs:
        render_clip(name, dur, st, trk, fn)
    print(f"All {len(jobs)} smooth Spatial Glass clips rendered to {OUT}!")


if __name__ == "__main__":
    main()
