# Tools

Seven small Python scripts from a real AI short-film pipeline, rewritten as generic, self-contained tools.
They cover the steps where a script saves the most time or prevents the most expensive mistakes:
approving paid generations, checking clips, keeping provenance, validating the shot list, cutting to music,
and the final loudness master.

All examples below use the repo's example film, *The Keeper's Daughter* (shot IDs SH01, SH02, ...).
Sample data lives in [`examples/`](examples/).

## At a glance

| Tool | Pipeline step | What it does | Needs |
|---|---|---|---|
| [`review_server.py`](review_server.py) + [`review_board/index.html`](review_board/index.html) | Before every paid generation | Local web board: the human sees the exact references, prompt, settings and cost, approves, then judges each result | Python only |
| [`check_clip.py`](check_clip.py) | After each video generation | ffprobe facts, a 1 fps labelled contact sheet, optional offline transcript vs the expected line | ffmpeg, ffprobe, Pillow; faster-whisper (optional) |
| [`provenance.py`](provenance.py) | Continuous; final run before submission | Traces every approved file back to model, job, date, prompt and references by content hash | Python only |
| [`shotlist_check.py`](shotlist_check.py) | Planning, and after every shot-list change | Times the shot list and checks runtime, shot count, AI/real shares, budget, required fields, script cards | Python only |
| [`contact_sheets.py`](contact_sheets.py) | Reviewing shoots, archives, batches | Labelled contact sheets of photos and videos in a folder | Pillow; ffmpeg/ffprobe for videos |
| [`beatmap.py`](beatmap.py) | Music and edit | BPM, beats, downbeats, energy curve and section changes of each track | numpy, librosa |
| [`master_loudness.py`](master_loudness.py) | Delivery | Two-pass EBU R128 loudness normalisation, optional upscale and text burn-in, then automated QC | ffmpeg, ffprobe |

How these fit into the whole process: see [Edit and delivery](../docs/06-edit-and-delivery.md) for the edit,
music and master steps, and [Working with AI agents](../docs/08-working-with-ai-agents.md) for the approval loop
and why the agent runs checks before a human looks at anything.

## Requirements

- Python 3.10 or newer.
- `review_server.py`, `provenance.py` and `shotlist_check.py` use the standard library only.
- External programs and packages, imported only when a tool needs them (so `--help` always works):

| Dependency | Used by | Install |
|---|---|---|
| ffmpeg + ffprobe (on PATH) | check_clip, contact_sheets (videos), master_loudness | https://ffmpeg.org/download.html (any build with libx264; libass if you burn `.ass` text) |
| Pillow | check_clip, contact_sheets | `pip install Pillow` |
| faster-whisper | check_clip (transcript; skip with `--no-transcribe`) | `pip install faster-whisper` |
| numpy, librosa | beatmap | `pip install librosa` |

Every tool prints its options with `--help`. Paths are arguments; defaults are relative to the current folder.

---

## review_server.py: approve before you generate

The single most useful habit in the project: **no paid generation runs until a human has seen the exact request.**
The agent writes cards into a queue file; the human opens the board, checks the references and the prompt,
edits if needed, and picks a decision. The agent acts only on recorded decisions, then attaches the results
to the same card for a verdict on each take.

```bash
# serve the example queue (files are served only from inside --root;
# saving creates backup/ and inbox/ next to the queue, so copy the examples elsewhere to experiment)
python tools/review_server.py --root tools/examples --queue review/queue.json --port 8765
# open http://127.0.0.1:8765
```

- Binds to `127.0.0.1` by default (`--host` changes it; keep it local). Refuses paths outside `--root` (HTTP 403).
- Every save writes a timestamped backup to `<queue folder>/backup/`.
- Files dropped onto a card are stored in `<queue folder>/inbox/<card id>/` and added to the card's references.
- Video files are served with Range support, so the browser can seek.
- If the queue file does not exist yet, the board starts empty.

### Queue format

```json
{
  "title": "The Keeper's Daughter - review board",
  "budget": {"unit": "credits", "spent": 6, "total": 400},
  "candidates": {"mara": [{"path": "refs/mara_face_A.png", "label": "Mara face A"}]},
  "items": [{
    "id": "SH05-frame",
    "round": "round 1 - keyframes",
    "title": "SH05 keyframe: Mara at the kitchen window, Tomas at the table",
    "kind": "image",
    "model": "nano-banana-pro",
    "settings": {"aspect": "16:9", "takes": 2},
    "est_cost": 4,
    "state": "human",
    "note": "Why this card exists, what to look at.",
    "cand_group": "mara",
    "refs": [{"path": "refs/mara_face_A.png", "label": "Mara face A", "role": "face only"},
             {"path": "refs/tomas_face_A.png", "label": "Tomas face A", "role": "face only"}],
    "prompt": "Medium shot, LIGHTHOUSE KITCHEN at dawn. MARA (28) at the window, TOMAS (64) at the table ...",
    "results": [{"path": "gens/SH05/F-SH05__nano-banana-pro__demo0011.png", "info": "take 1, 2 credits"}],
    "previous": [],
    "decision": "",
    "edits": "",
    "approved": ""
  }]
}
```

| Field | Written by | Meaning |
|---|---|---|
| `state` | both | `human` = waiting for the human, `agent` = waiting for the agent, `done` = closed |
| `decision` | human | `generate`, `revise`, `drop`, or `keep:<n>` (keep result number n, counted from 0) |
| `edits` | human | free-text notes for the revision |
| `prompt` / `prompt_agent` | both | the board keeps the agent's original in `prompt_agent` when the human edits the prompt |
| `refs[].path`, `results[].path`, `approved` | agent | paths relative to `--root` |
| `refs[].role` | agent | free text shown on the card; we used `first frame`, `face only`, `voice timbre only` |
| `candidates` + `cand_group` | agent | optional pool of other references the human can add with one click |
| `budget.spent` | agent | update it from the provider's balance after each run |
| `est_cost` | agent | estimated cost of the card; `est_credits` is accepted as an alias. A state of `queue` is shown like `agent` |

**If you are an agent:** add cards with `state: "human"`, then stop and wait. Generate only cards whose
`decision` is `generate`, exactly as the card shows them (references, prompt, settings). Attach every result to
the card, set `state` back to `human`, and wait for a `keep:<n>`, `revise` or `drop`. Never treat silence as approval.
The page autosaves the whole queue it loaded, so re-read the file right before you write it, and ask the human
to reload the board after you update it; otherwise one side can overwrite the other.

---

## check_clip.py: automated QA of one generated clip

Run it on every clip before a human watches it. It reports length, resolution and frame rate, shows what was
actually said next to the expected line, and gives a one-look picture of the motion. It does not pass or fail
a clip: a human or the agent compares the report with the shot card.

```bash
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --expected "The ferry leaves at six."
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --no-transcribe          # fast: sheet + facts only
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --offline --model large-v3 --vad-threshold 0.2
```

Writes `<clip>.sheet.jpg` (one tile per second, labelled `0-1s`, `1-2s`, ...) and `<clip>.check.json`
(duration, size, fps, transcript segments, expected line, and a 0-1 word-match score).
It does not check the file name, the aspect-ratio tolerance, the audio track or a checksum; that was the job of
the download checker, which is not included (see the end of this page).

Notes:
- The word-match score is rough: a synthetic test line "The ferry leaves at six." came back as
  "The fairy leaves at 6." and scored 0.6. Read the transcript; use the score only to sort clips for attention.
- A lower VAD threshold (0.2 instead of faster-whisper's 0.5) keeps quiet and off-screen lines from being dropped.
- `--offline` uses only cached models (no network). Transcription on CPU with `large-v3` is slow; when a human
  listens to every clip anyway, `--no-transcribe` keeps the check fast.
- The per-second sheets are also useful later for writing music cues: they show pace and action without playback.

---

## provenance.py: who made every approved file

AI film contests often require keeping prompts and generation history and an AI disclosure (read your own
contest's terms; they differ). Rebuilding that at the end is painful; logging from day one and running this
script makes it a table.

The convention it relies on: every generation appends one line to a JSONL log, and every generated original is
named `<ASSET ID>__<MODEL>__<JOB8>.<ext>` (`job8` = the first 8 characters of the job ID; for clips the asset ID
carries the take, e.g. `SH05-take1__seedance-2.5__<job8>.mp4`). The script matches by content hash, so the name is
for humans; it still keeps the model visible in every folder listing.

```json
{"file": "gens/SH03/SH03__gpt-image-2.6__demo0001.png", "model": "gpt-image-2.6", "job_id": "demo0001",
 "time": "2026-05-06 10:12", "cost": 2, "prompt": "Medium shot, LIGHTHOUSE KITCHEN at dawn ...",
 "refs": ["refs/mara_face_A.png"], "note": ""}
```

Required fields: `file` (relative to the root) and `model`. Also read: `reported` (the model the job reports, which
can differ from the one requested), and the aliases `credits` for `cost`, `inputs` for `refs`, `prompt_file` for `prompt`
(the field names used in [the provenance log template](../templates/provenance-log.md)). Approved files can be renamed copies anywhere
(e.g. `frames/SH03/SH03_frame_APPROVED.png`): the script matches them to log lines by SHA-256 of the content.

```bash
python tools/provenance.py --root tools/examples/provenance --log gens/log.jsonl \
  --approved "frames/*/*_APPROVED.*" --names model_names.json --out-dir out    # writes out/ inside --root
```

Output on the sample data: 3 approved files, 2 traced (to the right model and job), 1 untraced
(listed, so you can find its source before you submit). Writes `PROVENANCE.csv` (full prompts) and
`PROVENANCE.md` (summary table). `--queue review/queue.json` fills in prompts that are missing from the log
using the review board cards.

---

## shotlist_check.py: time and validate the shot list

```bash
python tools/shotlist_check.py tools/examples/shotlist.csv \
  --config tools/examples/shotlist_config.json --cards tools/examples/script_cards.md
```

CSV columns:

| Column | Meaning |
|---|---|
| `shot_id` | SH01, SH02, ... |
| `act` | act or sequence label (per-act timing summary) |
| `title` | one-line description |
| `kind` | `AI` (image-to-video), `REAL` (live footage), `HYB` (live footage restyled by AI), `STILL` (AI still with a camera move), `CARD` (text card). Any other value fails the check |
| `dur_s` | seconds in the edit |
| `gen_s` | seconds to generate (at least `dur_s`; generate a little longer than you cut) |
| `res` | resolution key in the price table, e.g. `720p` |
| `tag` | truth status: `fact`, `staged-fact`, `own-words`, `invented`, `real` (same meaning as in [shot-card.md](../templates/shot-card.md)) |
| `fallback` | what you cut to if the shot fails |
| `insert_s` | optional: seconds of real footage inside an AI shot |
| `start`, `end` | optional: plain seconds; if both are filled, `end - start` must equal `dur_s` |

Other columns (the example has `location` and `purpose`; the template has `tool`, `source`, `speech` ...) are
carried along and ignored. [templates/shot-list.csv](../templates/shot-list.csv) uses the same column names.

How the shares are counted: `REAL` plus any `insert_s` is real footage; `AI video` is `AI` + `HYB` minus inserts;
`STILL` is printed on its own line and does **not** count toward the AI-video share (an AI image, declared
separately in the disclosure); `CARD` counts toward the runtime only.

The config sets runtime and shot-count ranges, share limits (real, optional real + hybrid, minimum AI video), takes
per shot, a price per generated second by kind and resolution, flat fees, and a budget cap. Missing keys use the
built-in defaults: content 270-330 s, 20-60 shots, real at most 15%, AI video floor off (the example config uses 60%), real + hybrid not
checked, 1 take, prices in credits, no budget cap. **All of these are example values: set them from your own
rules.** [`examples/shotlist_config.json`](examples/shotlist_config.json) is sized for the short 23-shot example
(18-40 shots); our real ~5.5-minute film had 56 shots, so a film like it needs a wider range. The sample price
is about 7 credits per generated second (Seedance 2.5, 720p, late 2026; see
[04 Video generation](../docs/04-video-generation.md)); replace it with your platform's live price.

With `--cards`, every shot heading in the script must exist in the CSV with the same duration, and vice versa.
The default pattern reads the first `<N> s` after the shot ID, so it accepts the shot-card heading
`### SH07 · Mara sees it · 60.0-68.0 · edit 8 s · gen 10 s · AI · invented` (the edit length comes first) and the
short form `### SH05 | LIGHTHOUSE KITCHEN | 15 s`. `--write [OUT]` fills `start`/`end` as plain seconds (`65.0`),
the same form the template uses; the per-shot table on screen shows `m:ss.s`.

What the script does **not** check: that each scripted line appears word for word in the shot's video prompt.
That is part of the static prompt check in [04 Video generation](../docs/04-video-generation.md), done by the
agent reading the prompt files.

On [templates/shot-list.csv](../templates/shot-list.csv) (an 8-row excerpt) the runtime and shot-count checks fail
by design; every per-shot check passes.
Exit code 1 if any check fails, so an agent can run it after every change.

---

## contact_sheets.py: see a folder at a glance

```bash
python tools/contact_sheets.py shoot/day1 sheets/day1 --cols 4 --per-sheet 12 --frames-per-video 3
```

Photos become tiles labelled with their file names; each video becomes several tiles labelled `name @time/duration`.
Use the labels when you ask a human about images: "which of A, B, C" with the picture in front of them,
never "frame #12".

---

## beatmap.py: cut to the music

```bash
python tools/beatmap.py music --out music/beatmap.json
python tools/beatmap.py music/cue_M3.wav --beats-per-bar 3
```

Prints BPM, bar count, first downbeat, section changes and the loudest bar of each track, and writes a JSON with
beat and downbeat times and a 0.5 s energy curve. Use downbeats as candidate cut points and section changes
for scene transitions. Beat tracking is a suggestion: on rubato or ambient scores, check by ear.

---

## master_loudness.py: the last step

```bash
python tools/master_loudness.py cut_with_mix.mp4 --out film_720p.mp4
python tools/master_loudness.py cut_with_mix.mp4 --out film_1080p.mp4 --height 1080 --vf "ass=texts.ass" --fps 30
python tools/master_loudness.py film_1080p.mp4 --qc-only --report qc.json
```

- Pass 1 measures loudness; pass 2 applies it in linear mode (no pumping). Defaults: -14 LUFS integrated,
  -1.5 dBTP true peak. Check the delivery spec of your contest or platform and change `--target-i` / `--true-peak`.
- `--height` upscales with Lanczos plus light sharpening; `--vf` adds any filter after scaling, typically burning
  an `.ass` text layer (titles, subtitles, credits) so all on-screen text is drawn at full resolution.
- QC reports integrated loudness, true peak, black stretches (default > 1 s) and frozen picture (default > 4 s).
  Fades and held cards will show up there; check each one rather than treating them as errors.

---

## Not included, and why

These scripts were useful in the project but are **not included**: they were tied to one platform's account and
API, to one film's data, or to large models and a project-specific setup. The docs describe them; here is what
each one did, so you or your agent can rebuild it for your own setup.

| Not included | What it did | Where the method is described |
|---|---|---|
| Generation logger | Appended one `log.jsonl` line per generation (file, model, reported model, job ID, time, cost, prompt, refs), wrote the `.txt` sidecar, and named the file `<ASSET ID>__<MODEL>__<JOB8>.<ext>` | [07 Provenance](../docs/07-provenance-consent-rules.md), [provenance-log.md](../templates/provenance-log.md) |
| Download checker | For every downloaded take: file name follows the convention; the file plays; length >= the shot's `gen_s`; 16:9 within 0.03; at least 720p; audio track expected / found; size and SHA-256 logged; cost summed | [07 Provenance](../docs/07-provenance-consent-rules.md), [clip-qa-checklist.md](../templates/clip-qa-checklist.md) |
| Uploaders | Sent approved cards to the generation platform and fetched results | [AGENTS.md](../AGENTS.md) (how a generation flows) |
| Photomatic, animatic, previz and rough-cut builders | Built each stage of the cut from the shot records with ffmpeg | [06 Edit and delivery](../docs/06-edit-and-delivery.md), [edit-data-formats.md](../templates/edit-data-formats.md) |
| Face-masking (blur) tool | Detected faces (YuNet), recognised consenting people (SFace), blurred every other face before upload | [07 Provenance](../docs/07-provenance-consent-rules.md), section 9 |
| Subtitle alignment | Timed subtitle cues to the speech actually generated (voice-activity spans), keeping the script text | [06 Edit and delivery](../docs/06-edit-and-delivery.md) |

Until you have a download checker, do its checks with ffprobe by hand: `ffprobe -v error -show_entries
stream=codec_type,width,height -of csv=p=0 <clip>` lists the streams (an `audio` line means an audio track), and
`check_clip.py` gives duration, size and fps.
