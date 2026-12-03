#!/usr/bin/env python3
"""Transcribe speech or sung lines with word timestamps, offline, with faster-whisper.

One file or a whole folder (a shoot, a batch of generated clips, a music cue). For each input it writes
<out-dir>/<stem>.words.json:

  {"file": "SH05-take1.mp4", "model": "large-v3", "language": "en", "language_probability": 0.98,
   "duration": 14.9, "seconds_to_transcribe": 21.3,
   "segments": [{"start": 1.02, "end": 2.71, "text": "The ferry leaves at six.",
                 "no_speech_prob": 0.01, "avg_logprob": -0.21,
                 "words": [{"w": " The", "s": 1.02, "e": 1.18, "p": 0.97}, ...]}]}

and, for a folder, <out-dir>/transcripts.md with every clip's segments (a quick read for a human).
The "words" lists are what tools/align_lines.py reads to time known lines.

Notes from use:
  - For known text (script lines, lyrics) give it as --prompt / --prompt-file: it steers spelling and
    recognition. Then align the KNOWN text to the word times (align_lines.py); never subtitle with the
    recogniser's own text.
  - VAD (voice-activity filter): faster-whisper's default threshold 0.5 dropped a quiet off-screen line;
    0.2 caught it (--vad --vad-threshold 0.2). For sung material keep VAD off (the default here): it can cut
    held notes and whole sections.
  - Whisper can still skip long held notes or sections. A second pass without --prompt, or over a shorter
    excerpt, usually recovers them.
  - Video files are decoded directly (faster-whisper resamples to 16 kHz mono). Transcribe the final video
    rather than a separate audio export when you need its timing: their durations can differ.
  - On CPU, large-v3 with int8 is slow but the most accurate; small/medium are fine for a quick check.
  - Output names come from the file stem (subfolders joined with "__"): a.mp4 and a.wav in one folder map to
    the same JSON, and the second is reported as cached. Keep one media file per stem, or use --ext.

Requires faster-whisper (imported only when transcribing, so --help works without it).
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

MEDIA_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus",
             ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
PROMPT_CHARS = 600   # Whisper's prompt window is about 224 tokens; longer text is cut anyway


def prompt_text(a) -> str | None:
    text = a.prompt
    if a.prompt_file:
        text = Path(a.prompt_file).read_text(encoding="utf-8")
    if not text:
        return None
    text = re.sub(r"\[.*?\]", " ", text)          # drop section tags like [Verse] or [Chorus]
    return " ".join(text.split())[:PROMPT_CHARS] or None


def collect(src: Path, recursive: bool, exts: set) -> list:
    if src.is_file():
        return [src]
    it = src.rglob("*") if recursive else src.iterdir()
    return sorted(p for p in it if p.is_file() and p.suffix.lower() in exts)


def write_json(path: Path, data) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(part, path)


def load_model(a):
    if a.offline:   # must be set before the import so huggingface_hub never reaches the network
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed: pip install faster-whisper")
    kw = dict(device=a.device, compute_type=a.compute_type, local_files_only=a.offline)
    if a.threads:
        kw["cpu_threads"] = a.threads
    return WhisperModel(a.model, **kw)


def transcribe_one(model, path: Path, a, prompt) -> dict:
    t0 = time.time()
    kw = dict(language=a.language, word_timestamps=True, beam_size=a.beam_size,
              condition_on_previous_text=a.condition, initial_prompt=prompt, vad_filter=a.vad)
    if a.vad:
        kw["vad_parameters"] = dict(threshold=a.vad_threshold)
    if a.no_speech_threshold is not None:
        kw["no_speech_threshold"] = a.no_speech_threshold
    segs, info = model.transcribe(str(path), **kw)
    out = []
    for s in segs:   # a generator: the work happens here
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "no_speech_prob": round(s.no_speech_prob, 3), "avg_logprob": round(s.avg_logprob, 3),
                    "words": [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2),
                               "p": round(w.probability, 2)} for w in (s.words or [])]})
        if a.verbose:
            print(f"   {s.start:7.2f}-{s.end:7.2f} {s.text.strip()}", flush=True)
    return {"file": path.name, "model": a.model, "language": info.language,
            "language_probability": round(info.language_probability, 3),
            "duration": round(info.duration, 2), "seconds_to_transcribe": round(time.time() - t0, 1),
            "settings": {"vad": a.vad, "vad_threshold": a.vad_threshold if a.vad else None,
                         "prompt": bool(prompt), "beam_size": a.beam_size},
            "segments": out}


def main():
    ap = argparse.ArgumentParser(
        description="Offline transcription with word timestamps (faster-whisper) for one media file or a "
                    "folder. Writes <stem>.words.json per file and transcripts.md for a folder.",
        epilog="\n".join([
            "examples",
            "  python tools/transcribe.py clips/SH05/SH05-take1.mp4 --out-dir edit/words --language en",
            "  python tools/transcribe.py shoot/day1 --out-dir shoot/day1_text --vad --vad-threshold 0.2 --offline",
            "  python tools/transcribe.py music/M3.wav --out-dir edit/words --prompt-file music/M3_lyrics.txt"]),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="a media file, or a folder of them")
    ap.add_argument("--out-dir", default="transcripts",
                    help="where <stem>.words.json and transcripts.md go (default: ./transcripts)")
    ap.add_argument("--model", default="large-v3",
                    help="faster-whisper model name or local path (default large-v3; small/medium are faster)")
    ap.add_argument("--language", default=None,
                    help="language code, e.g. en; default: detect per file")
    ap.add_argument("--prompt", default=None, help="known text (lines, lyrics) to steer recognition")
    ap.add_argument("--prompt-file", default=None,
                    help="read the known text from a UTF-8 file; [Section] tags are removed, cut to 600 chars")
    ap.add_argument("--vad", action="store_true",
                    help="use the voice-activity filter (good for speech; leave off for singing)")
    ap.add_argument("--vad-threshold", type=float, default=0.2,
                    help="VAD speech threshold when --vad is on (default 0.2; library default 0.5 "
                         "missed a quiet off-screen line)")
    ap.add_argument("--no-speech-threshold", type=float, default=None,
                    help="raise (e.g. 0.9) to keep quiet or sung passages Whisper would mark as silence")
    ap.add_argument("--condition", action="store_true",
                    help="condition on previous text (off by default: it can repeat or drift on music)")
    ap.add_argument("--beam-size", type=int, default=5)
    ap.add_argument("--device", default="cpu", help="cpu or cuda (default cpu)")
    ap.add_argument("--compute-type", default="int8", help="int8 on CPU, float16 on GPU (default int8)")
    ap.add_argument("--threads", type=int, default=0, help="CPU threads (default: library default)")
    ap.add_argument("--offline", action="store_true",
                    help="use only cached models (sets HF_HUB_OFFLINE=1 and local_files_only)")
    ap.add_argument("--recursive", action="store_true", help="include subfolders when SRC is a folder")
    ap.add_argument("--ext", default=",".join(sorted(MEDIA_EXT)),
                    help="comma-separated extensions to pick up in a folder")
    ap.add_argument("--force", action="store_true", help="redo files whose .words.json already exists")
    ap.add_argument("--verbose", action="store_true", help="print every segment as it is recognised")
    a = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

    src = Path(a.src)
    if not src.exists():
        sys.exit(f"not found: {src}")
    exts = {e.strip().lower() if e.strip().startswith(".") else "." + e.strip().lower()
            for e in a.ext.split(",") if e.strip()}
    files = collect(src, a.recursive, exts)
    if not files:
        sys.exit(f"no media files in {src}")
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    prompt = prompt_text(a)

    model = None
    results = []
    for i, f in enumerate(files, 1):
        key = f.relative_to(src).with_suffix("") if src.is_dir() else Path(f.stem)
        jpath = out / (key.as_posix().replace("/", "__") + ".words.json")
        if jpath.exists() and not a.force:
            data = json.loads(jpath.read_text(encoding="utf-8"))
            note = "cached"
        else:
            if model is None:
                model = load_model(a)
            data = transcribe_one(model, f, a, prompt)
            write_json(jpath, data)
            note = f"{data['seconds_to_transcribe']} s"
        results.append(data)
        print(f"[{i}/{len(files)}] {f.name}  lang={data['language']} p={data['language_probability']}  "
              f"{len(data['segments'])} segments  ({note}) -> {jpath}", flush=True)

    if src.is_dir():
        md = [f"# Transcripts: {src.name}\n\n",
              f"Automatic speech-to-text (faster-whisper {a.model}). Not checked by a human.\n"]
        for d in results:
            md.append(f"\n## {d['file']} ({d['duration']} s, language {d['language']} "
                      f"p={d['language_probability']})\n\n")
            if not d["segments"]:
                md.append("(no speech detected)\n")
            for s in d["segments"]:
                md.append(f"- {s['start']:.1f}-{s['end']:.1f}: {s['text']}\n")
        mpath = out / "transcripts.md"
        mpath.write_text("".join(md), encoding="utf-8")
        print("wrote", mpath)


if __name__ == "__main__":
    main()
