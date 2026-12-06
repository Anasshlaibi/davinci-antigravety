"""
build_reel4_final_sync.py
=========================
1. Slices the user's uploaded premium SFX pack (`uploaded_media_1795103598118.mp3`) into 10 crisp WAV cues.
2. Re-renders ONLY the post-20.70s clips to match the user's trimmed Timeline 5 (`35.72s` total):
   - Island_04_Preuve3 (20.70s..25.86s) & Island_05_Preuve4 (25.86s..35.72s)
   - Card_04_Garantie (25.86s..32.80s)
   - Card_04_Bento_4_Preuves (25.86s..35.72s, bars finish at 32.50s right when speech ends!)
   - Title_04_A/B/C (25.86s..33.50s, cleanly exiting as speech finishes!)
"""

from pathlib import Path
import glob
import os
import subprocess
from PIL import Image, ImageDraw

from build_spatial_glass_style import (
    W, H,
    IRIS_ORANGE, IRIS_ORANGE_LT, WHITE, WHITE_SOFT,
    fnt, fit_fnt_width, clamp,
    make_glass_base, paste_card_with_shadow,
    draw_icon_badge,
)
import build_reel4_tl5_clips as tl5

tl5.REBUILD_ONLY.update({
    "Island_04_Preuve3", "Island_05_Preuve4",
    "Card_04_Garantie", "Card_04_Bento_4_Preuves",
    "Title_04_A_Garantie", "Title_04_B_Iris", "Title_04_C_Wadhin",
})

FPS = tl5.FPS
OUT = tl5.OUT
SFX_OUT = tl5.SFX_OUT


def slice_user_sfx():
    up_dir = r"C:\Users\HELIOS NEO 16\.gemini\antigravity\brain\1bf8729d-35b5-47c2-9785-ebf0f1296759\.user_uploaded"
    pack = max(glob.glob(os.path.join(up_dir, "uploaded_media_*")), key=os.path.getmtime)
    slices = [
        ("sfx_u01_ticks.wav",         0.00, 0.62, -4.0),
        ("sfx_u02_pop.wav",           1.34, 0.34, -3.0),
        ("sfx_u03_pop2.wav",          2.58, 0.36, -3.0),
        ("sfx_u04_whoosh_hit.wav",    3.92, 0.72, -3.5),
        ("sfx_u05_typing.wav",        5.16, 0.72, -3.5),
        ("sfx_u06_zip.wav",           6.45, 0.85, -4.0),
        ("sfx_u07_click.wav",         7.96, 0.34, -3.0),
        ("sfx_u08_double_pop.wav",    9.70, 0.70, -3.0),
        ("sfx_u09_impact.wav",       10.96, 0.94, -4.0),
        ("sfx_u10_whoosh_smooth.wav",12.50, 0.80, -4.0),
    ]
    for name, ss, dur, db in slices:
        dst = SFX_OUT / name
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", pack,
            "-af", f"afade=t=out:st={max(0.05, dur-0.06):.3f}:d=0.06,volume={db}dB",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dst)
        ], check=True)
    print(f"Sliced {len(slices)} crisp premium SFX cues from {os.path.basename(pack)}")


def make_bento_settled_fn():
    """All 4 proof progress bars finish smoothly by t=6.6s (~32.46s right as speech ends!), then hold cleanly."""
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

        all_done = t_sec > 5.8
        bd.rounded_rectangle((734, 22, 968, 66), radius=22, fill=IRIS_ORANGE if all_done else (255, 138, 22, 70), outline=IRIS_ORANGE, width=2)
        bd.ellipse((754, 38, 766, 50), fill=WHITE if all_done else IRIS_ORANGE)
        bd.text((860, 44), "100% Original", font=fnt(20, True), fill=WHITE, anchor="mm")

        for idx, (ic, tag, nm) in enumerate(cols):
            tx = 26 + idx * 240
            ty = 86
            tw, th_box = 228, 224
            tile_p = tl5.ease_out_quint((t_sec - (0.12 + idx * 0.28)) / 0.40)
            bar_p = tl5.ease_out_quint((t_sec - (0.30 + idx * 1.10)) / 0.90)
            is_done = bar_p > 0.92

            bd.rounded_rectangle(
                (tx, ty, tx + tw, ty + th_box), radius=26,
                fill=(255, 255, 255, 36 if is_done else 22),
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
        b_s = tl5.scale_img(bento, scale)
        x = (W - b_s.width) // 2
        y = int(1470 + (1.0 - enter) * 26 + hover * 0.4)
        paste_card_with_shadow(im, b_s, x, y, alpha=alpha)
    return draw_fn


def main():
    slice_user_sfx()

    # Dynamic Islands synced to 20.70s..35.72s
    for name, s, e, title, num in [
        ("Island_04_Preuve3", 20.70, 25.86, "03 · Facture Pro", "04"),
        ("Island_05_Preuve4", 25.86, 35.72, "04 · Garantie",    "05"),
    ]:
        def _isl(im, t_sec, dur, t_glob, enter, exit_a, alpha, hover, _t=title, _n=num):
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tl5.draw_smooth_dynamic_island(lay, _t, _n, t_glob)
            lay_a = tl5.apply_alpha(lay, alpha)
            if lay_a:
                im.alpha_composite(lay_a)
        tl5.render_clip(name, e - s, s, 3, _isl)

    # Preuve 4 Left Card (finishes right as speech finishes @ 32.80s)
    tl5.render_clip(
        "Card_04_Garantie", 6.94, 25.86, 4,
        tl5.make_dynamic_left_card_fn("PREUVE N°4 · CONSTRUCTEUR", "Garantie Officielle", "Protection complète certifiée", badge="check", orange=False)
    )

    # Preuve 4 Bento Dashboard (25.86s..35.72s, settles cleanly @ 32.50s!)
    tl5.render_clip("Card_04_Bento_4_Preuves", 9.86, 25.86, 5, make_bento_settled_fn())

    # Preuve 4 Titles synced strictly to speech (25.86s..33.50s)
    for name, s, e, l1, l2, yy in [
        ("Title_04_A_Garantie", 25.86, 28.30, "PREUVE N°4",   "GARANTIE CONSTRUCTEUR", 1290),
        ("Title_04_B_Iris",     28.30, 31.06, "3END IRIS.MA", "MA KANQEN3OUKCH",       1290),
        ("Title_04_C_Wadhin",   31.06, 33.50, "LES PREUVES",  "WADHIN W BAYNIN",       1290),
    ]:
        tl5.render_clip(name, e - s, s, 6, tl5.make_dynamic_title_fn(l1, l2, yy))

    print("All synced tail clips + premium user SFX ready!")


if __name__ == "__main__":
    main()
