#!/usr/bin/env python3
"""Script as data: one JSON file of shot records -> shot list CSV, script cards and video prompts.

The script lives in ONE hand-edited file (default story/script.json). Everything else is generated from it, so
the layers never disagree:
  shots/shot-list.csv        machine copy for tools/shotlist_check.py (same columns as templates/shot-list.csv)
  shots/script_cards.md      one readable card per shot (heading format of templates/shot-card.md)
  prompts/video_prompts.md   image-to-video prompts per generated shot (layout of templates/video-prompts.md):
                             a timed version for Seedance 2.5 and a First/Then/Finally version for 2.0 fast
  prompts/video_prompts.json the same prompts plus the reference files each one needs, for the review board
Generated files say "generated, do not edit by hand": change the JSON and rebuild.

The build FAILS (exit 1) when layers disagree:
  - a line quoted in a shot title ('...') is not word for word one of the shot's spoken lines;
  - the beats of a motion spec do not start at 0, have gaps, or do not end exactly at gen_s;
  - a speaker, face reference, cue shot or music track is unknown; a kind is not AI/REAL/HYB/STILL/CARD.

Shot record (see tools/examples/pipeline/script.json for a full film):
  {"id": "SH05", "act": 1, "title": "...", "location": "LIGHTHOUSE KITCHEN", "kind": "AI",
   "dur_s": 15, "gen_s": 15, "res": "720p", "tag": "invented", "purpose": "conflict", "fallback": "...",
   "chars": ["MARA", "TOMAS"], "camera": "Slow push-in on Mara.", "sound": ["kettle ticking", "distant gulls"],
   "lines": [{"who": "MARA", "delivery": "quietly", "text": "The ferry leaves at six.", "beat": 1}],
   "text": [{"at": 0.4, "dur": 3.0, "style": "stamp", "lines": ["The island. Dawn."]}],
   "motion": {"goal": "...", "first": "It fixes ...", "faces": ["MARA"],
              "beats": [[0, 4, "..."], [4, 8, "{SAY} ..."], [8, 15, "... At the end ..."]],
              "keep": "Keep ... exactly as in @Image1.", "move": {"cam": "push", "s0": 1.0, "s1": 1.06}}}
{SAY} marks where a beat's spoken lines go; a beat with lines but no {SAY} gets them at its end.
Generation length (gen_s) is whole seconds; edit length (dur_s) may be shorter: generate longer, cut in the edit.

Standard library only.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

KINDS = ("AI", "REAL", "HYB", "STILL", "CARD")
GENERATED = ("AI", "HYB")                    # kinds that need a motion spec and a video prompt
TEXT_STYLES = ("stamp", "name", "caption", "card", "disc", "end", "credits")
DOT = "\u00b7"                            # middle dot used in card headings (shot-card format)


def lab(name):
    """Section label of the Seedance 2.5 prompt layout, e.g. [Generation Goal] in full-width brackets."""
    return "\u3010" + name + "\u3011"


def num(x):
    """5.0 -> '5', 4.5 -> '4.5' (the CSV and the cards use plain numbers)."""
    x = float(x)
    return str(int(x)) if x == int(x) else f"{x:g}"


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def load_script(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"script not found: {path}")
    except json.JSONDecodeError as e:
        sys.exit(f"{path}: not valid JSON: {e}")
    t = 0.0
    for s in data.get("shots", []):
        s["start"] = round(t, 3)
        t += float(s.get("dur_s", 0))
        s["end"] = round(t, 3)
    data["total"] = round(t, 3)
    return data


# ---------------------------------------------------------------- checks

def quoted(title):
    """Lines quoted in a title with single quotes: Mara: 'The ferry leaves at six.' (apostrophes inside words are kept)."""
    return re.findall(r"(?:^|\s)'(.+?)'(?=\s|$|[.,;:!?])", title)


def validate(sc):
    err, warn = [], []
    chars = sc.get("characters", {})
    tracks = sc.get("music_tracks", {})
    ids = [s.get("id") for s in sc.get("shots", [])]
    if not ids:
        err.append("no shots")
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        err.append(f"duplicate shot ids: {sorted(dup)}")
    for s in sc.get("shots", []):
        sid = s.get("id", "?")
        kind = s.get("kind")
        if kind not in KINDS:
            err.append(f"{sid}: kind {kind!r} is not one of {KINDS}")
        try:
            dur, gen = float(s["dur_s"]), float(s.get("gen_s") or 0)
        except (KeyError, ValueError):
            err.append(f"{sid}: dur_s missing or not a number")
            continue
        if dur <= 0:
            err.append(f"{sid}: dur_s must be > 0")
        for c in s.get("chars", []):
            if c not in chars:
                err.append(f"{sid}: character {c} is not in 'characters'")
        lines = s.get("lines", [])
        for ln in lines:
            if ln.get("who") not in chars:
                err.append(f"{sid}: speaker {ln.get('who')} is not in 'characters'")
            if not ln.get("text"):
                err.append(f"{sid}: a line has no text")
        texts = [ln.get("text", "") for ln in lines]
        for q in quoted(s.get("title", "")):
            if q not in texts:
                err.append(f"{sid}: title quotes '{q}' but no spoken line says exactly that")
        for e in s.get("text", []):
            if e.get("style") not in TEXT_STYLES:
                err.append(f"{sid}: text style {e.get('style')!r} is not one of {TEXT_STYLES}")
            if abs(float(e.get("at", 0))) >= dur:
                err.append(f"{sid}: text at {e.get('at')} s is outside the shot ({num(dur)} s)")
        mo = s.get("motion")
        if kind in GENERATED:
            if gen < dur:
                err.append(f"{sid}: gen_s {num(gen)} < dur_s {num(dur)} (generate at least the edit length)")
            if gen != int(gen):
                err.append(f"{sid}: gen_s must be whole seconds")
            if not mo:
                err.append(f"{sid}: {kind} shot without a 'motion' spec")
        if mo:
            beats = mo.get("beats", [])
            if not beats:
                err.append(f"{sid}: motion has no beats")
            else:
                t = 0
                for k, b in enumerate(beats):
                    if len(b) != 3 or b[0] != t or b[1] <= b[0]:
                        err.append(f"{sid}: beat {k} {b[:2]} does not continue from {t} s")
                        break
                    t = b[1]
                if gen and beats[-1][1] != gen:
                    err.append(f"{sid}: last beat ends at {beats[-1][1]} s, gen_s is {num(gen)} s")
                for ln in lines:
                    if not 0 <= int(ln.get("beat", 0)) < len(beats):
                        err.append(f"{sid}: line {ln.get('text')!r} points at beat {ln.get('beat')}, which does not exist")
                for k, b in enumerate(beats):
                    if "{SAY}" in b[2] and not any(int(ln.get("beat", 0)) == k for ln in lines):
                        err.append(f"{sid}: beat {k} has {{SAY}} but no line is assigned to it")
            for f in mo.get("faces", []):
                if f not in chars or not chars[f].get("face_ref"):
                    err.append(f"{sid}: face reference for {f} is not defined in 'characters'")
        elif lines and kind in GENERATED:
            err.append(f"{sid}: spoken lines but no motion spec to carry them")
    for c in sc.get("cues", []):
        for key in ("from_shot", "to_shot"):
            v = c.get(key)
            if v not in ids and not (key == "to_shot" and v == "END"):
                err.append(f"cue {c.get('cue')}: {key} {v!r} is not a shot id" + (" or END" if key == "to_shot" else ""))
        if c.get("track") not in tracks:
            err.append(f"cue {c.get('cue')}: track {c.get('track')!r} is not in 'music_tracks'")
    return err, warn


# ---------------------------------------------------------------- prompts

def _listeners(s, who, chars):
    quiet = [c for c in s.get("chars", []) if c != who]
    if len(quiet) == 1:
        c = chars[quiet[0]]
        return f" {c['name']} keeps {c.get('pronoun', 'their')} mouth closed and listens."
    if quiet:
        return " " + " and ".join(chars[c]["name"] for c in quiet) + " keep their mouths closed and listen."
    return ""


def speech25(s, ln, chars):
    name = chars[ln["who"]]["name"]
    return f"Use English. {name} speaks {ln.get('delivery', 'naturally')}: {{{ln['text']}}}" + _listeners(s, ln["who"], chars)


def speech20(s, ln, chars):
    name = chars[ln["who"]]["name"]
    solo = len({x["who"] for x in s.get("lines", [])}) == 1
    out = f"{name} speaks ({ln.get('delivery', 'naturally')}): \"{ln['text']}\" Speak exactly this line once."
    if solo:
        out += " No other speaker."
    return out + _listeners(s, ln["who"], chars).replace(" and listens.", ".").replace(" and listen.", ".")


def beat_text(s, k, chars, say):
    said = " ".join(say(s, ln, chars) for ln in s.get("lines", []) if int(ln.get("beat", 0)) == k)
    txt = s["motion"]["beats"][k][2]
    return " ".join((txt.replace("{SAY}", said) if "{SAY}" in txt else f"{txt} {said}").split())


def ref_lines(s, chars, frames_dir):
    """Reference roles for the 2.5 prompt and the files to upload, in upload order."""
    mo, lines, files = s["motion"], [], [("@Image1", f"{frames_dir}/{s['id']}/{s['id']}_frame_APPROVED.png")]
    for n, who in enumerate(mo.get("faces", []), start=2):
        lines.append(f"Use @Image{n} for {chars[who]['name']}'s face and hair only; the layout of @Image1 stays as it is.")
        files.append((f"@Image{n}", chars[who]["face_ref"]))
    a = 1
    for who in dict.fromkeys(ln["who"] for ln in s.get("lines", [])):
        if chars[who].get("voice_ref"):
            nm = chars[who]["name"]
            lines.append(f"@Audio{a} is a sample of {nm}'s voice: use it only for the sound of the voice. "
                         f"{nm} says only the dialogue below, never the words of @Audio{a}.")
            files.append((f"@Audio{a}", chars[who]["voice_ref"]))
            a += 1
    return lines, files


def who_lines(s, chars):
    mo = s["motion"]
    if mo.get("who"):
        return [mo["who"]]
    return [f"{chars[c]['name']} is {chars[c]['desc']}." for c in s.get("chars", []) if chars[c].get("desc")]


def bans(sc, s):
    return " ".join(x for x in (sc.get("prompt_bans", "No text, letters, logos or flags anywhere."), s.get("bans", "")) if x)


def prompt25(sc, s, frames_dir):
    chars, mo = sc.get("characters", {}), s["motion"]
    rl, _ = ref_lines(s, chars, frames_dir)
    out = [lab("Generation Goal"), mo["goal"], "", lab("Reference Asset Roles"), "Use @Image1 as the first frame.",
           mo.get("first", "It fixes the people, the set, the light and the camera position.")]
    out += who_lines(s, chars) + rl
    out += ["", lab("Event Script")]
    out += [f"{a}-{b} seconds: {beat_text(s, k, chars, speech25)}" for k, (a, b, _) in enumerate(mo["beats"])]
    sound = ", ".join(f"<{x}>" for x in s.get("sound", []))
    out += ["", lab("Camera"), s.get("camera", "Locked camera."), "", lab("Sound"),
            (sound + ". " if sound else "") + "No background music. No subtitles appear on screen.", "",
            lab("Maintain Consistency"), mo.get("keep", "Keep faces, clothes and the set exactly as in @Image1."), bans(sc, s)]
    return "\n".join(out)


LOWER_OK = {"the", "a", "an", "his", "her", "their", "its", "she", "he", "they", "it", "two", "both", "one"}


def lower_first(t):
    """Lower-case the first word after First/Then/Finally only when it is an article or pronoun (never a name)."""
    w = t.split(" ", 1)[0]
    return t[0].lower() + t[1:] if w.lower() in LOWER_OK else t


def prompt20(sc, s):
    """Seedance 2.0 fast ignores timestamps and gets the first frame only: beats become First / Then / Finally."""
    chars, mo = sc.get("characters", {}), s["motion"]
    n = len(mo["beats"])
    steps = []
    for k in range(n):
        t = beat_text(s, k, chars, speech20)
        lead = "First" if k == 0 else "Finally" if k == n - 1 else "Then"
        steps.append(t if n == 1 else f"{lead}, {lower_first(t)}")
    if s.get("lines"):
        steps.insert(0, "Use English for all dialogue.")
    head = []
    if s.get("chars") and not s.get("lines"):
        head = ["Mouth closed, not speaking."]
    out = head + [mo["goal"], "Image 1 is the first frame. Keep the same faces, clothes, setting and light as Image 1.",
                  " ".join(steps), f"Camera: {s.get('camera', 'Locked camera.')}"]
    if s.get("sound"):
        out.append("Sound: " + ", ".join(s["sound"]) + ".")
    out.append("Normal human eyes. No subtitles. No background music: only the dialogue named above and natural ambience. "
               + bans(sc, s))
    return "\n".join(out)


# ---------------------------------------------------------------- writers

def write_text(path, text, src):
    path = Path(path)
    if path.resolve() == Path(src).resolve():
        sys.exit(f"refusing to overwrite the input file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def csv_text(sc):
    import io
    cols = ["shot_id", "act", "title", "location", "kind", "dur_s", "gen_s", "res", "tag", "purpose", "fallback",
            "insert_s", "start", "end", "chars", "speech"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for s in sc["shots"]:
        w.writerow(dict(shot_id=s["id"], act=s.get("act", ""), title=s.get("title", ""), location=s.get("location", ""),
                        kind=s["kind"], dur_s=num(s["dur_s"]), gen_s=num(s.get("gen_s") or 0), res=s.get("res", ""),
                        tag=s.get("tag", ""), purpose=s.get("purpose", ""), fallback=s.get("fallback", ""),
                        insert_s=num(s["insert_s"]) if s.get("insert_s") not in (None, "") else "",
                        start=f"{s['start']:.1f}", end=f"{s['end']:.1f}", chars=" ".join(s.get("chars", [])),
                        speech="yes" if s.get("lines") else ""))
    return buf.getvalue()


def cards_text(sc, src_name):
    chars = sc.get("characters", {})
    acts = sc.get("acts", {})
    out = [f"# {sc.get('title', 'Untitled')}: script cards",
           f"Generated by tools/build_script.py from {src_name}. Do not edit by hand: change the JSON and rebuild.", "",
           f"- Content: {num(sc['total'])} s ({mmss(sc['total'])}) in {len(sc['shots'])} shots; "
           f"{sum(1 for s in sc['shots'] if s.get('lines'))} shots with spoken lines.",
           "- Heading: `### <ID> " + DOT + " <TITLE> " + DOT + " <START>-<END> " + DOT + " edit <N> s " + DOT
           + " gen <N> s " + DOT + " <KIND> " + DOT + " <TAG>` (templates/shot-card.md).", ""]
    seen = set()
    for s in sc["shots"]:
        a = str(s.get("act", ""))
        if a not in seen:
            seen.add(a)
            shots = [x for x in sc["shots"] if str(x.get("act", "")) == a]
            t0, t1 = shots[0]["start"], shots[-1]["end"]
            act = acts.get(a, {})
            out.append(f"## Act {a}" + (f" {DOT} {act['name']}" if act.get("name") else "")
                       + f" ({mmss(t0)}-{mmss(t1)}, {num(t1 - t0)} s)")
            if act.get("music"):
                out.append(f"Music: {act['music']}.")
            out.append("")
        out.append(f"### {s['id']} {DOT} {s.get('title', '')} {DOT} {s['start']:.1f}-{s['end']:.1f} {DOT} edit {num(s['dur_s'])} s "
                   f"{DOT} gen {num(s.get('gen_s') or 0)} s {DOT} {s['kind']} {DOT} {s.get('tag', '')}")
        who = ", ".join(s.get("chars", [])) or "-"
        out.append(f"- Who / where: {who} {DOT} {s.get('location', '')}")
        if s.get("purpose"):
            out.append(f"- Purpose: {s['purpose']}")
        mo = s.get("motion")
        if mo:
            out.append(f"- Action: {mo['goal']}")
            out += [f"  - {a}-{b} s: {t.replace('{SAY}', '(line)')}" for a, b, t in mo["beats"]]
        elif s.get("action"):
            out.append(f"- Action: {s['action']}")
        for ln in s.get("lines", []):
            out.append(f"- Line: {chars[ln['who']]['name'].upper()} ({ln.get('delivery', '')}): \"{ln['text']}\"")
        if not s.get("lines"):
            out.append("- Line: none")
        if s.get("camera"):
            out.append(f"- Camera: {s['camera']}")
        if s.get("sound"):
            out.append("- Sound: " + ", ".join(s["sound"]))
        txt = [f"{e['style']} \"{' / '.join(x for x in e['lines'] if x)}\"" for e in s.get("text", [])]
        out.append("- Stamp / card: " + ("; ".join(txt) if txt else "none"))
        if s.get("media"):
            out.append(f"- Source: {s['media']}")
        if s.get("insert"):
            ins = s["insert"]
            out.append(f"- Insert: {ins['media']} at {num(ins['at'])} s for {num(ins['dur'])} s")
        out.append(f"- Fallback: {s.get('fallback', '-')}")
        out.append("")
    return "\n".join(out)


def prompts_out(sc, src_name, frames_dir):
    rows, md = [], []
    gen_shots = [s for s in sc["shots"] if s["kind"] in GENERATED and s.get("motion")]
    total_gen = sum(int(s["gen_s"]) for s in gen_shots)
    md += [f"# {sc.get('title', 'Untitled')}: video prompts",
           f"Generated by tools/build_script.py from {src_name}. Do not edit by hand: change the motion specs and rebuild.", "",
           f"- {len(gen_shots)} prompts, {total_gen} s to generate in total (one take each).",
           "- Duration, aspect ratio and resolution are generation settings, not prompt text. Generate gen_s, cut to edit_s.",
           "- Upload the files in the order listed; @Image1 also goes in the first-frame slot.", "",
           "| Shot | Edit s | Gen s | Speakers | Refs |", "|---|---|---|---|---|"]
    chars = sc.get("characters", {})
    for s in gen_shots:
        _, files = ref_lines(s, chars, frames_dir)
        sp = ", ".join(dict.fromkeys(chars[ln["who"]]["name"] for ln in s.get("lines", []))) or "-"
        md.append(f"| {s['id']} | {num(s['dur_s'])} | {int(s['gen_s'])} | {sp} | {len(files)} |")
    md.append("")
    for s in gen_shots:
        _, files = ref_lines(s, chars, frames_dir)
        p25, p20 = prompt25(sc, s, frames_dir), prompt20(sc, s)
        rows.append(dict(shot=s["id"], title=s.get("title", ""), edit_s=s["dur_s"], gen_s=int(s["gen_s"]),
                         res=s.get("res", ""), refs=[dict(label=l, file=f) for l, f in files],
                         prompt_25=p25, prompt_20=p20))
        md += [f"## {s['id']} {DOT} {s.get('title', '')} {DOT} edit {num(s['dur_s'])} s {DOT} generate {int(s['gen_s'])} s", ""]
        md += [f"- {l}: `{f}`" for l, f in files]
        md += ["", "Seedance 2.5:", "```text", p25, "```", "", "Seedance 2.0 fast (first frame only):", "```text", p20, "```", ""]
    return "\n".join(md), json.dumps(rows, ensure_ascii=False, indent=1) + "\n", len(gen_shots), total_gen


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(
        description="Build the shot list CSV, script cards and video prompts from one script JSON (script as data).",
        epilog="Example: python tools/build_script.py --script tools/examples/pipeline/script.json "
               "--csv out/shot-list.csv --cards out/script_cards.md --prompts out/video_prompts.md")
    ap.add_argument("--root", default=".", help="project root; the other paths are relative to it (default: .)")
    ap.add_argument("--script", default="story/script.json", help="script JSON (default: story/script.json)")
    ap.add_argument("--csv", default="shots/shot-list.csv", help="shot list CSV to write (default: shots/shot-list.csv)")
    ap.add_argument("--cards", default="shots/script_cards.md", help="script cards to write (default: shots/script_cards.md)")
    ap.add_argument("--prompts", default="prompts/video_prompts.md",
                    help="video prompts to write; a .json copy is written next to it (default: prompts/video_prompts.md)")
    ap.add_argument("--frames-dir", default="frames",
                    help="folder of approved first frames, as written into the prompt file lists (default: frames)")
    ap.add_argument("--check", action="store_true", help="only validate the script; write nothing")
    a = ap.parse_args()
    for k in ("script", "csv", "cards", "prompts"):
        setattr(a, k, str(Path(a.root) / getattr(a, k)))

    sc = load_script(a.script)
    err, warn = validate(sc)
    for w in warn:
        print("WARNING:", w)
    for e in err:
        print("ERROR:", e)
    if err:
        sys.exit(1)
    real = sum(float(s["dur_s"]) for s in sc["shots"] if s["kind"] == "REAL")
    print(f"{len(sc['shots'])} shots, {num(sc['total'])} s ({mmss(sc['total'])}); real footage {num(real)} s "
          f"({100 * real / sc['total']:.1f} %); {sum(1 for s in sc['shots'] if s.get('lines'))} shots with lines")
    if a.check:
        print("script OK")
        return
    src_name = Path(a.script).name
    write_text(a.csv, csv_text(sc), a.script)
    write_text(a.cards, cards_text(sc, src_name), a.script)
    md, js, n, gen_total = prompts_out(sc, src_name, a.frames_dir)
    write_text(a.prompts, md, a.script)
    write_text(Path(a.prompts).with_suffix(".json"), js, a.script)
    print(f"wrote {a.csv}, {a.cards}, {a.prompts} (+ .json): {n} prompts, {gen_total} s to generate")
    print(f"check: python tools/shotlist_check.py {a.csv} --cards {a.cards} --config <shotlist_config.json>")


if __name__ == "__main__":
    main()
