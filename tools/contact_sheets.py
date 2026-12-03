#!/usr/bin/env python3
"""Labelled contact sheets for a folder of photos and videos.

Photos: one tile each, labelled with the file name, --per-sheet tiles per sheet.
Videos: --frames-per-video tiles each (spread over the clip), labelled "name @time/duration".
Use the sheets to review a shoot, a reference archive or a batch of generations in one look,
and to ask a human about specific images by label instead of by file number.

Requires Pillow; ffmpeg and ffprobe on PATH only if the folder contains videos.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv"}


def load_font(path, size):
    from PIL import ImageFont
    if path:
        return ImageFont.truetype(path, size)
    try:
        return ImageFont.load_default(size=size)   # Pillow >= 10.1
    except TypeError:
        return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser(
        description="Make labelled contact sheets (JPEG) from the photos and videos in a folder.",
        epilog="Example: python tools/contact_sheets.py shoot/day1 sheets/day1 --cols 4 --per-sheet 12")
    ap.add_argument("src", help="folder with photos and/or videos")
    ap.add_argument("out", help="output folder for the sheets")
    ap.add_argument("--recursive", action="store_true", help="include subfolders")
    ap.add_argument("--cols", type=int, default=4, help="tiles per row (default: 4)")
    ap.add_argument("--per-sheet", type=int, default=12, help="photo tiles per sheet (default: 12)")
    ap.add_argument("--videos-per-sheet", type=int, default=4, help="videos per sheet (default: 4)")
    ap.add_argument("--frames-per-video", type=int, default=3, help="frames per video (default: 3)")
    ap.add_argument("--tile", default="480x360", help="tile size WxH in pixels (default: 480x360)")
    ap.add_argument("--font", help="TTF font for labels (default: Pillow's built-in font)")
    a = ap.parse_args()

    from PIL import Image, ImageDraw, ImageOps

    src, out = Path(a.src), Path(a.out)
    if not src.is_dir():
        sys.exit(f"not a folder: {src}")
    out.mkdir(parents=True, exist_ok=True)
    tw, th = (int(x) for x in a.tile.lower().split("x"))
    font = load_font(a.font, 20)
    files = sorted(src.rglob("*") if a.recursive else src.iterdir())

    def label_of(p):
        return p.relative_to(src).as_posix()

    def thumb(img, label):
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((tw, th - 30))
        tile = Image.new("RGB", (tw, th), "white")
        tile.paste(img, ((tw - img.width) // 2, 0))
        ImageDraw.Draw(tile).text((6, th - 26), label[:44], fill="black", font=font)
        return tile

    def save_sheet(tiles, path):
        rows = (len(tiles) + a.cols - 1) // a.cols
        sheet = Image.new("RGB", (tw * a.cols, th * rows), "white")
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % a.cols) * tw, (i // a.cols) * th))
        sheet.save(path, quality=85)
        print(path)

    photos = [p for p in files if p.is_file() and p.suffix.lower() in PHOTO_EXT]
    for k in range(0, len(photos), a.per_sheet):
        tiles = []
        for p in photos[k:k + a.per_sheet]:
            with Image.open(p) as im:
                tiles.append(thumb(im, label_of(p)))
        save_sheet(tiles, out / f"photos_{k // a.per_sheet + 1:02d}.jpg")

    videos = [p for p in files if p.is_file() and p.suffix.lower() in VIDEO_EXT]
    n = max(1, a.frames_per_video)
    fractions = [(j + 0.5) / n for j in range(n)]          # e.g. 3 frames -> 1/6, 1/2, 5/6 of the clip
    with tempfile.TemporaryDirectory() as tmp:
        for k in range(0, len(videos), a.videos_per_sheet):
            tiles = []
            for v in videos[k:k + a.videos_per_sheet]:
                dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                     "-of", "csv=p=0", str(v)]).decode().strip() or 0)
                for j, frac in enumerate(fractions):
                    fp = Path(tmp) / f"v{k}_{v.stem}_{j}.jpg"
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * frac:.2f}", "-i", str(v),
                                    "-frames:v", "1", "-vf", f"scale={tw * 2}:-2", str(fp)], check=True)
                    with Image.open(fp) as im:
                        tiles.append(thumb(im, f"{label_of(v)} @{dur * frac:.0f}s/{dur:.0f}s"))
                # pad so every video starts on a new row
                while len(tiles) % a.cols:
                    tiles.append(Image.new("RGB", (tw, th), "white"))
            save_sheet(tiles, out / f"videos_{k // a.videos_per_sheet + 1:02d}.jpg")

    if not photos and not videos:
        print("no photos or videos found")


if __name__ == "__main__":
    main()
