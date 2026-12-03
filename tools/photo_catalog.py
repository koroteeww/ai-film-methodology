#!/usr/bin/env python3
"""Describe a photo archive with a small local vision-language model, then search it by words.

Picking references from thousands of photos ("a harbour at dawn", "two people at a kitchen table") is slow
by eye. This tool captions each photo locally (nothing is uploaded), keeps the captions in a JSON catalogue,
and loads every catalogue into one SQLite database with a full-text (FTS5) index.

  caption  <photo folder> <catalogue.json>   caption new photos; checkpoints and resumes
  build    <catalogue.json> [...] --db photos.sqlite   (re)load catalogues into the database
  search   "harbour dawn" --db photos.sqlite             full-text search, best matches first

Catalogue: {"model", "prompt", "source_dir", "updated", "photos": {"<file>": {"description", "taken",
"camera", "size", "orientation", ["gps"], ["error"]}}}. Photos already in the catalogue are skipped, so you
can stop and restart, or caption a sample first (--files, --limit).

Database tables: photos (one row per photo), photos_fts (the index), sources (one row per catalogue) and
notes (your own tags/notes per path: a rebuild never touches it). Query it with any SQLite tool.

Notes from use:
  - The default model is HuggingFaceTB/SmolVLM2-500M-Video-Instruct: small enough for CPU; captions are
    short and generic but good enough to search. Any image-text-to-text model in transformers works via
    --model; a bigger one is slower and better.
  - Image splitting is turned off (one tile per photo): about 4x faster on CPU for little loss in a caption.
  - Captions name what is visible, not who or where: add names and places as notes, never trust the model
    for them. Location (EXIF GPS) is private data and is stored only with --keep-gps.
  - With conda builds on Windows, torch and MKL can both load an OpenMP runtime; if Python aborts with
    "libiomp5md.dll already initialized", set KMP_DUPLICATE_LIB_OK=TRUE in the shell.

Requires Pillow, torch and transformers for `caption` (imported only there); `build` and `search` use the
standard library (sqlite3 with FTS5, included in normal Python builds).
"""
import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from pathlib import Path

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
DEFAULT_MODEL = "HuggingFaceTB/SmolVLM2-500M-Video-Instruct"
DEFAULT_PROMPT = ("Describe this photo in two short sentences: the place, the people and what they do, "
                  "the main objects, the time of day and the mood.")


# ---------------------------------------------------------------- caption

def gps_deg(v, ref):
    d, m, s = (float(x) for x in v)
    r = d + m / 60 + s / 3600
    return round(-r if ref in ("S", "W") else r, 6)


def exif_info(im, keep_gps: bool) -> dict:
    out = {}
    ex = im.getexif()
    if not ex:
        return out
    dt = ex.get(306) or ex.get_ifd(0x8769).get(36867)    # DateTime, DateTimeOriginal
    if dt:
        out["taken"] = str(dt)
    model = ex.get(272)
    if model:
        out["camera"] = str(model).strip("\x00 ")
    if keep_gps:
        gps = ex.get_ifd(0x8825)
        try:
            if gps and 2 in gps and 4 in gps:
                out["gps"] = [gps_deg(gps[2], gps.get(1, "N")), gps_deg(gps[4], gps.get(3, "E"))]
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    return out


def save_json(path: Path, data) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(part, path)


def cmd_caption(a):
    src, out = Path(a.src), Path(a.catalogue)
    if not src.is_dir():
        sys.exit(f"not a folder: {src}")
    out.parent.mkdir(parents=True, exist_ok=True)   # before the slow model load, not at the first checkpoint
    data =json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "model": a.model, "prompt": a.prompt, "source_dir": src.as_posix(), "photos": {}}
    done = data["photos"]
    it = src.rglob("*") if a.recursive else src.iterdir()
    files = sorted(p for p in it if p.is_file() and p.suffix.lower() in IMG_EXT)
    if a.files:   # caption only the listed files (one path per line, relative to the folder)
        keep = {(src / l.strip()).resolve() for l in Path(a.files).read_text(encoding="utf-8").splitlines()
                if l.strip()}
        files = [p for p in files if p.resolve() in keep]
    key = lambda p: p.relative_to(src).as_posix()   # noqa: E731
    todo = [p for p in files if key(p) not in done][: a.limit or None]
    print(f"{len(files)} images, {len(done)} already in the catalogue, {len(todo)} to do", flush=True)
    if not todo:
        return

    if a.offline:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        import torch
        from PIL import Image, ImageOps
        from transformers import AutoModelForImageTextToText, AutoProcessor
    except ImportError as e:
        sys.exit(f"missing package for captioning ({e.name}): pip install torch transformers Pillow")
    if a.threads:
        torch.set_num_threads(a.threads)
    proc = AutoProcessor.from_pretrained(a.model, local_files_only=a.offline)
    ip = getattr(proc, "image_processor", None)
    if ip is not None and hasattr(ip, "do_image_splitting"):
        ip.do_image_splitting = False     # one tile per photo: ~4x faster on CPU
    model = AutoModelForImageTextToText.from_pretrained(a.model, dtype=torch.float32,
                                                        local_files_only=a.offline).eval()

    t0 = time.time()
    for i, p in enumerate(todo, 1):
        rec = {"file": key(p), "model": a.model.split("/")[-1]}
        try:
            im = Image.open(p)
            rec.update(exif_info(im, a.keep_gps))
            im = ImageOps.exif_transpose(im).convert("RGB")
            rec["size"] = list(im.size)
            rec["orientation"] = "portrait" if im.height > im.width else "landscape"
            im.thumbnail((a.max_side, a.max_side))
            msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": a.prompt}]}]
            text = proc.apply_chat_template(msgs, add_generation_prompt=True)
            inputs = proc(text=text, images=[im], return_tensors="pt")
            with torch.inference_mode():
                ids = model.generate(**inputs, max_new_tokens=a.max_tokens, do_sample=False,
                                     repetition_penalty=1.1)
            cap = proc.batch_decode(ids[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0].strip()
            if not cap.endswith((".", "!", "?")) and "." in cap:    # drop a sentence cut off by max tokens
                cap = cap[: cap.rfind(".") + 1]
            rec["description"] = cap
        except Exception as e:   # one bad file must not stop a long run
            rec["error"] = f"{type(e).__name__}: {e}"
        done[key(p)] = rec
        el = time.time() - t0
        print(f"[{i}/{len(todo)}] {key(p)} {el / i:.1f} s/img | "
              f"{(rec.get('description') or rec.get('error', ''))[:110]}", flush=True)
        if i % a.every == 0 or i == len(todo):
            data["updated"] = datetime.now().isoformat(timespec="seconds")
            save_json(out, data)
    print("wrote", out)


# ---------------------------------------------------------------- database

SCHEMA = """
DROP TABLE IF EXISTS photos_fts; DROP TABLE IF EXISTS photos; DROP TABLE IF EXISTS sources;
CREATE TABLE sources(id INTEGER PRIMARY KEY, catalogue TEXT UNIQUE, source_dir TEXT,
    model TEXT, prompt TEXT, updated TEXT, n INTEGER);
CREATE TABLE photos(id INTEGER PRIMARY KEY, source_id INTEGER REFERENCES sources(id),
    path TEXT UNIQUE, folder TEXT, file TEXT, taken TEXT, camera TEXT, width INTEGER, height INTEGER,
    orientation TEXT, lat REAL, lon REAL, model TEXT, description TEXT, error TEXT);
CREATE INDEX photos_taken ON photos(taken);
CREATE INDEX photos_folder ON photos(folder);
CREATE VIRTUAL TABLE photos_fts USING fts5(description, file, folder, content='photos', content_rowid='id');
CREATE TABLE IF NOT EXISTS notes(path TEXT PRIMARY KEY, tags TEXT, note TEXT,
    updated TEXT DEFAULT CURRENT_TIMESTAMP);
"""


def cmd_build(a):
    con = sqlite3.connect(a.db)
    con.executescript(SCHEMA)
    total = 0
    for jf in map(Path, a.catalogues):
        d = json.loads(jf.read_text(encoding="utf-8"))
        src = Path(d.get("source_dir") or jf.parent)
        if not src.is_absolute():   # catalogues store the folder as given; resolve it from --base
            src = Path(a.base) / src
        ph = d.get("photos", {})
        sid = con.execute("INSERT INTO sources(catalogue,source_dir,model,prompt,updated,n) VALUES(?,?,?,?,?,?)",
                          (jf.as_posix(), src.as_posix(), d.get("model"), d.get("prompt"), d.get("updated"),
                           len(ph))).lastrowid
        for key, r in ph.items():
            p = src / key
            w, h = (r.get("size") or [None, None])[:2]
            lat, lon = (r.get("gps") or [None, None])[:2]
            taken = (r.get("taken") or "").replace(":", "-", 2) or None    # EXIF 2026:05:06 -> 2026-05-06
            con.execute("""INSERT OR REPLACE INTO photos(source_id,path,folder,file,taken,camera,width,height,
                orientation,lat,lon,model,description,error) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (sid, p.as_posix(), p.parent.as_posix(), p.name, taken, r.get("camera"), w, h,
                         r.get("orientation"), lat, lon, r.get("model") or (d.get("model") or "").split("/")[-1],
                         r.get("description"), r.get("error")))
            total += 1
        print(f"{len(ph):6d} photos | {jf}")
    con.execute("INSERT INTO photos_fts(photos_fts) VALUES('rebuild')")
    con.commit()
    con.close()
    print(f"{total} photos -> {a.db}")


def cmd_search(a):
    if not Path(a.db).exists():
        sys.exit(f"no database {a.db}: run `build` first")
    con = sqlite3.connect(a.db)
    q = " ".join(a.query)
    sql = """SELECT p.taken, p.path, p.description, n.tags, n.note FROM photos_fts f
             JOIN photos p ON p.id = f.rowid LEFT JOIN notes n ON n.path = p.path
             WHERE photos_fts MATCH ? ORDER BY rank LIMIT ?"""
    try:
        rows = con.execute(sql, (q, a.limit)).fetchall()
    except sqlite3.OperationalError:   # FTS5 syntax error (a stray quote, a hyphen): search the words plainly
        q = " ".join('"%s"' % w.replace('"', "") for w in q.split())
        rows = con.execute(sql, (q, a.limit)).fetchall()
    for taken, path, desc, tags, note in rows:
        extra = " | ".join(x for x in (tags, note) if x)
        print(f"{taken or '-'} | {path}{' | ' + extra if extra else ''}\n    {desc}")
    print(f"{len(rows)} matches for {q!r}")


def main():
    ap = argparse.ArgumentParser(
        description="Caption photos with a local vision-language model, load the captions into SQLite with "
                    "FTS5, and search them.",
        epilog="\n".join([
            "examples",
            "  python tools/photo_catalog.py caption refs/archive refs/archive_captions.json --limit 20 --offline",
            "  python tools/photo_catalog.py build refs/archive_captions.json --db refs/photos.sqlite",
            '  python tools/photo_catalog.py search harbour dawn --db refs/photos.sqlite',
            '  python tools/photo_catalog.py search "kitchen AND table NOT night" --db refs/photos.sqlite']),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("caption", help="caption the photos in a folder into a JSON catalogue (resumable)")
    c.add_argument("src", help="photo folder")
    c.add_argument("catalogue", help="JSON catalogue to create or extend")
    c.add_argument("--model", default=DEFAULT_MODEL, help=f"Hugging Face model id or local path ({DEFAULT_MODEL})")
    c.add_argument("--prompt", default=DEFAULT_PROMPT, help="the instruction given with every photo")
    c.add_argument("--max-side", type=int, default=768, help="downscale photos to this size first (768)")
    c.add_argument("--max-tokens", type=int, default=70, help="caption length limit in tokens (70)")
    c.add_argument("--every", type=int, default=10, help="save the catalogue every N photos (10)")
    c.add_argument("--limit", type=int, default=0, help="caption at most N new photos this run")
    c.add_argument("--files", help="text file listing the subset to caption (paths relative to SRC)")
    c.add_argument("--recursive", action="store_true", help="include subfolders (keys become relative paths)")
    c.add_argument("--threads", type=int, default=0, help="torch CPU threads (default: library default)")
    c.add_argument("--keep-gps", action="store_true", help="store EXIF GPS coordinates (private; off by default)")
    c.add_argument("--offline", action="store_true",
                   help="use only cached models (HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, local_files_only)")
    c.set_defaults(func=cmd_caption)

    b = sub.add_parser("build", help="(re)load catalogues into the SQLite database; keeps the notes table")
    b.add_argument("catalogues", nargs="+", help="one or more JSON catalogues")
    b.add_argument("--db", default="photos.sqlite", help="database file (default ./photos.sqlite)")
    b.add_argument("--base", default=".", help="folder that relative source_dir values are relative to (.)")
    b.set_defaults(func=cmd_build)

    s = sub.add_parser("search", help="full-text search (FTS5 syntax: AND, OR, NOT, \"exact phrase\", pre*)")
    s.add_argument("query", nargs="+")
    s.add_argument("--db", default="photos.sqlite", help="database file (default ./photos.sqlite)")
    s.add_argument("--limit", type=int, default=30)
    s.set_defaults(func=cmd_search)

    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    a.func(a)


if __name__ == "__main__":
    main()
