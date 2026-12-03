#!/usr/bin/env python3
"""Write a YAML index of a project folder, so an agent can see the whole project without reading it.

After a few days a film project holds thousands of files. Listing every generated frame wastes an agent's
context; listing nothing makes it guess. This index lists text files one by one (path, bytes, lines, title)
and summarizes media and bulk folders per directory (file count, bytes, extensions).

  - Text files (by extension) are listed with their title: the first non-empty line of .md/.txt.
  - Every non-text file, and every file under a --summarize prefix, is counted into a group. A group is the
    file's folder, cut to --group-depth parts below the summarize prefix (default 1: gens/SH05, clips/SH12).
  - --classification merges extra fields (e.g. category, keep, public) from a JSON file mapping a path or a
    group folder to an object, so a human or agent can annotate the index and rebuild it.

The defaults summarize the bulk folders of the project layout in AGENTS.md (gens, clips, frames, refs,
review/backup, review/inbox, edit/_build). Replace them with --summarize, or add to them with --also-summarize.
Paths in the index are relative to the root; the root's absolute path is not written.

Requires PyYAML for YAML output (pip install pyyaml); without it, or with --json, the index is written as
JSON (which YAML readers also accept).
"""
import argparse
import fnmatch
import json
import os
import sys
from pathlib import Path

TEXT_EXT = {".md", ".txt", ".csv", ".tsv", ".json", ".jsonl", ".py", ".js", ".html", ".css", ".srt", ".ass",
            ".yaml", ".yml", ".toml", ".ini", ".edl"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".ipynb_checkpoints"}
SUMMARIZE = ["gens/", "clips/", "frames/", "refs/", "review/backup/", "review/inbox/", "edit/_build/"]


def title_of(p: Path) -> str:
    if p.suffix.lower() not in {".md", ".txt"}:
        return ""
    try:
        with p.open(encoding="utf-8", errors="replace") as fh:
            for _, line in zip(range(15), fh):
                s = line.strip().lstrip("#").strip()
                if s:
                    return s[:120]
    except OSError:
        pass
    return ""


def count_lines(p: Path):
    try:
        with p.open("rb") as fh:
            return sum(chunk.count(b"\n") for chunk in iter(lambda: fh.read(1 << 20), b"")) + 1
    except OSError:
        return None


def group_key(rel: str, bucket: str | None, depth: int) -> str:
    parent = rel.rsplit("/", 1)[0] if "/" in rel else "."
    if not bucket:
        return parent
    base = bucket.rstrip("/")
    below = rel[len(bucket):].split("/")[:-1] if rel.startswith(bucket) else []
    return "/".join([base] + below[:depth]) if base else "/".join(below[:depth]) or "."


def main():
    ap = argparse.ArgumentParser(
        description="Write a YAML index of a project folder: text files listed one by one, media and bulk "
                    "folders summarized per directory.",
        epilog="\n".join([
            "examples",
            "  python tools/project_index.py <project> --out <project>/FILE_INDEX.yaml",
            "  python tools/project_index.py <project> --out index.yaml --summarize gens/ clips/ music/takes/ "
            "--group-depth 0",
            "  python tools/project_index.py <project> --out index.yaml --also-summarize archive/ "
            "--classification notes/classification.json"]),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".", help="project folder (default: current folder)")
    ap.add_argument("--out", default="FILE_INDEX.yaml", help="output file (default ./FILE_INDEX.yaml)")
    ap.add_argument("--summarize", nargs="*", metavar="PREFIX", default=None,
                    help="path prefixes (relative to root, '/'-separated) to summarize instead of listing; "
                         "replaces the defaults: " + " ".join(SUMMARIZE))
    ap.add_argument("--also-summarize", nargs="*", metavar="PREFIX", default=[],
                    help="prefixes to summarize in addition to the defaults (or to --summarize)")
    ap.add_argument("--group-depth", type=int, default=1,
                    help="folder levels kept below a summarize prefix when grouping (default 1; 0 = one group "
                         "per prefix)")
    ap.add_argument("--skip-dir", nargs="*", default=[], metavar="NAME",
                    help="extra folder names to skip anywhere (always skipped: " + " ".join(sorted(SKIP_DIRS)) + ")")
    ap.add_argument("--exclude", nargs="*", default=[], metavar="GLOB",
                    help="glob patterns of relative paths to leave out entirely, e.g. 'private/*'")
    ap.add_argument("--text-ext", nargs="*", default=None, metavar="EXT",
                    help="extensions listed one by one (default: " + " ".join(sorted(TEXT_EXT)) + ")")
    ap.add_argument("--classification", help="JSON file: {path or group folder: {field: value, ...}} to merge")
    ap.add_argument("--json", action="store_true", help="write JSON instead of YAML")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    root = Path(a.root).resolve()
    if not root.is_dir():
        sys.exit(f"not a folder: {a.root}")
    out = Path(a.out).resolve()
    prefixes = [p if p.endswith("/") else p + "/" for p in
                ((SUMMARIZE if a.summarize is None else a.summarize) + a.also_summarize)]
    prefixes.sort(key=len, reverse=True)   # most specific prefix wins
    skip = SKIP_DIRS | set(a.skip_dir)
    text_ext = {e if e.startswith(".") else "." + e for e in (a.text_ext or TEXT_EXT)}
    cls = json.loads(Path(a.classification).read_text(encoding="utf-8")) if a.classification else {}

    files, groups = [], {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        for name in sorted(filenames):
            p = Path(dirpath) / name
            if p.resolve() == out or name.endswith(".part"):
                continue
            rel = p.relative_to(root).as_posix()
            if any(fnmatch.fnmatch(rel, g) for g in a.exclude):
                continue
            try:
                size = p.stat().st_size
            except OSError:
                continue
            bucket = next((s for s in prefixes if rel.startswith(s)), None)
            if bucket or p.suffix.lower() not in text_ext:
                key = group_key(rel, bucket, a.group_depth)
                g = groups.setdefault(key, {"dir": key, "files": 0, "bytes": 0, "ext": {}})
                g["files"] += 1
                g["bytes"] += size
                ext = p.suffix.lower() or "(none)"
                g["ext"][ext] = g["ext"].get(ext, 0) + 1
                continue
            entry = {"path": rel, "bytes": size, "lines": count_lines(p)}
            t = title_of(p)
            if t:
                entry["title"] = t
            entry.update(cls.get(rel, {}))
            files.append(entry)
    for g in groups.values():
        g["ext"] = dict(sorted(g["ext"].items(), key=lambda kv: -kv[1]))
        g.update(cls.get(g["dir"], {}))

    doc = {
        "generated_by": "tools/project_index.py",
        "root": root.name,
        "summarized_prefixes": sorted(prefixes),
        "totals": {"text_files_listed": len(files), "summarized_groups": len(groups),
                   "summarized_files": sum(g["files"] for g in groups.values()),
                   "bytes": sum(f["bytes"] for f in files) + sum(g["bytes"] for g in groups.values())},
        "text_files": files,
        "summarized_folders": sorted(groups.values(), key=lambda g: g["dir"]),
    }
    text = None
    if not a.json:
        try:
            import yaml
            text = yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=200)
        except ImportError:
            print("PyYAML not installed: writing JSON (valid YAML) instead")
    if text is None:
        text = json.dumps(doc, ensure_ascii=False, indent=1)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, out)
    print(out.name, doc["totals"])


if __name__ == "__main__":
    main()
