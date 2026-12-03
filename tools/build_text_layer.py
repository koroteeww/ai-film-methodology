#!/usr/bin/env python3
"""All on-screen text in ONE subtitle layer: stamps, name cards, captions, title/disclosure/credits cards and
spoken-line subtitles, written as one ASS file from the script data and the cut's timeline.

Why one ASS layer: sizes, fonts, positions and fades live in the style table below, so a wrong size is one number
and a re-render, not a picture rebuild. The rough cut leaves cards blank; this layer draws them. Text is anchored
to shot IDs (via timeline.json), so a shot that changes length moves its text with it.

Inputs:
  --script    the script JSON (tools/build_script.py). Per shot:
              "text":  [{"at": 0.4, "dur": 3.0, "style": "stamp|name|caption|card|disc|end|credits", "lines": [...]}]
                       at = seconds from the shot start; a negative at counts from the shot end
              "lines": spoken lines; subtitle time = "sub": [from, to] (seconds in the shot, e.g. from voice-activity
                       detection on the kept clip), else "at"/"dur", else the line's beat start scaled by dur_s/gen_s
                       plus 0.3 s, lasting max(1.4 s, words / 2.4 per second). "show": false keeps a line off screen.
  --timeline  timeline.json from tools/build_roughcut.py (start of every shot in the cut)
Outputs in --out (default edit/text):
  <name>.ass          every text event (PlayResX 1920, PlayResY 1080), each with its own fade
  <name>.en.srt       spoken lines and captions, for the submission form (deliver it next to the burned master)
  text_review.md      one review sheet for the author: every stamp/card and every subtitle, overlaps flagged
  check_<n>.jpg       with --check-video: one frame of each text kind at full resolution, tiled 2x3

Subtitle hygiene applied: at most 2 lines, split near the middle above 48 characters (--split-at, same default
as build_subs.py); at least 1.2 s and at most 10 s on screen; each ends 0.08 s before the next starts (no
overlaps); gaps under 0.7 s are bridged.
The generated speech, not the script, should set the timing: put measured times into "sub" and keep the script text.

Burning: run from the folder that holds the .ass and pass a relative name (the ass filter breaks on drive colons
and non-ASCII paths on Windows), e.g.  cd edit/text && python <repo>/tools/master_loudness.py ../roughcut/cut_mix.mp4
--out film_1080p.mp4 --height 1080 --vf "ass=film.ass"  (text is drawn after the upscale, so it stays sharp).
Standard library only; --check-video needs ffmpeg built with libass.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# ASS units are pixels of a 1920x1080 frame. Alignment: 1-3 bottom, 4-6 middle, 7-9 top (left / centre / right).
# BorderStyle 1 = outline + shadow, 3 = opaque box. Colours are &HAABBGGRR (AA = transparency, 00 = opaque).
# (name, font, size, primary, outline, back, bold, alignment, marginL, marginR, marginV, borderstyle, outline, shadow)
STYLES = [
    ("Sub",     "SANS",  54,  "&H00FFFFFF", "&H00000000", "&H80000000", 0, 2, 220, 220, 64, 1, 3.0, 1.5),
    ("Stamp",   "SERIF", 46,  "&H26FFFFFF", "&H00000000", "&H80000000", 0, 7, 90, 90, 70, 1, 2.2, 1.5),
    ("Name",    "SERIF", 52,  "&H10FFFFFF", "&H00000000", "&H80000000", 1, 7, 90, 90, 70, 1, 2.4, 1.5),
    ("Caption", "SANS",  46,  "&H00FFFFFF", "&H00000000", "&H70000000", 0, 8, 200, 200, 70, 3, 14.0, 0.0),
    ("Card",    "SERIF", 76,  "&H00FFFFFF", "&H00000000", "&H00000000", 0, 5, 200, 200, 0, 1, 0.0, 0.0),
    ("Disc",    "SERIF", 46,  "&H00FFFFFF", "&H00000000", "&H00000000", 0, 5, 260, 260, 0, 1, 0.0, 0.0),
    ("End",     "SERIF", 110, "&H00FFFFFF", "&H00000000", "&H00000000", 0, 5, 100, 100, 0, 1, 0.0, 0.0),
    ("Credits", "SERIF", 46,  "&H00FFFFFF", "&H00000000", "&H00000000", 0, 5, 200, 200, 0, 1, 0.0, 0.0),
]
STYLE_OF = {"stamp": "Stamp", "name": "Name", "caption": "Caption", "card": "Card", "disc": "Disc", "end": "End",
            "credits": "Credits"}
FADE = {"Sub": (120, 120), "Caption": (300, 300), "Card": (500, 500), "Disc": (500, 500), "End": (500, 500),
        "Credits": (500, 500)}                           # everything else: 400 ms in and out
DEFAULT_DUR = {"stamp": 3.0, "name": 3.6, "caption": None}   # None = to the end of the shot
SPLIT_AT, MIN_ON, MAX_ON, GAP, BRIDGE = 48, 1.2, 10.0, 0.08, 0.7   # same split default as build_subs.py


def ass_t(t):
    t = max(0.0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t - h * 3600 - m * 60:05.2f}"


def srt_t(t):
    t = max(0.0, t)
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h:02d}:{m:02d}:{t - h * 3600 - m * 60:06.3f}".replace(".", ",")


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def esc(text):
    """ASS text: braces start override blocks, so replace them; newlines become \\N."""
    return text.replace("{", "(").replace("}", ")").replace("\n", "\\N")


def split2(text):
    """Two balanced lines, split at the space nearest the middle, when the text is longer than SPLIT_AT."""
    if len(text) <= SPLIT_AT or " " not in text:
        return [text]
    mid = len(text) // 2
    cut = min((i for i, c in enumerate(text) if c == " "), key=lambda i: abs(i - mid))
    return [text[:cut], text[cut + 1:]]


def line_times(s):
    dur, gen = float(s["dur_s"]), float(s.get("gen_s") or s["dur_s"])
    beats = (s.get("motion") or {}).get("beats", [])
    out = []
    for ln in s.get("lines", []):
        if ln.get("show") is False:
            continue
        if ln.get("sub"):
            a, b = float(ln["sub"][0]), float(ln["sub"][1])
        else:
            a = float(ln["at"]) if "at" in ln else (beats[int(ln.get("beat", 0))][0] * dur / gen + 0.3 if beats else 0.3)
            b = a + float(ln.get("dur", max(1.4, len(ln["text"].split()) / 2.4)))
        out.append((a, min(b, dur), ln["text"]))
    return out


def clean_subs(subs):
    """Min/max time on screen, no overlaps, small gaps bridged. Returns cues and notes of what was changed."""
    subs = sorted([list(x) for x in subs])
    notes = {}
    for i, c in enumerate(subs):
        nxt = subs[i + 1][0] if i + 1 < len(subs) else None
        end = min(max(c[1], c[0] + MIN_ON), c[0] + MAX_ON)
        if nxt is not None:
            if end > nxt - GAP:
                notes[i] = f"overlapped the next by {end - (nxt - GAP):.2f} s, shortened"
                end = nxt - GAP
            elif nxt - end < BRIDGE:
                end = nxt - GAP
        c[1] = end
        if c[1] - c[0] < MIN_ON:
            notes[i] = (notes.get(i, "") + "; " if i in notes else "") + f"only {c[1] - c[0]:.2f} s on screen"
    return subs, notes


def build(sc, tl):
    starts = {}
    for e in tl:
        if e.get("shot") and e["shot"] not in starts:
            starts[e["shot"]] = (float(e["start"]), float(e["dur"]))
    events, review, subs, srt_extra, hidden = [], [], [], [], []

    def add(style, a, b, text):
        fi, fo = FADE.get(style, (400, 400))
        events.append((a, f"Dialogue: 0,{ass_t(a)},{ass_t(b)},{style},,0,0,0,,{{\\fad({fi},{fo})}}{text}"))

    missing = []
    for s in sc["shots"]:
        sid = s["id"]
        if sid not in starts:
            if s.get("text") or s.get("lines"):
                missing.append(sid)
            continue
        t0, dur = starts[sid]
        for e in s.get("text", []):
            st = e["style"]
            at = float(e.get("at", 0.4))
            a = t0 + (at if at >= 0 else dur + at)
            d = e.get("dur", DEFAULT_DUR.get(st))
            b = min(t0 + dur - 0.05, a + float(d)) if d is not None else t0 + dur - 0.05
            lines = [x for x in e.get("lines", [])]
            if st == "name" and len(lines) > 1:
                text = esc(lines[0]) + "\\N{\\b0\\fs38}" + esc(" ".join(lines[1:]))
            else:
                text = "\\N".join(esc(x) for x in lines)
            add(STYLE_OF[st], a, b, text)
            review.append((a, sid, st, " / ".join(x for x in lines if x), e.get("status", "script")))
            if st == "caption":
                srt_extra.append([a, b, "\n".join(lines)])
        for a, b, text in line_times(s):
            subs.append((t0 + a, t0 + b, text))
        hidden += [(sid, ln["text"]) for ln in s.get("lines", []) if ln.get("show") is False]
    subs, notes = clean_subs(subs)
    for a, b, text in subs:
        add("Sub", a, b, "\\N".join(esc(x) for x in split2(text)))
    return events, review, subs, notes, srt_extra, hidden, missing, starts


def ass_text(events, sans, serif):
    head = ["[Script Info]", "; generated by tools/build_text_layer.py - do not edit by hand", "ScriptType: v4.00+",
            "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding"]
    for n, f, size, pc, oc, bc, bold, al, ml, mr, mv, bs, o, sh in STYLES:
        font = sans if f == "SANS" else serif
        head.append(f"Style: {n},{font},{size},{pc},&H000000FF,{oc},{bc},{-1 if bold else 0},0,0,0,100,100,0,0,{bs},"
                    f"{o},{sh},{al},{ml},{mr},{mv},1")
    head += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    return "\n".join(head + [x for _, x in sorted(events, key=lambda e: e[0])]) + "\n"


def review_text(title, review, subs, notes, hidden):
    out = [f"# {title}: on-screen text review", "Generated by tools/build_text_layer.py. Mark each row OK or write the fix.", "",
           "## Stamps, name cards, captions and cards", "",
           "| # | Shot | In the cut | Style | On screen | Status |", "|---|---|---|---|---|---|"]
    for i, (a, sid, st, text, status) in enumerate(sorted(review), 1):
        out.append(f"| {i} | {sid} | {mmss(a)} | {st} | {text} | {status} |")
    out += ["", "## Subtitles", "", "| # | From | To | Subtitle text | Overlap with next? |", "|---|---|---|---|---|"]
    for i, (a, b, text) in enumerate(subs):
        out.append(f"| {i + 1} | {mmss(a)} | {mmss(b)} | {text} | {notes.get(i, 'no')} |")
    out += ["", "Not shown as text, by design: " + ("; ".join(f"{sid} '{t}'" for sid, t in hidden) or "none"), ""]
    return "\n".join(out)


def check_sheets(video, out_dir, name, events_review, subs, ffmpeg, height, starts):
    """One frame per text kind at full resolution, labelled, tiled 2x3. ffmpeg runs inside out_dir with a
    relative .ass name; setpts shifts the timestamps so -ss seeking keeps the subtitles in sync."""
    times, seen = [], set()
    for a, sid, st, text, _ in sorted(events_review):
        if st not in seen or st in ("stamp", "name"):
            times.append((f"{st} {sid}", a + 1.2))
            seen.add(st)
    for a, b, text in sorted(subs, key=lambda c: -len(c[2]))[:3]:
        times.append(("sub " + text[:20], (a + b) / 2))
    times = times[:12]
    width = height * 16 // 9
    files = []
    video = Path(video).resolve()
    for i, (label, t) in enumerate(times):
        f = f"_chk_{i:02d}.jpg"
        lab = "".join(c for c in label if c.isalnum() or c in " -")
        vf = (f"setpts=PTS+{t:.2f}/TB,scale={width}:{height}:flags=lanczos,ass={name}.ass,setpts=PTS-STARTPTS,"
              f"scale=960:-2")
        r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
                            "-frames:v", "1", "-vf", vf, f], cwd=out_dir, capture_output=True, text=True)
        if r.returncode:
            sys.exit("check frame failed (is ffmpeg built with libass?)\n" + r.stderr[-1500:])
        files.append((f, f"{i:02d} {lab} @{mmss(t)}"))
    sheets = []
    for k in range(0, len(files), 6):
        group = files[k:k + 6]
        n = len(group)
        ins = sum([["-i", g] for g, _ in group], [])
        lay = "|".join(f"{(j % 2) * 960}_{(j // 2) * 540}" for j in range(n))
        fc = (";".join(f"[{j}:v]scale=960:540,setsar=1[v{j}]" for j in range(n)) + ";"
              + "".join(f"[v{j}]" for j in range(n)) + (f"xstack=inputs={n}:layout={lay}:fill=black" if n > 1 else "null"))
        out = f"check_{k // 6 + 1}.jpg"
        r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1", out],
                           cwd=out_dir, capture_output=True, text=True)
        if r.returncode:
            sys.exit("tiling failed\n" + r.stderr[-1500:])
        sheets.append(out)
    for g, _ in files:
        (Path(out_dir) / g).unlink()
    (Path(out_dir) / "check_index.txt").write_text("\n".join(lbl for _, lbl in files) + "\n", encoding="utf-8")
    return sheets


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(
        description="Write every on-screen text (stamps, name cards, captions, cards, subtitles) into one ASS file, "
                    "plus an .srt and a review sheet.",
        epilog="Example: python tools/build_text_layer.py --script story/script.json "
               "--timeline edit/roughcut/timeline.json --out edit/text --check-video edit/roughcut/roughcut.mp4")
    ap.add_argument("--root", default=".", help="project root; the other paths are relative to it (default: .)")
    ap.add_argument("--script", default="story/script.json", help="script JSON (default: story/script.json)")
    ap.add_argument("--timeline", default="edit/roughcut/timeline.json",
                    help="timeline.json of the cut (default: edit/roughcut/timeline.json)")
    ap.add_argument("--out", default="edit/text", help="output folder (default: edit/text)")
    ap.add_argument("--name", default="film", help="output file name without extension (default: film)")
    ap.add_argument("--sans", default="Arial", help="font for subtitles and captions (default: Arial)")
    ap.add_argument("--serif", default="Georgia", help="font for stamps, names and cards (default: Georgia)")
    ap.add_argument("--check-video", help="render check sheets from this cut (one frame per text kind, full resolution)")
    ap.add_argument("--check-height", type=int, default=1080, help="resolution of the check frames (default: 1080)")
    ap.add_argument("--split-at", type=int, default=48,
                    help="split a subtitle into two balanced lines above this many characters (default: 48)")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable for --check-video (default: ffmpeg on PATH)")
    a = ap.parse_args()
    global SPLIT_AT
    SPLIT_AT = a.split_at
    for k in ("script", "timeline", "out", "check_video"):
        if getattr(a, k):
            setattr(a, k, str(Path(a.root) / getattr(a, k)))

    try:
        sc = json.loads(Path(a.script).read_text(encoding="utf-8"))
        tl = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read input: {e}")
    events, review, subs, notes, srt_extra, hidden, missing, starts = build(sc, tl)
    if missing:
        print("WARNING: shots with text but not in the timeline (skipped):", " ".join(missing))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # utf-8 with BOM: libass and most players read it; plain utf-8 also works
    ass_path = out / f"{a.name}.ass"
    tmp = ass_path.with_name(ass_path.name + ".tmp")
    tmp.write_text(ass_text(events, a.sans, a.serif), encoding="utf-8-sig")
    os.replace(tmp, ass_path)
    srt = sorted([list(x) for x in subs] + srt_extra)
    (out / f"{a.name}.en.srt").write_text("".join(f"{i}\n{srt_t(x[0])} --> {srt_t(x[1])}\n{x[2]}\n\n"
                                                  for i, x in enumerate(srt, 1)), encoding="utf-8")
    (out / "text_review.md").write_text(review_text(sc.get("title", "Untitled"), review, subs, notes, hidden), encoding="utf-8")
    kinds = {}
    for _, _, st, _, _ in review:
        kinds[st] = kinds.get(st, 0) + 1
    print(f"{ass_path}: " + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) + f", {len(subs)} subtitles"
          + (f" ({len(notes)} timing fixes, see text_review.md)" if notes else ""))
    print(f"wrote {out / (a.name + '.en.srt')} and {out / 'text_review.md'}")
    if a.check_video:
        sheets = check_sheets(a.check_video, out, a.name, review, subs, a.ffmpeg, a.check_height, starts)
        print("check sheets:", ", ".join(sheets), "(labels in check_index.txt)")
    print(f"burn: cd {out} && ffmpeg -i <cut> -vf \"scale=1920:1080:flags=lanczos,ass={a.name}.ass\" ... "
          f"or tools/master_loudness.py --height 1080 --vf \"ass={a.name}.ass\" from that folder")


if __name__ == "__main__":
    main()
