from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).parent / "current-timeline-graphics"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 1080, 1920
BG = (15, 16, 20, 228)
ORANGE = (255, 158, 28, 255)
WHITE = (250, 247, 241, 255)
MUTED = (205, 199, 190, 255)
FONT_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_REG = r"C:\Windows\Fonts\arial.ttf"

CARDS = [
    ("01_hook.png", "POV • PC PORTABLE JDDID ?", "3 JOURS APRÈS…", "KAMMEL SETUP MEN NHAR LWEL", "laptop"),
    ("02_sleeve.png", "PC À 7 000 DH ?", "SAC À DOS LENOVO 16″", "PROTÈGE TON PC DÈS LE 1ER JOUR", "bag"),
    ("03_mouse.png", "CONSEIL 02 • CONFORT", "SOURIS BSEH", "TRACKPAD = DIAL L9RAYA", "mouse"),
    ("04_setup.png", "CHECK TON SETUP", "ÉCRAN + STOCKAGE", "ET L’AUTONOMIE DYAL L-BATTERIE", "monitor"),
    ("05_tiers.png", "BLACK FRIDAY • IRIS", "3 PALIERS", "3 CADEAUX DIFFÉRENTS", "gift"),
    ("06_dates.png", "OFFRE DU", "15 → 30 NOVEMBRE", "KONO LWLIN • STOCK LIMITÉ", "calendar"),
    ("07_speaker.png", "CADEAU SETUP", "ENCEINTE BLUETOOTH", "MEBROUK 3LIK", "speaker"),
]


def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def fit_font(draw, text, path, start, max_width):
    size = start
    while size > 30:
        font = ImageFont.truetype(path, size)
        if draw.textbbox((0, 0), text, font=font)[2] <= max_width:
            return font
        size -= 2
    return ImageFont.truetype(path, size)


def icon(draw, kind, cx=882, cy=430):
    stroke = ORANGE
    cream = WHITE
    width = 12
    if kind in ("laptop", "bag"):
        rounded(draw, (cx-73, cy-58, cx+73, cy+40), 12, (0, 0, 0, 0), stroke, width)
        draw.line((cx-97, cy+58, cx+97, cy+58), fill=stroke, width=width)
        if kind == "bag":
            draw.arc((cx-33, cy-80, cx+33, cy-25), 180, 360, fill=stroke, width=width)
    elif kind == "mouse":
        draw.rounded_rectangle((cx-55, cy-80, cx+55, cy+80), radius=48, outline=stroke, width=width)
        draw.line((cx, cy-76, cx, cy-12), fill=stroke, width=width)
        draw.ellipse((cx-8, cy-57, cx+8, cy-38), fill=cream)
    elif kind == "monitor":
        rounded(draw, (cx-87, cy-64, cx+87, cy+43), 12, (0, 0, 0, 0), stroke, width)
        draw.line((cx, cy+44, cx, cy+68), fill=stroke, width=width)
        draw.line((cx-40, cy+70, cx+40, cy+70), fill=stroke, width=width)
    elif kind == "gift":
        rounded(draw, (cx-75, cy-12, cx+75, cy+78), 8, (0, 0, 0, 0), stroke, width)
        draw.rectangle((cx-86, cy-36, cx+86, cy-6), outline=stroke, width=width)
        draw.line((cx, cy-34, cx, cy+76), fill=cream, width=width)
        draw.arc((cx-53, cy-90, cx, cy-35), 180, 360, fill=stroke, width=width)
        draw.arc((cx, cy-90, cx+53, cy-35), 180, 360, fill=stroke, width=width)
    elif kind == "calendar":
        rounded(draw, (cx-78, cy-67, cx+78, cy+74), 16, (0, 0, 0, 0), stroke, width)
        draw.line((cx-77, cy-22, cx+77, cy-22), fill=stroke, width=width)
        for dx in (-42, 0, 42):
            draw.line((cx+dx, cy-80, cx+dx, cy-49), fill=cream, width=width)
        for dx in (-42, 0, 42):
            for dy in (5, 42):
                draw.ellipse((cx+dx-6, cy+dy-6, cx+dx+6, cy+dy+6), fill=stroke)
    elif kind == "speaker":
        rounded(draw, (cx-74, cy-83, cx+74, cy+83), 30, (0, 0, 0, 0), stroke, width)
        for radius in (31, 16):
            draw.ellipse((cx-radius, cy-radius-24, cx+radius, cy+radius-24), outline=cream, width=width-2)
        draw.ellipse((cx-5, cy+53, cx+5, cy+63), fill=stroke)


def make_card(filename, label, title, subtitle, kind):
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    # Compact upper-third panel: keeps the presenter's face and hands clear.
    rounded(draw, (44, 154, 1036, 612), 44, BG, (255, 255, 255, 55), 2)
    rounded(draw, (44, 154, 65, 612), 10, ORANGE)
    rounded(draw, (88, 190, 476, 246), 24, (255, 158, 28, 42), (255, 158, 28, 170), 2)
    label_font = ImageFont.truetype(FONT_BOLD, 24)
    draw.text((111, 202), label, font=label_font, fill=WHITE)

    title_font = fit_font(draw, title, FONT_BOLD, 62, 700)
    draw.text((94, 288), title, font=title_font, fill=WHITE, stroke_width=1, stroke_fill=(0, 0, 0, 100))
    sub_font = fit_font(draw, subtitle, FONT_REG, 36, 700)
    draw.text((98, 385), subtitle, font=sub_font, fill=MUTED)
    icon(draw, kind)
    # small orange sound-wave ticks lend the card a branded motion-graphics cue
    for i, h in enumerate((20, 34, 52, 34, 20)):
        x = 830 + i * 24
        draw.rounded_rectangle((x, 534-h/2, x+9, 534+h/2), radius=5, fill=ORANGE)
    image.save(OUT / filename)


for card in CARDS:
    make_card(*card)

print(f"Created {len(CARDS)} transparent title cards in {OUT}")
