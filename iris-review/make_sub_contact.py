import os
from PIL import Image

dir_path = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_subtitles"
imgs = [
    os.path.join(dir_path, "resolve_sub_verify_1.80s.jpg"),
    os.path.join(dir_path, "resolve_sub_verify_3.10s.jpg"),
    os.path.join(dir_path, "resolve_sub_verify_4.40s.jpg")
]

tw, th = 480, 854 # 16:9 9:16 vertical ratio
sheet = Image.new("RGB", (tw * 3, th), (20, 20, 20))

for idx, p in enumerate(imgs):
    im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    sheet.paste(im, (idx * tw, 0))

sheet_out = os.path.join(dir_path, "yellow_subtitles_contact.jpg")
sheet.save(sheet_out, quality=92)
print("Saved contact sheet:", sheet_out)

