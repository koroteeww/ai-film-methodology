#!/usr/bin/env python3
"""Keep the faces of enrolled (consenting) people sharp and blur every other face in photos.

Use it before real photos go to an AI service as references, onto a shared board or into the film:
only people who signed a consent form stay recognisable; bystanders are blurred.

Models (OpenCV, run on the CPU, a few MB each):
  - detector:   YuNet       (Hugging Face opencv/face_detection_yunet, face_detection_yunet_2023mar.onnx)
  - recogniser: SFace       (Hugging Face opencv/face_recognition_sface, face_recognition_sface_2021dec.onnx)
Pass local files with --detector/--recognizer, or they are downloaded once into the normal HF cache
(set HF_HUB_OFFLINE=1 to use only the cache).

Match rule: cosine similarity >= 0.363 to any reference face of a person (SFace's published
threshold). Enrol from SOLO photos only (one face per picture); the largest face in each photo is used.
Several references per person (different light, angles, ages of photo) make matching much more reliable.

Subcommands:
  enroll  --person NAME FILE [FILE ...] (repeatable)   add reference faces to the database (--db);
                                                       --replace starts that person's references afresh
  scan    DIR [--apply] [--out-dir D]                  report faces per image; --apply writes blurred copies
  one     IN OUT                                       blur one image
Originals are never modified or deleted. Blurred copies are <stem>_masked.jpg next to the original,
or in --out-dir. --out-dir receives ONLY the images that had a stranger: images without strangers are
not copied, so it is not a complete upload set on its own. ALWAYS look at the result: a missed
detection (profile, small, occluded face) is not blurred. File arguments may contain wildcards
(* ?), which the tool expands itself, so they also work in shells that do not expand them.
Requires: opencv-python, numpy, Pillow (+ huggingface_hub if model files are not given).
"""
import argparse
import os
import sys
from pathlib import Path

THRESHOLD = 0.363
EXTS = (".jpg", ".jpeg", ".png", ".webp")


class Faces:
    def __init__(self, detector=None, recognizer=None, min_score=0.7):
        os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
        import cv2
        self.cv2 = cv2
        if not detector or not recognizer:
            from huggingface_hub import hf_hub_download
            detector = detector or hf_hub_download("opencv/face_detection_yunet", "face_detection_yunet_2023mar.onnx")
            recognizer = recognizer or hf_hub_download("opencv/face_recognition_sface", "face_recognition_sface_2021dec.onnx")
        self.det_path, self.min_score = detector, min_score
        self.rec = cv2.FaceRecognizerSF.create(recognizer, "")

    def load(self, p):
        """Read via Pillow (handles EXIF rotation and non-ASCII paths, which cv2.imread does not)."""
        import numpy as np
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
        return self.cv2.cvtColor(np.array(im), self.cv2.COLOR_RGB2BGR)

    def detect(self, img):
        """Return [(box x,y,w,h in full-size pixels, embedding, detector score)]. Detects on <= 1600 px."""
        cv2 = self.cv2
        h, w = img.shape[:2]
        s = min(1.0, 1600 / max(w, h))
        small = cv2.resize(img, (int(w * s), int(h * s))) if s < 1 else img
        d = cv2.FaceDetectorYN.create(self.det_path, "", (small.shape[1], small.shape[0]), self.min_score, 0.3, 5000)
        _, found = d.detect(small)
        out = []
        for row in (found if found is not None else []):
            emb = self.rec.feature(self.rec.alignCrop(small, row))
            out.append(((row[:4] / s).astype(int), emb, float(row[-1])))
        return out

    def who(self, emb, db, threshold):
        import numpy as np
        best, name = -1.0, None
        for k, arr in db.items():
            for ref in arr:
                sim = self.rec.match(emb, ref.reshape(1, -1).astype(np.float32), self.cv2.FaceRecognizerSF_FR_COSINE)
                if sim > best:
                    best, name = sim, k
        return (name, best) if best >= threshold else (None, best)

    def mask(self, img, db, threshold):
        cv2 = self.cv2
        rep = []
        for (x, y, w, h), emb, _ in self.detect(img):
            name, sim = self.who(emb, db, threshold)
            rep.append((name, round(float(sim), 2), int(w)))
            if name is None:
                pad = int(0.3 * w)  # cover hair and ears too
                x0, y0 = max(x - pad, 0), max(y - pad, 0)
                x1, y1 = min(x + w + pad, img.shape[1]), min(y + h + pad, img.shape[0])
                k = max(31, (w // 2) * 2 + 1)  # odd kernel, scales with face size
                img[y0:y1, x0:x1] = cv2.GaussianBlur(img[y0:y1, x0:x1], (k, k), 0)
        return img, rep

    def save(self, img, path, quality=92):
        """Encode by the file extension (.jpg/.jpeg/.png/.webp); write .part, then rename."""
        path = Path(path)
        ext = path.suffix.lower()
        if ext not in EXTS:
            sys.exit(f"unsupported output type {ext!r}; use one of {', '.join(EXTS)}")
        params = [self.cv2.IMWRITE_JPEG_QUALITY, quality] if ext in (".jpg", ".jpeg") else []
        part = path.with_name(path.stem + ".part" + ext)
        # imencode + tofile works with non-ASCII paths on Windows, unlike cv2.imwrite
        ok, buf = self.cv2.imencode(ext, img, params)
        if not ok:
            sys.exit(f"could not encode {path}")
        buf.tofile(str(part))
        os.replace(part, path)


def expand(files):
    """Expand * and ? ourselves (PowerShell and cmd pass them through literally)."""
    import glob
    out = []
    for f in files:
        hits = sorted(glob.glob(f)) if any(c in f for c in "*?[") else []
        out.extend(hits or [f])
    return out


def load_db(path):
    import numpy as np
    p = Path(path)
    if not p.exists():
        sys.exit(f"no reference database at {p}; run 'enroll' first")
    return {k: v for k, v in np.load(p).items() if len(v)}


def fmt(rep):
    return ", ".join(f"{n or 'stranger'}({s})" for n, s, _ in rep) or "no faces"


def main():
    ap = argparse.ArgumentParser(
        description="Keep enrolled faces, blur all other faces (OpenCV YuNet + SFace, CPU).",
        epilog="Examples\n"
               "  python tools/blur_faces.py enroll --person MARA refs/mara/solo_*.jpg --person TOMAS refs/tomas/solo_*.jpg\n"
               "  python tools/blur_faces.py scan refs/harbour_day\n"
               "  python tools/blur_faces.py scan refs/harbour_day --apply --out-dir refs/harbour_day_masked\n"
               "  python tools/blur_faces.py one refs/ferry_crowd.jpg refs/ferry_crowd_masked.jpg --db refs/faces/refs.npz\n"
               "Options such as --db and --min-score go after the subcommand (see: blur_faces.py scan --help).",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--db", default="refs/faces/refs.npz", help="reference database (default: refs/faces/refs.npz)")
    common.add_argument("--detector", help="local YuNet .onnx (default: download from Hugging Face)")
    common.add_argument("--recognizer", help="local SFace .onnx (default: download from Hugging Face)")
    common.add_argument("--threshold", type=float, default=THRESHOLD, help=f"cosine match threshold (default: {THRESHOLD})")
    common.add_argument("--min-score", type=float, default=0.7, help="detector confidence (default: 0.7; lower finds more faces)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enroll", parents=[common], help="add reference faces for named people")
    e.add_argument("--person", nargs="+", action="append", required=True, metavar=("NAME", "FILE"),
                   help="a name followed by its solo photos; repeat for each person")
    e.add_argument("--replace", action="store_true", help="replace the named people's references instead of adding")
    s = sub.add_parser("scan", parents=[common], help="report faces in every image under a folder")
    s.add_argument("dir")
    s.add_argument("--apply", action="store_true", help="write blurred copies of images with strangers")
    s.add_argument("--out-dir", help="put blurred copies here (default: next to each original); "
                                    "only images with strangers are written")
    o = sub.add_parser("one", parents=[common], help="blur one image")
    o.add_argument("src")
    o.add_argument("dst")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    fx = Faces(a.detector, a.recognizer, a.min_score)
    if a.cmd == "enroll":
        import numpy as np
        dbp = Path(a.db)
        if dbp.suffix != ".npz":
            sys.exit("--db must end in .npz")
        db = {k: v for k, v in np.load(dbp).items()} if dbp.exists() else {}
        for group in a.person:
            name, files = group[0], expand(group[1:])
            embs = []
            for p in files:
                if not Path(p).is_file():
                    print("  missing", p)
                    continue
                fs = fx.detect(fx.load(p))
                if not fs:
                    print("  no face found in", p)
                    continue
                if len(fs) > 1:
                    print(f"  {len(fs)} faces in {p}; using the largest (solo photos are safer)")
                big = max(fs, key=lambda f: f[0][2] * f[0][3])
                embs.append(big[1].ravel())
            old = db.get(name)
            if old is not None and len(old) and not a.replace:
                embs = list(old) + embs
            db[name] = np.array(embs)
            print(name, len(embs), "reference face(s) in total")
        dbp.parent.mkdir(parents=True, exist_ok=True)
        part = dbp.with_name(dbp.stem + ".part.npz")
        np.savez(part, **db)
        os.replace(part, dbp)
        print("saved", dbp)
        return

    db = load_db(a.db)
    if a.cmd == "one":
        src, dst = Path(a.src).resolve(), Path(a.dst).resolve()
        if src == dst:
            sys.exit("dst must differ from src")
        img, rep = fx.mask(fx.load(src), db, a.threshold)
        fx.save(img, dst)
        print(fmt(rep), "->", dst)
        return

    root = Path(a.dir).resolve()
    out_dir = Path(a.out_dir).resolve() if a.out_dir else None
    n_blur = 0
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in EXTS or p.stem.endswith("_masked"):
            continue
        if out_dir and out_dir in p.parents:
            continue
        img, rep = fx.mask(fx.load(p), db, a.threshold)
        strangers = [r for r in rep if r[0] is None]
        print(f"{'BLUR' if strangers else 'ok  '} {p.relative_to(root)}: {fmt(rep)}")
        if a.apply and strangers:
            n_blur += 1
            if out_dir:
                dst = out_dir / p.relative_to(root).parent / (p.stem + "_masked.jpg")
                dst.parent.mkdir(parents=True, exist_ok=True)
            else:
                dst = p.with_name(p.stem + "_masked.jpg")
            fx.save(img, dst)
    if a.apply:
        print(f"{n_blur} blurred cop(ies) written; originals untouched"
              + ("; images without strangers were NOT copied to --out-dir" if out_dir else ""))


if __name__ == "__main__":
    main()
