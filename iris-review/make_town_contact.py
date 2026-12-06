import os
from PIL import Image

out_dir = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\town_edit_stills"
stills = sorted([os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith("still_") and f.endswith(".jpg")])

cols = 4
rows = (len(stills) + cols - 1) // cols
tw, th = 360, 640

sheet = Image.new("RGB", (cols * tw, rows * th), (30, 30, 30))
for idx, path in enumerate(stills):
    im = Image.open(path).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    c = idx % cols
    r = idx // cols
    sheet.paste(im, (c * tw, r * th))

sheet_path = os.path.join(out_dir, "contact_sheet.jpg")
sheet.save(sheet_path, quality=90)
print("Saved contact sheet:", sheet_path)

