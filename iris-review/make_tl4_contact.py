import os
from PIL import Image

dir_p = r"C:\Users\HELIOS NEO 16\Documents\ChatGPT\da\iris-review\timeline4_stills"
stills = sorted([os.path.join(dir_p, f) for f in os.listdir(dir_p) if f.startswith("tl4_still_") and f.endswith(".jpg")])

cols = 5
rows = 2
tw, th = 360, 640

sheet = Image.new("RGB", (cols * tw, rows * th), (30, 30, 30))
for idx, p in enumerate(stills):
    im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    c = idx % cols
    r = idx // cols
    sheet.paste(im, (c * tw, r * th))

sheet_out = os.path.join(dir_p, "tl4_contact_sheet.jpg")
sheet.save(sheet_out, quality=90)
print("Saved tl4_contact_sheet.jpg")

