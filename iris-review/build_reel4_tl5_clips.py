"""
build_reel4_tl5_clips.py
========================
Upgraded Dynamic VisionOS Engine for `Timeline 5` (`REEL 4 : 4 Preuves d'Originalité`, 50.0fps)
matching the dynamic reference style:
- Staggered card inner-element reveals (badge pop -> pill pop -> text reveal)
- Live 0%->100% Animated Ring Gauge Card (Preuve 2: Étiquette Officielle)
- Animated S/N Scanner sweep bar (Preuve 1 B-Roll)
- 3D Rotating Carousel of the 4 Preuves (Preuve 3: Facture Officielle)
- 4-Tile Bento Verification Dashboard with staggered filling bars (Preuve 4 + Finale)
- Smooth masked slide-up + spring-pop 2-Line Impact Typography
- Pre-leveled crisp UI SFX cues (pops, clicks, whooshes, digital ring, confirm chime)
"""

from pathlib import Path
import math
import shutil
import subprocess
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT, WHITE_MUTED,
    ISLAND_BG, GLASS_RIM_ORANGE,
    fnt, fit_fnt_width, clamp,
    warp_card_3d, make_glass_base, paste_card_with_shadow,
    draw_icon_badge,
)

FPS = 50.0
OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\reel4_tl5_clips")
SFX_OUT = OUT / "sfx"
OUT.mkdir(parents=True, exist_ok=True)
SFX_OUT.mkdir(parents=True, exist_ok=True)

MOD_SFX = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\modular")
V2_SFX = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\v2\sfx")
TOWN_SFX = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_sfx")


def ease_out_quint(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 5


def ease_out_back(x):
    x = clamp(x)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def ease_in_out_cubic(x):
    x = clamp(x)
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def scale_img(img, scale):
    if abs(scale - 1.0) < 0.002:
        return img
    nw = max(2, round(img.width * scale))
    nh = max(2, round(img.height * scale))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def apply_alpha(img, alpha):
    if alpha >= 0.999:
        return img
    if alpha <= 0.005:
        return None
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda p: round(p * alpha)))
    return out


REBUILD_ONLY = {
    "Card_02_Ring_Gauge_100", "Card_04_Bento_4_Preuves", "Card_01b_Serial_Scan",
    "Title_03_A_Facture", "Title_03_B_Colis", "Title_04_A_Garantie", "Title_04_B_Iris", "Title_04_C_Wadhin",
}

def render_clip(name, duration, start_sec, track_idx, draw_fn):
    out_path = OUT / f"{name}.mov"
    if out_path.exists() and name not in REBUILD_ONLY:
        return (f"{name}.mov", duration, start_sec, track_idx)
    n_frames = max(1, round(duration * FPS))
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pixel_format", "rgba",
        "-video_size", f"{W}x{H}", "-framerate", "50",
        "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
        str(out_path),
    ]
    print(f"[V{track_idx}] Rendering {name}.mov ({n_frames}f / {duration:.2f}s @ {start_sec:.2f}s)...", flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    enter_dur = min(0.55, duration * 0.28)
    exit_dur = min(0.40, duration * 0.22)
    for f in range(n_frames):
        t_sec = f / FPS
        t_glob = start_sec + t_sec
        enter = ease_out_quint(t_sec / enter_dur)
        exit_a = ease_in_out_cubic((duration - t_sec) / exit_dur)
        alpha = clamp(enter * exit_a)
        hover = math.sin(t_glob * 1.45) * 3.0

        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_fn(im, t_sec, duration, t_glob, enter, exit_a, alpha, hover)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed on {name}")
    return (f"{name}.mov", duration, start_sec, track_idx)


# ── Dynamic Island (Top Center y=58) ───────────────────────────────────────────
def draw_smooth_dynamic_island(frame, chapter_title, chapter_num, t_global):
    iw, ih = 440, 62
    ix = (W - iw) // 2
    iy = 58
    island = Image.new("RGBA", (iw * 2, ih * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(island)
    d.rounded_rectangle((2, 2, iw * 2 - 3, ih * 2 - 3), radius=ih, fill=ISLAND_BG, outline=GLASS_RIM_ORANGE, width=3)

    cx, cy, cr = 64, ih, 38
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=IRIS_ORANGE)
    for k, bh in enumerate((16, 26, 20, 24, 14)):
        bx = cx - 16 + k * 8
        d.rounded_rectangle((bx - 2, cy - bh // 2, bx + 2, cy + bh // 2), radius=2, fill=WHITE)

    f_title = fit_fnt_width(d, chapter_title, 38, 500, True, 26)
    d.text((124, cy), chapter_title, font=f_title, fill=WHITE, anchor="lm")
    tw = d.textbbox((0, 0), chapter_title, font=f_title)[2]
    d.text((124 + tw + 16, cy + 2), chapter_num, font=fnt(32, False), fill=IRIS_ORANGE_LT, anchor="lm")

    eq_x0 = iw * 2 - 114
    for k in range(6):
        bh = int(16 + 24 * abs(math.sin(t_global * 4.8 + k * 0.8)))
        bx = eq_x0 + k * 14
        d.rounded_rectangle((bx, cy - bh // 2, bx + 6, cy + bh // 2), radius=3, fill=IRIS_ORANGE_LT)

    island_sm = island.resize((iw, ih), Image.Resampling.LANCZOS)
    frame.alpha_composite(island_sm, (ix, iy))


# ── Dynamic Left Card with Staggered Inner Animations (y=142) ──────────────────
def make_dynamic_left_card_fn(eyebrow, title, sub, badge="check", orange=False, checklist=None):
    cw, ch = 330, 178 if not checklist else 228
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        c = make_glass_base(cw, ch, radius=32, orange_mode=orange)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange else IRIS_ORANGE_LT
        sub_col = WHITE if orange else WHITE_SOFT

        # Stagger 1: Icon badge pops with back-spring at t=0.08s
        p_badge = ease_out_back((t_sec - 0.08) / 0.32)
        if p_badge > 0.02:
            draw_icon_badge(
                d, 48, 54, badge,
                bg_col=WHITE if orange else IRIS_ORANGE,
                fg_col=IRIS_ORANGE if orange else WHITE,
                r=max(4, round(24 * clamp(p_badge, 0.2, 1.05))),
            )

        # Stagger 2: Eyebrow + Title reveal cleanly at t=0.14s
        p_txt = ease_out_quint((t_sec - 0.14) / 0.35)
        if p_txt > 0.05:
            dy_t = round((1.0 - p_txt) * 10)
            d.text((84, 38 + dy_t), eyebrow, font=fit_fnt_width(d, eyebrow, 15, 220, True, 11), fill=tag_col, anchor="lm")
            d.text((84, 70 + dy_t), title, font=fit_fnt_width(d, title, 24, 220, True, 16), fill=WHITE, anchor="lm")

        # Stagger 3: Sub or live staggered 4-row checklist
        if not checklist:
            p_sub = ease_out_quint((t_sec - 0.28) / 0.35)
            if p_sub > 0.05:
                d.text((24, 128 + round((1.0 - p_sub) * 8)), sub, font=fit_fnt_width(d, sub, 17, 280, False, 13), fill=sub_col, anchor="lm")
        else:
            for idx, row_txt in enumerate(checklist):
                row_p = ease_out_quint((t_sec - (0.35 + idx * 0.48)) / 0.32)
                ry = 110 + idx * 27
                if row_p > 0.05:
                    d.rounded_rectangle((24, ry - 9, 42, ry + 9), radius=9, fill=IRIS_ORANGE if row_p > 0.7 else (255, 255, 255, 60))
                    d.line((29, ry, 32, ry + 4, 38, ry - 4), fill=WHITE, width=2)
                    d.text((52, ry), row_txt, font=fit_fnt_width(d, row_txt, 16, 252, True, 12), fill=WHITE if row_p > 0.7 else WHITE_SOFT, anchor="lm")

        warped = warp_card_3d(c, tilt="left", amount=0.055)
        scale = 0.92 + 0.08 * enter
        w_s = scale_img(warped, scale)
        dx = (1.0 - enter) * -20
        dy = (1.0 - enter) * 16 + (1.0 - exit_a) * -10 + hover
        paste_card_with_shadow(im, w_s, 22 + dx + (warped.width - w_s.width) * 0.5, 142 + dy + (warped.height - w_s.height) * 0.5, alpha=alpha)
    return draw_fn


# ── Dynamic Right Card with Staggered Inner Animations + Optional Scanner Bar ──
def make_dynamic_right_card_fn(pill, title, sub, orange=False, scanner=False):
    cw, ch = 330, 178
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        c = make_glass_base(cw, ch, radius=32, orange_mode=orange)
        d = ImageDraw.Draw(c)
        tag_col = WHITE_SOFT if orange else IRIS_ORANGE_LT

        p_pill = ease_out_back((t_sec - 0.08) / 0.32)
        if p_pill > 0.05:
            pw = round(162 * clamp(p_pill, 0.4, 1.04))
            d.rounded_rectangle((22, 22, 22 + pw, 54), radius=16, fill=WHITE if orange else IRIS_ORANGE)
            d.text((22 + pw // 2, 38), pill, font=fit_fnt_width(d, pill, 16, 142, True, 12), fill=IRIS_ORANGE if orange else WHITE, anchor="mm")

        p_txt = ease_out_quint((t_sec - 0.18) / 0.35)
        if p_txt > 0.05:
            dy_t = round((1.0 - p_txt) * 10)
            d.text((24, 92 + dy_t), title, font=fit_fnt_width(d, title, 25, 280, True, 17), fill=WHITE, anchor="lm")
            d.text((24, 130 + dy_t), sub, font=fit_fnt_width(d, sub, 17, 280, False, 13), fill=tag_col, anchor="lm")

        if scanner:
            bx0, by0, bw, bh = 24, 154, 280, 10
            d.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), radius=5, fill=(255, 255, 255, 50))
            scan_p = ease_in_out_cubic(min(1.0, max(0.0, (t_sec - 0.25) / min(1.5, dur * 0.6))))
            fw = max(12, round(bw * scan_p))
            d.rounded_rectangle((bx0, by0, bx0 + fw, by0 + bh), radius=5, fill=WHITE if orange else IRIS_ORANGE_LT)

        warped = warp_card_3d(c, tilt="right", amount=0.055)
        scale = 0.92 + 0.08 * enter
        w_s = scale_img(warped, scale)
        dx = (1.0 - enter) * 20
        dy = (1.0 - enter) * 16 + (1.0 - exit_a) * -10 - hover
        paste_card_with_shadow(im, w_s, (W - cw - 22) + dx + (warped.width - w_s.width) * 0.5, 142 + dy + (warped.height - w_s.height) * 0.5, alpha=alpha)
    return draw_fn


# ── Live 0%->100% Animated Ring Gauge Card (Preuve 2: Étiquette Fabricant) ────
def make_ring_gauge_card_fn():
    cw, ch = 285, 320
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        c = make_glass_base(cw, ch, radius=36, orange_mode=False)
        d = ImageDraw.Draw(c)
        rcx, rcy, rr = cw // 2, 118, 66
        d.ellipse((rcx - rr, rcy - rr, rcx + rr, rcy + rr), outline=(255, 255, 255, 50), width=10)
        ring_p = ease_out_quint(min(1.0, max(0.0, (t_sec - 0.15) / 1.85)))
        end_ang = -90 + int(360 * ring_p)
        if end_ang > -88:
            d.arc((rcx - rr, rcy - rr, rcx + rr, rcy + rr), -90, end_ang, fill=IRIS_ORANGE, width=10)
        pct = round(100 * ring_p)
        d.text((rcx, rcy), f"{pct}%", font=fnt(40, True), fill=WHITE, anchor="mm")
        d.text((rcx, 224), "Étiquette Usine", font=fit_fnt_width(d, "Étiquette Usine", 26, 240, True, 18), fill=WHITE, anchor="mm")
        d.text((rcx, 260), "Authenticité Fabricant", font=fit_fnt_width(d, "Authenticité Fabricant", 17, 240, False, 13), fill=IRIS_ORANGE_LT, anchor="mm")
        d.rounded_rectangle((56, 282, cw - 56, 308), radius=13, fill=IRIS_ORANGE if pct == 100 else (255, 255, 255, 35))
        d.text((rcx, 295), "CERTIFIÉ 100%" if pct == 100 else "VÉRIFICATION...", font=fnt(14, True), fill=WHITE, anchor="mm")

        warped = warp_card_3d(c, tilt="left", amount=0.06)
        scale = 0.92 + 0.08 * enter
        w_s = scale_img(warped, scale)
        paste_card_with_shadow(im, w_s, 22 + (warped.width - w_s.width) * 0.5, 142 + (1.0 - enter) * 18 + hover, alpha=alpha)
    return draw_fn


# ── 3D Orbiting Carousel of the 4 Preuves (Preuve 3: 20.72s..26.54s) ───────────
def make_3d_carousel_fn():
    items = [
        ("bolt",  "01 · SCELLÉ",    "Carton Neuf"),
        ("check", "02 · USINE",     "Étiquette Pro"),
        ("bag",   "03 · FACTURE",   "Nom & ICE"),
        ("check", "04 · GARANTIE",  "Constructeur"),
    ]
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        # Sweeps cleanly from Proof 1 -> 2 -> 3 -> 4 across 5.8s
        step_dur = (dur - 0.8) / 3.0
        pos = clamp(max(0.0, t_sec - 0.4) / max(0.5, step_dur), 0.0, 3.0)
        seg = int(min(2, math.floor(pos)))
        frac = ease_in_out_cubic(pos - seg)
        focus = seg + frac

        order = sorted(range(4), key=lambda idx: -abs(idx - focus))
        for idx in order:
            icon_k, tag_txt, title_txt = items[idx]
            rel = idx - focus
            if abs(rel) > 1.7:
                continue
            closeness = clamp(1.0 - abs(rel))
            is_active = closeness > 0.62

            cw = round(215 + 65 * closeness)
            ch = round(215 + 65 * closeness)
            cx = round(W // 2 + rel * 295)
            cy = round(1510 - 28 * closeness + hover * (0.45 if is_active else -0.45))

            card = make_glass_base(cw, ch, radius=38, orange_mode=is_active)
            cd = ImageDraw.Draw(card)
            ir = round(32 + 10 * closeness)
            icx, icy = cw // 2, round(ch * 0.34)
            draw_icon_badge(
                cd, icx, icy, icon_k,
                bg_col=WHITE if is_active else (255, 255, 255, 45),
                fg_col=IRIS_ORANGE if is_active else WHITE,
                r=ir,
            )
            cd.text((cw // 2, round(ch * 0.66)), title_txt, font=fit_fnt_width(cd, title_txt, round(24 + 9 * closeness), cw - 28, True, 16), fill=WHITE, anchor="mm")
            cd.text((cw // 2, round(ch * 0.84)), tag_txt, font=fit_fnt_width(cd, tag_txt, round(16 + 5 * closeness), cw - 28, True, 12), fill=WHITE if is_active else IRIS_ORANGE_LT, anchor="mm")
            paste_card_with_shadow(im, card, cx - cw // 2, cy - ch // 2, alpha=alpha * clamp(1.15 - abs(rel) * 0.35))
    return draw_fn


# ── Finale 4-Tile Bento Verification Dashboard (31.80s..39.52s) ────────────────
def make_bento_4_preuves_fn():
    bento_w, bento_h = 1004, 336
    cols = [
        ("bolt",  "PREUVE 01", "Carton Scellé"),
        ("check", "PREUVE 02", "Étiq. Usine"),
        ("bag",   "PREUVE 03", "Facture ICE"),
        ("check", "PREUVE 04", "Garantie 1 An"),
    ]
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        bento = make_glass_base(bento_w, bento_h, radius=40)
        bd = ImageDraw.Draw(bento)
        bd.text((38, 44), "4 Preuves Vérifiées · Iris.ma", font=fit_fnt_width(bd, "4 Preuves Vérifiées · Iris.ma", 30, 620, True, 22), fill=WHITE, anchor="lm")

        # Top-right live verified pill
        bd.rounded_rectangle((734, 22, 968, 66), radius=22, fill=(255, 138, 22, 70), outline=IRIS_ORANGE, width=2)
        bd.ellipse((754, 38, 766, 50), fill=IRIS_ORANGE)
        bd.text((860, 44), "100% Original", font=fnt(20, True), fill=WHITE, anchor="mm")

        for idx, (ic, tag, nm) in enumerate(cols):
            tx = 26 + idx * 240
            ty = 86
            tw, th_box = 228, 224
            tile_p = ease_out_quint((t_sec - (0.15 + idx * 0.35)) / 0.45)
            bar_p = ease_out_quint((t_sec - (0.35 + idx * 0.45)) / 0.85)
            is_done = bar_p > 0.92

            bd.rounded_rectangle(
                (tx, ty, tx + tw, ty + th_box), radius=26,
                fill=(255, 255, 255, 34 if is_done else 22),
                outline=IRIS_ORANGE_LT if is_done else (255, 255, 255, 75), width=2
            )
            if tile_p > 0.05:
                draw_icon_badge(bd, tx + 42, ty + 46, ic, bg_col=IRIS_ORANGE, fg_col=WHITE, r=22)
                bd.text((tx + 76, ty + 46), tag, font=fit_fnt_width(bd, tag, 17, 136, True, 12), fill=IRIS_ORANGE_LT, anchor="lm")
                bd.text((tx + 20, ty + 114), nm, font=fit_fnt_width(bd, nm, 25, 188, True, 17), fill=WHITE, anchor="lm")
                bd.text((tx + 20, ty + 150), "Vérifié · OK" if is_done else "Contrôle...", font=fnt(17, True), fill=IRIS_ORANGE_LT if is_done else WHITE_SOFT, anchor="lm")

            bx1, by, bx2 = tx + 20, ty + 190, tx + tw - 20
            bd.rounded_rectangle((bx1, by - 5, bx2, by + 5), radius=5, fill=(255, 255, 255, 55))
            if bar_p > 0.02:
                bd.rounded_rectangle((bx1, by - 5, bx1 + round((bx2 - bx1) * bar_p), by + 5), radius=5, fill=IRIS_ORANGE)

        scale = 0.94 + 0.06 * enter
        b_s = scale_img(bento, scale)
        x = (W - b_s.width) // 2
        y = int(1470 + (1.0 - enter) * 26 + hover * 0.5)
        paste_card_with_shadow(im, b_s, x, y, alpha=alpha)
    return draw_fn


# ── Dynamic Word-by-Word Masked Impact Titles (V6) ─────────────────────────────
def make_dynamic_title_fn(line1, line2, y=1560):
    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        if alpha <= 0.02:
            return
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        f1 = fit_fnt_width(d, line1, 56, 880, True, 34)
        f2 = fit_fnt_width(d, line2, 74, 900, True, 42)

        p1 = ease_out_quint(t_sec / min(0.38, dur * 0.25))
        p2 = ease_out_back((t_sec - 0.14) / min(0.42, dur * 0.28))

        if p1 > 0.03:
            y1 = round(y - 36 + (1.0 - p1) * 22)
            d.text((W // 2 + 2, y1 + 3), line1, font=f1, fill=(0, 0, 0, round(150 * p1)), anchor="mm")
            d.text((W // 2, y1), line1, font=f1, fill=(255, 255, 255, round(255 * p1)), anchor="mm")

        if p2 > 0.03:
            # Subtle spring pop on line 2
            y2 = round(y + 42 + (1.0 - p2) * 18)
            a2 = clamp(p2)
            d.text((W // 2 + 2, y2 + 4), line2, font=f2, fill=(0, 0, 0, round(165 * a2)), anchor="mm")
            d.text((W // 2, y2), line2, font=f2, fill=(255, 142, 26, round(255 * a2)), anchor="mm")

        lay_a = apply_alpha(lay, exit_a)
        if lay_a:
            im.alpha_composite(lay_a)
    return draw_fn


def prep_leveled_sfx():
    """Creates -6dB / -8dB leveled WAV copies in SFX_OUT so SFX sound punchy yet balanced under voice."""
    sources = {
        "whoosh_cut.wav":     (MOD_SFX / "SFX 04 - whoosh.wav", -5.0),
        "whoosh_soft.wav":    (MOD_SFX / "SFX 17 - whoosh.wav", -6.0),
        "whoosh_end.wav":     (MOD_SFX / "SFX 19 - whoosh.wav", -5.0),
        "pop_card.wav":       (MOD_SFX / "SFX 03 - pop.wav", -4.0),
        "pop_pill.wav":       (V2_SFX / "11_tier1_pop.wav", -3.0),
        "pop_tier2.wav":      (V2_SFX / "12_tier2_pop.wav", -3.0),
        "click_row.wav":      (MOD_SFX / "SFX 05 - click.wav", -4.0),
        "digital_scan.wav":   (MOD_SFX / "SFX 16 - digital.wav", -5.0),
        "confirm_ding.wav":   (TOWN_SFX / "03_counter_click_ding.wav", -5.0),
        "close_cta.wav":      (V2_SFX / "15_close_cta.wav", -3.0),
    }
    for out_name, (src_path, db) in sources.items():
        dst = SFX_OUT / out_name
        if src_path.exists():
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src_path), "-af", f"volume={db}dB", str(dst)
            ], check=True)
    print(f"Prepared {len(sources)} leveled UI/Transition SFX cues in {SFX_OUT}")


def main():
    prep_leveled_sfx()
    clips = []

    # ── Track V3: 5 Dynamic Islands ───────────────────────────────────────────
    islands = [
        ("Island_01_Originalite",  0.00,  8.32, "Originalité",        "01"),
        ("Island_02_Preuve1",      8.50, 15.34, "01 · Carton Scellé", "02"),
        ("Island_03_Preuve2",     15.44, 20.62, "02 · Étiquette",     "03"),
        ("Island_04_Preuve3",     20.72, 31.70, "03 · Facture Pro",   "04"),
        ("Island_05_Preuve4",     31.80, 39.52, "04 · Garantie",      "05"),
    ]
    for name, s, e, title, num in islands:
        def _isl(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover, _t=title, _n=num):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            draw_smooth_dynamic_island(lay, _t, _n, t_glob)
            lay_a = apply_alpha(lay, alpha)
            if lay_a:
                im.alpha_composite(lay_a)
        clips.append(render_clip(name, e - s, s, 3, _isl))

    # ── Track V4: Dynamic Left Cards + 0%->100% Ring Gauge (Preuve 2) ─────────
    clips.append(render_clip(
        "Card_00_Hook_Checklist", 8.32, 0.00, 4,
        make_dynamic_left_card_fn(
            "IRIS.MA · AUTHENTIQUE", "100% Original", "", badge="check", orange=False,
            checklist=["01 Carton Scellé", "02 Étiq. Usine", "03 Facture ICE", "04 Garantie 1 An"]
        )
    ))
    clips.append(render_clip(
        "Card_01_Carton_Scelle", 6.84, 8.50, 4,
        make_dynamic_left_card_fn("PREUVE N°1 · NEUF", "Carton Scellé", "Jamais ouvert · 100% neuf", badge="bolt", orange=False)
    ))
    clips.append(render_clip(
        "Card_02_Ring_Gauge_100", 5.18, 15.44, 4,
        make_ring_gauge_card_fn()
    ))
    clips.append(render_clip(
        "Card_03_Facture_Pro", 10.98, 20.72, 4,
        make_dynamic_left_card_fn("PREUVE N°3 · LÉGAL", "Facture Officielle", "Nom & ICE · Dans le colis", badge="check", orange=True)
    ))
    clips.append(render_clip(
        "Card_04_Garantie", 7.72, 31.80, 4,
        make_dynamic_left_card_fn("PREUVE N°4 · CONSTRUCTEUR", "Garantie Officielle", "Protection complète certifiée", badge="check", orange=False)
    ))

    # ── Track V5: Companion Right Cards + 3D Carousel (Preuve 3) + 4-Tile Bento ─
    clips.append(render_clip(
        "Card_00b_Zero_Blabla", 4.77, 3.55, 5,
        make_dynamic_right_card_fn("ZÉRO BLABLA", "Preuves Directes", "Pas de faux discours pub", orange=True)
    ))
    clips.append(render_clip(
        "Card_01b_Serial_Scan", 3.24, 12.10, 5,
        make_dynamic_right_card_fn("N° DE SÉRIE", "Vérifiable en Ligne", "Scan officiel · Certifié", orange=True, scanner=True)
    ))
    clips.append(render_clip(
        "Card_02b_Usine_Origin", 2.17, 18.45, 5,
        make_dynamic_right_card_fn("ORIGINE USINE", "Direct Fabricant", "Zéro intermédiaire", orange=False)
    ))
    clips.append(render_clip(
        "Card_03_Carousel_4_Preuves", 5.82, 20.72, 5,
        make_3d_carousel_fn()
    ))
    clips.append(render_clip(
        "Card_03b_Garantie_ICE", 5.06, 26.64, 5,
        make_dynamic_right_card_fn("TRAÇABILITÉ", "B Smeytek w l'ICE", "Document officiel joint", orange=False, scanner=True)
    ))
    clips.append(render_clip(
        "Card_04_Bento_4_Preuves", 7.72, 31.80, 5,
        make_bento_4_preuves_fn()
    ))

    # ── Track V6: Voice-Synced Dynamic Reveal Impact Titles ───────────────────
    # Note: During Carousel (20.72..26.54) and Bento (31.80..39.52), titles sit cleanly at y=1260 right above the widgets!
    titles = [
        ("Title_00_Hook_A",       0.00,  3.55, "WACH HADCHI",        "ORIGINAL ?",          1560),
        ("Title_00_Hook_B",       3.55,  8.32, "4 PREUVES",          "VÉRIFIABLES",         1560),
        ("Title_01_A_Scelle",     8.50, 12.10, "PREUVE N°1",         "CARTON SCELLÉ",       1560),
        ("Title_01_B_Serie",     12.10, 15.34, "NUMÉRO DE SÉRIE",    "WADEH W VÉRIFIABLE",  1560),
        ("Title_02_A_Etiquette", 15.44, 18.45, "PREUVE N°2",         "ÉTIQUETTE FABRICANT", 1560),
        ("Title_02_B_Usine",     18.45, 20.62, "KHARJA M3AH",        "MN L'USINE",          1560),
        ("Title_03_A_Facture",   20.72, 23.15, "PREUVE N°3",         "FACTURE OFFICIELLE",  1230),
        ("Title_03_B_Colis",     23.15, 26.54, "TES INFORMATIONS",   "WEST LE COLIS",       1230),
        ("Title_03_C_Nominal",   26.64, 28.66, "FACTURE NOMINALE",   "100% OFFICIELLE",     1560),
        ("Title_03_D_Incluse",   28.66, 31.70, "INCLUSE DIRECT",     "F L'COLIS DIALEK",    1560),
        ("Title_04_A_Garantie",  31.80, 34.30, "PREUVE N°4",         "GARANTIE CONSTRUCTEUR",1290),
        ("Title_04_B_Iris",      34.30, 37.25, "3END IRIS.MA",       "MA KANQEN3OUKCH",     1290),
        ("Title_04_C_Wadhin",    37.25, 39.52, "LES PREUVES",        "WADHIN W BAYNIN",     1290),
    ]
    for name, s, e, l1, l2, yy in titles:
        clips.append(render_clip(name, e - s, s, 6, make_dynamic_title_fn(l1, l2, yy)))

    print(f"All {len(clips)} upgraded dynamic VisionOS clips rendered to {OUT}!")


if __name__ == "__main__":
    main()
