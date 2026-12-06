import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920

font_path = r"C:\Windows\Fonts\HelveticaNowDisplay-Black.ttf"
if not os.path.exists(font_path):
    font_path = r"C:\Windows\Fonts\arialbd.ttf"

def draw_yellow_subtitle(base_im, text, y_pos=1380, font_size=72):
    font = ImageFont.truetype(font_path, font_size)
    
    # Measure text
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x_pos = (W - tw) // 2
    
    # Create an overlay layer
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # Draw dark shadow / glow for separation
    shadow_offset = 6
    draw.text((x_pos + shadow_offset, y_pos + shadow_offset), text, font=font, fill=(0, 0, 0, 220), stroke_width=8, stroke_fill=(0, 0, 0, 220))
    
    # Crisp black border
    draw.text((x_pos, y_pos), text, font=font, fill=(0, 0, 0, 255), stroke_width=6, stroke_fill=(0, 0, 0, 255))
    
    # Vibrant Yellow fill
    yellow_color = (255, 230, 0, 255) # Electric bright yellow
    draw.text((x_pos, y_pos), text, font=font, fill=yellow_color)
    
    # Composite over base_im
    out = base_im.convert("RGBA")
    out = Image.alpha_composite(out, overlay)
    return out

def main():
    stills_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills"
    
    # Test on still_02.0s.jpg
    im1 = Image.open(os.path.join(stills_dir, "still_02.0s.jpg"))
    out1 = draw_yellow_subtitle(im1, "SAHBI, HOT DAKCHI LI 3NDK !", y_pos=1380, font_size=68)
    out1.convert("RGB").save(os.path.join(stills_dir, "test_subtitle_1.jpg"), quality=92)
    
    # Test on still_04.0s.jpg
    im2 = Image.open(os.path.join(stills_dir, "still_04.0s.jpg"))
    out2 = draw_yellow_subtitle(im2, "AJI NWERIK CHI HAJA HSEN !", y_pos=1380, font_size=68)
    out2.convert("RGB").save(os.path.join(stills_dir, "test_subtitle_2.jpg"), quality=92)
    
    print("Saved test_subtitle_1.jpg and test_subtitle_2.jpg")

if __name__ == "__main__":
    main()

