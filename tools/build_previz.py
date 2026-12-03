#!/usr/bin/env python3
"""Free previz video from the script data: watch the whole film before (and while) paying for generation.

Per shot, the best source that exists (same order as the rough cut, so the previz grows into it):
  accepted clip  <frames>/<SHOT>/<SHOT>_clip_APPROVED.mp4, with its own sound
  real clip      the shot's "media" video (real footage), from "media_in" seconds, with its own sound
  still + zoom   <frames>/<SHOT>/<SHOT>_frame_APPROVED.png, else the shot's "media" photo or "ref" stand-in photo,
                 fitted over a blurred copy of itself, with the planned camera move (motion.move)
  text card      CARD shots draw their text; a shot with no picture yet gets a slate with its action
Burned on top (drawtext): a small status label (what the shot is made of), the timed action beats on shots that
are not clips yet, every stamp / name card / caption / card from the script, and subtitles for spoken lines.

Scratch voices (--tts): spoken lines of shots that are not accepted clips are voiced by the OS text-to-speech, only
to test timing. A line with an "audio" file (a real recording) uses that file instead. Engines: sapi (Windows,
System.Speech through PowerShell, voice picked by the character's scratch_voice gender, SSML rate and pitch),
say (macOS), espeak (espeak-ng / espeak), none. Keep scratch voices at natural speed: they set timing, and a slow
voice made one character hard to follow.
No music here: run tools/build_temp_score.py on the previz with its timeline.json for a temp score.

Writes into --out (default edit/previz): previz.mp4 (.part then rename), timeline.json (same format as the
rough cut), previz.cuts.txt, segments/ (reused with --reuse / --only), tts/ (cached scratch voices).
Requires ffmpeg and ffprobe, and a TTF font for the burned text (--font, or a common system font).
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

_WINFONTS = Path(os.environ.get("WINDIR", "")) / "Fonts" if os.environ.get("WINDIR") else None
FONT_CANDIDATES = ([str(_WINFONTS / "arial.ttf"), str(_WINFONTS / "segoeui.ttf")] if _WINFONTS else []) + [
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                   "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
STATUS = {"clip": "ACCEPTED TAKE", "real": "REAL FOOTAGE", "frame": "FRAME APPROVED - video to generate",
          "still": "STILL", "ref": "STAND-IN PHOTO - frame to make", "slate": "NO PICTURE YET", "card": "CARD"}


class Builder:
    def __init__(self, a, root, out):
        self.ffmpeg, self.ffprobe = a.ffmpeg, a.ffprobe
        if not shutil.which(self.ffmpeg):
            sys.exit(f"ffmpeg not found: {self.ffmpeg} (install it or pass --ffmpeg)")
        self.w, self.h = (int(x) for x in a.size.lower().split("x"))
        self.fps, self.root, self.out, self.voice_gain = a.fps, root, out, a.voice_gain
        self.dir = out / "segments"
        self.dir.mkdir(parents=True, exist_ok=True)
        font = next((Path(f) for f in ([a.font] if a.font else []) + FONT_CANDIDATES if f and Path(f).is_file()), None)
        if not font:
            sys.exit("no font found for the burned text: pass --font <file.ttf>")
        shutil.copyfile(font, self.dir / "_font.ttf")   # relative name in filters: no drive-colon escaping
        self.venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(self.fps)]
        self.aenc = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        self.fit = f"scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h},setsar=1,fps={self.fps}"
        self.n_txt = 0

    def run(self, args, cwd=None):
        r = subprocess.run([self.ffmpeg, "-hide_banner", "-v", "error", "-y", *map(str, args)], cwd=cwd,
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit("\n".join(["ffmpeg failed. Command:", " ".join(map(str, args))[:2500], r.stderr[-2000:]]))

    def probe(self, src, what):
        if what == "audio":
            r = subprocess.run([self.ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                                "-of", "csv=p=0", str(src)], capture_output=True, text=True)
            return bool(r.stdout.strip())
        r = subprocess.run([self.ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                           capture_output=True, text=True)
        try:
            return float(r.stdout.strip())
        except ValueError:
            return 0.0

    # ---- text
    def dt(self, text, size, x, y, t0=None, t1=None, color="white", box=None, border=0):
        """drawtext with the text in a file (quotes, colons and non-ASCII break text=) and sizes given for 720p."""
        if not text.strip():
            return None
        self.n_txt += 1
        name = f"_txt_{self.n_txt:05d}.txt"
        (self.dir / name).write_text(text, encoding="utf-8")
        size = max(9, int(size * self.h / 720))
        s = (f"drawtext=fontfile=_font.ttf:textfile={name}:fontsize={size}:fontcolor={color}:x={x}:y={y}:"
             f"line_spacing={max(2, size // 5)}")
        if border:
            s += f":borderw={border}:bordercolor=black@0.85"
        if box:
            s += f":box=1:boxcolor={box}:boxborderw={max(4, size // 3)}"
        if t0 is not None:
            s += f":enable='gte(t,{t0:.2f})*lt(t,{t1:.2f})'"     # half-open: back-to-back beats never overlap
        return s

    def overlays(self, s, src_kind, subs):
        dur, sc = float(s["dur_s"]), self.h / 720
        f = [self.dt(f"{s['id']} | {STATUS[src_kind]}", 18, 14, 12, color="white@0.8", box="black@0.45")]
        mo = s.get("motion") or {}
        if src_kind not in ("clip", "real", "card") and mo.get("beats"):
            k = dur / float(s.get("gen_s") or dur)
            for a, b, txt in mo["beats"]:
                txt = txt.replace("{SAY}", "(speaks)")
                f.append(self.dt("\n".join(textwrap.wrap(f"{a * k:.1f}-{b * k:.1f} s: {txt}", 70)), 20, 14, int(48 * sc),
                                 a * k, b * k, color="yellow@0.9", box="black@0.45"))
        elif src_kind == "slate" and s.get("action"):
            f.append(self.dt("\n".join(textwrap.wrap(s["action"], 70)), 22, 14, int(48 * sc), color="yellow@0.9",
                             box="black@0.45"))
        for e in s.get("text", []):
            st, lines = e["style"], [x for x in e.get("lines", [])]
            at = float(e.get("at", 0.4))
            a = at if at >= 0 else dur + at
            b = min(dur - 0.05, a + float(e["dur"])) if e.get("dur") is not None else dur - 0.05
            txt = "\n".join(lines)
            if st in ("stamp", "name"):
                f.append(self.dt(txt, 28, int(40 * sc), int(110 * sc), a, b, border=2))
            elif st == "caption":
                f.append(self.dt(txt, 28, "(w-text_w)/2", int(110 * sc), a, b, box="black@0.5"))
            else:
                size = 44 if st in ("card", "end") else 26
                f.append(self.dt(txt, size, "(w-text_w)/2", "(h-text_h)/2", a, b))
        for a, b, text in subs:
            f.append(self.dt("\n".join(textwrap.wrap(text, 48)), 32, "(w-text_w)/2", f"h-text_h-{int(40 * sc)}", a, b,
                             border=3))
        return ",".join(x for x in f if x)

    # ---- one segment: picture + overlays, base sound + voices, in one ffmpeg call
    def segment(self, s, src_kind, src, out, subs, voices):
        dur = float(s["dur_s"])
        n = max(1, int(round(dur * self.fps)))
        ov = self.overlays(s, src_kind, subs)
        args, fc = [], []
        if src_kind in ("clip", "real"):
            ss = float(s.get("media_in", 0)) if src_kind == "real" else 0.0
            args += ["-ss", f"{ss:.3f}", "-i", Path(src).resolve()]
            fc.append(f"[0:v]{self.fit},tpad=stop_mode=clone:stop_duration={dur:.3f}" + (f",{ov}" if ov else "") + "[v]")
            base = "[0:a]" if self.probe(src, "audio") else None
        elif src_kind in ("frame", "still", "ref"):
            w, h = self.w, self.h
            m = (s.get("motion") or {}).get("move") or {"cam": "push", "s0": 1.0, "s1": 1.06}
            s0, s1, cam = float(m.get("s0", 1.0)), float(m.get("s1", 1.06)), m.get("cam", "push")
            x = {"panL": f"(iw-iw/zoom)*(1-on/{n})", "panR": f"(iw-iw/zoom)*on/{n}"}.get(cam, "iw/2-(iw/zoom/2)")
            y = {"tiltUp": f"(ih-ih/zoom)*(1-on/{n})", "tiltDown": f"(ih-ih/zoom)*on/{n}"}.get(cam, "ih/2-(ih/zoom/2)")
            args += ["-framerate", self.fps, "-loop", "1", "-i", Path(src).resolve()]
            fc.append(f"[0:v]split[a][b];[a]scale={2 * w}:{2 * h}:force_original_aspect_ratio=increase,crop={2 * w}:{2 * h},"
                      f"boxblur=30:5,eq=brightness=-0.15[bg];[b]scale={2 * w}:{2 * h}:force_original_aspect_ratio=decrease[fg];"
                      f"[bg][fg]overlay=(W-w)/2:(H-h)/2,zoompan=z='{s0}+({s1 - s0:.4f})*on/{n}':x='{x}':y='{y}':d=1:"
                      f"s={w}x{h}:fps={self.fps},setsar=1" + (f",{ov}" if ov else "") + "[v]")
            base = None
        else:
            color = "black" if src_kind == "card" else "0x12161c"
            args += ["-f", "lavfi", "-i", f"color=c={color}:s={self.w}x{self.h}:r={self.fps}:d={dur:.3f}"]
            if src_kind == "slate":
                head = self.dt("\n".join(textwrap.wrap(f"{s['id']}  {s.get('title', '')}", 44)), 40, "(w-text_w)/2",
                               "h/2-text_h-20", color="white@0.9")
                ov = ",".join(x for x in (head, ov) if x)
            fc.append("[0:v]" + (ov or "null") + "[v]")
            base = None
        if base is None:
            args += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            base = f"[{len([x for x in args if x == '-i']) - 1}:a]"
        fc.append(f"{base}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad[a0]")
        mix = ["[a0]"]
        for k, (at, wav) in enumerate(voices):
            args += ["-i", Path(wav).resolve()]
            i = len([x for x in args if x == "-i"]) - 1
            d = int(round(at * 1000))
            fc.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={self.voice_gain},adelay={d}|{d}[v{k}]")
            mix.append(f"[v{k}]")
        fc.append("".join(mix) + (f"amix=inputs={len(mix)}:normalize=0:duration=first[a]" if len(mix) > 1 else "anull[a]"))
        part = out.with_name(out.stem + ".part.mp4")
        self.run(args + ["-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-frames:v", n, "-t", f"{dur:.3f}",
                         *self.venc, *self.aenc, part.name], cwd=self.dir)
        os.replace(self.dir / part.name, out)


# ---------------------------------------------------------------- scratch voices

def tts_engine(choice):
    if choice != "auto":
        return choice
    if platform.system() == "Windows" and shutil.which("powershell"):
        return "sapi"
    if platform.system() == "Darwin" and shutil.which("say"):
        return "say"
    if shutil.which("espeak-ng") or shutil.which("espeak"):
        return "espeak"
    return "none"


def make_tts(engine, jobs, ffmpeg):
    """jobs: (out_wav, text, voice dict). Raw speech goes to <out>.raw.*, then is trimmed of silence and resampled."""
    todo = [j for j in jobs if not Path(j[0]).exists()]
    if not todo or engine == "none":
        return
    raws = []
    if engine == "sapi":
        ps = ["Add-Type -AssemblyName System.Speech", "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer"]
        for out, text, v in todo:
            raw = str(Path(out).resolve().with_suffix(".raw.wav"))
            ssml = (f"<speak version='1.0' xml:lang='en-US' xmlns='http://www.w3.org/2001/10/synthesis'>"
                    f"<voice xml:lang='en-US' gender='{v.get('gender', 'neutral')}'><prosody rate='{v.get('rate', '0%')}' "
                    f"pitch='{v.get('pitch', '0%')}'>{xml_escape(text)}</prosody></voice></speak>")
            ps += ["$s.SetOutputToWaveFile('" + raw.replace("'", "''") + "')", "$s.SpeakSsml(@'", ssml, "'@)"]
            raws.append((raw, out))
        ps.append("$s.SetOutputToNull()")
        script = Path(todo[0][0]).resolve().parent / "_tts.ps1"
        script.write_text("\n".join(ps) + "\n", encoding="utf-8-sig")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit("\n".join(["scratch voices failed (SAPI)", r.stderr[-1500:]]))
    else:
        for out, text, v in todo:
            if engine == "say":
                raw = str(Path(out).with_suffix(".raw.aiff"))
                cmd = ["say", "-o", raw, text]
            else:
                raw = str(Path(out).with_suffix(".raw.wav"))
                exe = shutil.which("espeak-ng") or shutil.which("espeak")
                cmd = [exe, "-v", "en+f3" if v.get("gender") == "female" else "en", "-w", raw, text]
            subprocess.run(cmd, check=True, capture_output=True)
            raws.append((raw, out))
    for raw, out in raws:
        trim = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
                "silenceremove=start_periods=1:start_threshold=-50dB,areverse")
        r = subprocess.run([ffmpeg, "-hide_banner", "-v", "error", "-y", "-i", raw, "-af", trim, "-ar", "48000", "-ac", "2",
                            str(out)], capture_output=True, text=True)
        if r.returncode:
            sys.exit("\n".join(["could not convert a scratch voice", r.stderr[-800:]]))
        os.remove(raw)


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


def pick_source(s, root, frames):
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


def line_start(s, ln):
    dur, gen = float(s["dur_s"]), float(s.get("gen_s") or s["dur_s"])
    beats = (s.get("motion") or {}).get("beats", [])
    if "at" in ln:
        return float(ln["at"])
    return beats[int(ln.get("beat", 0))][0] * dur / gen + 0.3 if beats else 0.3


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(
        description="Render a previz video from the script: best picture per shot, burned beats, text and subtitles, "
                    "scratch voices.",
        epilog="Example: python tools/build_previz.py --root <project> --script story/script.json --tts auto --small")
    ap.add_argument("--root", default=".", help="project root (default: .)")
    ap.add_argument("--script", default="story/script.json", help="script JSON, relative to --root")
    ap.add_argument("--frames", default="frames", help="approved frames and clips folder, relative to --root")
    ap.add_argument("--out", default="edit/previz", help="output folder, relative to --root (default: edit/previz)")
    ap.add_argument("--name", default="previz", help="output file name without extension (default: previz)")
    ap.add_argument("--size", default="1280x720", help="frame size WxH (default: 1280x720)")
    ap.add_argument("--fps", type=int, default=30, help="frame rate (default: 30)")
    ap.add_argument("--tts", default="auto", choices=["auto", "sapi", "say", "espeak", "none"],
                    help="scratch voice engine (default: auto = sapi on Windows, say on macOS, espeak if installed)")
    ap.add_argument("--voice-gain", type=float, default=1.6, help="gain of scratch voices in the mix (default: 1.6)")
    ap.add_argument("--font", help="TTF/OTF font for the burned text (default: a common system font)")
    ap.add_argument("--only", help="comma-separated shot IDs to rebuild; other existing segments are reused")
    ap.add_argument("--reuse", action="store_true", help="reuse every existing segment")
    ap.add_argument("--small", action="store_true", help="also write a 360p copy for the phone")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: ffmpeg on PATH)")
    ap.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable (default: ffprobe on PATH)")
    a = ap.parse_args()

    root = Path(a.root)
    sc = load_script(root / a.script)
    frames, out = root / a.frames, root / a.out
    out.mkdir(parents=True, exist_ok=True)
    b = Builder(a, root, out)
    chars = sc.get("characters", {})
    only = set(x.strip() for x in a.only.split(",")) if a.only else None

    # scratch voices for lines of shots that are not accepted clips or real footage (those carry their own sound)
    engine = tts_engine(a.tts)
    tts_dir = out / "tts"
    tts_dir.mkdir(exist_ok=True)
    plan, jobs = [], []
    for s in sc["shots"]:
        kind, src = pick_source(s, root, frames)
        voices, subs = [], []
        for k, ln in enumerate(s.get("lines", [])):
            at = line_start(s, ln)
            wav = None
            if kind not in ("clip", "real"):
                if ln.get("audio") and (root / ln["audio"]).is_file():
                    wav = root / ln["audio"]
                elif engine != "none":
                    wav = tts_dir / f"{s['id']}_{k}.wav"
                    jobs.append((wav, ln["text"], chars.get(ln["who"], {}).get("scratch_voice", {})))
            if wav:
                voices.append((at, wav))
            if ln.get("show") is not False:
                subs.append([at, None, ln["text"], wav])
        plan.append((s, kind, src, voices, subs))
    print(f"scratch voices: {engine} ({len(jobs)} lines)")
    make_tts(engine, jobs, a.ffmpeg)

    t0 = time.time()
    files, rows = [], []
    for k, (s, kind, src, voices, subs) in enumerate(plan, 1):
        dur = float(s["dur_s"])
        # subtitle stays while the voice speaks (+0.4 s), at least 1.4 s; without a voice: words / 2.4 per second
        timed = []
        for at, _, text, wav in subs:
            length = b.probe(wav, "duration") + 0.4 if wav and Path(wav).exists() else max(1.4, len(text.split()) / 2.4)
            timed.append((at, min(dur, at + max(1.4, length)), text))
        voices = [(at, w) for at, w in voices if Path(w).exists()]
        f = b.dir / f"{k:03d}_{s['id']}.mp4"
        files.append(f)
        rows.append(dict(start=s["start"], dur=dur, kind=s["kind"], shot=s["id"],
                         asset=s.get("asset") or s["id"], label=f"{s['id']} {s.get('title', '')}",
                         text="\n".join("\n".join(e.get("lines", [])) for e in s.get("text", [])) if s["kind"] == "CARD" else "",
                         src=kind))
        if f.exists() and (a.reuse or (only is not None and s["id"] not in only)):
            continue
        print(f"segment {s['id']} ({kind}, {dur:g} s)", flush=True)
        b.segment(s, kind, src, f, timed, [(at, w) for at, w in voices])
    lst = out / "concat.txt"
    lst.write_text("".join(f"file 'segments/{f.name}'\n" for f in files), encoding="utf-8")
    final = out / f"{a.name}.mp4"
    part = out / f"{a.name}.part.mp4"
    b.run(["-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", "-movflags", "+faststart", part.name], cwd=out)
    os.replace(part, final)
    tl = [{k: r[k] for k in ("start", "dur", "kind", "shot", "asset", "label", "text")} for r in rows]
    (out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / f"{a.name}.cuts.txt").write_text(
        "\n".join(f"{int(r['start'] // 60)}:{r['start'] % 60:04.1f}  {r['shot']:<6}{r['dur']:5.1f}  {r['src'].upper():<6} "
                  f"{r['label'].split(' ', 1)[-1]}" for r in rows) + f"\nTOTAL {sc['total']:g} s\n", encoding="utf-8")
    real = b.probe(final, "duration")
    print(f"previz: {final} ({real:.2f} s, timeline {sc['total']:g} s) in {time.time() - t0:.0f} s")
    print(f"temp score on it: python tools/build_temp_score.py --cut {final} --timeline {out / 'timeline.json'} --script ...")
    if a.small:
        sp = out / f"{a.name}_small.part.mp4"
        b.run(["-i", final, "-vf", "scale=-2:360", "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
               "-c:a", "aac", "-b:a", "96k", sp])
        os.replace(sp, out / f"{a.name}_small.mp4")
        print("phone copy:", out / f"{a.name}_small.mp4")


if __name__ == "__main__":
    main()
