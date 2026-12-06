"""
build_reel4_invoice_3d.py
=========================
Hero-Focus 3D French Pop-Up Invoice animation (`Card_03_Invoice_3D.mov`, 20.72s..31.70s @ 50fps)
for `Timeline 5` (`REEL 4 : 4 Preuves d'Originalité`):
- Smooth cinema spotlight backdrop (dims background so the 3D Invoice is 100% hero focus)
- Fast, snappy choreography synced to first voiceover pass (0.00s..4.50s -> 20.72s..25.22s):
  White paper unfolds -> FACTURE + Iris.ma logo -> SGM2I ICE + Client & Votre ICE ->
  Product rows -> Sous-total HT / TVA 20% / TOTAL TTC + Stamp -> 3 Checkmark Badges
- Clean bottom voice-synced titles at y=1660
"""

from pathlib import Path
import math
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from build_spatial_glass_style import (
    W, H,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE,
    fnt, fit_fnt_width, clamp, paste_card_with_shadow,
)
from build_reel4_tl5_clips import (
    FPS, OUT, SFX_OUT, MOD_SFX,
    ease_out_quint, ease_out_back, ease_in_out_cubic,
    scale_img, apply_alpha, make_dynamic_title_fn,
)
import build_reel4_tl5_clips as tl5_mod

tl5_mod.REBUILD_ONLY.update({
    "Card_03_Invoice_3D", "Title_03_A_Facture", "Title_03_B_Colis",
    "Title_03_C_Nominal", "Title_03_D_Incluse",
})
render_clip = tl5_mod.render_clip

LOGO_PATH = Path(r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\logo-outro\Iris-Official-Logo.png")

PAPER_BG = (249, 247, 242, 255)
INK_DARK = (22, 22, 26, 255)
INK_MUTED = (90, 90, 98, 255)
LINE_GRAY = (214, 210, 202, 255)
ROW_ALT = (241, 238, 231, 255)


def load_transparent_iris_logo(target_w=195):
    im = Image.open(LOGO_PATH).convert("RGBA")
    arr = np.array(im, dtype=np.int16)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    is_bg = (r > 228) & (g > 225) & (b > 218)
    arr[is_bg, 3] = 0
    near_bg = (r > 205) & (g > 202) & (b > 195) & (~is_bg)
    arr[near_bg, 3] = 140
    clean = Image.fromarray(arr.astype(np.uint8), "RGBA")
    bbox = clean.getbbox()
    if bbox:
        clean = clean.crop(bbox)
    aspect = clean.height / max(1, clean.width)
    return clean.resize((target_w, max(1, round(target_w * aspect))), Image.Resampling.LANCZOS)


def make_cinema_spotlight_backdrop():
    """Smooth dark radial cinema spotlight backdrop + subtle warm orange ambient glow behind the hero invoice."""
    yy, xx = np.mgrid[0:H, 0:W]
    dx = (xx - W * 0.5) / (W * 0.55)
    dy = (yy - 920.0) / (H * 0.42)
    dist2 = dx * dx + dy * dy
    # Darker edges (alpha ~ 215) to slightly softer center (alpha ~ 165)
    vignette_a = np.clip(165.0 + 50.0 * np.clip(dist2, 0.0, 1.0), 0, 225).astype(np.uint8)
    bg = np.zeros((H, W, 4), dtype=np.uint8)
    bg[..., 0] = 8
    bg[..., 1] = 10
    bg[..., 2] = 15
    bg[..., 3] = vignette_a
    base = Image.fromarray(bg, "RGBA")

    # Subtle warm orange ambient halo right behind the white invoice paper
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W // 2 - 420, 420, W // 2 + 420, 1380), fill=(255, 138, 22, 48))
    glow = glow.filter(ImageFilter.GaussianBlur(95))
    base.alpha_composite(glow)
    return base


def warp_3d_perspective(img, yaw_norm=0.04, pitch_norm=0.025):
    w, h = img.size
    dx_r = w * max(0.0, yaw_norm)
    dx_l = w * max(0.0, -yaw_norm)
    dy_b = h * abs(pitch_norm)
    pad_x, pad_y = 20, 28
    canvas = Image.new("RGBA", (w + pad_x * 2, h + pad_y * 2), (0, 0, 0, 0))
    canvas.alpha_composite(img, (pad_x, pad_y))
    cw, ch = canvas.size

    src_pts = [(pad_x, pad_y), (pad_x + w, pad_y), (pad_x + w, pad_y + h), (pad_x, pad_y + h)]
    dst_pts = [
        (pad_x + dx_l, pad_y + (dy_b if yaw_norm < 0 else 0)),
        (pad_x + w - dx_r, pad_y + (dy_b if yaw_norm > 0 else 0)),
        (pad_x + w - dx_r * 0.4, pad_y + h - (dy_b * 0.4 if yaw_norm > 0 else 0)),
        (pad_x + dx_l * 0.4, pad_y + h - (dy_b * 0.4 if yaw_norm < 0 else 0)),
    ]

    matrix = []
    for p1, p2 in zip(dst_pts, src_pts):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0]*p1[0], -p2[0]*p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1]*p1[0], -p2[1]*p1[1]])
    A = np.matrix(matrix, dtype=float)
    B = np.array(src_pts).reshape(8)
    coeffs = np.dot(np.linalg.inv(A.T * A) * A.T, B).A1
    return canvas.transform((cw, ch), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)


def draw_pop_element(base_img, draw_elem_fn, t_sec, t_trigger, lift_px=12):
    if t_sec < t_trigger:
        return
    p = ease_out_back((t_sec - t_trigger) / 0.30)
    a = clamp((t_sec - t_trigger) / 0.16)
    sc = 0.86 + 0.14 * p
    layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    draw_elem_fn(layer, ImageDraw.Draw(layer))
    if abs(sc - 1.0) > 0.005:
        bbox = layer.getbbox()
        if bbox:
            crop = layer.crop(bbox)
            sc_crop = scale_img(crop, sc)
            cx = (bbox[0] + bbox[2]) * 0.5
            cy = (bbox[1] + bbox[3]) * 0.5 - (1.0 - clamp(p)) * lift_px
            lifted = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
            lifted.alpha_composite(sc_crop, (round(cx - sc_crop.width * 0.5), round(cy - sc_crop.height * 0.5)))
            layer = lifted
    layer_a = apply_alpha(layer, a)
    if layer_a:
        base_img.alpha_composite(layer_a)


def make_invoice_3d_fn():
    logo_img = load_transparent_iris_logo(195)
    backdrop = make_cinema_spotlight_backdrop()
    iw, ih = 740, 920

    paper_template = Image.new("RGBA", (iw, ih), (0, 0, 0, 0))
    mask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, iw - 1, ih - 1), radius=30, fill=255)
    fill_p = Image.new("RGBA", (iw, ih), PAPER_BG)
    paper_template.paste(fill_p, (0, 0), mask)
    ImageDraw.Draw(paper_template).rounded_rectangle((1, 1, iw - 2, ih - 2), radius=30, outline=(228, 224, 216, 255), width=2)

    def draw_fn(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover):
        if alpha <= 0.01:
            return

        # 1. Cinema spotlight backdrop fades in smoothly to isolate & focus on the 3D Invoice
        bg_in = ease_out_quint(t_sec / 0.40)
        bg_a = clamp(bg_in * exit_a)
        bg_layer = apply_alpha(backdrop, bg_a)
        if bg_layer:
            im.alpha_composite(bg_layer)

        # Snappy entrance (0.30s) + subtle slow hero push-in over 5.16s
        paper_in = ease_out_quint(t_sec / 0.30)
        hero_push = 1.0 + 0.025 * ease_in_out_cubic(min(1.0, max(0.0, (t_sec - 0.8) / 3.8)))
        yaw = 0.042 * math.cos(t_sec * 0.85) - (1.0 - paper_in) * 0.16
        pitch = 0.02 + 0.012 * math.sin(t_sec * 0.95)

        sheet = paper_template.copy()

        # Beat 1 (t=0.20s): White paper -> FACTURE + Iris.ma logo pop up
        def _header(ly, d):
            d.text((44, 36), "FACTURE", font=fnt(54, True), fill=INK_DARK)
            d.rounded_rectangle((44, 108, 256, 144), radius=18, fill=WHITE, outline=INK_DARK, width=2)
            d.text((150, 126), "Facture n° 2026-0418", font=fnt(15, True), fill=INK_DARK, anchor="mm")
            d.rounded_rectangle((268, 108, 404, 144), radius=18, fill=WHITE, outline=INK_DARK, width=2)
            d.text((336, 126), "19 / 11 / 2026", font=fnt(15, True), fill=INK_DARK, anchor="mm")
            ly.alpha_composite(logo_img, (iw - logo_img.width - 44, 40))
            d.line((44, 166, iw - 44, 166), fill=LINE_GRAY, width=2)

        draw_pop_element(sheet, _header, t_sec, 0.20)

        # Beat 2 (t=0.55s): ÉMETTEUR (Iris.ma + SGM2I ICE) & CLIENT (Votre Société + Votre ICE)
        def _parties(ly, d):
            # Left: Iris.ma / SGM2I
            d.text((44, 186), "ÉMETTEUR", font=fnt(15, True), fill=IRIS_ORANGE)
            d.text((44, 212), "SGM2I S.A.R.L. (iris.ma)", font=fnt(19, True), fill=INK_DARK)
            d.text((44, 240), "ICE : 001542830000046", font=fnt(15, True), fill=INK_DARK)
            d.text((44, 264), "Tél : +212 05 30 31 64 21", font=fnt(15, False), fill=INK_MUTED)
            d.text((44, 288), "service.client@iris.ma", font=fnt(15, False), fill=INK_MUTED)
            d.text((44, 312), "Bd El Hachmi El Filali, Casablanca", font=fnt(14, False), fill=INK_MUTED)

            # Right: Client + highlighted ICE pill
            rx = iw - 44
            d.text((rx, 186), "CLIENT · À L'ATTENTION DE", font=fnt(15, True), fill=IRIS_ORANGE, anchor="ra")
            d.text((rx, 212), "Votre Société / Nom", font=fnt(19, True), fill=INK_DARK, anchor="ra")
            d.rounded_rectangle((rx - 252, 236, rx, 266), radius=8, fill=(255, 241, 224, 255), outline=IRIS_ORANGE, width=2)
            d.text((rx - 12, 251), "ICE : 00XXXXXXXXXXXXX", font=fnt(15, True), fill=IRIS_ORANGE, anchor="rm")
            d.text((rx, 278), "client@entreprise.ma", font=fnt(15, False), fill=INK_MUTED, anchor="ra")
            d.text((rx, 302), "Casablanca · Maroc", font=fnt(15, False), fill=INK_MUTED, anchor="ra")

        draw_pop_element(sheet, _parties, t_sec, 0.55)

        # Beat 3 (t=0.95s..1.65s): Table header & product lines pop up quickly
        def _table_hdr(ly, d):
            d.rectangle((44, 350, iw - 44, 394), fill=INK_DARK)
            d.text((62, 372), "DESCRIPTION", font=fnt(15, True), fill=WHITE, anchor="lm")
            d.text((415, 372), "PRIX HT", font=fnt(15, True), fill=WHITE, anchor="mm")
            d.text((532, 372), "QTÉ", font=fnt(15, True), fill=WHITE, anchor="mm")
            d.text((iw - 62, 372), "TOTAL", font=fnt(15, True), fill=WHITE, anchor="rm")

        draw_pop_element(sheet, _table_hdr, t_sec, 0.95)

        rows = [
            ("MacBook Air 13\" M3 · Scellé", "10 408 DH", "01", "10 408 DH", 1.15),
            ("Cartable Pro Anti-Choc 14\"",  "325 DH",    "01", "325 DH",    1.38),
            ("Garantie Constructeur 1 An",   "Incluse",   "01", "0 DH",      1.60),
        ]
        for idx, (desc, prix, qte, tot, trig) in enumerate(rows):
            ry0 = 394 + idx * 52
            def _row(ly, d, _y0=ry0, _idx=idx, _desc=desc, _prix=prix, _qte=qte, _tot=tot):
                bg = ROW_ALT if _idx % 2 == 1 else (253, 252, 249, 255)
                d.rectangle((44, _y0, iw - 44, _y0 + 52), fill=bg, outline=LINE_GRAY, width=1)
                d.text((62, _y0 + 26), _desc, font=fnt(17, _idx == 0), fill=INK_DARK, anchor="lm")
                d.text((415, _y0 + 26), _prix, font=fnt(16, False), fill=INK_DARK, anchor="mm")
                d.text((532, _y0 + 26), _qte, font=fnt(16, False), fill=INK_DARK, anchor="mm")
                d.text((iw - 62, _y0 + 26), _tot, font=fnt(17, True), fill=INK_DARK, anchor="rm")
            draw_pop_element(sheet, _row, t_sec, trig, lift_px=8)

        # Beat 4 (t=1.95s): Totals + Blue Official SGM2I Stamp + Footer pop up right on cue
        def _totals(ly, d):
            d.text((530, 584), "Sous-total HT :", font=fnt(17, True), fill=INK_MUTED, anchor="rm")
            d.text((iw - 62, 584), "10 733 DH", font=fnt(18, True), fill=INK_DARK, anchor="rm")
            d.text((530, 618), "TVA (20%) :", font=fnt(17, True), fill=INK_MUTED, anchor="rm")
            d.text((iw - 62, 618), "2 147 DH", font=fnt(18, True), fill=INK_DARK, anchor="rm")

            d.rounded_rectangle((44, 646, iw - 44, 702), radius=12, fill=INK_DARK)
            d.text((455, 674), "TOTAL TTC :", font=fnt(20, True), fill=WHITE, anchor="rm")
            d.text((iw - 62, 674), "12 880 DH", font=fnt(26, True), fill=IRIS_ORANGE_LT, anchor="rm")

            # Official Blue Stamp
            d.rounded_rectangle((48, 728, 308, 822), radius=14, outline=(36, 99, 198, 220), width=3)
            d.text((178, 754), "SGM2I · IRIS.MA", font=fnt(17, True), fill=(36, 99, 198, 235), anchor="mm")
            d.text((178, 778), "FACTURE CERTIFIÉE", font=fnt(14, True), fill=(36, 99, 198, 220), anchor="mm")
            d.text((178, 800), "Jointe dans le colis", font=fnt(13, False), fill=(36, 99, 198, 200), anchor="mm")

            d.text((iw - 44, 744), "CONDITIONS DE LIVRAISON", font=fnt(15, True), fill=INK_DARK, anchor="ra")
            d.text((iw - 44, 770), "Facture officielle jointe au colis", font=fnt(15, False), fill=INK_MUTED, anchor="ra")
            d.text((iw - 44, 794), "Paiement validé · Garantie 1 An", font=fnt(15, False), fill=INK_MUTED, anchor="ra")

            d.line((44, 846, iw - 44, 846), fill=LINE_GRAY, width=2)
            d.text((iw // 2, 882), "MERCI DE VOTRE CONFIANCE · WWW.IRIS.MA", font=fnt(16, True), fill=INK_DARK, anchor="mm")

        draw_pop_element(sheet, _totals, t_sec, 1.95, lift_px=10)

        warped = warp_3d_perspective(sheet, yaw_norm=yaw, pitch_norm=pitch)
        sc = (0.88 + 0.12 * paper_in) * hero_push
        w_s = scale_img(warped, sc)
        x = round((W - w_s.width) * 0.5)
        y = round(435 + (1.0 - paper_in) * 80 + hover * 1.4)
        paste_card_with_shadow(im, w_s, x, y, alpha=clamp(paper_in * exit_a))

        # Beat 5 (t=2.55s..3.55s): 3 Floating 3D Checkmark Badges cleanly along edges
        callouts = [
            (2.55, "Logo & ICE Iris.ma",  34,  415,  True),
            (3.05, "Votre Nom & ICE",     745, 560,  False),
            (3.55, "Prix, TVA & Total",   34,  1315, True),
        ]
        for trig, label, bx, by, org in callouts:
            if t_sec >= trig:
                cp = ease_out_back((t_sec - trig) / 0.30)
                ca = clamp((t_sec - trig) / 0.16) * exit_a
                pw, ph = 305, 54
                badge = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
                bd = ImageDraw.Draw(badge)
                fill_c = WHITE if not org else IRIS_ORANGE
                txt_c = INK_DARK if not org else WHITE
                out_c = INK_DARK if not org else WHITE
                bd.rounded_rectangle((2, 2, pw - 3, ph - 3), radius=27, fill=fill_c, outline=out_c, width=3)
                bd.ellipse((12, 11, 44, 43), fill=IRIS_ORANGE if not org else WHITE)
                chk_c = WHITE if not org else IRIS_ORANGE
                bd.line((20, 27, 26, 33, 36, 21), fill=chk_c, width=3)
                bd.text((54, ph // 2), label, font=fit_fnt_width(bd, label, 19, pw - 70, True, 14), fill=txt_c, anchor="lm")
                b_sc = scale_img(badge, 0.80 + 0.20 * cp)
                paste_card_with_shadow(
                    im, b_sc,
                    bx + (pw - b_sc.width) * 0.5,
                    by - (1.0 - clamp(cp)) * 16 + hover * 0.8,
                    alpha=ca
                )

    return draw_fn


def prep_paper_sfx():
    src = MOD_SFX / "SFX 06 - paper.wav"
    dst = SFX_OUT / "paper_unfold.wav"
    if src.exists():
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src), "-af", "volume=-3.5dB", str(dst)
        ], check=True)
        print("Prepared", dst)


def main():
    prep_paper_sfx()
    render_clip("Card_03_Invoice_3D", 5.16, 20.70, 4, make_invoice_3d_fn())

    titles = [
        ("Title_03_A_Facture",  20.70, 22.90, "PREUVE N°3",       "FACTURE OFFICIELLE", 1590),
        ("Title_03_B_Colis",    22.90, 25.86, "TES INFORMATIONS", "WEST LE COLIS",      1590),
    ]
    for name, s, e, l1, l2, yy in titles:
        render_clip(name, e - s, s, 6, make_dynamic_title_fn(l1, l2, yy))

    print("Rendered Snappy 5.16s Hero-Focus 3D Invoice + aligned titles successfully!")


if __name__ == "__main__":
    main()
