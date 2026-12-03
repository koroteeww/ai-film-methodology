#!/usr/bin/env python3
"""Blur rectangular regions of an image with soft, feathered edges.

Use it before you upload a real photo to an AI service as a reference: blur bystanders who have not
consented, number plates, screens, logos or printed brands you do not want the model to copy.
A rounded box plus a feathered mask avoids the hard "censor rectangle" edge that image models
sometimes reproduce as an object.

Boxes are x0,y0,x1,y1 in pixels of the input image (after EXIF rotation, i.e. as a viewer shows it).
The output must be a new file; the input is never overwritten. Requires Pillow.
"""
import argparse
import os
import sys
from pathlib import Path


def parse_box(s: str):
    try:
        x0, y0, x1, y1 = (int(round(float(v))) for v in s.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"bad box {s!r}; use x0,y0,x1,y1")
    if x1 <= x0 or y1 <= y0:
        raise argparse.ArgumentTypeError(f"bad box {s!r}; x1 > x0 and y1 > y0 required")
    return x0, y0, x1, y1


def main():
    ap = argparse.ArgumentParser(
        description="Blur rectangular regions of an image with feathered edges (e.g. bystanders before an AI upload).",
        epilog="Examples\n"
               "  python tools/mask_regions.py refs/harbour_plate.jpg refs/harbour_plate_masked.jpg 820,310,990,560\n"
               "  python tools/mask_regions.py in.png out.png 10,10,200,120 400,50,520,300 --blur 40 --feather 15",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="input image (not modified)")
    ap.add_argument("dst", help="output image (format from the extension)")
    ap.add_argument("boxes", nargs="+", type=parse_box, help="regions as x0,y0,x1,y1 in pixels")
    ap.add_argument("--blur", type=int, default=60, help="Gaussian blur radius inside the boxes (default: 60)")
    ap.add_argument("--feather", type=int, default=25, help="edge softness in pixels (default: 25)")
    ap.add_argument("--overwrite", action="store_true", help="replace dst if it exists")
    a = ap.parse_args()

    from PIL import Image, ImageDraw, ImageFilter, ImageOps

    src, dst = Path(a.src).resolve(), Path(a.dst).resolve()
    if src == dst:
        sys.exit("dst must differ from src")
    if dst.exists() and not a.overwrite:
        sys.exit(f"{dst} exists; pass --overwrite to replace it")
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    blurred = im.filter(ImageFilter.GaussianBlur(a.blur))
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    for x0, y0, x1, y1 in a.boxes:
        d.rounded_rectangle([x0, y0, x1, y1], radius=min(x1 - x0, y1 - y0) // 4, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(a.feather))
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.stem + ".part" + dst.suffix)
    Image.composite(blurred, im, mask).save(part, quality=95)
    os.replace(part, dst)
    print("saved", dst, f"({len(a.boxes)} region(s))")


if __name__ == "__main__":
    main()
