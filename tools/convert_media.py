#!/usr/bin/env python3
"""Convert phone media for review and editing: HEIC -> JPEG, MOV (often HEVC) -> MP4 (H.264, short side <= 1080).

Resumable: a file whose output already exists is skipped, so you can stop and restart a long run.
Originals are never touched; every output is written as .part and renamed when complete.

Output:
  <dst>/jpg/<name>.jpg     quality 92, 4:4:4 chroma, ICC profile kept, EXIF kept with orientation reset
  <dst>/mp4/<name>.mp4     H.264 + AAC 192k, metadata (creation time, GPS) copied, faststart
  <dst>/convert_log.json   per-file status

Details kept from the original pipeline:
  - The JPEG is rotated upright from the EXIF orientation, and then the orientation tag (274) is reset
    to 1. Otherwise viewers rotate the already-rotated picture a second time.
  - Scaling keeps the long side free and caps the short side at 1080 (portrait clips stay portrait),
    and never upscales.
  - Video tries hardware decode + Intel Quick Sync H.264 first (fast on laptops with Intel graphics,
    --encoder auto), and falls back to libx264 CRF 20 if that fails.
Requires: Pillow + pillow-heif for images; ffmpeg for videos.
"""
import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SCALE = "scale='if(gt(iw,ih),-2,min(1080,iw))':'if(gt(iw,ih),min(1080,ih),-2)'"


def heic_to_jpg(job):
    """Worker (top-level so the Windows process pool can pickle it)."""
    src, dst = job
    try:
        from PIL import Image, ImageOps
        import pillow_heif
        pillow_heif.register_heif_opener()
        im = Image.open(src)
        exif = im.info.get("exif")
        icc = im.info.get("icc_profile")
        im = ImageOps.exif_transpose(im).convert("RGB")
        kw = {"quality": 92, "subsampling": 0, "optimize": True}
        if exif:
            ex = Image.Exif()
            ex.load(exif)
            ex[274] = 1  # orientation already applied
            kw["exif"] = ex.tobytes()
        if icc:
            kw["icc_profile"] = icc
        tmp = Path(dst).with_name(Path(dst).stem + ".part.jpg")
        im.save(tmp, "JPEG", **kw)
        tmp.replace(dst)
        return (Path(src).name, "ok")
    except Exception as e:  # report and continue with the next file
        return (Path(src).name, f"error: {e}")


def video_to_mp4(ffmpeg, src: Path, dst: Path, encoder: str) -> str:
    tmp = dst.with_name(dst.stem + ".part.mp4")
    base = [ffmpeg, "-hide_banner", "-y", "-v", "error"]
    out = ["-vf", SCALE, "-c:a", "aac", "-b:a", "192k", "-map_metadata", "0", "-movflags", "+faststart", str(tmp)]
    qsv = base + ["-hwaccel", "auto", "-i", str(src), "-c:v", "h264_qsv", "-global_quality", "22",
                  "-preset", "medium"] + out
    x264 = base + ["-i", str(src), "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p"] + out
    tries = {"auto": [(qsv, "qsv"), (x264, "x264")], "qsv": [(qsv, "qsv")], "x264": [(x264, "x264")]}[encoder]
    for cmd, name in tries:
        if subprocess.run(cmd).returncode == 0:
            tmp.replace(dst)
            return name
    tmp.unlink(missing_ok=True)
    return "error"


def main():
    ap = argparse.ArgumentParser(
        description="Convert HEIC photos to JPEG and MOV videos to H.264 MP4 (resumable, originals untouched).",
        epilog="Examples\n"
               "  python tools/convert_media.py refs/phone_dump refs/phone_converted\n"
               "  python tools/convert_media.py refs/phone_dump refs/phone_converted --videos --encoder x264 --limit 5",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="folder with the original files (not modified)")
    ap.add_argument("dst", help="output folder (jpg/ and mp4/ are created inside)")
    ap.add_argument("--images", action="store_true", help="convert images only")
    ap.add_argument("--videos", action="store_true", help="convert videos only")
    ap.add_argument("--image-ext", default=".heic,.heif", help="image extensions (default: .heic,.heif)")
    ap.add_argument("--video-ext", default=".mov", help="video extensions (default: .mov)")
    ap.add_argument("--encoder", choices=["auto", "qsv", "x264"], default="auto",
                    help="auto = Quick Sync then libx264 fallback (default: auto)")
    ap.add_argument("--workers", type=int, default=4, help="parallel image workers (default: 4)")
    ap.add_argument("--limit", type=int, default=0, help="convert at most N files of each kind (0 = all)")
    ap.add_argument("--ffmpeg", default="ffmpeg")
    a = ap.parse_args()

    both = not (a.images or a.videos)
    src, dst = Path(a.src).resolve(), Path(a.dst).resolve()
    if not src.is_dir():
        sys.exit(f"not a folder: {src}")
    if dst == src:
        sys.exit("dst must differ from src")
    img_ext = {e.strip().lower() for e in a.image_ext.split(",") if e.strip()}
    vid_ext = {e.strip().lower() for e in a.video_ext.split(",") if e.strip()}
    files = sorted(p for p in src.iterdir() if p.is_file())
    dst.mkdir(parents=True, exist_ok=True)
    log_path = dst / "convert_log.json"
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {}

    def save_log():
        log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")

    if both or a.images:
        (dst / "jpg").mkdir(exist_ok=True)
        jobs = [(p, dst / "jpg" / (p.stem + ".jpg")) for p in files if p.suffix.lower() in img_ext]
        jobs = [j for j in jobs if not j[1].exists()][: a.limit or None]
        print(f"images: {len(jobs)} to convert", flush=True)
        t = time.time()
        if jobs:
            with ProcessPoolExecutor(a.workers) as ex:
                for i, (name, st) in enumerate(ex.map(heic_to_jpg, jobs, chunksize=4), 1):
                    log[name] = st
                    if st != "ok" or i % 100 == 0 or i == len(jobs):
                        print(f"  {i}/{len(jobs)} {name} {st} ({time.time() - t:.0f}s)", flush=True)
        save_log()

    if both or a.videos:
        (dst / "mp4").mkdir(exist_ok=True)
        jobs = [(p, dst / "mp4" / (p.stem + ".mp4")) for p in files if p.suffix.lower() in vid_ext]
        jobs = [j for j in jobs if not j[1].exists()][: a.limit or None]
        print(f"videos: {len(jobs)} to convert", flush=True)
        t = time.time()
        for i, (s, d) in enumerate(jobs, 1):
            st = video_to_mp4(a.ffmpeg, s, d, a.encoder)
            log[s.name] = st
            print(f"  {i}/{len(jobs)} {s.name} -> {st} ({time.time() - t:.0f}s)", flush=True)
            save_log()
    print("done")


if __name__ == "__main__":
    main()
