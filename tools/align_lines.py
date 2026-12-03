#!/usr/bin/env python3
"""Time KNOWN lines (script lines, lyrics) to the word timestamps Whisper heard.

The recogniser's text is never used as the subtitle: it mishears names and numbers ("The fairy leaves at 6").
Instead the known text is matched to the recognised words character by character (difflib), and each line
takes its start and end from the words its characters landed on.

Inputs
  LINES  .txt (one line per non-empty line) or .json in the shape of templates/edit-data-formats.md, section 8:
         {"input": {"lines": [{"text": "The ferry leaves at six."}, ...]}}  (also accepted: {"lines": [...]}
         or a plain list; items may be strings or objects; extra fields such as "shot" or a translation are kept)
  WORDS  <stem>.words.json from tools/transcribe.py (or any list of segments with words [{w, s, e, p}])

Output (JSON, same section 8 shape)
  {"input": {...}, "words": "<file>", "overrides": {...},
   "timed": [{"i": 0, "text": "...", "start": 1.02, "end": 2.71, "coverage": 0.96, "confidence": "high"}]}

  coverage    share of the line's letters/digits found in the recognised words
  confidence  high   coverage >= --high (0.75)
              low    timed from fewer matches, or interpolated (then "interpolated": true)
              manual set by an override
Lines under --min-coverage (0.35) are interpolated between their timed neighbours, by length. Listen to every
low line, then record a fix in an overrides file ({"3": [12.10, 14.00]}, 0-based line index -> start, end in
seconds) kept next to the run instructions, so the next run reproduces it.

Standard library only.
"""
import argparse
import json
import os
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


def norm(s: str) -> str:
    """Lower-case letters and digits only, accents folded (any script)."""
    s = unicodedata.normalize("NFKD", s.casefold())
    return "".join(c for c in s if c.isalnum() and not unicodedata.combining(c))


def load_lines(path: Path):
    if path.suffix.lower() == ".json":
        d = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            d = (d.get("input") or d).get("lines", [])
        items = [x if isinstance(x, dict) else {"text": str(x)} for x in d]
    else:
        items = [{"text": l.strip()} for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    derived = ("i", "start", "end", "coverage", "confidence", "interpolated")   # from an earlier run
    items = [{k: v for k, v in x.items() if k not in derived} for x in items]
    for k, x in enumerate(items):
        if not str(x.get("text", "")).strip():
            sys.exit(f"line {k} has no text: {x}")
    return items


def load_words(path: Path) -> list:
    d = json.loads(path.read_text(encoding="utf-8"))
    segs = d.get("segments", []) if isinstance(d, dict) else d
    words = []
    for s in segs:
        for w in s.get("words") or []:
            words.append((w.get("w", w.get("word", "")), float(w.get("s", w.get("start"))),
                          float(w.get("e", w.get("end"))), float(w.get("p", w.get("probability", 1.0)))))
    return words


def load_overrides(a) -> dict:
    ov = {}
    if a.overrides:
        ov.update({int(k): v for k, v in json.loads(Path(a.overrides).read_text(encoding="utf-8")).items()})
    for spec in a.override or []:
        k, _, t = spec.partition("=")
        s, _, e = t.partition(",")
        ov[int(k)] = [float(s), float(e)]
    return ov


def align(lines, words, min_cov, high_cov):
    # recognised character stream, each char with a time slice of its word
    wchars, wtimes = [], []
    for w, s, e, _p in words:
        t = norm(w)
        for i in range(len(t)):
            wchars.append(t[i])
            wtimes.append((s + (e - s) * i / len(t), s + (e - s) * (i + 1) / len(t)))
    lchars, lidx = [], []
    for k, x in enumerate(lines):
        t = norm(x["text"])
        lchars.extend(t)
        lidx.extend([k] * len(t))
    sm = SequenceMatcher(None, "".join(lchars), "".join(wchars), autojunk=False)
    mapped = [None] * len(lchars)
    for a0, b0, n in sm.get_matching_blocks():
        for i in range(n):
            mapped[a0 + i] = b0 + i
    out = []
    for k, x in enumerate(lines):
        pos = [i for i, j in enumerate(lidx) if j == k]
        hits = [mapped[i] for i in pos if mapped[i] is not None]
        cov = len(hits) / max(1, len(pos))
        rec = {"i": k, **x, "coverage": round(cov, 2)}
        if hits and cov >= min_cov:
            rec["start"] = round(wtimes[min(hits)][0], 2)
            rec["end"] = round(wtimes[max(hits)][1], 2)
            rec["confidence"] = "high" if cov >= high_cov else "low"
        out.append(rec)
    return out


def interpolate(out, t0, t1):
    """Spread runs of untimed lines over the gap between their timed neighbours, by text length."""
    k = 0
    while k < len(out):
        if "start" in out[k]:
            k += 1
            continue
        j = k
        while j < len(out) and "start" not in out[j]:
            j += 1
        lo = out[k - 1]["end"] if k > 0 else t0
        hi = out[j]["start"] if j < len(out) else t1
        if hi <= lo:
            hi = lo + 1.5 * (j - k)   # no room: give each a nominal 1.5 s and let the human fix it
        weights = [max(1, len(norm(out[m]["text"]))) for m in range(k, j)]
        total, t = sum(weights), lo
        for m, wgt in zip(range(k, j), weights):
            d = (hi - lo) * wgt / total
            out[m].update(start=round(t, 2), end=round(t + d, 2), confidence="low", interpolated=True)
            t += d
        k = j


def main():
    ap = argparse.ArgumentParser(
        description="Align known lines to Whisper word timestamps (character-level), with manual overrides "
                    "and confidence labels. Output feeds tools/build_subs.py.",
        epilog="\n".join([
            "examples",
            "  python tools/align_lines.py edit/lines_SH05.txt edit/words/SH05-take1.words.json --out edit/SH05.timed.json",
            "  python tools/align_lines.py edit/lines.json edit/words/film.words.json --out edit/film.timed.json \\",
            "      --overrides edit/overrides.json",
            "  python tools/align_lines.py edit/lines.json edit/words/film.words.json --out edit/film.timed.json \\",
            "      --override 3=12.10,14.00"]),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lines", help="known lines: .txt (one per line) or .json (edit-data-formats section 8)")
    ap.add_argument("words", help="<stem>.words.json from tools/transcribe.py")
    ap.add_argument("--out", required=True, help="output timed JSON")
    ap.add_argument("--overrides", help='JSON file {"<line index>": [start, end]} (0-based index, seconds)')
    ap.add_argument("--override", action="append", metavar="I=START,END",
                    help="one override on the command line; repeatable; wins over --overrides. Override times are "
                         "output times, i.e. after --offset")
    ap.add_argument("--min-coverage", type=float, default=0.35,
                    help="below this a line is interpolated instead of timed (default 0.35)")
    ap.add_argument("--high", type=float, default=0.75, help="coverage for confidence 'high' (default 0.75)")
    ap.add_argument("--offset", type=float, default=0.0,
                    help="seconds added to every time, e.g. the clip's start in the cut (default 0)")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    lp, wp, op = Path(a.lines), Path(a.words), Path(a.out)
    if op.resolve() in (lp.resolve(), wp.resolve()):
        sys.exit("--out must not overwrite an input")
    lines, words = load_lines(lp), load_words(wp)
    if not words:
        sys.exit(f"no word timestamps in {wp} (was it transcribed with word timestamps?)")
    out = align(lines, words, a.min_coverage, a.high)
    interpolate(out, words[0][1], words[-1][2])
    if a.offset:
        for r in out:
            r["start"], r["end"] = round(r["start"] + a.offset, 2), round(r["end"] + a.offset, 2)
    ov = load_overrides(a)   # override times are output times (after --offset)
    for k, (s, e) in ov.items():
        if not 0 <= k < len(out):
            sys.exit(f"override index {k} out of range (0-{len(out) - 1})")
        out[k].update(start=float(s), end=float(e), confidence="manual")
        out[k].pop("interpolated", None)

    for r in out:
        flag = {"high": "", "manual": "  (manual)"}.get(r["confidence"],
                                                         "  <-- INTERPOLATED" if r.get("interpolated") else "  <-- low")
        print(f"{r['i']:3d} cov={r['coverage']:.2f} {r['start']:8.2f}-{r['end']:8.2f} {r['text']}{flag}")
    doc = {"input": {"lines": lines}, "words": wp.name, "overrides": {str(k): v for k, v in sorted(ov.items())},
           "settings": {"min_coverage": a.min_coverage, "high": a.high, "offset": a.offset}, "timed": out}
    op.parent.mkdir(parents=True, exist_ok=True)
    part = op.with_name(op.name + ".part")
    part.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(part, op)
    check = [(r["i"], r["confidence"]) for r in out if r["confidence"] != "high"]
    print(f"{len(out)} lines -> {op}; listen to these: {check if check else 'none'}")


if __name__ == "__main__":
    main()
