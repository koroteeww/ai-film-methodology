#!/usr/bin/env python3
"""Turn scanned documents (letters, certificates, programmes, PDFs, photos of pages) into plain text.

For archive mining: an agent cannot read a 40-page scan, but it can search text. One .txt per document plus
a TSV summary (group, file, method, pages, chars, first line) lets the agent and the human find which
document holds a fact before anyone opens the image.

  - PDF with a text layer: the layer is used as is (fast, exact).
  - PDF without one (a scan): pages are rendered (default 200 dpi) and run through Tesseract, up to
    --max-pages per file; a cut is recorded in the TSV ("pages" shows done/total).
  - Images (jpg, jpeg, png, tif, tiff, bmp, webp): Tesseract.

Output: <out>/<source folder name>/<file name>.txt (the extension stays in the name, so a.pdf and a.jpg do not
collide) and <out>/ocr_summary.tsv. Existing .txt files are kept unless --force.

OCR text is a lead, not a fact: check names, dates and numbers against the image before they go into
story/facts.md.

Requires Tesseract (the command-line program, on PATH or via --tesseract, with the language packs you name in
--lang) and, for PDFs, PyMuPDF (pip install pymupdf). Both are needed only when used.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}


def tesseract(exe: str, img: Path, lang: str, psm: int) -> str:
    r = subprocess.run([exe, str(img), "stdout", "-l", lang, "--psm", str(psm)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"tesseract failed on {img.name}: {r.stderr.strip()[:300]}")
    return r.stdout


def doc_text(f: Path, a):
    """Returns (text, method, pages_done, pages_total)."""
    if f.suffix.lower() == ".pdf":
        try:
            import fitz   # PyMuPDF
        except ImportError:
            sys.exit("PyMuPDF is not installed (needed for PDFs): pip install pymupdf")
        with fitz.open(f) as d:
            n = len(d)
            layer = "\n".join(p.get_text() for p in d)
            if len(layer.strip()) >= a.min_text_layer:
                return layer, "pdf-text", n, n
            out = []
            with tempfile.TemporaryDirectory() as t:
                for i, p in enumerate(d):
                    if a.max_pages and i >= a.max_pages:
                        break
                    png = Path(t) / f"p{i:04d}.png"
                    p.get_pixmap(dpi=a.dpi).save(str(png))
                    out.append(tesseract(a.tesseract, png, a.lang, a.psm))
            return "\n\f\n".join(out), "ocr", len(out), n
    return tesseract(a.tesseract, f, a.lang, a.psm), "ocr", 1, 1


def main():
    ap = argparse.ArgumentParser(
        description="OCR folders of scans and PDFs into one .txt per document plus ocr_summary.tsv "
                    "(PDF text layer when present, else Tesseract).",
        epilog="\n".join([
            "examples",
            "  python tools/ocr_docs.py archive/letters archive/programmes --out archive/text",
            "  python tools/ocr_docs.py archive/letters --out archive/text --lang eng+fra --dpi 300 --max-pages 20",
            "  python tools/ocr_docs.py archive/letters --out archive/text --tesseract <path to tesseract>"]),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="+", help="one or more folders of PDFs and images")
    ap.add_argument("--out", default="ocr_text", help="output folder (default ./ocr_text)")
    ap.add_argument("--tesseract", default="tesseract", help="Tesseract executable (default: on PATH)")
    ap.add_argument("--lang", default="eng", help="Tesseract languages, e.g. eng or eng+deu (default eng)")
    ap.add_argument("--psm", type=int, default=3, help="Tesseract page segmentation mode (default 3, automatic)")
    ap.add_argument("--dpi", type=int, default=200, help="render DPI for scanned PDF pages (default 200)")
    ap.add_argument("--max-pages", type=int, default=6,
                    help="OCR at most this many pages per scanned PDF; 0 = all (default 6)")
    ap.add_argument("--min-text-layer", type=int, default=80,
                    help="a PDF text layer shorter than this many characters counts as a scan (default 80)")
    ap.add_argument("--recursive", action="store_true", help="include subfolders")
    ap.add_argument("--force", action="store_true", help="redo documents whose .txt already exists")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if not (shutil.which(a.tesseract) or Path(a.tesseract).is_file()):
        sys.exit(f"Tesseract not found: {a.tesseract} (install it or pass --tesseract <path>)")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = out / "ocr_summary.tsv"
    previous = {}   # (group, file) -> (method, pages) from an earlier run, reused for skipped documents
    if summary.exists():
        for line in summary.read_text(encoding="utf-8").splitlines()[1:]:
            c = line.split("\t")
            if len(c) >= 4:
                previous[(c[0], c[1])] = (c[2], c[3])
    rows = ["group\tfile\tmethod\tpages\tchars\tfirst_line"]
    for src in map(Path, a.src):
        if not src.is_dir():
            print(f"skip (not a folder): {src}")
            continue
        it = src.rglob("*") if a.recursive else src.iterdir()
        for f in sorted(p for p in it if p.is_file() and p.suffix.lower() in IMG_EXT | {".pdf"}):
            rel = f.relative_to(src)
            dest = out / src.name / rel.parent / (rel.name + ".txt")
            if dest.exists() and not a.force:
                text = dest.read_text(encoding="utf-8")
                how, pages = previous.get((src.name, rel.as_posix()), ("cached", ""))
                done = total = None
            else:
                try:
                    text, how, done, total = doc_text(f, a)
                except RuntimeError as e:
                    print(f"ERROR {e}")
                    rows.append(f"{src.name}\t{rel.as_posix()}\terror\t\t0\t{str(e)[:80]}")
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                part = dest.with_name(dest.name + ".part")
                part.write_text(text, encoding="utf-8")
                os.replace(part, dest)
                pages = f"{done}/{total}" if done != total else str(total)
            first = next((l.strip() for l in text.splitlines() if len(l.strip()) > 3), "")
            first = first.replace("\t", " ")[:80]
            rows.append(f"{src.name}\t{rel.as_posix()}\t{how}\t{pages}\t{len(text.strip())}\t{first}")
            print(rows[-1], flush=True)
    summary.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(rows) - 1} documents -> {summary}")


if __name__ == "__main__":
    main()
