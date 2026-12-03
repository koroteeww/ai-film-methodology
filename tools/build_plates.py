#!/usr/bin/env python3
"""Make 16:9 plates from photos: the photo fitted in the frame over a blurred, darkened copy of itself.

Use it for a photomatic (reference photos standing in for shots before any generation), for real photos that
go into the film as stills, or for set references. Portrait and odd-sized photos keep their full picture;
the empty sides are filled with the same photo, blurred and dimmed, instead of black bars.
Small photos (under --fill-small of the frame in both directions) are enlarged until they fit the frame.

Two ways to say what to build:
  --src <folder>   every image in the folder becomes <out>/<file stem>.jpg
  --spec <csv>     one row per plate: shot_id,file[,crop][,focus]
                   crop  = "x0,y0,x1,y1" as fractions of the photo (optional), e.g. "0.1,0,0.9,0.7"
                   focus = "fx,fy" as fractions of the plate (optional, default 0.5,0.5): the point a later
                           push-in move should aim at; stored in plates.json for the edit script
Writes <out>/<SHOT or stem>.jpg and <out>/plates.json ({id: {"src", "crop", "focus"}}).

Faces: this tool does not detect or blur anyone. Blur the faces of people who have not consented BEFORE you
build plates (tools/blur_faces.py, tools/mask_regions.py; docs/07-provenance-consent-rules.md), and never
upload an unblurred plate to an AI tool.
Originals are only read. Requires Pillow.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def fractions(s: str, n: int):
    if not s or not s.strip():
        return None
    v = [float(x) for x in s.replace(" ", "").split(",")]
    if len(v) != n or not all(0 <= x <= 1 for x in v):
        raise ValueError(f"expected {n} fractions between 0 and 1, got '{s}'")
    return v


def plate(img, crop, size, blur, dim, fill_small):
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    W, H = size
    if crop:
        x0, y0, x1, y1 = crop
        w, h = img.size
        img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    bg = ImageOps.fit(img, (W, H)).filter(ImageFilter.GaussianBlur(blur))
    bg = ImageEnhance.Brightness(bg).enhance(dim)
    fg = img.copy()
    fg.thumbnail((W, H), Image.LANCZOS)
    if fg.width < W * fill_small and fg.height < H * fill_small:     # small photo: enlarge to fit the frame
        s = min(W / img.width, H / img.height)
        fg = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
    bg.paste(fg, ((W - fg.width) // 2, (H - fg.height) // 2))
    return bg


def main():
    ap = argparse.ArgumentParser(
        description="16:9 plates: each photo fitted over a blurred, darkened copy of itself.",
        epilog="Examples: python tools/build_plates.py --src refs/harbour --out edit/plates   |   "
               "python tools/build_plates.py --spec edit/plates.csv --out edit/plates")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--src", help="folder of photos: one plate per photo")
    g.add_argument("--spec", help="CSV: shot_id,file[,crop][,focus] (file relative to the CSV's folder, else to cwd, or absolute)")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--size", default="1920x1080", help="plate size WxH (default: 1920x1080)")
    ap.add_argument("--blur", type=float, default=40, help="background blur radius (default: 40)")
    ap.add_argument("--dim", type=float, default=0.45, help="background brightness factor (default: 0.45)")
    ap.add_argument("--fill-small", type=float, default=0.7,
                    help="enlarge photos smaller than this share of the frame in both directions (default: 0.7)")
    ap.add_argument("--quality", type=int, default=92, help="JPEG quality (default: 92)")
    a = ap.parse_args()

    from PIL import Image, ImageOps

    size = tuple(int(x) for x in a.size.lower().split("x"))
    jobs = []
    if a.src:
        src = Path(a.src)
        if not src.is_dir():
            sys.exit(f"not a folder: {src}")
        jobs = [(p.stem, p, p.as_posix(), None, [0.5, 0.5]) for p in sorted(src.iterdir())
                if p.suffix.lower() in IMAGE_EXT]
    else:
        spec = Path(a.spec)
        with open(spec, encoding="utf-8-sig", newline="") as f:
            for n, r in enumerate(csv.DictReader(f), 2):
                if not (r.get("shot_id") or "").strip():
                    continue
                p = Path(r["file"].strip())
                if not p.is_absolute():                     # relative to the CSV's folder, else to cwd
                    p = spec.parent / p if (spec.parent / p).is_file() or not p.is_file() else p
                try:
                    jobs.append((r["shot_id"].strip(), p, r["file"].strip(), fractions(r.get("crop", ""), 4),
                                 fractions(r.get("focus", ""), 2) or [0.5, 0.5]))
                except ValueError as e:
                    sys.exit(f"{spec.name} line {n}: {e}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    meta, missing = {}, 0
    for pid, p, shown, crop, focus in jobs:
        if not p.is_file():
            missing += 1
            print(f"MISSING {pid}: {shown}", file=sys.stderr)
            continue
        dst = out / f"{pid}.jpg"
        if dst.resolve() == p.resolve():
            sys.exit(f"refusing to overwrite the source photo {shown}; choose another --out")
        img = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        tmp = dst.with_name(dst.stem + ".part.jpg")
        plate(img, crop, size, a.blur, a.dim, a.fill_small).save(tmp, format="JPEG", quality=a.quality)
        os.replace(tmp, dst)
        meta[pid] = {"src": shown, "crop": crop, "focus": focus}
        print(pid, "<-", shown)
    (out / "plates.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"{len(meta)} plates in {out.as_posix()} ({missing} missing sources)")
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
