#!/usr/bin/env python3
"""Build subtitles (SRT + a styled ASS layer + a review sheet) from timed lines.

Input: the timed JSON written by tools/align_lines.py ({"timed": [...]}) or any JSON list of
{"start": s, "end": s, "text": "..."} (seconds, film time). A line with a start but no end gets the estimate
max(1.4 s, words / 2.4 per second). Use --text-field to subtitle another field (e.g. a translation "en").

Timing rules (docs/06-edit-and-delivery.md, section 6), all adjustable:
  lead 0.15 s before the first word, tail 0.6 s after the last (the values we used for sung lines; for
  speech a shorter tail such as 0.3 s also works), at least 1.3 s and at most 10 s on screen, end 0.08 s
  before the next cue, and bridge gaps under 0.7 s (the earlier cue runs on to 0.08 s before the next).
  One line up to 48 characters; longer text is split into two balanced lines near the middle.
  Text with an explicit line break keeps it. Problems left after the fixes are printed, not hidden.

The ASS file uses PlayResX 1920 / PlayResY 1080 (libass scales it to any video size) and defines the whole
on-screen text style table from docs/06 and templates/edit-data-formats.md: Sub, Stamp, Name, Caption, Card,
Disc, End, Credits. This tool writes the spoken-line cues as Sub events; add stamps, name cards and cards as
more Dialogue lines with those styles, so all on-screen text stays in one layer burned last.

Burn it from the subtitle's own folder with a relative ASCII file name (the ass filter breaks on drive colons
and non-ASCII paths on Windows):  cd edit && ffmpeg -i ../cut.mp4 -vf "ass=film.ass" ...
For a test slice cut with -ss, wrap it: setpts=PTS+START/TB,ass=film.ass,setpts=PTS-START/TB

Standard library only.
"""
import argparse
import json
import os
import sys
from pathlib import Path

STYLE_FORMAT = ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
                "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
                "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")


def styles(sans: str, serif: str, sub_size: int) -> list:
    # colours are &HAABBGGRR, alpha 00 = opaque. Alignment: numpad (2 bottom centre, 7 top left, 8 top centre, 5 centre)
    rows = [
        # name     font   size      primary      outline      back         bold bord outl shad align  L    R    V
        ("Sub",     sans,  sub_size, "&H00FFFFFF", "&H00000000", "&H96000000", 0, 1, 3.0, 1.5, 2, 160, 160, 64),
        ("Stamp",   serif, 46,       "&H26FFFFFF", "&H00000000", "&H80000000", 0, 1, 0.0, 2.0, 7, 80, 80, 60),
        ("Name",    serif, 50,       "&H10FFFFFF", "&H00000000", "&H80000000", 0, 1, 0.0, 2.0, 7, 80, 80, 60),
        ("Caption", sans,  44,       "&H00FFFFFF", "&H80000000", "&H00000000", 0, 3, 12., 0.0, 8, 200, 200, 60),
        ("Card",    serif, 72,       "&H00FFFFFF", "&H00000000", "&H00000000", 0, 1, 0.0, 0.0, 5, 200, 200, 0),
        ("Disc",    serif, 44,       "&H00FFFFFF", "&H00000000", "&H00000000", 0, 1, 0.0, 0.0, 5, 240, 240, 0),
        ("End",     serif, 64,       "&H00FFFFFF", "&H00000000", "&H00000000", 0, 1, 0.0, 0.0, 5, 200, 200, 0),
        ("Credits", serif, 46,       "&H00FFFFFF", "&H00000000", "&H00000000", 0, 1, 0.0, 0.0, 5, 200, 200, 0),
    ]
    out = []
    for n, f, sz, pc, oc, bc, b, bs, ol, sh, al, ml, mr, mv in rows:
        out.append(f"Style: {n},{f},{sz},{pc},&H00FFFFFF,{oc},{bc},{b},0,0,0,100,100,0.5,0,{bs},{ol:g},{sh:g},"
                   f"{al},{ml},{mr},{mv},1")
    return out


def load(path: Path, field: str) -> list:
    d = json.loads(path.read_text(encoding="utf-8"))
    rows = d.get("timed", d.get("lines", [])) if isinstance(d, dict) else d
    out = []
    for k, r in enumerate(rows):
        text = str(r.get(field) or "").strip()
        if not text:
            print(f"skip line {k}: no '{field}' text")
            continue
        if r.get("start") is None:
            print(f"skip line {k}: no start time: {text[:50]}")
            continue
        s = float(r["start"])
        e = r.get("end")
        e = float(e) if e is not None else s + max(1.4, len(text.split()) / 2.4)
        out.append({"src": r.get("i", k), "start": s, "end": e, "text": text,
                    "confidence": r.get("confidence", "")})
    return sorted(out, key=lambda c: c["start"])


def wrap(text: str, split_at: int) -> list:
    if "\n" in text:
        return [t.strip() for t in text.split("\n") if t.strip()]
    if len(text) <= split_at:
        return [text]
    mid = len(text) // 2
    spaces = [i for i, c in enumerate(text) if c == " "]
    if not spaces:
        return [text]
    i = min(spaces, key=lambda x: abs(x - mid))
    return [text[:i], text[i + 1:]]


def build_cues(rows, a) -> list:
    cues = []
    for r in rows:
        s = max(0.0, r["start"] - a.lead)
        e = r["end"] + a.tail
        e = max(e, s + a.min_dur)
        e = min(e, s + a.max_dur)
        cues.append({**r, "s": s, "e": e, "lines": wrap(r["text"], a.split_at)})
    for k in range(len(cues) - 1):
        nxt = cues[k + 1]["s"]
        if cues[k]["e"] > nxt - a.gap or nxt - cues[k]["e"] < a.bridge:
            cues[k]["e"] = max(cues[k]["s"] + 0.5, nxt - a.gap)
    for k, c in enumerate(cues):
        issues = []
        if k + 1 < len(cues) and c["e"] > cues[k + 1]["s"]:
            issues.append("overlaps next")
        if c["e"] - c["s"] < a.min_dur - 1e-6:
            issues.append(f"short {c['e'] - c['s']:.2f} s")
        if len(c["lines"]) > 2:
            issues.append(f"{len(c['lines'])} lines")
        if any(len(l) > a.max_chars for l in c["lines"]):
            issues.append(f"line over {a.max_chars} chars")
        if c["confidence"] in ("low",):
            issues.append("low-confidence timing")
        c["issues"] = issues
    return cues


def ts_srt(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def ts_ass(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def mmss(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}"


def ass_text(line: str) -> str:
    # braces open override blocks and a backslash starts a tag: keep the text literal
    return line.replace("\\", "/").replace("{", "(").replace("}", ")")


def write(path: Path, text: str, encoding="utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding=encoding)
    os.replace(part, path)


def main():
    ap = argparse.ArgumentParser(
        description="Build SRT + styled ASS subtitles (and a review sheet) from timed lines, with lead, tail, "
                    "minimum/maximum duration, gap and bridge rules.",
        epilog="\n".join([
            "examples",
            "  python tools/build_subs.py edit/film.timed.json --srt delivery/film.srt --ass edit/film.ass "
            "--sheet edit/subs_review.md",
            "  python tools/build_subs.py edit/film.timed.json --srt delivery/film.srt --lead 0.1 --tail 0.3"]),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("timed", help="timed JSON from tools/align_lines.py, or a list of {start, end, text}")
    ap.add_argument("--srt", help="write an SRT here")
    ap.add_argument("--ass", help="write a styled ASS here (UTF-8 with BOM)")
    ap.add_argument("--sheet", help="write a Markdown review sheet here (in, out, text, overlap, issues)")
    ap.add_argument("--text-field", default="text", help="which field holds the subtitle text (default text)")
    ap.add_argument("--lead", type=float, default=0.15, help="seconds shown before the line starts (0.15)")
    ap.add_argument("--tail", type=float, default=0.6, help="seconds held after the line ends (0.6)")
    ap.add_argument("--min-dur", type=float, default=1.3, help="minimum seconds on screen (1.3)")
    ap.add_argument("--max-dur", type=float, default=10.0, help="maximum seconds on screen (10)")
    ap.add_argument("--gap", type=float, default=0.08, help="end this many seconds before the next cue (0.08)")
    ap.add_argument("--bridge", type=float, default=0.7, help="close gaps shorter than this (0.7)")
    ap.add_argument("--split-at", type=int, default=48, help="split into two lines above this length (48)")
    ap.add_argument("--max-chars", type=int, default=42, help="warn when a line is longer than this (42)")
    ap.add_argument("--font", default="Arial", help="sans-serif font for Sub and Caption (default Arial)")
    ap.add_argument("--serif-font", default="Georgia", help="serif font for the other styles (default Georgia)")
    ap.add_argument("--size", type=int, default=54, help="Sub font size at 1080 lines (default 54)")
    ap.add_argument("--fade-in", type=int, default=120, help="Sub fade-in in ms (default 120)")
    ap.add_argument("--fade-out", type=int, default=160, help="Sub fade-out in ms (default 160)")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    if not (a.srt or a.ass or a.sheet):
        ap.error("give at least one of --srt, --ass, --sheet")
    src = Path(a.timed)
    for o in (a.srt, a.ass, a.sheet):
        if o and Path(o).resolve() == src.resolve():
            sys.exit("an output must not overwrite the input")

    cues = build_cues(load(src, a.text_field), a)
    if not cues:
        sys.exit("no timed lines to write")

    if a.srt:
        srt = [f"{i}\n{ts_srt(c['s'])} --> {ts_srt(c['e'])}\n" + "\n".join(c["lines"]) + "\n"
               for i, c in enumerate(cues, 1)]
        write(Path(a.srt), "\n".join(srt))
        print("wrote", a.srt)
    if a.ass:
        head = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 2",
                "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "", "[V4+ Styles]", STYLE_FORMAT,
                *styles(a.font, a.serif_font, a.size), "", "[Events]",
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
        fx = "{\\fad(%d,%d)\\blur0.6}" % (a.fade_in, a.fade_out)
        ev = [f"Dialogue: 0,{ts_ass(c['s'])},{ts_ass(c['e'])},Sub,,0,0,0,,{fx}"
              + "\\N".join(ass_text(l) for l in c["lines"]) for c in cues]
        write(Path(a.ass), "\n".join(head + ev) + "\n", encoding="utf-8-sig")
        print("wrote", a.ass)
    if a.sheet:
        md = ["# Subtitle review sheet", "",
              "| # | From | To | Subtitle text | Overlap with next? | Check |", "|---|---|---|---|---|---|"]
        for i, c in enumerate(cues, 1):
            ov = "YES" if "overlaps next" in c["issues"] else "no"
            rest = ", ".join(x for x in c["issues"] if x != "overlaps next")
            md.append(f"| {i} | {mmss(c['s'])} | {mmss(c['e'])} | {' / '.join(c['lines']).replace('|', '/')} "
                      f"| {ov} | {rest} |")
        write(Path(a.sheet), "\n".join(md) + "\n")
        print("wrote", a.sheet)

    flagged = [(i, c["issues"]) for i, c in enumerate(cues, 1) if c["issues"]]
    print(f"{len(cues)} cues; with issues: {len(flagged)}")
    for i, iss in flagged:
        print(f"  cue {i}: {', '.join(iss)}")


if __name__ == "__main__":
    main()
