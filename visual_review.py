"""Create timestamped shot strips, then apply reviewed frame offsets to a new plan."""
import argparse
import json
from pathlib import Path
from hashlib import sha256


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def inspect_plan(plan, dest):
    import cv2
    from PIL import Image, ImageDraw
    dest.mkdir(parents=True, exist_ok=False)
    entries = []
    shots = read(plan)["shots"]
    for i, shot in enumerate(shots):
        if i % 4 == 0:
            page = Image.new("RGB", (960, 4*240), "#151719")
            draw = ImageDraw.Draw(page)
        y = i % 4 * 240
        path = Path(shot["file_path"])
        cap = cv2.VideoCapture(str(path))
        try:
            count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if count < 1 or abs(fps-shot["source_fps"]) > .01:
                raise ValueError(f"Check media or FPS: {path.name}")
            draw.text((5,y), f"{i+1}  {path.name}  {shot['beat_name']}  {fps:.3f} fps", fill="white")
            for j in range(8):
                frame = round((count-1)*j/7)
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
                ok, img = cap.read()
                if not ok:
                    raise ValueError(f"Decode failed: {path.name} frame {frame}")
                thumb = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                thumb.thumbnail((118,200))
                page.paste(thumb,(120*j,y+17))
                draw.text((120*j+2,y+219),f"{frame} / {frame/fps:.2f}s",fill="#8ae7de")
            entries.append(dict(clip=path.name, frames=count, start=None, reason=""))
        finally:
            cap.release()
        if i%4 == 3 or i == len(shots)-1:
            page.save(dest/f"shots-{i//4+1}.jpg", quality=90)
    review = dict(plan_hash=sha256(plan.read_bytes()).hexdigest(), shots=entries)
    (dest/"review.json").write_text(json.dumps(review,indent=2),encoding="utf8")


def revise(plan, review):
    data = read(plan)
    if review["plan_hash"] != sha256(plan.read_bytes()).hexdigest():
        raise ValueError("Plan changed since review")
    changed = False
    for shot, choice in zip(data["shots"], review["shots"], strict=True):
        start = choice["start"]
        if start is None:
            continue
        fps = shot["source_fps"]
        duration = shot["source_end_sec"] - shot["source_start_sec"]
        size = shot["source_end"] - shot["source_start"] + 1
        if (choice["clip"] != Path(shot["file_path"]).name or type(start) is not int
                or start < 0 or size < 1 or duration <= 0 or not choice["reason"].strip()
                or start + max(size, duration*fps) > choice["frames"] + 1e-6):
            raise ValueError(f"Invalid choice for {shot['clip_name']}")
        shot.update(source_start=start, source_end=start+size-1,
                    source_start_sec=start/fps, source_end_sec=start/fps+duration,
                    rationale=choice["reason"])
        changed = True
    if not changed:
        raise ValueError("No reviewed selections")
    data["timeline_name"] += "_visual_review"
    data["rebuild"] = False
    for key in ("quality_report", "validation", "validation_report"):
        data.pop(key,None)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply:
        result = revise(args.plan, read(args.folder/"review.json"))
        with (args.folder/"reviewed-plan.json").open("x",encoding="utf8") as out:
            json.dump(result,out,indent=2)
    else:
        inspect_plan(args.plan,args.folder)
