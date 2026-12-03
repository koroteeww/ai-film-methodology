#!/usr/bin/env python3
"""Numbered contact sheets plus an index file, for a large folder of photos (an archive, a shoot, a batch).

Every image gets a big label (1, 2, 3 ... or A, B, C ... with --letters) in the top-left corner of its tile, and
<prefix>_index.tsv maps each label to its file name. Use it to scan hundreds of photos fast, and to talk about
them by label. When you ask a human to choose, show the sheet itself and name the labels; never ask about
"sheet 3, numbers 878-885" without the picture in front of them.

Writes <prefix>_contact_<N>.jpg (one per --per images) and <prefix>_index.tsv (label, sheet, file).
Originals are only read. Requires Pillow. For videos use tools/contact_sheets.py.
"""
import argparse
import os
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def load_font(path, size):
    from PIL import ImageFont
    if path:
        return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size=size)   # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def letters(n: int) -> str:
    """1 -> A, 26 -> Z, 27 -> AA ..."""
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def main():
    ap = argparse.ArgumentParser(
        description="Numbered contact sheets and an index (label -> file) for a folder of images.",
        epilog="Example: python tools/make_contact.py refs/archive review/sheets/archive --per 100 --cols 10")
    ap.add_argument("src", help="folder of images (sorted by name)")
    ap.add_argument("out", help="output prefix, e.g. review/sheets/archive (folders are created)")
    ap.add_argument("--recursive", action="store_true", help="include subfolders")
    ap.add_argument("--per", type=int, default=100, help="images per sheet (default: 100)")
    ap.add_argument("--cols", type=int, default=10, help="tiles per row (default: 10)")
    ap.add_argument("--cell", type=int, default=240, help="square tile size in pixels (default: 240)")
    ap.add_argument("--letters", action="store_true", help="label A, B, C ... instead of 1, 2, 3 ...")
    ap.add_argument("--font", help="TTF font for labels (default: Pillow's built-in font)")
    ap.add_argument("--font-size", type=int, default=26, help="label size (default: 26)")
    a = ap.parse_args()

    from PIL import Image, ImageDraw, ImageOps

    src = Path(a.src)
    if not src.is_dir():
        sys.exit(f"not a folder: {src}")
    files = sorted(p for p in (src.rglob("*") if a.recursive else src.iterdir())
                   if p.is_file() and p.suffix.lower() in IMAGE_EXT)
    if not files:
        sys.exit("no images found")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    font = load_font(a.font, a.font_size)
    label = (lambda i: letters(i)) if a.letters else (lambda i: str(i))

    index = ["label\tsheet\tfile"]
    skipped = 0
    for s in range(0, len(files), a.per):
        chunk = files[s:s + a.per]
        sheet_no = s // a.per + 1
        rows = (len(chunk) + a.cols - 1) // a.cols
        sheet = Image.new("RGB", (a.cols * a.cell, rows * a.cell), "black")
        d = ImageDraw.Draw(sheet)
        for k, p in enumerate(chunk):
            n = label(s + k + 1)
            index.append(f"{n}\t{sheet_no}\t{p.relative_to(src).as_posix()}")
            try:
                im = Image.open(p)
                im.draft("RGB", (a.cell * 2, a.cell * 2))     # fast JPEG decode at reduced size
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((a.cell - 4, a.cell - 4))
            except Exception as e:  # noqa: BLE001 - a broken file must not stop the sheet
                skipped += 1
                print(f"skipped {p.name}: {e}", file=sys.stderr)
                continue
            x, y = (k % a.cols) * a.cell, (k // a.cols) * a.cell
            sheet.paste(im, (x + (a.cell - im.width) // 2, y + (a.cell - im.height) // 2))
            box = d.textbbox((x + 4, y + 1), n, font=font)
            d.rectangle([x, y, box[2] + 4, box[3] + 4], fill="black")
            d.text((x + 4, y + 1), n, fill="yellow", font=font)
        dst = Path(f"{out}_contact_{sheet_no}.jpg")
        tmp = dst.with_name(dst.stem + ".part.jpg")
        sheet.save(tmp, format="JPEG", quality=85)
        os.replace(tmp, dst)
    idx = Path(f"{out}_index.tsv")
    idx.write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"{len(files)} images on {sheet_no} sheets ({skipped} unreadable); index: {idx.as_posix()}")


if __name__ == "__main__":
    main()
