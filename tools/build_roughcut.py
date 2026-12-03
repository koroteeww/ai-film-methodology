#!/usr/bin/env python3
"""Rough cut from the script data: every shot becomes one normalised segment, then all are joined.

Reads the script JSON (see tools/build_script.py) and, per shot, the best source that exists, in this order:
  CARD  -> a black card (blank by default: all text is drawn later in one ASS layer, tools/build_text_layer.py)
  clip  -> <frames>/<SHOT>/<SHOT>_clip_APPROVED.mp4 (the kept generated take), trimmed from its start
  real  -> the shot's "media" video (real footage), from "media_in" seconds, with its own sound
  frame -> <frames>/<SHOT>/<SHOT>_frame_APPROVED.png with the planned slow camera move, silent
  still -> the shot's "media" photo (STILL shots) with a slow push, silent
  ref   -> the shot's "ref" photo (a stand-in) with a slow push, silent
  slate -> a dark slate with the shot ID and title (needs a font; plain dark frame if none is found)
A shot with an "insert" ({"media", "at", "dur"}) gets that real footage laid over its picture for that stretch.

Every segment has ONE format so the concat demuxer joins them with stream copy and no drift:
WxH (default 1280x720), constant fps (default 30), yuv420p, libx264 CRF 18, AAC 48 kHz stereo; a silent
track is added where the source has none. Clips keep their own sound; no music here (tools/build_temp_score.py).

Writes into --out (default edit/roughcut):
  <name>.mp4         the cut (written as <name>.part.mp4, renamed when ffmpeg succeeds)
  timeline.json      one record per segment: start, dur, kind, shot, asset, label, text (templates/edit-data-formats.md)
  EDL.md             | In | Shot | Kind | Length | Source file | ... Total: N s
  <name>.cuts.txt    one line per segment, for reading cut points at a glance
  <name>.en.srt      spoken lines at estimated times (the text layer re-times them properly)
  segments/          one file per shot; reused with --reuse / --only, so one changed shot is a fast rebuild

Do not rebuild after every accepted clip: batch changes, rebuild when the human asks (--only SH05 helps).
Requires ffmpeg and ffprobe (on PATH or via --ffmpeg / --ffprobe).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

_WINFONTS = Path(os.environ.get("WINDIR", "")) / "Fonts" if os.environ.get("WINDIR") else None
FONT_CANDIDATES = ([str(_WINFONTS / "arial.ttf"), str(_WINFONTS / "segoeui.ttf")] if _WINFONTS else []) + [
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                   "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
DOT = "\u00b7"


class FF:
    """ffmpeg / ffprobe runner. Filters use relative file names with cwd set to the work folder, which avoids
    the Windows drive-colon escaping problem in filter arguments (textfile=, fontfile=, ass=)."""

    def __init__(self, ffmpeg="ffmpeg", ffprobe="ffprobe"):
        self.ffmpeg, self.ffprobe = ffmpeg, ffprobe
        if not shutil.which(ffmpeg):
            sys.exit(f"ffmpeg not found: {ffmpeg} (install it or pass --ffmpeg)")

    def run(self, args, cwd=None):
        r = subprocess.run([self.ffmpeg, "-hide_banner", "-v", "error", "-y", *map(str, args)], cwd=cwd,
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit("\n".join(["ffmpeg failed. Command:", " ".join(map(str, args))[:2000], r.stderr[-2000:]]))

    def has_audio(self, src):
        r = subprocess.run([self.ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                            "-of", "csv=p=0", str(src)], capture_output=True, text=True)
        return bool(r.stdout.strip())

    def duration(self, src):
        r = subprocess.run([self.ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                           capture_output=True, text=True)
        try:
            return float(r.stdout.strip())
        except ValueError:
            return 0.0


def find_font(user_font=None):
    for f in ([user_font] if user_font else []) + FONT_CANDIDATES:
        if f and Path(f).is_file():
            return Path(f)
    return None


class Seg:
    """Segment builders. All write <out> as .part.mp4 first, then rename."""

    def __init__(self, ff, w, h, fps, workdir, font=None):
        self.ff, self.w, self.h, self.fps, self.dir = ff, w, h, fps, Path(workdir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.font = None
        if font:
            shutil.copyfile(font, self.dir / "_font.ttf")
            self.font = "_font.ttf"
        self.venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(fps)]
        self.aenc = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        self.fit = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps}")
        self.n_txt = 0

    def _final(self, part, out):
        os.replace(part, out)
        return out

    def _part(self, out):
        return Path(out).with_name(Path(out).stem + ".part.mp4")

    def textfile(self, text):
        """drawtext reads text from a file: quotes, colons and non-ASCII in text= break the filter."""
        self.n_txt += 1
        name = f"_txt_{self.n_txt:04d}.txt"
        (self.dir / name).write_text(text, encoding="utf-8")
        return name

    def drawtext(self, text, size, x, y, color="white", box=None, border=0, t0=None, t1=None):
        if not self.font or not text.strip():
            return ""
        size = max(10, int(size * self.h / 720))        # sizes are given for 720p and scaled to the output height
        s = (f"drawtext=fontfile={self.font}:textfile={self.textfile(text)}:fontsize={size}:fontcolor={color}:"
             f"x={x}:y={y}:line_spacing=8")
        if border:
            s += f":borderw={border}:bordercolor=black@0.8"
        if box:
            s += f":box=1:boxcolor={box}:boxborderw=10"
        if t0 is not None:
            s += f":enable='between(t,{t0:.2f},{t1:.2f})'"
        return s

    def clip(self, src, dur, out, ss=0.0, vf_extra=""):
        """A video trimmed from ss to dur seconds; a short clip holds its last frame; silent track if none."""
        part, src = self._part(out), Path(src).resolve()
        vf = f"[0:v]{self.fit},tpad=stop_mode=clone:stop_duration={dur:.3f}" + (f",{vf_extra}" if vf_extra else "") + "[v]"
        if self.ff.has_audio(src):
            fc = vf + ";[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad[a]"
            args = ["-ss", f"{ss:.3f}", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]"]
        else:
            args = ["-ss", f"{ss:.3f}", "-i", src, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-filter_complex", vf, "-map", "[v]", "-map", "1:a"]
        self.ff.run(args + ["-t", f"{dur:.3f}", *self.venc, *self.aenc, part.name], cwd=self.dir)
        return self._final(self.dir / part.name, out)

    def still(self, img, dur, out, move=None, vf_extra=""):
        """A still fitted over a blurred, darkened copy of itself (no AI fill), with a slow camera move.
        Scaled to 2x before zoompan and output at 1x: zooming at 1x makes the picture jitter."""
        part, img = self._part(out), Path(img).resolve()
        w, h, n = self.w, self.h, max(1, int(round(dur * self.fps)))
        m = move or {"cam": "push", "s0": 1.0, "s1": 1.06}
        s0, s1, cam = float(m.get("s0", 1.0)), float(m.get("s1", 1.06)), m.get("cam", "push")
        z = f"{s0}+({s1 - s0:.4f})*on/{n}"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
        if cam == "panL":
            x = f"(iw-iw/zoom)*(1-on/{n})"
        elif cam == "panR":
            x = f"(iw-iw/zoom)*on/{n}"
        elif cam == "tiltUp":
            y = f"(ih-ih/zoom)*(1-on/{n})"
        elif cam == "tiltDown":
            y = f"(ih-ih/zoom)*on/{n}"
        fc = (f"[0:v]split[a][b];[a]scale={2 * w}:{2 * h}:force_original_aspect_ratio=increase,crop={2 * w}:{2 * h},"
              f"boxblur=30:5,eq=brightness=-0.15[bg];[b]scale={2 * w}:{2 * h}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,zoompan=z='{z}':x='{x}':y='{y}':d=1:s={w}x{h}:fps={self.fps},setsar=1"
              + (f",{vf_extra}" if vf_extra else "") + "[v]")
        self.ff.run(["-framerate", self.fps, "-loop", "1", "-i", img, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                     "-filter_complex", fc, "-map", "[v]", "-map", "1:a", "-frames:v", n, "-t", f"{dur:.3f}",
                     *self.venc, *self.aenc, part.name], cwd=self.dir)
        return self._final(self.dir / part.name, out)

    def card(self, text, dur, out, size=46, color="black", vf_extra=""):
        """A plain card; text is drawn only when given (rough cuts leave cards blank for the ASS layer)."""
        part = self._part(out)
        vf = [f"fade=t=in:st=0:d=0.4,fade=t=out:st={max(0, dur - 0.4):.2f}:d=0.4"]
        dt = self.drawtext(text, size, "(w-text_w)/2", "(h-text_h)/2") if text else ""
        if dt:
            vf.insert(0, dt)
        if vf_extra:
            vf.append(vf_extra)
        self.ff.run(["-f", "lavfi", "-i", f"color=c={color}:s={self.w}x{self.h}:r={self.fps}:d={dur:.3f}",
                     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-vf", ",".join(vf),
                     "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}", *self.venc, *self.aenc, part.name], cwd=self.dir)
        return self._final(self.dir / part.name, out)

    def slate(self, sid, title, dur, out, note="", vf_extra=""):
        part = self._part(out)
        head = "\n".join(textwrap.wrap(f"{sid}  {title}", 44))
        parts = [self.drawtext(head, 40, "(w-text_w)/2", "h/2-text_h-10", color="white@0.9"),
                 self.drawtext(note, 26, "(w-text_w)/2", "h/2+20", color="white@0.65")]
        vf = ",".join(p for p in parts + [vf_extra] if p) or "null"
        self.ff.run(["-f", "lavfi", "-i", f"color=c=0x12161c:s={self.w}x{self.h}:r={self.fps}:d={dur:.3f}",
                     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-vf", vf,
                     "-map", "0:v", "-map", "1:a", "-t", f"{dur:.3f}", *self.venc, *self.aenc, part.name], cwd=self.dir)
        return self._final(self.dir / part.name, out)

    def overlay_insert(self, seg, src, at, dur, ss=0.0):
        """Lay real footage over a segment from `at` for `dur` seconds (picture only; the segment keeps its sound)."""
        seg = Path(seg)
        tmp = seg.with_name(seg.stem + "_ins.part.mp4")
        fc = (f"[1:v]trim=duration={dur:.3f},setpts=PTS-STARTPTS,{self.fit},setpts=PTS+{at:.3f}/TB[i];"
              f"[0:v][i]overlay=enable='between(t,{at:.3f},{at + dur:.3f})':eof_action=pass[v]")
        self.ff.run(["-i", seg.name, "-ss", f"{ss:.3f}", "-i", Path(src).resolve(), "-filter_complex", fc,
                     "-map", "[v]", "-map", "0:a", *self.venc, "-c:a", "copy", tmp.name], cwd=self.dir)
        os.replace(self.dir / tmp.name, seg)

    def concat(self, files, out, cwd):
        """Join segments with the concat demuxer and stream copy (all segments share one format)."""
        cwd = Path(cwd)
        lst = cwd / "concat.txt"
        lst.write_text("".join(f"file '{Path(os.path.relpath(f, cwd)).as_posix()}'\n" for f in files), encoding="utf-8")
        part = self._part(out)
        self.ff.run(["-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", "-movflags", "+faststart", part.name], cwd=cwd)
        os.replace(cwd / part.name, out)
        return out


# ---------------------------------------------------------------- data

def load_script(path):
    try:
        sc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read script {path}: {e}")
    t = 0.0
    for s in sc.get("shots", []):
        s["start"] = round(t, 3)
        t += float(s["dur_s"])
    sc["total"] = round(t, 3)
    return sc


def asset_of(s):
    return s.get("asset") or {"CARD": "CARD-", "REAL": "REAL-", "STILL": "STILL-"}.get(s["kind"], "V-") + s["id"]


def card_text(s):
    return "\n\n".join("\n".join(e.get("lines", [])) for e in s.get("text", []) if s["kind"] == "CARD")


def pick_source(s, root, frames):
    """(source kind, path or None) for one shot, best first."""
    if s["kind"] == "CARD":
        return "card", None
    sid = s["id"]
    clip = frames / sid / f"{sid}_clip_APPROVED.mp4"
    if clip.is_file():
        return "clip", clip
    media = root / s["media"] if s.get("media") else None
    if media and media.is_file() and media.suffix.lower() not in IMAGE_EXT:
        return "real", media
    frame = frames / sid / f"{sid}_frame_APPROVED.png"
    if frame.is_file():
        return "frame", frame
    if media and media.is_file():
        return "still", media
    if s.get("ref") and (root / s["ref"]).is_file():
        return "ref", root / s["ref"]
    return "slate", None


def line_times(s):
    """Edit-time (start, end) of each spoken line, seconds from the shot start.
    Explicit "at"/"dur" win; else the line's beat start scaled by dur_s/gen_s plus 0.3 s, and max(1.4, words/2.4) s."""
    out = []
    dur, gen = float(s["dur_s"]), float(s.get("gen_s") or s["dur_s"])
    beats = (s.get("motion") or {}).get("beats", [])
    for ln in s.get("lines", []):
        if ln.get("show") is False:          # spoken but deliberately not subtitled
            continue
        if "at" in ln:
            a = float(ln["at"])
        elif beats:
            a = beats[int(ln.get("beat", 0))][0] * dur / gen + 0.3
        else:
            a = 0.3
        b = a + float(ln.get("dur", max(1.4, len(ln["text"].split()) / 2.4)))
        out.append((round(a, 2), round(min(b, dur), 2), ln))
    return out


def ts(t, sep=","):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h:02d}:{m:02d}:{t - h * 3600 - m * 60:06.3f}".replace(".", sep)


def write_data(out, name, rows, total):
    out = Path(out)
    tl = [dict(start=r["start"], dur=r["dur"], kind=r["kind"], shot=r["shot"], asset=r["asset"], label=r["label"],
               text=r["text"]) for r in rows]
    (out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    edl = [f"# Edit decision list: {name}", "Generated by tools/build_roughcut.py. Do not edit by hand.", "",
           f"| In (HH:MM:SS.s) | Shot (id {DOT} asset {DOT} title) | Kind | Length | Source file |", "|---|---|---|---|---|"]
    for r in rows:
        edl.append(f"| {ts(r['start'], '.')[:-2]} | {r['shot']} {DOT} {r['asset']} {DOT} {r['title']} | {r['kind']} | "
                   f"{r['dur']:g} s | {r['source'] or r['source_kind']} |")
    edl += ["", f"Total: {total:g} s", ""]
    (out / "EDL.md").write_text("\n".join(edl), encoding="utf-8")
    cuts = [f"{int(r['start'] // 60)}:{r['start'] % 60:04.1f}  {r['shot']:<6}{r['dur']:5.1f}  {r['source_kind'].upper():<6} {r['title']}"
            for r in rows] + [f"TOTAL {total:g} s"]
    (out / f"{name}.cuts.txt").write_text("\n".join(cuts) + "\n", encoding="utf-8")
    subs = []
    for r in rows:
        for a, b, ln in r["lines"]:
            subs.append((r["start"] + a, r["start"] + b, ln["text"]))
    subs.sort()
    (out / f"{name}.en.srt").write_text("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(subs, 1)),
                                        encoding="utf-8")
    return len(subs)


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(
        description="Build the rough cut (one normalised segment per shot, joined) plus timeline.json, EDL.md, cut list and .srt.",
        epilog="Example: python tools/build_roughcut.py --root <project> --script story/script.json --out edit/roughcut")
    ap.add_argument("--root", default=".", help="project root; relative paths in the script are resolved from here (default: .)")
    ap.add_argument("--script", default="story/script.json", help="script JSON, relative to --root (default: story/script.json)")
    ap.add_argument("--frames", default="frames", help="approved frames and clips folder, relative to --root (default: frames)")
    ap.add_argument("--out", default="edit/roughcut", help="output folder, relative to --root (default: edit/roughcut)")
    ap.add_argument("--name", default="roughcut", help="output file name without extension (default: roughcut)")
    ap.add_argument("--size", default="1280x720", help="segment size WxH (default: 1280x720; upscale once at the end)")
    ap.add_argument("--fps", type=int, default=30, help="constant frame rate (default: 30)")
    ap.add_argument("--card-text", action="store_true",
                    help="draw card text into the picture (default: blank cards; the ASS text layer draws them later)")
    ap.add_argument("--font", help="TTF/OTF font for card and slate text (default: a common system font if found)")
    ap.add_argument("--only", help="comma-separated shot IDs to rebuild; existing segments of other shots are reused")
    ap.add_argument("--reuse", action="store_true", help="reuse every existing segment (rebuild only missing ones)")
    ap.add_argument("--no-video", action="store_true", help="write only timeline.json, EDL.md, cut list and .srt (fast)")
    ap.add_argument("--small", action="store_true", help="also write <name>_small.mp4 at 360p for watching on a phone")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: ffmpeg on PATH)")
    ap.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable (default: ffprobe on PATH)")
    a = ap.parse_args()

    root = Path(a.root)
    sc = load_script(root / a.script)
    frames, out = root / a.frames, root / a.out
    out.mkdir(parents=True, exist_ok=True)
    try:
        w, h = (int(x) for x in a.size.lower().split("x"))
    except ValueError:
        sys.exit("--size must look like 1280x720")
    only = set(x.strip() for x in a.only.split(",")) if a.only else None

    rows = []
    for s in sc["shots"]:
        kind_src, path = pick_source(s, root, frames)
        rows.append(dict(start=s["start"], dur=float(s["dur_s"]), kind=s["kind"], shot=s["id"], asset=asset_of(s),
                         title=s.get("title", ""), label=f"{s['id']} {s.get('title', '')}", text=card_text(s),
                         source_kind=kind_src, source=Path(os.path.relpath(path, root)).as_posix() if path else "",
                         path=path, s=s, lines=line_times(s)))
    nsubs = write_data(out, a.name, rows, sc["total"])
    missing = [r["shot"] for r in rows if r["source_kind"] == "slate"]
    print(f"{len(rows)} shots, {sc['total']:g} s; sources: "
          + ", ".join(f"{k} {sum(1 for r in rows if r['source_kind'] == k)}"
                      for k in ("clip", "real", "still", "frame", "ref", "slate", "card")
                      if any(r["source_kind"] == k for r in rows)))
    if missing:
        print("no picture yet (slate):", " ".join(missing))
    if a.no_video:
        print(f"wrote {out / 'timeline.json'}, EDL.md, {a.name}.cuts.txt, {a.name}.en.srt ({nsubs} lines)")
        return

    ff = FF(a.ffmpeg, a.ffprobe)
    font = find_font(a.font)
    if a.font and not font:
        sys.exit(f"font not found: {a.font}")
    if not font:
        print("WARNING: no font found; slates and card text are left blank (pass --font)")
    seg = Seg(ff, w, h, a.fps, out / "segments", font)
    t0 = time.time()
    files = []
    for k, r in enumerate(rows, 1):
        s, dur = r["s"], r["dur"]
        f = seg.dir / f"{k:03d}_{r['shot']}.mp4"
        files.append(f)
        if f.exists() and (a.reuse or (only is not None and r["shot"] not in only)):
            continue
        print(f"segment {r['shot']} ({r['source_kind']}, {dur:g} s)", flush=True)
        sk = r["source_kind"]
        if sk == "card":
            seg.card(r["text"] if a.card_text else "", dur, f, size=46 if len(r["text"]) > 40 else 64)
        elif sk in ("clip", "real"):
            seg.clip(r["path"], dur, f, ss=float(s.get("media_in", 0)) if sk == "real" else 0.0)
        elif sk in ("frame", "still", "ref"):
            seg.still(r["path"], dur, f, move=(s.get("motion") or {}).get("move"))
        else:
            seg.slate(r["shot"], r["title"], dur, f, note="no picture yet")
        ins = s.get("insert")
        if ins and (root / ins["media"]).is_file():
            seg.overlay_insert(f, root / ins["media"], float(ins["at"]), float(ins["dur"]), float(ins.get("media_in", 0)))
        elif ins:
            print(f"  insert not found, skipped: {ins['media']}")
    final = out / f"{a.name}.mp4"
    seg.concat(files, final, out)
    real = ff.duration(final)
    print(f"rough cut: {final} ({real:.2f} s, timeline {sc['total']:g} s, {len(files)} segments, {nsubs} subtitle lines) "
          f"in {time.time() - t0:.0f} s")
    if abs(real - sc["total"]) > 0.5:
        print("WARNING: file duration differs from the timeline by more than 0.5 s")
    if a.small:
        small = out / f"{a.name}_small.mp4"
        ff.run(["-i", final, "-vf", "scale=-2:360", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
                "-c:a", "aac", "-b:a", "96k", small.with_name(small.stem + ".part.mp4")])
        os.replace(small.with_name(small.stem + ".part.mp4"), small)
        print("phone copy:", small)


if __name__ == "__main__":
    main()
