import os
import sys
import subprocess
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 50.0

font_path = r"C:\Windows\Fonts\HelveticaNowDisplay-Black.ttf"
if not os.path.exists(font_path):
    font_path = r"C:\Windows\Fonts\arialbd.ttf"

out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_subtitles"
os.makedirs(out_dir, exist_ok=True)

def render_subtitle_clip(fname, text, duration_sec, y_center=1410, font_size=68):
    total_frames = int(round(duration_sec * FPS))
    font = ImageFont.truetype(font_path, font_size)
    
    # Measure text
    bbox = font.getbbox(text)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    
    # Temp frames dir
    tmp_dir = os.path.join(out_dir, "tmp_" + os.path.splitext(fname)[0])
    os.makedirs(tmp_dir, exist_ok=True)
    
    # Pre-render text on a tight canvas
    pad = 30
    cw = tw + pad * 2
    ch = th + pad * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    c_draw = ImageDraw.Draw(canvas)
    
    tx = pad - bbox[0]
    ty = pad - bbox[1]
    
    # Deep drop shadow
    c_draw.text((tx + 6, ty + 6), text, font=font, fill=(0, 0, 0, 220), stroke_width=8, stroke_fill=(0, 0, 0, 220))
    # Crisp black border
    c_draw.text((tx, ty), text, font=font, fill=(0, 0, 0, 255), stroke_width=6, stroke_fill=(0, 0, 0, 255))
    # Electric Yellow fill
    yellow = (255, 230, 0, 255)
    c_draw.text((tx, ty), text, font=font, fill=yellow)
    
    for f in range(total_frames):
        t_sec = f / FPS
        # Pop in animation in first 0.12s
        if t_sec < 0.12:
            p = t_sec / 0.12
            # overshoot bounce: 0.85 -> 1.06 -> 1.00
            scale = 0.85 + 0.21 * (1 - (1 - p)**2)
            alpha = min(1.0, p * 1.5)
        elif t_sec > duration_sec - 0.08:
            # fade out in last 0.08s
            scale = 1.0
            alpha = max(0.0, (duration_sec - t_sec) / 0.08)
        else:
            scale = 1.0
            alpha = 1.0
            
        frame_im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        
        if scale != 1.0:
            sw = max(1, int(round(cw * scale)))
            sh = max(1, int(round(ch * scale)))
            scaled = canvas.resize((sw, sh), Image.Resampling.LANCZOS)
        else:
            scaled = canvas
            sw, sh = cw, ch
            
        if alpha < 1.0:
            r, g, b, a = scaled.split()
            a = a.point(lambda v: int(v * alpha))
            scaled = Image.merge("RGBA", (r, g, b, a))
            
        paste_x = (W - sw) // 2
        paste_y = y_center - (sh // 2)
        frame_im.paste(scaled, (paste_x, paste_y), scaled)
        
        frame_path = os.path.join(tmp_dir, f"frame_{f:04d}.png")
        frame_im.save(frame_path)
        
    mov_path = os.path.join(out_dir, fname)
    if os.path.exists(mov_path):
        os.remove(mov_path)
        
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(int(FPS)),
        "-i", os.path.join(tmp_dir, "frame_%04d.png"),
        "-c:v", "png",
        "-pix_fmt", "rgba",
        mov_path
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Cleanup tmp frames
    for f in os.listdir(tmp_dir):
        os.remove(os.path.join(tmp_dir, f))
    os.rmdir(tmp_dir)
    
    print(f"Rendered: {fname} ({duration_sec}s, {total_frames} frames)")
    return mov_path

def main():
    # 1. "SAHBI, HOT DAKCHI LI 3NDK !"
    render_subtitle_clip("Sub_01_Sahbi_Hot_Dakchi.mov", "SAHBI, HOT DAKCHI LI 3NDK !", duration_sec=1.35, y_center=1410, font_size=66)
    
    # 2A. "ASAHBI HADA..."
    render_subtitle_clip("Sub_02A_Asbah_Hada.mov", "ASAHBI HADA...", duration_sec=1.15, y_center=1410, font_size=72)
    
    # 2B. "AJI NWERIK CHI HAJA HSEN !"
    render_subtitle_clip("Sub_02B_Aji_Nwerik.mov", "AJI NWERIK CHI HAJA HSEN !", duration_sec=1.95, y_center=1410, font_size=66)

if __name__ == "__main__":
    main()

