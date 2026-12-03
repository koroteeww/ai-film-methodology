#!/usr/bin/env python3
"""One lettered sheet of the generated variants of one or more assets, to ask a human "A, B or C?".

Collects the images in gens/<ASSET>/ for every asset you name (or any files you pass with --files), puts them
side by side, and labels each tile with a big letter and its file name. The file name carries the model
(<ASSET>__<MODEL>__<JOB8>.png), so the sheet also compares models. A legend (letter -> file) is printed
and written next to the sheet. Show the sheet and ask about letters.

Requires Pillow.
"""
import argparse
import os
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def load_font(path, size):
    from PIL import ImageFont
    if path:
        return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size=size)   # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def letters(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def main():
    ap = argparse.ArgumentParser(
        description="Lettered comparison sheet of generated image variants (labels show the file name and model).",
        epilog="Example: python tools/variant_sheet.py review/sheets/SH05_variants.jpg F-SH05 MARA-1 --gens my-film/gens")
    ap.add_argument("out", help="output JPEG")
    ap.add_argument("assets", nargs="*", help="asset or shot folders under --gens (e.g. F-SH05 SH05)")
    ap.add_argument("--gens", default="gens", help="folder that holds one subfolder per asset (default: gens)")
    ap.add_argument("--files", nargs="*", default=[], help="extra image files to include, in this order")
    ap.add_argument("--cols", type=int, default=3, help="tiles per row (default: 3)")
    ap.add_argument("--tile", default="640x390", help="tile size WxH (default: 640x390)")
    ap.add_argument("--font", help="TTF font (default: Pillow's built-in font)")
    a = ap.parse_args()

    from PIL import Image, ImageDraw

    files = [f for asset in a.assets for f in sorted((Path(a.gens) / asset).glob("*"))
             if f.suffix.lower() in IMAGE_EXT and ".part" not in f.name] + [Path(f) for f in a.files]
    if not files:
        sys.exit("no images found (check --gens and the asset names)")
    tw, th = (int(x) for x in a.tile.lower().split("x"))
    big, small = load_font(a.font, 34), load_font(a.font, 18)
    rows = (len(files) + a.cols - 1) // a.cols
    sheet = Image.new("RGB", (tw * a.cols, th * rows), "white")
    d = ImageDraw.Draw(sheet)
    legend = []
    for k, p in enumerate(files):
        lab = letters(k + 1)
        legend.append(f"{lab}\t{p.as_posix()}")
        x, y = (k % a.cols) * tw, (k // a.cols) * th
        try:
            im = Image.open(p).convert("RGB")
            im.thumbnail((tw - 6, th - 32))
            sheet.paste(im, (x + 3 + (tw - 6 - im.width) // 2, y + 3))
        except Exception as e:  # noqa: BLE001
            d.text((x + 10, y + 40), f"unreadable: {e}"[:60], fill="red", font=small)
        box = d.textbbox((x + 8, y + 6), lab, font=big)
        d.rectangle([x + 3, y + 3, box[2] + 6, box[3] + 6], fill="black")
        d.text((x + 8, y + 6), lab, fill="yellow", font=big)
        d.text((x + 6, y + th - 26), p.stem[:64], fill="black", font=small)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.jpg")
    sheet.save(tmp, format="JPEG", quality=88)
    os.replace(tmp, out)
    out.with_suffix(".txt").write_text("\n".join(legend) + "\n", encoding="utf-8")
    print("\n".join(legend))
    print(f"{len(files)} variants -> {out.as_posix()} (legend: {out.with_suffix('.txt').as_posix()})")


if __name__ == "__main__":
    main()
