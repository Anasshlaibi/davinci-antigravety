"""
build_clean_story_graphics.py
=============================
Generates 7 compact, floating, ZERO-BLACK, 2x-supersampled motion graphic overlays
for 'Timeline 1 - Graphics Draft' (1080x1920 @ 50fps, QuickTime Animation RGBA).
"""

from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\current-timeline-graphics\v2")
OUT.mkdir(parents=True, exist_ok=True)

W, H, FPS = 1080, 1920, 50

# Supersampled ROI canvas for ultra-clean anti-aliased vector drawing
# Active region on 1080x1920 is x in [90..990] (w=900), y in [1260..1780] (h=520)
ROI_X, ROI_Y = 90, 1260
ROI_W, ROI_H = 900, 520
SS = 2
SW, SH = ROI_W * SS, ROI_H * SS

# ── STRICTLY ZERO-BLACK PALETTE ────────────────────────────────────────────────
CREAM       = (255, 252, 246, 248)   # Warm ivory/cream surface
CREAM_SOFT  = (255, 246, 232, 242)   # Secondary warm cream tint
ORANGE      = (255, 136, 18, 255)    # Iris primary vibrant orange
ORANGE_LT   = (255, 168, 52, 255)    # Lighter warm amber
ORANGE_BG   = (255, 236, 210, 245)   # Soft peach badge fill
ORANGE_BDR  = (255, 182, 92, 235)    # Warm gold-orange border
COPPER_DARK = (158, 62, 6, 255)      # Deep warm terracotta/copper for primary text (NO BLACK!)
COPPER_MID  = (192, 96, 28, 255)     # Medium warm bronze for secondary labels
WHITE       = (255, 253, 250, 255)   # Crisp warm white
EMERALD     = (22, 168, 98, 255)     # Fresh green for "FABOUR / OFFERT"
EMERALD_BG  = (228, 250, 238, 248)   # Soft mint pill surface
CORAL       = (242, 88, 58, 255)     # Warm coral for crossed-out discount / urgency pulse
SHADOW_COL  = (145, 58, 8, 52)       # Warm amber shadow (zero black!)

FONT_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_R = r"C:\Windows\Fonts\arial.ttf"
_font_cache = {}

def fnt(size, bold=True):
    key = (max(8, int(size * SS)), bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, key[0])
    return _font_cache[key]

# ── Easing & Math Helpers ──────────────────────────────────────────────────────
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3

def ease_in_out(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x

def spring(x, overshoot=1.08):
    x = clamp(x)
    if x < 0.7:
        return max(0.35, (x / 0.7) ** 1.4 * overshoot)
    t = (x - 0.7) / 0.3
    return overshoot - (overshoot - 1.0) * (1.0 - (1.0 - t) ** 2)

def lerp(a, b, t):
    return a + (b - a) * t

# ── Drawing Primitives (in ROI coordinates 0..900, 0..520, auto-scaled by SS) ──
def S(val):
    if isinstance(val, (tuple, list)):
        return tuple(round(v * SS) for v in val)
    return round(val * SS)

def rrect(d, box, r, fill=None, outline=None, width=2):
    d.rounded_rectangle(S(box), radius=S(r), fill=fill, outline=outline, width=max(1, S(width)))

def circle(d, cx, cy, r, fill=None, outline=None, width=2):
    d.ellipse(S((cx - r, cy - r, cx + r, cy + r)), fill=fill, outline=outline, width=max(1, S(width)))

def draw_text(d, xy, txt, size, fill=COPPER_DARK, bold=True, anchor="la"):
    d.text(S(xy), txt, font=fnt(size, bold), fill=fill, anchor=anchor)

def pill(d, cx, cy, w, h, fill, outline=None, width=2):
    rrect(d, (cx - w/2, cy - h/2, cx + w/2, cy + h/2), h/2, fill=fill, outline=outline, width=width)

_shadow_cache = {}
def paste_shadow_card(canvas, box, radius):
    """Pastes a cached warm amber soft-shadow for a floating card (zero black, super fast)."""
    x1, y1, x2, y2 = box
    w, h = round(x2 - x1), round(y2 - y1)
    key = (w, h, round(radius))
    pad = 24
    if key not in _shadow_cache:
        sh = Image.new("RGBA", S((w + pad*2, h + pad*2)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        rrect(sd, (pad + 3, pad + 8, pad + w + 3, pad + h + 11), radius, fill=SHADOW_COL)
        _shadow_cache[key] = sh.filter(ImageFilter.GaussianBlur(10 * SS))
    canvas.alpha_composite(_shadow_cache[key], S((x1 - pad, y1 - pad)))

# ── Clean Vector Micro-Icons ───────────────────────────────────────────────────
def icon_gift(d, cx, cy, scale=1.0, open_prog=0.0):
    s = scale
    circle(d, cx, cy, 46 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    bw, bh = 44 * s, 34 * s
    by = cy + 6 * s
    rrect(d, (cx - bw/2, by - bh/2 + 6*s, cx + bw/2, by + bh/2), 6*s, fill=ORANGE, outline=WHITE, width=2)
    d.rectangle(S((cx - 5*s, by - bh/2 + 6*s, cx + 5*s, by + bh/2)), fill=WHITE)
    lift = 8 * s * open_prog
    ly = by - bh/2 - 4*s - lift
    rrect(d, (cx - bw/2 - 4*s, ly, cx + bw/2 + 4*s, ly + 12*s), 4*s, fill=ORANGE_LT, outline=WHITE, width=2)
    d.rectangle(S((cx - 5*s, ly, cx + 5*s, ly + 12*s)), fill=WHITE)
    d.arc(S((cx - 18*s, ly - 13*s, cx - 1*s, ly + 3*s)), 160, 360, fill=ORANGE, width=max(1, S(3.5*s)))
    d.arc(S((cx + 1*s, ly - 13*s, cx + 18*s, ly + 3*s)), 180, 20, fill=ORANGE, width=max(1, S(3.5*s)))

def icon_tag_no_discount(d, cx, cy, scale=1.0):
    s = scale
    circle(d, cx, cy, 46 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    rrect(d, (cx - 30*s, cy - 20*s, cx + 30*s, cy + 20*s), 8*s, fill=WHITE, outline=ORANGE, width=3*s)
    draw_text(d, (cx, cy), "%", int(28*s), fill=ORANGE, bold=True, anchor="mm")
    d.line(S((cx - 24*s, cy + 16*s, cx + 24*s, cy - 16*s)), fill=CORAL, width=max(1, S(4*s)))

def icon_calendar(d, cx, cy, scale=1.0):
    s = scale
    circle(d, cx, cy, 48 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    w, h = 54 * s, 50 * s
    rrect(d, (cx - w/2, cy - h/2 + 3*s, cx + w/2, cy + h/2 + 3*s), 10*s, fill=WHITE, outline=ORANGE, width=2.5*s)
    rrect(d, (cx - w/2, cy - h/2 + 3*s, cx + w/2, cy - h/2 + 18*s), 8*s, fill=ORANGE)
    for rx in (-14*s, 14*s):
        rrect(d, (cx + rx - 3*s, cy - h/2 - 4*s, cx + rx + 3*s, cy - h/2 + 9*s), 3*s, fill=COPPER_DARK)
    draw_text(d, (cx, cy + 11*s), "15-30", int(16*s), fill=COPPER_DARK, bold=True, anchor="mm")

def icon_earphones(d, cx, cy, scale=1.0, wave_phase=0.0):
    s = scale
    circle(d, cx, cy, 48 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    d.arc(S((cx - 26*s, cy - 28*s, cx + 26*s, cy + 20*s)), 180, 360, fill=ORANGE, width=max(1, S(4.5*s)))
    rrect(d, (cx - 30*s, cy - 6*s, cx - 16*s, cy + 22*s), 6*s, fill=ORANGE, outline=WHITE, width=1.5*s)
    rrect(d, (cx + 16*s, cy - 6*s, cx + 30*s, cy + 22*s), 6*s, fill=ORANGE, outline=WHITE, width=1.5*s)
    for i, bh in enumerate((10, 18, 12)):
        bx = cx + (i - 1) * 7 * s
        h_mod = bh * s * (0.75 + 0.25 * math.sin(wave_phase * 6 + i * 1.3))
        rrect(d, (bx - 2*s, cy + 4*s - h_mod/2, bx + 2*s, cy + 4*s + h_mod/2), 2*s, fill=EMERALD)

def icon_backpack(d, cx, cy, scale=1.0):
    s = scale
    circle(d, cx, cy, 48 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    d.arc(S((cx - 12*s, cy - 34*s, cx + 12*s, cy - 14*s)), 180, 360, fill=COPPER_DARK, width=max(1, S(3.5*s)))
    rrect(d, (cx - 24*s, cy - 22*s, cx + 24*s, cy + 26*s), 12*s, fill=ORANGE, outline=WHITE, width=2*s)
    rrect(d, (cx - 17*s, cy - 2*s, cx + 17*s, cy + 20*s), 7*s, fill=WHITE)
    draw_text(d, (cx, cy + 9*s), '16"', int(15*s), fill=COPPER_DARK, bold=True, anchor="mm")

def icon_speaker(d, cx, cy, scale=1.0, wave_phase=0.0):
    s = scale
    circle(d, cx, cy, 48 * s, fill=ORANGE_BG, outline=ORANGE_BDR, width=2)
    rrect(d, (cx - 26*s, cy - 28*s, cx + 10*s, cy + 28*s), 12*s, fill=ORANGE, outline=WHITE, width=2*s)
    circle(d, cx - 8*s, cy - 9*s, 9*s, fill=WHITE)
    circle(d, cx - 8*s, cy - 9*s, 3.5*s, fill=ORANGE)
    circle(d, cx - 8*s, cy + 13*s, 6*s, fill=WHITE)
    for k in (1, 2):
        rad = (16 + k * 11 + 3 * math.sin(wave_phase * 8 - k)) * s
        d.arc(S((cx - 2*s - rad, cy - rad, cx - 2*s + rad, cy + rad)), -42, 42, fill=EMERALD if k==2 else ORANGE, width=max(1, S(3.2*s)))

def draw_check_pill(d, cx, cy, w, h, label, fill=EMERALD):
    """Draws a pill with text + a clean vector checkmark (no missing unicode glyphs!)."""
    pill(d, cx, cy, w, h, fill=fill, outline=None)
    draw_text(d, (cx - 12, cy), label, 17, fill=WHITE, bold=True, anchor="mm")
    # Vector checkmark on the right side of the pill
    kx = cx + w/2 - 22
    ky = cy
    d.line(S((kx - 7, ky, kx - 2, ky + 6, kx + 8, ky - 6)), fill=WHITE, width=max(1, S(2.8)))

# ── 7 Story-Driven Scene Renderers ─────────────────────────────────────────────
def render_scene(kind, t_sec, duration):
    u = clamp(t_sec / duration)
    enter = ease_out(t_sec / 0.32)
    exit_a = ease_out((duration - t_sec) / 0.26)
    master_alpha = clamp(enter * exit_a)
    y_slide = (1.0 - enter) * 28

    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))

    # ── 1. HOOK: Pas de remise ? -> On n'oublie personne (0.20s - 4.55s) ───────
    if kind == "01_hook":
        box = (110, 175, 790, 335)
        paste_shadow_card(canvas, box, 36)
        d = ImageDraw.Draw(canvas)
        rrect(d, box, 36, fill=CREAM, outline=ORANGE_BDR, width=2.5)

        if t_sec < 1.85:
            icon_tag_no_discount(d, 185, 255, scale=0.95 * spring(t_sec / 0.4))
            pill(d, 385, 214, 250, 34, fill=ORANGE_BG, outline=ORANGE_BDR, width=1.5)
            draw_text(d, (385, 214), "PAS EN VENTE FLASH ?", 17, fill=COPPER_DARK, bold=True, anchor="mm")
            draw_text(d, (256, 264), "MA FIHCH REMISE ?", 34, fill=ORANGE, bold=True, anchor="lm")
            draw_text(d, (256, 304), "Produit bla promo ? Aucun souci", 20, fill=COPPER_MID, bold=False, anchor="lm")
        else:
            t2 = t_sec - 1.85
            pop = spring(t2 / 0.38)
            icon_gift(d, 185, 255, scale=0.98 * pop, open_prog=ease_out(t2 / 0.6))
            draw_check_pill(d, 392, 212, 268, 34, "MAKAYNCH MOCHKIL", fill=EMERALD)
            draw_text(d, (256, 263), "ON N'OUBLIE PERSONNE", 33, fill=COPPER_DARK, bold=True, anchor="lm")
            draw_text(d, (256, 304), "Des cadeaux offerts sur tes achats !", 21, fill=ORANGE, bold=True, anchor="lm")

    # ── 2. DATES: Du 15 au 30 Novembre (4.80s - 6.50s) ─────────────────────────
    elif kind == "02_dates":
        box = (130, 175, 770, 335)
        paste_shadow_card(canvas, box, 36)
        d = ImageDraw.Draw(canvas)
        rrect(d, box, 36, fill=CREAM, outline=ORANGE_BDR, width=2.5)

        icon_calendar(d, 205, 255, scale=0.96 * spring(t_sec / 0.35))
        pill(d, 388, 210, 232, 32, fill=ORANGE, outline=None)
        draw_text(d, (388, 210), "BLACK NOVEMBER • IRIS", 16, fill=WHITE, bold=True, anchor="mm")

        draw_text(d, (272, 258), "DU 15 AU 30 NOVEMBRE", 32, fill=COPPER_DARK, bold=True, anchor="lm")

        # Animated progress gauge from 15 to 30
        gx1, gy, gx2 = 274, 302, 725
        rrect(d, (gx1, gy - 7, gx2, gy + 7), 7, fill=ORANGE_BG)
        prog = ease_in_out((t_sec - 0.15) / 1.1)
        gw = max(18, (gx2 - gx1) * prog)
        rrect(d, (gx1, gy - 7, gx1 + gw, gy + 7), 7, fill=ORANGE)
        circle(d, gx1 + gw, gy, 10, fill=EMERALD, outline=WHITE, width=2)

    # ── 3. PALIER 1: > 3 000 DH -> Écouteurs Energy Sistem (6.55s - 10.80s) ────
    elif kind == "03_palier1":
        top_box = (230, 130, 670, 182)
        paste_shadow_card(canvas, top_box, 26)
        d = ImageDraw.Draw(canvas)
        rrect(d, top_box, 26, fill=ORANGE, outline=WHITE, width=2)
        draw_text(d, (450, 156), "PALIER 1  •  COMMANDE > 3 000 DH", 22, fill=WHITE, bold=True, anchor="mm")

        if t_sec > 0.65:
            t2 = t_sec - 0.65
            c_enter = ease_out(t2 / 0.32)
            dy = round((1.0 - c_enter) * 20)
            box = (110, 196 + dy, 790, 344 + dy)
            paste_shadow_card(canvas, box, 34)
            d = ImageDraw.Draw(canvas)
            rrect(d, box, 34, fill=CREAM, outline=ORANGE_BDR, width=2.5)

            icon_earphones(d, 182, 270 + dy, scale=0.95 * spring(t2 / 0.38), wave_phase=t_sec)
            draw_text(d, (248, 250 + dy), "ÉCOUTEURS ENERGY", 28, fill=COPPER_DARK, bold=True, anchor="lm")
            draw_text(d, (248, 292 + dy), "Energy Sistem • Son & Micro", 20, fill=COPPER_MID, bold=False, anchor="lm")

            if t2 > 0.25:
                bp = spring((t2 - 0.25) / 0.32)
                if bp > 0.65:
                    draw_check_pill(d, 686, 270 + dy, 154, 44, "FABOUR", fill=EMERALD)

    # ── 4. PALIER 2: > 7 000 DH -> Sac à dos Lenovo 16" (11.05s - 15.45s) ─────
    elif kind == "04_palier2":
        top_box = (230, 210, 670, 262)
        paste_shadow_card(canvas, top_box, 26)
        d = ImageDraw.Draw(canvas)
        rrect(d, top_box, 26, fill=ORANGE, outline=WHITE, width=2)
        draw_text(d, (450, 236), "PALIER 2  •  ACHATS > 7 000 DH", 22, fill=WHITE, bold=True, anchor="mm")

        if t_sec > 0.85:
            t2 = t_sec - 0.85
            c_enter = ease_out(t2 / 0.32)
            dy = round((1.0 - c_enter) * 20)
            box = (110, 276 + dy, 790, 424 + dy)
            paste_shadow_card(canvas, box, 34)
            d = ImageDraw.Draw(canvas)
            rrect(d, box, 34, fill=CREAM, outline=ORANGE_BDR, width=2.5)

            icon_backpack(d, 182, 350 + dy, scale=0.95 * spring(t2 / 0.38))
            draw_text(d, (248, 330 + dy), "SAC À DOS LENOVO 16\"", 27, fill=COPPER_DARK, bold=True, anchor="lm")
            draw_text(d, (248, 372 + dy), "Protection 16 pouces • Confort", 20, fill=COPPER_MID, bold=False, anchor="lm")

            if t2 > 0.25:
                bp = spring((t2 - 0.25) / 0.32)
                if bp > 0.65:
                    draw_check_pill(d, 686, 350 + dy, 154, 44, "OFFERT", fill=EMERALD)

    # ── 5. PALIER 3: > 15 000 DH -> Enceinte Bluetooth (15.75s - 19.00s) ──────
    elif kind == "05_palier3":
        top_box = (220, 140, 680, 192)
        paste_shadow_card(canvas, top_box, 26)
        d = ImageDraw.Draw(canvas)
        rrect(d, top_box, 26, fill=ORANGE, outline=WHITE, width=2)
        draw_text(d, (450, 166), "PALIER 3  •  ACHATS > 15 000 DH", 22, fill=WHITE, bold=True, anchor="mm")

        if t_sec > 0.45:
            t2 = t_sec - 0.45
            c_enter = ease_out(t2 / 0.30)
            dy = round((1.0 - c_enter) * 18)
            box = (110, 206 + dy, 790, 354 + dy)
            paste_shadow_card(canvas, box, 34)
            d = ImageDraw.Draw(canvas)
            rrect(d, box, 34, fill=CREAM, outline=ORANGE_BDR, width=2.5)

            icon_speaker(d, 182, 280 + dy, scale=0.96 * spring(t2 / 0.35), wave_phase=t_sec)
            draw_text(d, (248, 260 + dy), "ENCEINTE BLUETOOTH", 27, fill=COPPER_DARK, bold=True, anchor="lm")
            draw_text(d, (248, 302 + dy), "Soundbliss • Sans fil", 20, fill=COPPER_MID, bold=False, anchor="lm")

            if t2 > 0.20:
                bp = spring((t2 - 0.20) / 0.30)
                if bp > 0.65:
                    draw_check_pill(d, 686, 280 + dy, 158, 44, "OFFERTE", fill=EMERALD)

    # ── 6. RECAP: 3 Paliers = 3 Cadeaux Différents (19.30s - 23.65s) ──────────
    elif kind == "06_tiers":
        hdr = (205, 65, 695, 117)
        paste_shadow_card(canvas, hdr, 26)
        d = ImageDraw.Draw(canvas)
        rrect(d, hdr, 26, fill=ORANGE, outline=WHITE, width=2)
        draw_text(d, (450, 91), "3 PALIERS  =  3 CADEAUX OFFERTS", 22, fill=WHITE, bold=True, anchor="mm")

        rows = [
            (0.28, "1", "> 3 000 DH",  "Écouteurs Energy Sistem", "FABOUR"),
            (0.68, "2", "> 7 000 DH",  "Sac à dos Lenovo 16\"",   "OFFERT"),
            (1.08, "3", "> 15 000 DH", "Enceinte Bluetooth",      "OFFERTE"),
        ]
        for idx, (delay, num, thresh, gift, tag) in enumerate(rows):
            if t_sec < delay:
                continue
            rt = t_sec - delay
            rp = ease_out(rt / 0.30)
            ry = 134 + idx * 96 + round((1.0 - rp) * 22)
            rbox = (115, ry, 785, ry + 80)
            paste_shadow_card(canvas, rbox, 26)
            d = ImageDraw.Draw(canvas)
            rrect(d, rbox, 26, fill=CREAM, outline=ORANGE_BDR, width=2)

            circle(d, 160, ry + 40, 24, fill=ORANGE)
            draw_text(d, (160, ry + 40), num, 22, fill=WHITE, bold=True, anchor="mm")

            pill(d, 278, ry + 40, 156, 42, fill=ORANGE_BG, outline=ORANGE_BDR, width=1.5)
            draw_text(d, (278, ry + 40), thresh, 20, fill=COPPER_DARK, bold=True, anchor="mm")

            draw_text(d, (374, ry + 40), gift, 22, fill=COPPER_DARK, bold=True, anchor="lm")

            pill(d, 712, ry + 40, 108, 36, fill=EMERALD)
            draw_text(d, (712, ry + 40), tag, 16, fill=WHITE, bold=True, anchor="mm")

    # ── 7. OUTRO CTA: Offre Limitée • Bali Qbel Ma Ysali (24.00s - 27.85s) ────
    elif kind == "07_close":
        top_box = (255, 130, 645, 184)
        paste_shadow_card(canvas, top_box, 27)
        d = ImageDraw.Draw(canvas)
        rrect(d, top_box, 27, fill=CREAM, outline=ORANGE, width=2.5)
        draw_text(d, (365, 157), "iris.ma", 28, fill=ORANGE, bold=True, anchor="mm")
        d.line(S((438, 142, 438, 172)), fill=ORANGE_BDR, width=max(1, S(2)))
        draw_text(d, (540, 157), "15 - 30 NOV", 20, fill=COPPER_DARK, bold=True, anchor="mm")

        box = (125, 198, 775, 348)
        paste_shadow_card(canvas, box, 34)
        d = ImageDraw.Draw(canvas)
        rrect(d, box, 34, fill=CREAM, outline=ORANGE_BDR, width=2.5)

        icon_calendar(d, 200, 273, scale=0.94 * spring(t_sec / 0.35))
        draw_text(d, (268, 244), "OFFRE & STOCK LIMITÉS", 31, fill=COPPER_DARK, bold=True, anchor="lm")
        draw_text(d, (268, 284), "Kono lwelin • Bali qbel ma ysali !", 21, fill=ORANGE, bold=True, anchor="lm")

        # Animated stock bar + live pulse dot
        gx1, gy, gx2 = 268, 320, 715
        rrect(d, (gx1, gy - 6, gx2, gy + 6), 6, fill=ORANGE_BG)
        # Fills then gently pulses
        fill_p = ease_out(max(0.0, (t_sec - 0.2) / 0.9))
        rrect(d, (gx1, gy - 6, gx1 + (gx2 - gx1) * fill_p, gy + 6), 6, fill=ORANGE)
        pulse_r = 7 + 3 * (math.sin(t_sec * 9) ** 2)
        circle(d, 742, gy, pulse_r, fill=CORAL)

    # Downsample 2x supersampled ROI to 1x (900x520) with LANCZOS
    roi_1x = canvas.resize((ROI_W, ROI_H), Image.Resampling.LANCZOS)
    if master_alpha < 0.999:
        roi_1x.putalpha(roi_1x.getchannel("A").point(lambda a: round(a * master_alpha)))

    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(roi_1x, (ROI_X, ROI_Y + round(y_slide)))
    return full


SCENES = [
    ("01_hook",    4.35, 0.20),
    ("02_dates",   1.70, 4.80),
    ("03_palier1", 4.25, 6.55),
    ("04_palier2", 4.40, 11.05),
    ("05_palier3", 3.25, 15.75),
    ("06_tiers",   4.35, 19.30),
    ("07_close",   3.85, 24.00),
]

def build_all():
    for name, dur, start_sec in SCENES:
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
        mid_frame = round(dur * 0.62 * FPS)
        try:
            for i in range(n_frames):
                img = render_scene(name, i / FPS, dur)
                if i == mid_frame:
                    img.save(OUT / f"{name}_preview.png")
                proc.stdin.write(img.tobytes())
        finally:
            proc.stdin.close()
        rc = proc.wait()
        assert rc == 0, f"ffmpeg failed on {name}"
        print(f"[OK] Rendered {out_mov.name} ({dur:.2f}s, {n_frames} frames)")

if __name__ == "__main__":
    build_all()
