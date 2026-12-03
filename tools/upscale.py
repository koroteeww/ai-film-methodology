#!/usr/bin/env python3
"""Upscale images x2 or x4 with Real-ESRGAN on the CPU, tiled so memory stays small.

Use it for reference photos that are too small for an image model's reference slot, or to lift an
approved keyframe before image-to-video. It is a local, free step: no upload, no credits.

Tiling: the image is processed in --tile x --tile blocks with a 16 px overlap on each side; only the
centre of each block is kept, which hides seams. CPU upscaling is slow and grows with the output
area: try one image first, and use --scale 2 when x2 is enough.

Weights: --weights FILE (any Real-ESRGAN .pth that spandrel can load), or downloaded once from the
Hugging Face repo --hf-repo (default ai-forever/Real-ESRGAN, file RealESRGAN_x<scale>.pth) into the
normal HF cache. Set HF_HUB_OFFLINE=1 to use only the cache.
Output: <out-dir>/<stem>_x<scale>.png; existing outputs are skipped; originals are never touched.
Requires: torch, spandrel, numpy, Pillow (+ huggingface_hub if --weights is not given).
"""
import argparse
import os
import sys
import time
from pathlib import Path

EXTS = (".jpg", ".jpeg", ".png", ".webp")


def run_tiled(model, im, scale, tile, pad=16):
    import numpy as np
    import torch
    x = torch.from_numpy(np.asarray(im, dtype=np.float32) / 255).permute(2, 0, 1)[None]
    _, _, h, w = x.shape
    out = torch.zeros(1, 3, h * scale, w * scale)
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            ya, xa = max(y0 - pad, 0), max(x0 - pad, 0)
            yb, xb = min(y0 + tile + pad, h), min(x0 + tile + pad, w)
            with torch.inference_mode():
                o = model(x[:, :, ya:yb, xa:xb])
            ty, tx = (y0 - ya) * scale, (x0 - xa) * scale
            th, tw = (min(y0 + tile, h) - y0) * scale, (min(x0 + tile, w) - x0) * scale
            out[:, :, y0 * scale:y0 * scale + th, x0 * scale:x0 * scale + tw] = o[:, :, ty:ty + th, tx:tx + tw]
    arr = (out[0].clamp(0, 1).permute(1, 2, 0).numpy() * 255).round().astype(np.uint8)
    from PIL import Image
    return Image.fromarray(arr)


def main():
    ap = argparse.ArgumentParser(
        description="Upscale images x2/x4 with Real-ESRGAN (CPU, tiled).",
        epilog="Examples\n"
               "  python tools/upscale.py refs/tomas_old_photo.jpg refs/upscaled\n"
               "  python tools/upscale.py frames/SH05 refs/upscaled --scale 2 --tile 192\n"
               "  python tools/upscale.py refs/small refs/upscaled --weights models/RealESRGAN_x4.pth",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="an image file or a folder of images (not modified)")
    ap.add_argument("out_dir", help="output folder")
    ap.add_argument("--scale", type=int, default=4, choices=[2, 4], help="upscale factor (default: 4)")
    ap.add_argument("--tile", type=int, default=256, help="tile size in input pixels (default: 256; lower = less RAM)")
    ap.add_argument("--weights", help="local .pth file; if omitted, downloaded from --hf-repo")
    ap.add_argument("--hf-repo", default="ai-forever/Real-ESRGAN", help="Hugging Face repo for the weights")
    ap.add_argument("--threads", type=int, default=os.cpu_count() or 4, help="torch CPU threads")
    a = ap.parse_args()

    src, out = Path(a.src), Path(a.out_dir)
    if not src.exists():
        sys.exit(f"not found: {src}")
    files = [src] if src.is_file() else sorted(p for p in src.iterdir() if p.suffix.lower() in EXTS)
    if not files:
        sys.exit("no images found")

    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")  # avoids an OpenMP clash on some installs
    import torch
    from PIL import Image, ImageOps
    from spandrel import ModelLoader

    weights = a.weights
    if not weights:
        from huggingface_hub import hf_hub_download
        weights = hf_hub_download(a.hf_repo, f"RealESRGAN_x{a.scale}.pth")
    torch.set_num_threads(a.threads)
    desc = ModelLoader().load_from_file(weights)
    if getattr(desc, "scale", a.scale) != a.scale:
        sys.exit(f"weights are x{desc.scale}, but --scale is {a.scale}")
    model = desc.model.eval()

    out.mkdir(parents=True, exist_ok=True)
    for p in files:
        dst = out / f"{p.stem}_x{a.scale}.png"
        if dst.exists():
            print("skip (exists)", dst.name)
            continue
        t = time.time()
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        r = run_tiled(model, im, a.scale, a.tile)
        part = dst.with_name(dst.stem + ".part.png")
        r.save(part)
        os.replace(part, dst)
        print(f"{p.name} {im.size} -> {r.size} {time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
