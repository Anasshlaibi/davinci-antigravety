"""
build_spatial_glass_style.py
============================
Builds the VisionOS / Spatial Glassmorphic UI + Dynamic Island + 3D Carousel style
(inspired by the UGREEN reference video) in Iris Brand Colors (Orange/Warm Glass/White, zero black).
Outputs 6 transparent 1080x1920 @ 50fps QuickTime Animation (qtrle) clips.
"""

from pathlib import Path
import math
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\spatial_v1")
OUT.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 50

# ── IRIS SPATIAL GLASS PALETTE (Zero Black!) ───────────────────────────────────
IRIS_ORANGE     = (255, 138, 22, 255)   # Primary brand accent (replaces Ugreen green)
IRIS_ORANGE_LT  = (255, 176, 68, 255)   # Lighter warm amber highlight
IRIS_ORANGE_GLOW= (255, 145, 30, 95)    # Soft ambient orange glow
WHITE           = (255, 253, 250, 255)  # Crisp pure white
WHITE_SOFT      = (242, 236, 228, 235)  # Secondary subtitle white
WHITE_MUTED     = (220, 210, 198, 200)  # Muted uppercase label
WARM_DARK_TEXT  = (78, 34, 6, 255)      # Deep espresso-copper text inside bright orange pills (no black)

# Frosted glass colors (warm smoky quartz translucency, no black)
GLASS_TOP       = (128, 116, 106, 182)  # Upper-left frosted glass tint
GLASS_BOT       = (86, 76, 68, 168)     # Lower-right frosted glass tint
GLASS_RIM_HI    = (255, 248, 238, 175)  # Specular rim border highlight
GLASS_RIM_ORANGE= (255, 168, 72, 150)   # Orange-tinted rim border
ISLAND_BG       = (74, 60, 50, 224)     # Warm bronze-glass Dynamic Island capsule

FONT_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_R = r"C:\Windows\Fonts\arial.ttf"
_fonts = {}

def fnt(sz, bold=True):
    k = (max(8, round(sz)), bold)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(FONT_B if bold else FONT_R, k[0])
    return _fonts[k]

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3

def ease_in_out(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x

def spring(x, over=1.06):
    x = clamp(x)
    if x < 0.72:
        return (x / 0.72) ** 1.5 * over
    t = (x - 0.72) / 0.28
    return over - (over - 1.0) * (1.0 - (1.0 - t) ** 2)

# ── Perspective Quad Transform Helper (3D VisionOS Spatial Tilt) ───────────────
def find_perspective_coeffs(src_pts, dst_pts):
    """Computes 8 perspective coefficients mapping dst_pts -> src_pts for PIL."""
    matrix = []
    for (x, y), (X, Y) in zip(dst_pts, src_pts):
        matrix.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        matrix.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    A = np.asarray(matrix, dtype=np.float64)
    B = np.asarray(src_pts, dtype=np.float64).reshape(8)
    res = np.linalg.solve(A, B)
    return res.tolist()

def warp_card_3d(card_img, tilt="left", amount=0.065):
    """
    Applies a subtle 3D perspective tilt like the floating glass cards in the UGREEN video.
    tilt='left': card sits on left side of screen, angled inward toward center.
    tilt='right': card sits on right side of screen, angled inward toward center.
    """
    w, h = card_img.size
    pad = 24
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    canvas.paste(card_img, (pad, pad))
    cw, ch = canvas.size
    src = [(0, 0), (cw, 0), (cw, ch), (0, ch)]
    dy = ch * amount
    dx = cw * (amount * 0.35)
    if tilt == "left":
        # Left edge taller, right edge slightly compressed & shifted down slightly
        dst = [(0, 0), (cw - dx, dy * 0.45), (cw - dx, ch - dy * 0.55), (0, ch)]
    elif tilt == "right":
        # Right edge taller, left edge slightly compressed
        dst = [(dx, dy * 0.55), (cw, 0), (cw, ch), (dx, ch - dy * 0.45)]
    else:
        return canvas
    coeffs = find_perspective_coeffs(src, dst)
    return canvas.transform((cw, ch), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

# ── Frosted Glass Card Surface Generator (Cached Base) ─────────────────────────
_glass_cache = {}
def make_glass_base(w, h, radius=38, orange_mode=False):
    key = (w, h, radius, orange_mode)
    if key in _glass_cache:
        return _glass_cache[key].copy()

    # Render at 2x for ultra-smooth anti-aliased rounded corners & rim border
    ss = 2
    sw, sh, sr = w * ss, h * ss, radius * ss
    im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))

    # Gradient fill
    grad = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(sh):
        t = y / max(1, sh - 1)
        if orange_mode:
            r = round(255 - 18 * t)
            g = round(148 - 32 * t)
            b = round(32 - 14 * t)
            a = 238
        else:
            r = round(GLASS_TOP[0] * (1 - t) + GLASS_BOT[0] * t)
            g = round(GLASS_TOP[1] * (1 - t) + GLASS_BOT[1] * t)
            b = round(GLASS_TOP[2] * (1 - t) + GLASS_BOT[2] * t)
            a = round(GLASS_TOP[3] * (1 - t) + GLASS_BOT[3] * t)
        gd.line((0, y, sw, y), fill=(r, g, b, a))

    # Diagonal glass specular sheen
    sheen = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.polygon([(0, 0), (int(sw * 0.65), 0), (int(sw * 0.25), sh), (0, sh)], fill=(255, 255, 255, 26))
    grad.alpha_composite(sheen)

    # Rounded mask
    mask = Image.new("L", (sw, sh), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((2, 2, sw - 3, sh - 3), radius=sr, fill=255)
    im.paste(grad, (0, 0), mask)

    # Crisp specular rim outline
    od = ImageDraw.Draw(im)
    rim = (255, 255, 255, 210) if orange_mode else GLASS_RIM_HI
    od.rounded_rectangle((2, 2, sw - 3, sh - 3), radius=sr, outline=rim, width=3)

    res = im.resize((w, h), Image.Resampling.LANCZOS)
    _glass_cache[key] = res
    return res.copy()

_card_sh_cache = {}
def paste_card_with_shadow(frame, card_img, x, y, alpha=1.0):
    if alpha <= 0.01:
        return
    w, h = card_img.size
    if (w, h) not in _card_sh_cache:
        sh = Image.new("RGBA", (w, h), (95, 42, 8, 0))
        sh.putalpha(card_img.getchannel("A").point(lambda v: round(v * 0.22)))
        _card_sh_cache[(w, h)] = sh.filter(ImageFilter.GaussianBlur(10))
    sh = _card_sh_cache[(w, h)]
    c = card_img
    if alpha < 0.999:
        c = card_img.copy()
        c.putalpha(c.getchannel("A").point(lambda v: round(v * alpha)))
        sh = sh.copy()
        sh.putalpha(sh.getchannel("A").point(lambda v: round(v * alpha)))
    frame.alpha_composite(sh, (round(x + 4), round(y + 10)))
    frame.alpha_composite(c, (round(x), round(y)))

# ── Top Dynamic Island Component ───────────────────────────────────────────────
def draw_dynamic_island(frame, chapter_title, chapter_num, t_global):
    iw, ih = 410, 68
    ix = (W - iw) // 2
    iy = 72
    island = Image.new("RGBA", (iw * 2, ih * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(island)
    d.rounded_rectangle((2, 2, iw * 2 - 3, ih * 2 - 3), radius=ih, fill=ISLAND_BG, outline=GLASS_RIM_ORANGE, width=3)

    # Left circular brand icon with mini sound waves
    cx, cy, cr = 68, ih, 42
    d.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=IRIS_ORANGE)
    for k, bh in enumerate((16, 28, 20, 26, 14)):
        bx = cx - 16 + k * 8
        d.rounded_rectangle((bx - 2, cy - bh // 2, bx + 2, cy + bh // 2), radius=2, fill=WHITE)

    # Chapter Title + Number
    d.text((132, cy), chapter_title, font=fnt(44, True), fill=WHITE, anchor="lm")
    tw = d.textbbox((0, 0), chapter_title, font=fnt(44, True))[2]
    d.text((132 + tw + 18, cy + 2), chapter_num, font=fnt(38, False), fill=IRIS_ORANGE_LT, anchor="lm")

    # Right animated equalizer bars (6 bars in Iris Orange)
    eq_x0 = iw * 2 - 118
    for b in range(6):
        phase = t_global * 11.0 + b * 1.15
        amp = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(phase) * math.cos(phase * 0.7))
        bh = round(14 + 34 * amp)
        bx = eq_x0 + b * 15
        d.rounded_rectangle((bx, cy - bh // 2, bx + 8, cy + bh // 2), radius=4, fill=IRIS_ORANGE)

    island_1x = island.resize((iw, ih), Image.Resampling.LANCZOS)
    paste_card_with_shadow(frame, island_1x, ix, iy, alpha=1.0)

# ── Center 2-Line Impact Typography (White Top + Bold Iris Orange Bottom) ──────
_impact_cache = {}
def fit_fnt_width(draw, text, start_sz, max_w, bold=True, min_sz=24):
    sz = int(start_sz)
    while sz > min_sz:
        fn = fnt(sz, bold)
        bbox = draw.textbbox((0, 0), text, font=fn)
        if (bbox[2] - bbox[0]) <= max_w:
            return fn
        sz -= 2
    return fnt(min_sz, bold)

def draw_center_impact_text(frame, line1, line2, y_center, prog):
    if prog <= 0.01:
        return
    a = ease_out(prog)
    dy = round((1.0 - a) * 26)
    key = (line1, line2)
    if key not in _impact_cache:
        layer = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f1 = fit_fnt_width(d, line1, 42, 880, True, 26)
        f2 = fit_fnt_width(d, line2, 64, 900, True, 32)
        sh = Image.new("RGBA", (W, 240), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.text((W // 2, 68), line1, font=f1, fill=(110, 45, 5, 190), anchor="mm")
        sd.text((W // 2, 148), line2, font=f2, fill=(120, 48, 5, 210), anchor="mm")
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        layer.alpha_composite(sh, (0, 4))
        d.text((W // 2, 68), line1, font=f1, fill=WHITE, anchor="mm")
        d.text((W // 2, 148), line2, font=f2, fill=IRIS_ORANGE, anchor="mm")
        _impact_cache[key] = layer
    layer = _impact_cache[key]
    if a < 0.999:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point(lambda v: round(v * a)))
    frame.alpha_composite(layer, (0, round(y_center - 120 + dy)))

# ── Clean Vector Icon Helpers ──────────────────────────────────────────────────
def draw_icon_badge(d, cx, cy, kind, bg_col=IRIS_ORANGE, fg_col=WHITE, r=38):
    d.rounded_rectangle((cx - r, cy - r, cx + r, cy + r), radius=int(r * 0.45), fill=bg_col)
    if kind == "gift":
        d.rounded_rectangle((cx - 18, cy - 8, cx + 18, cy + 20), radius=4, outline=fg_col, width=4)
        d.line((cx - 22, cy - 8, cx + 22, cy - 8), fill=fg_col, width=5)
        d.line((cx, cy - 16, cx, cy + 20), fill=fg_col, width=4)
        d.arc((cx - 14, cy - 22, cx, cy - 8), 160, 360, fill=fg_col, width=4)
        d.arc((cx, cy - 22, cx + 14, cy - 8), 180, 20, fill=fg_col, width=4)
    elif kind == "calendar":
        d.rounded_rectangle((cx - 18, cy - 16, cx + 18, cy + 18), radius=5, outline=fg_col, width=4)
        d.line((cx - 18, cy - 4, cx + 18, cy - 4), fill=fg_col, width=4)
        d.line((cx - 9, cy - 22, cx - 9, cy - 12), fill=fg_col, width=4)
        d.line((cx + 9, cy - 22, cx + 9, cy - 12), fill=fg_col, width=4)
    elif kind == "earphones":
        d.arc((cx - 18, cy - 20, cx + 18, cy + 16), 180, 360, fill=fg_col, width=5)
        d.rounded_rectangle((cx - 21, cy - 3, cx - 11, cy + 17), radius=4, fill=fg_col)
        d.rounded_rectangle((cx + 11, cy - 3, cx + 21, cy + 17), radius=4, fill=fg_col)
    elif kind == "bag":
        d.arc((cx - 9, cy - 24, cx + 9, cy - 10), 180, 360, fill=fg_col, width=4)
        d.rounded_rectangle((cx - 18, cy - 15, cx + 18, cy + 20), radius=8, outline=fg_col, width=4)
        d.rounded_rectangle((cx - 11, cy + 1, cx + 11, cy + 14), radius=4, fill=fg_col)
    elif kind == "speaker":
        d.rounded_rectangle((cx - 18, cy - 20, cx + 6, cy + 20), radius=8, outline=fg_col, width=4)
        d.ellipse((cx - 11, cy - 13, cx + 1, cy - 1), fill=fg_col)
        d.ellipse((cx - 10, cy + 4, cx, cy + 14), fill=fg_col)
        d.arc((cx - 2, cy - 16, cx + 20, cy + 16), -45, 45, fill=fg_col, width=4)
    elif kind == "check":
        d.line((cx - 14, cy + 1, cx - 4, cy + 12, cx + 15, cy - 10), fill=fg_col, width=6)
    elif kind == "bolt":
        d.polygon([(cx + 3, cy - 20), (cx - 14, cy + 2), (cx - 1, cy + 2), (cx - 5, cy + 20), (cx + 14, cy - 2), (cx + 1, cy - 2)], fill=fg_col)

# ── Scene Renderer ─────────────────────────────────────────────────────────────
def render_spatial_scene(kind, t_sec, duration, t_start_global):
    t_glob = t_start_global + t_sec
    enter = ease_out(t_sec / 0.30)
    exit_a = ease_out((duration - t_sec) / 0.25)
    master_a = clamp(enter * exit_a)
    hover = math.sin(t_glob * 2.6) * 5.0

    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # ── SCENE 1: Hook (0.15s - 4.60s) ──────────────────────────────────────────
    if kind == "spatial_01_hook":
        draw_dynamic_island(frame, "Black November", "01", t_glob)

        # Card 1 (Upper-Left tilted glass card — compact so it clears his head/glasses)
        c1 = make_glass_base(365, 195, radius=36)
        d1 = ImageDraw.Draw(c1)
        d1.ellipse((28, 32, 42, 46), fill=IRIS_ORANGE)
        d1.text((54, 39), "PAS EN VENTE FLASH ?", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
        d1.text((28, 92), "Ma fihch remise ?", font=fnt(34, True), fill=WHITE, anchor="lm")
        d1.text((28, 144), "Aucun souci · Chez Iris.ma", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
        w1 = warp_card_3d(c1, tilt="left", amount=0.06)
        p1 = ease_out(t_sec / 0.35)
        paste_card_with_shadow(frame, w1, 22, 185 + (1 - p1) * 28 + hover, alpha=p1 * exit_a)

        # Card 2 (Mid-Right tilted glass card): IRIS.MA Cadeau garanti
        if t_sec > 0.75:
            p2 = ease_out((t_sec - 0.75) / 0.35)
            c2 = make_glass_base(320, 215, radius=36)
            d2 = ImageDraw.Draw(c2)
            d2.text((28, 36), "OFFRE CADEAUX", font=fnt(17, True), fill=WHITE_MUTED, anchor="lm")
            d2.rounded_rectangle((26, 60, 196, 108), radius=24, fill=IRIS_ORANGE)
            d2.text((111, 84), "IRIS.MA", font=fnt(25, True), fill=WHITE, anchor="mm")
            d2.text((28, 142), "Cadeau garanti", font=fnt(28, True), fill=WHITE, anchor="lm")
            d2.text((28, 180), "15 - 30 Novembre", font=fnt(20, False), fill=IRIS_ORANGE_LT, anchor="lm")
            w2 = warp_card_3d(c2, tilt="right", amount=0.065)
            paste_card_with_shadow(frame, w2, 705, 510 + (1 - p2) * 28 - hover, alpha=p2 * exit_a)

        # Card 3 (Lower-Left compact glass card): 3 Paliers
        if t_sec > 1.65:
            p3 = ease_out((t_sec - 1.65) / 0.35)
            c3 = make_glass_base(285, 175, radius=34)
            d3 = ImageDraw.Draw(c3)
            d3.ellipse((28, 34, 42, 48), fill=IRIS_ORANGE)
            d3.text((54, 41), "Offert", font=fnt(22, True), fill=WHITE, anchor="lm")
            d3.text((28, 94), "3 Paliers", font=fnt(34, True), fill=WHITE, anchor="lm")
            d3.text((28, 136), "de cadeaux", font=fnt(25, False), fill=WHITE_SOFT, anchor="lm")
            w3 = warp_card_3d(c3, tilt="left", amount=0.05)
            paste_card_with_shadow(frame, w3, 28, 1020 + (1 - p3) * 24 + hover * 0.7, alpha=p3 * exit_a)

        # Center 2-Line Impact Typography at 2.0s ("ON N'OUBLIE / PERSONNE")
        if t_sec > 1.95:
            draw_center_impact_text(frame, "ON N'OUBLIE", "PERSONNE", 1380, (t_sec - 1.95) / 0.32)

    # ── SCENE 2: Dates + Palier 1 > 3000 DH -> Écouteurs (4.75s - 10.85s) ──────
    elif kind == "spatial_02_palier1":
        draw_dynamic_island(frame, "Palier 3 000 DH", "02", t_glob)

        # Upper-Left Chapter Card: 15 -> 30 Novembre
        c1 = make_glass_base(365, 155, radius=34)
        d1 = ImageDraw.Draw(c1)
        draw_icon_badge(d1, 58, 77, "calendar", bg_col=IRIS_ORANGE, fg_col=WHITE, r=34)
        d1.text((110, 52), "DU 15 AU 30 NOV", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
        d1.text((110, 96), "Offre Cadeaux", font=fnt(31, True), fill=WHITE, anchor="lm")
        w1 = warp_card_3d(c1, tilt="left", amount=0.06)
        p1 = ease_out(t_sec / 0.35)
        paste_card_with_shadow(frame, w1, 22, 190 + (1 - p1) * 24 + hover, alpha=p1 * exit_a)

        # Mid-Right Glass Card: Palier 01 > 3 000 DH
        if t_sec > 1.25:
            p2 = ease_out((t_sec - 1.25) / 0.35)
            c2 = make_glass_base(325, 205, radius=34)
            d2 = ImageDraw.Draw(c2)
            d2.text((28, 34), "PALIER 01 · COMMANDE", font=fnt(16, True), fill=WHITE_MUTED, anchor="lm")
            d2.text((28, 76), "Dès 3 000 DH", font=fnt(31, True), fill=WHITE, anchor="lm")
            d2.text((28, 116), "d'achats sur iris.ma", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
            draw_icon_badge(d2, 48, 164, "earphones", bg_col=IRIS_ORANGE, fg_col=WHITE, r=19)
            draw_icon_badge(d2, 92, 164, "gift", bg_col=IRIS_ORANGE, fg_col=WHITE, r=19)
            d2.text((126, 164), "FABOUR", font=fnt(26, True), fill=IRIS_ORANGE_LT, anchor="lm")
            w2 = warp_card_3d(c2, tilt="right", amount=0.065)
            paste_card_with_shadow(frame, w2, 695, 450 + (1 - p2) * 26 - hover, alpha=p2 * exit_a)

        # Lower-Right Product Spec Card when he holds up the earphones box
        if t_sec > 2.65:
            p3 = ease_out((t_sec - 2.65) / 0.35)
            c3 = make_glass_base(320, 200, radius=34)
            d3 = ImageDraw.Draw(c3)
            d3.ellipse((28, 32, 42, 46), fill=IRIS_ORANGE)
            d3.text((52, 39), "Cadeau #1", font=fnt(20, True), fill=WHITE, anchor="lm")
            d3.text((28, 86), "Écouteurs", font=fnt(35, True), fill=WHITE, anchor="lm")
            d3.text((28, 132), "Energy Sistem", font=fnt(26, True), fill=IRIS_ORANGE_LT, anchor="lm")
            d3.text((28, 168), "Son & Micro intégrés", font=fnt(19, False), fill=WHITE_SOFT, anchor="lm")
            w3 = warp_card_3d(c3, tilt="right", amount=0.055)
            paste_card_with_shadow(frame, w3, 700, 930 + (1 - p3) * 24 + hover * 0.8, alpha=p3 * exit_a)

        # Center 2-Line Impact Text (over dark vest at y=1370)
        if t_sec < 2.55:
            draw_center_impact_text(frame, "COMMANDE", "> 3 000 DH", 1370, (t_sec - 0.8) / 0.35)
        else:
            draw_center_impact_text(frame, "ÉCOUTEURS", "FABOUR", 1370, (t_sec - 2.55) / 0.35)

    # ── SCENE 3: Palier 2 > 7000 DH -> Sac à dos Lenovo 16" (11.00s - 15.55s) ──
    elif kind == "spatial_03_palier2":
        draw_dynamic_island(frame, "Palier 7 000 DH", "03", t_glob)

        # Upper-Left Chapter Card: Palier 02 > 7 000 DH
        c1 = make_glass_base(370, 158, radius=34)
        d1 = ImageDraw.Draw(c1)
        draw_icon_badge(d1, 58, 79, "bag", bg_col=IRIS_ORANGE, fg_col=WHITE, r=34)
        d1.text((110, 54), "PALIER 02 · ACHATS", font=fnt(18, True), fill=IRIS_ORANGE_LT, anchor="lm")
        d1.text((110, 98), "Plus de 7 000 DH", font=fnt(30, True), fill=WHITE, anchor="lm")
        w1 = warp_card_3d(c1, tilt="left", amount=0.06)
        p1 = ease_out(t_sec / 0.35)
        paste_card_with_shadow(frame, w1, 22, 190 + (1 - p1) * 24 + hover, alpha=p1 * exit_a)

        # Mid-Right Glass Card: Lenovo 16" Backpack specs
        if t_sec > 1.10:
            p2 = ease_out((t_sec - 1.10) / 0.35)
            c2 = make_glass_base(320, 210, radius=34)
            d2 = ImageDraw.Draw(c2)
            d2.ellipse((28, 34, 42, 48), fill=IRIS_ORANGE)
            d2.text((52, 41), "Cadeau #2", font=fnt(20, True), fill=WHITE, anchor="lm")
            d2.text((28, 90), "Sac Lenovo", font=fnt(35, True), fill=WHITE, anchor="lm")
            d2.text((28, 138), "Format 16\"", font=fnt(30, True), fill=IRIS_ORANGE_LT, anchor="lm")
            d2.text((28, 178), "2 bretelles · Confort", font=fnt(19, False), fill=WHITE_SOFT, anchor="lm")
            w2 = warp_card_3d(c2, tilt="right", amount=0.065)
            paste_card_with_shadow(frame, w2, 700, 470 + (1 - p2) * 24 - hover, alpha=p2 * exit_a)

        # Center 2-Line Impact Text over lower dark bag/vest (y=1420)
        if t_sec > 1.25:
            draw_center_impact_text(frame, "SAC LENOVO 16\"", "AYWELLI DYALK", 1420, (t_sec - 1.25) / 0.35)

    # ── SCENE 4: Palier 3 > 15000 DH -> Enceinte Bluetooth (15.75s - 19.05s) ───
    elif kind == "spatial_04_palier3":
        draw_dynamic_island(frame, "Palier 15 000 DH", "04", t_glob)

        # Left Vertical Ring-Gauge Glass Card
        c1 = make_glass_base(310, 390, radius=38)
        d1 = ImageDraw.Draw(c1)
        rcx, rcy, rr = 155, 138, 80
        d1.ellipse((rcx - rr, rcy - rr, rcx + rr, rcy + rr), outline=(255, 255, 255, 55), width=11)
        ring_p = ease_out(min(1.0, t_sec / 1.35))
        end_ang = -90 + int(360 * ring_p)
        if end_ang > -88:
            d1.arc((rcx - rr, rcy - rr, rcx + rr, rcy + rr), -90, end_ang, fill=IRIS_ORANGE, width=11)
        draw_icon_badge(d1, rcx, rcy, "speaker", bg_col=IRIS_ORANGE, fg_col=WHITE, r=40)
        val_k = round(15 * ring_p)
        d1.text((rcx, 278), f">{val_k} 000 DH", font=fnt(38, True), fill=WHITE, anchor="mm")
        d1.text((rcx, 328), "Palier 03 · Cadeau Max", font=fnt(20, False), fill=WHITE_SOFT, anchor="mm")
        w1 = warp_card_3d(c1, tilt="left", amount=0.065)
        p1 = ease_out(t_sec / 0.35)
        paste_card_with_shadow(frame, w1, 24, 880 + (1 - p1) * 26 + hover, alpha=p1 * exit_a)

        # Right Tilted Glass Card: Soundbliss Bluetooth Speaker
        if t_sec > 0.45:
            p2 = ease_out((t_sec - 0.45) / 0.35)
            c2 = make_glass_base(325, 210, radius=34)
            d2 = ImageDraw.Draw(c2)
            d2.text((28, 36), "CADEAU #3 · OFFERT", font=fnt(17, True), fill=IRIS_ORANGE_LT, anchor="lm")
            d2.rounded_rectangle((26, 60, 220, 108), radius=24, fill=IRIS_ORANGE)
            d2.text((123, 84), "SOUNDBLISS", font=fnt(23, True), fill=WHITE, anchor="mm")
            d2.text((28, 142), "Enceinte BT", font=fnt(32, True), fill=WHITE, anchor="lm")
            d2.text((28, 180), "Mebrouk 3lik !", font=fnt(21, False), fill=WHITE_SOFT, anchor="lm")
            w2 = warp_card_3d(c2, tilt="right", amount=0.06)
            paste_card_with_shadow(frame, w2, 695, 470 + (1 - p2) * 24 - hover, alpha=p2 * exit_a)

        # Center 2-Line Impact Text positioned over his dark vest (y=1330, above white desk!)
        draw_center_impact_text(frame, "ENCEINTE", "BLUETOOTH", 1330, (t_sec - 0.3) / 0.35)

    # ── SCENE 5: 3D Spatial Carousel ("3 Paliers = 3 Cadeaux", 19.20s - 23.70s) ─
    elif kind == "spatial_05_carousel":
        draw_dynamic_island(frame, "3 Paliers Cadeaux", "05", t_glob)

        # 2-Line Impact Title above carousel
        draw_center_impact_text(frame, "3 PALIERS", "3 CADEAUX", 1090, t_sec / 0.35)

        items = [
            ("earphones", "> 3 000 DH",  "Écouteurs"),
            ("bag",       "> 7 000 DH",  "Sac 16\""),
            ("speaker",   "> 15 000 DH", "Enceinte"),
        ]
        if t_sec < 1.35:
            focus = 0.0
        elif t_sec < 1.75:
            focus = ease_in_out((t_sec - 1.35) / 0.40)
        elif t_sec < 2.75:
            focus = 1.0
        elif t_sec < 3.15:
            focus = 1.0 + ease_in_out((t_sec - 2.75) / 0.40)
        else:
            focus = 2.0

        order = sorted(range(3), key=lambda idx: -abs(idx - focus))
        for idx in order:
            icon_k, thresh_txt, title_txt = items[idx]
            rel = idx - focus
            if rel < -1.5:
                rel += 3.0
            if rel > 1.5:
                rel -= 3.0
            closeness = clamp(1.0 - abs(rel))
            is_active = closeness > 0.65

            cw = round(260 + 80 * closeness)
            ch = round(260 + 80 * closeness)
            cx = round(W // 2 + rel * 335)
            cy = round(1470 - 35 * closeness + hover * (0.5 if is_active else -0.5))

            card = make_glass_base(cw, ch, radius=44, orange_mode=is_active)
            cd = ImageDraw.Draw(card)

            ir = round(42 + 12 * closeness)
            icx, icy = cw // 2, round(ch * 0.36)
            if is_active:
                draw_icon_badge(cd, icx, icy, icon_k, bg_col=WHITE, fg_col=IRIS_ORANGE, r=ir)
            else:
                draw_icon_badge(cd, icx, icy, icon_k, bg_col=(255, 255, 255, 45), fg_col=WHITE, r=ir)

            cd.text((cw // 2, round(ch * 0.68)), title_txt, font=fnt(round(28 + 12 * closeness), True), fill=WHITE, anchor="mm")
            cd.text((cw // 2, round(ch * 0.85)), thresh_txt, font=fnt(round(20 + 6 * closeness), True), fill=WHITE if is_active else IRIS_ORANGE_LT, anchor="mm")

            paste_card_with_shadow(frame, card, cx - cw // 2, cy - ch // 2, alpha=master_a)

    # ── SCENE 6: Finale Bento Dashboard + Floating Tags (23.95s - 27.85s) ──────
    elif kind == "spatial_06_close":
        draw_dynamic_island(frame, "Offre Limitée", "06", t_glob)

        # Left Tilted Floating Glass Badge (upper-left, completely clear of his face!)
        if t_sec > 0.15:
            p1 = ease_out((t_sec - 0.15) / 0.35)
            c1 = make_glass_base(340, 175, radius=34)
            d1 = ImageDraw.Draw(c1)
            draw_icon_badge(d1, 56, 72, "check", bg_col=IRIS_ORANGE, fg_col=WHITE, r=32)
            d1.text((104, 48), "SITE OFFICIEL", font=fnt(17, True), fill=WHITE_MUTED, anchor="lm")
            d1.text((104, 88), "iris.ma", font=fnt(38, True), fill=WHITE, anchor="lm")
            d1.text((28, 142), "L'affaire dial bseh", font=fnt(21, False), fill=IRIS_ORANGE_LT, anchor="lm")
            w1 = warp_card_3d(c1, tilt="left", amount=0.065)
            paste_card_with_shadow(frame, w1, 22, 195 + (1 - p1) * 24 + hover, alpha=p1 * exit_a)

        # Right Tilted Floating Glass Badge (mid-right beside his shoulder)
        if t_sec > 0.40:
            p2 = ease_out((t_sec - 0.40) / 0.35)
            c2 = make_glass_base(330, 180, radius=34)
            d2 = ImageDraw.Draw(c2)
            draw_icon_badge(d2, 56, 74, "bolt", bg_col=IRIS_ORANGE, fg_col=WHITE, r=32)
            d2.text((104, 46), "STOCK LIMITÉ", font=fnt(17, True), fill=IRIS_ORANGE_LT, anchor="lm")
            d2.text((104, 86), "Kono lwelin", font=fnt(30, True), fill=WHITE, anchor="lm")
            d2.text((104, 124), "Bali qbel ma ysali", font=fnt(20, True), fill=IRIS_ORANGE_LT, anchor="lm")
            w2 = warp_card_3d(c2, tilt="right", amount=0.065)
            paste_card_with_shadow(frame, w2, 695, 480 + (1 - p2) * 24 - hover, alpha=p2 * exit_a)

        # Center 2-Line Impact Title over his dark vest (y=1215, right above the Bento box!)
        draw_center_impact_text(frame, "DU 15 AU 30 NOV", "OFFRE LIMITÉE", 1215, t_sec / 0.35)

        # Bottom 3-Column Spatial Bento Dashboard Card (like "Testez avant d'acheter" at 00:31 in UGREEN!)
        bento_w, bento_h = 996, 360
        bento = make_glass_base(bento_w, bento_h, radius=44)
        bd = ImageDraw.Draw(bento)
        bd.text((42, 48), "Vos 3 paliers de cadeaux", font=fnt(32, True), fill=WHITE, anchor="lm")

        # Top-right status pill inside bento
        bd.rounded_rectangle((720, 24, 956, 72), radius=24, fill=(255, 138, 22, 65), outline=IRIS_ORANGE, width=2)
        bd.ellipse((744, 41, 758, 55), fill=IRIS_ORANGE)
        bd.text((850, 48), "15 - 30 Nov", font=fnt(22, True), fill=WHITE, anchor="mm")

        # 3 Inner Frosted Sub-Tiles with individual animated bars
        cols = [
            ("earphones", "> 3 000 DH",  "Écouteurs Energy"),
            ("bag",       "> 7 000 DH",  "Sac Lenovo 16\""),
            ("speaker",   "> 15 000 DH", "Enceinte BT"),
        ]
        for idx, (ic, th, nm) in enumerate(cols):
            tx = 30 + idx * 318
            ty = 94
            tw, th_box = 300, 236
            bd.rounded_rectangle((tx, ty, tx + tw, ty + th_box), radius=28, fill=(255, 255, 255, 28), outline=(255, 255, 255, 70), width=2)
            draw_icon_badge(bd, tx + 46, ty + 52, ic, bg_col=IRIS_ORANGE, fg_col=WHITE, r=26)
            bd.text((tx + 88, ty + 52), "OFFERT", font=fnt(20, True), fill=IRIS_ORANGE_LT, anchor="lm")
            bd.text((tx + 26, ty + 124), th, font=fnt(34, True), fill=WHITE, anchor="lm")
            bd.text((tx + 26, ty + 168), nm, font=fnt(22, False), fill=WHITE_SOFT, anchor="lm")

            # Progress bar at bottom of tile
            bx1, by, bx2 = tx + 26, ty + 206, tx + tw - 26
            bd.rounded_rectangle((bx1, by - 5, bx2, by + 5), radius=5, fill=(255, 255, 255, 55))
            bar_p = ease_out((t_sec - 0.25 - idx * 0.18) / 0.75)
            if bar_p > 0.02:
                bd.rounded_rectangle((bx1, by - 5, bx1 + round((bx2 - bx1) * bar_p), by + 5), radius=5, fill=IRIS_ORANGE)

        pb = ease_out(t_sec / 0.35)
        paste_card_with_shadow(frame, bento, (W - bento_w) // 2, 1390 + (1 - pb) * 32, alpha=pb * exit_a)

    return frame


SCENES = [
    ("spatial_01_hook",     4.45, 0.15),
    ("spatial_02_palier1",  6.10, 4.75),
    ("spatial_03_palier2",  4.55, 11.00),
    ("spatial_04_palier3",  3.30, 15.75),
    ("spatial_05_carousel", 4.50, 19.20),
    ("spatial_06_close",    3.90, 23.95),
]

def build_all():
    for name, dur, st_sec in SCENES:
        out_mov = OUT / f"{name}.mov"
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pixel_format", "rgba",
            "-video_size", f"{W}x{H}", "-framerate", str(FPS),
            "-i", "-", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
            str(out_mov)
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n_frames = round(dur * FPS)
        try:
            for i in range(n_frames):
                img = render_spatial_scene(name, i / FPS, dur, st_sec)
                proc.stdin.write(img.tobytes())
        finally:
            proc.stdin.close()
        rc = proc.wait()
        assert rc == 0, f"ffmpeg failed on {name}"
        print(f"[OK] Rendered {out_mov.name} ({dur:.2f}s, {n_frames} frames)")

if __name__ == "__main__":
    build_all()
