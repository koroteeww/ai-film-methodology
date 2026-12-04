# Tools

38 Python tools from a real AI short-film pipeline, rewritten as generic, self-contained command-line tools.
They cover the whole path from story to submission: mining an archive, the script as data, the approval board
for paid generations, saving and checking every result, previews and cuts, subtitles, music placement,
the loudness master, and the provenance table a contest may ask for.

All examples use the repo's example film, *The Keeper's Daughter* (shot IDs SH01, SH02, ...).
Sample data lives in [`examples/`](examples/). `<project>` stands for the human's own project folder, laid out as in
[AGENTS.md, section 3](../AGENTS.md#3-set-up-the-humans-project). Run every command from the root of this repo.
Tools with `--root` resolve their paths inside the project; for the others, paths such as `refs/`, `clips/`,
`edit/` or `review/` in the examples mean the folders inside `<project>/` (write `<project>/refs/...`), never
folders in this repo.

**If you are an agent, start with these:** `save_generation.py`, `queue_cards.py`, `review_server.py`,
`check_clip.py`, `provenance.py`, `shotlist_check.py` and `build_script.py`. They carry the approval gate, the
logs and the checks; everything else is used when its stage comes.

## Pipeline map

```text
STORY ---------> REVIEW BOARD ----> IMAGES ---------> VIDEO ----------> SOUND ---------> EDIT ----------> DELIVERY ------> PROVENANCE
archive,         approve every      refs, anchors,    save, check,      beats, cues,     animatic,        burn text,       trace every
concepts,        paid run first     first frames      export takes      temp score       previz, cut,     master, QC       approved file
script as data                                                                           subtitles
```

| Stage | Tools | Docs |
|---|---|---|
| Story | `ocr_docs`, `photo_catalog`, `make_contact`, `contact_sheets`, `make_picker` (archive mining); `make_logline_test` (concept test); `build_script`, `shotlist_check` (script as data, shot list) | [01](../docs/01-story-development.md), [06 s.2](../docs/06-edit-and-delivery.md#2-script-as-data-one-source-of-truth) |
| Review board | `queue_cards` (write cards), `review_server` (the board), `variant_sheet` ("A, B or C?") | [02](../docs/02-review-loop.md), [08](../docs/08-working-with-ai-agents.md) |
| Images | `convert_media`, `blur_faces`, `mask_regions` (real photos in), `upscale`, `build_plates` (photomatic plates), `save_generation` | [03](../docs/03-images-and-characters.md) |
| Video | `save_generation`, `check_downloads`, `check_clip`, `transcribe`, `export_clips`; `best_window` (real footage) | [04](../docs/04-video-generation.md) |
| Sound | `beatmap`, `build_temp_score`, `extract_audio` | [05](../docs/05-music-and-sound.md) |
| Edit | `build_animatic` (+ `range_server`), `build_previz`, `build_roughcut`, `normalize_clips`; `align_lines`, `build_subs`, `build_text_layer` (text layer) | [06](../docs/06-edit-and-delivery.md) |
| Delivery | `burn_subs`, `master_loudness`, `qc_render` | [06 s.4-8](../docs/06-edit-and-delivery.md#4-encoding-settings) |
| Provenance | `provenance` (table), fed by `save_generation` and `check_downloads` logs | [07](../docs/07-provenance-consent-rules.md) |
| Any stage | `project_index` (a map of the project for a new session or subagent) | [08](../docs/08-working-with-ai-agents.md) |
| Choosing the story | [`scenario_tournament/`](scenario_tournament/README.md): a package, not a single script. It reads the archive into a SQLite brain, then runs blind pairwise judging, evolution and finalist scripts through OpenRouter (paid; a free dry run gives the estimate) | [09](../docs/09-scenario-tournament.md) |

## Contents

- [Review board and generations](#review-board-and-generations): review_server, queue_cards, save_generation, check_downloads, check_clip, export_clips, variant_sheet
- [Planning and script](#planning-and-script): build_script, shotlist_check, make_logline_test, project_index
- [Previews and cuts](#previews-and-cuts): build_plates, build_animatic, build_previz, build_roughcut, build_temp_score, beatmap, range_server
- [Video, audio and media utilities](#video-audio-and-media-utilities): convert_media, normalize_clips, best_window, upscale, extract_audio
- [Speech, subtitles and text](#speech-subtitles-and-text): transcribe, align_lines, build_subs, build_text_layer, burn_subs
- [Archives and photos](#archives-and-photos): ocr_docs, photo_catalog, make_contact, contact_sheets, make_picker, blur_faces, mask_regions
- [Provenance and QC](#provenance-and-qc): provenance, qc_render, master_loudness
- [Overlaps](#overlaps-which-tool-when) and [Not included, and why](#not-included-and-why)

## Requirements

- Python 3.10 or newer. Every tool prints its options with `--help`, and `--help` works without any optional package:
  heavy packages are imported only when a tool needs them.
- Standard library only: review_server, queue_cards, save_generation, export_clips, provenance, shotlist_check,
  build_script, build_animatic, range_server, align_lines, build_subs, build_text_layer, make_logline_test,
  project_index (the last two have optional extras below).
- Paths are arguments; defaults are relative to the current folder or to `--root`. The tools read originals and
  never edit them; most media outputs are written to `.part` files and renamed when complete. Servers bind
  `127.0.0.1`.

| Dependency | Used by | Install |
|---|---|---|
| ffmpeg + ffprobe (on PATH; most tools also take `--ffmpeg` / `--ffprobe`) | check_clip, check_downloads, contact_sheets (videos), make_picker (videos), export_clips (optional, clip lengths), build_previz, build_roughcut, build_temp_score, normalize_clips, best_window, extract_audio, burn_subs, qc_render, master_loudness, build_text_layer (`--check-video`) | https://ffmpeg.org/download.html (any build with libx264; libass to burn `.ass` text) |
| Pillow | check_clip, contact_sheets, make_contact, variant_sheet, make_picker, build_plates, mask_regions, blur_faces, upscale, convert_media, photo_catalog (captioning) | `pip install Pillow` |
| pillow-heif | convert_media (HEIC photos) | `pip install pillow-heif` |
| numpy | beatmap, blur_faces, best_window, upscale | `pip install numpy` |
| opencv-python | blur_faces, best_window | `pip install opencv-python` |
| torch + spandrel | upscale | `pip install torch spandrel` |
| huggingface_hub | blur_faces, upscale (fetch model files once, unless you pass them) | `pip install huggingface_hub` |
| faster-whisper | transcribe; check_clip (optional, skip with `--no-transcribe`) | `pip install faster-whisper` |
| librosa | beatmap | `pip install librosa` |
| torch + transformers | photo_catalog `caption` (a small local vision-language model) | `pip install torch transformers` |
| Tesseract (program) | ocr_docs | https://github.com/tesseract-ocr/tesseract, plus language packs |
| PyMuPDF | ocr_docs (PDFs only) | `pip install pymupdf` |
| PyYAML | project_index (YAML output; JSON without it) | `pip install pyyaml` |
| python-docx | make_logline_test (optional `--docx` copies) | `pip install python-docx` |

---

## Review board and generations

### review_server.py: approve before you generate

The single most useful habit in the project: **no paid generation runs until a human has seen the exact request.**
The agent writes cards into a queue file (by hand or with `queue_cards.py`); the human opens the board, checks the
references and the prompt, edits if needed, and picks a decision. The agent acts only on recorded decisions, then
attaches the results to the same card for a verdict on each take.

Deps: Python only. The page is [`review_board/index.html`](review_board/index.html).
Docs: [02 Review loop](../docs/02-review-loop.md), [08, section 2](../docs/08-working-with-ai-agents.md#2-the-review-board-the-approval-gate-for-paid-work), [review-board-card.md](../templates/review-board-card.md).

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

#### Queue format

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
| `prompt` / `prompt_agent` | both | the board keeps the agent's original in `prompt_agent` when the human edits the prompt. `queue_cards.py` sets `prompt_agent` when it creates a card; an equal value shows as not edited |
| `refs_agent` | agent | optional: the agent's original references (set by `queue_cards.py`), so a re-run can tell when the human changed them |
| `refs[].path`, `results[].path`, `approved` | agent | paths relative to `--root` |
| `refs[].role` | agent | free text shown on the card; we used `first frame`, `face only`, `voice timbre only` |
| `candidates` + `cand_group` | agent | optional pool of other references the human can add with one click |
| `budget.spent` | agent | update it from the provider's balance after each run |
| `est_cost` | agent | estimated cost of the card; `est_credits` is accepted as an alias; `null` when no price is known (the board shows `?`). A state of `queue` is shown like `agent` |

The board saves fields it does not know as they are, so tools can add their own.

**If you are an agent:** add cards with `state: "human"`, then stop and wait. Generate only cards whose
`decision` is `generate`, exactly as the card shows them (references, prompt, settings). Attach every result to
the card, set `state` back to `human`, and wait for a `keep:<n>`, `revise` or `drop`. Never treat silence as approval.
The page autosaves the whole queue it loaded, so re-read the file right before you write it, and ask the human
to reload the board after you update it; otherwise one side can overwrite the other.

### queue_cards.py: write cards, attach takes, close kept cards

Writes cards into `review/queue.json` in the format `review_server.py` serves. Subcommands: `add-images` (image
cards from a CSV), `add-videos` (video cards from a motion-spec JSON), `result` (attach a generated file as a new
take), `keep` (close cards whose recorded decision is `keep:<N>`: copy the take to
`frames/<SHOT>/<SHOT>_frame|clip_APPROVED.<ext>`, set `approved` and `state: done`, add a `gens/LOG.md` row).

Deps: Python only. Docs: [02](../docs/02-review-loop.md), [review-board-card.md](../templates/review-board-card.md), [AGENTS.md, section 5](../AGENTS.md#5-how-one-generation-flows).

```bash
python tools/queue_cards.py --root <project> add-images shots/frame_cards.csv --price nano-banana-pro=2 --price gpt-image-2.6=1.75
python tools/queue_cards.py --root <project> add-videos prompts/motion_spec.json --price-per-second 7 --one-at-a-time
python tools/queue_cards.py --root <project> result --card V-SH05 --file clips/SH05/SH05-take1__seedance-2.5__3f9a1c22.mp4
python tools/queue_cards.py --root <project> keep --all
```

- Safety rules, enforced: new cards get `state: "human"` and an empty decision; the tool never sets `generate` or
  `keep`. `keep` acts only on a `keep:<N>` the human recorded. `result` attaches takes only to cards whose decision is
  `generate` (`--force` for a run the human delegated in chat).
- Re-runs never touch a card that has results, is done, or is marked `generate` or `drop`. With `--update` it keeps
  the human's prompt and reference edits and answers a `revise` by resetting the card to `human`.
- Every reference path must exist under `--root` (unless `--allow-missing`). Every write leaves a timestamped backup
  in `review/backup/` and goes through a `.part` file.
- CSV columns: `id,round,title,model,prompt,refs,note,est_cost,aspect,resolution,takes,cand_group`, with
  `refs` = `path|label|role; ...`. Motion spec: `{"defaults": {...}, "shots": [{shot, title, first_frame, refs,
  prompt, gen_s, edit_s, note, id}]}`; the card ID defaults to `V-<SHOT>`.
- A delegated "auto-keep" mode, where the agent records the keep itself, was deliberately left out.

### save_generation.py: save and log every generation

Saves a generated file as `<ASSET>__<MODEL>__<JOB8>.<ext>` in `gens/<SHOT>/` (images) or `clips/<SHOT>/` (videos),
writes the `.txt` sidecar, and appends a `gens/log.jsonl` line and a `gens/LOG.md` row. Run it after every paid
generation, before the result goes on the card.

Deps: Python only. Docs: [07 Provenance](../docs/07-provenance-consent-rules.md), [provenance-log.md](../templates/provenance-log.md).

```bash
python tools/save_generation.py --root <project> --src downloads/out.png --shot SH05 --asset F-SH05 \
  --model nano-banana-pro --job-id 3f9a1c22-77b0 --cost 2 --prompt-file <project>/prompts/SH05.txt \
  --ref refs/mara_face_A.png --ref refs/kitchen_plate.png
python tools/save_generation.py --root <project> --jobs downloads/jobs.json   # batch: a list of {src|url, shot, asset|take, model, job_id, ...}
```

- Copies the bytes unchanged (provenance traces files by SHA-256). Never overwrites: the same content is reported as
  already saved and not logged twice; different content under the same name stops with an error.
- `--url` downloads with plain urllib (not a vendor API); the URL is recorded nowhere, because platform URLs are
  often signed. `--take N` (without `--asset`) names a clip `<SHOT>-take<N>__...`. With no job ID, JOB8 is the
  SHA-256 prefix and the log note says so.
- Log fields are the canonical ones (`file, model, reported, job_id, time, cost, prompt, refs, note, id, shot, mode,
  res, dur_s, result, used`) plus `sha256`, which `provenance.py` ignores.

### check_downloads.py: check every downloaded clip against the plan

For every take of a shot that needs generation: the name follows the convention, the file plays, it is long
enough, 16:9 within 0.03, at least 720p, the audio track is as expected, and a log line exists.

Deps: ffprobe; ffmpeg for the 4-frame preview strips. Docs: [04 Video](../docs/04-video-generation.md), [clip-qa-checklist.md](../templates/clip-qa-checklist.md), [provenance-log.md, section 3](../templates/provenance-log.md#3-download-check-log-one-line-per-downloaded-file).

```bash
python tools/check_downloads.py --root <project> --shotlist shots/shot-list.csv --audio expect
python tools/check_downloads.py --root <project> --need gen --no-previews --strict    # exit 1 on any problem
```

- Minimum length is `dur_s - insert_s` by default; `--need gen` uses `gen_s`. `--audio expect|forbid|any`.
- Tool, cost, job and time come from `gens/log.jsonl`; a clip with no log line is flagged.
- Writes `review/downloads.jsonl` (the provenance-log section 3 fields, SHA-256 as `checksum`; rewritten each run),
  `review/DOWNLOADS.md` and `review/previews/<SHOT>/<take>.jpg`. Never touches the log or the clips.

### check_clip.py: automated QA of one generated clip

Run it on every clip before a human watches it. It reports length, resolution and frame rate, shows what was
actually said next to the expected line, and gives a one-look picture of the motion. It does not pass or fail
a clip: a human or the agent compares the report with the shot card.

Deps: ffmpeg, ffprobe, Pillow; faster-whisper (optional). Docs: [04 Video](../docs/04-video-generation.md), [clip-qa-checklist.md](../templates/clip-qa-checklist.md).

```bash
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --expected "The ferry leaves at six."
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --no-transcribe          # fast: sheet + facts only
python tools/check_clip.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --offline --model large-v3 --vad-threshold 0.2
```

Writes `<clip>.sheet.jpg` (one tile per second, labelled `0-1s`, `1-2s`, ...) and `<clip>.check.json`
(duration, size, fps, transcript segments, expected line, and a 0-1 word-match score).
It does not check the file name, the aspect-ratio tolerance, the audio track or a checksum; `check_downloads.py`
does that for a whole batch.

- The word-match score is rough: a synthetic test line "The ferry leaves at six." came back as
  "The fairy leaves at 6." and scored 0.6. Read the transcript; use the score only to sort clips for attention.
- A lower VAD threshold (0.2 instead of faster-whisper's 0.5) keeps quiet and off-screen lines from being dropped.
- `--offline` uses only cached models (no network). Transcription on CPU with `large-v3` is slow; when a human
  listens to every clip anyway, `--no-transcribe` keeps the check fast.
- The per-second sheets are also useful later for writing music cues: they show pace and action without playback.

### export_clips.py: approved clips into one edit folder

Copies every approved clip from the board into one folder, numbered in film order
(`edit/clips/<NN>_<SHOT>_<CARD>.mp4`), and writes `LIST.md`: clip length, seconds used in the film
(`dur_s - insert_s`), title and card, then the generated shots that have no approved clip yet. Safe to re-run.

Deps: Python only; ffprobe optional (real clip lengths). Docs: [06 Edit and delivery](../docs/06-edit-and-delivery.md).

```bash
python tools/export_clips.py --root <project> --queue review/queue.json --shotlist shots/shot-list.csv --out edit/clips
python tools/export_clips.py --root <project> --round "video round 1"
```

### variant_sheet.py: "A, B or C?" with the picture in front of the human

One lettered sheet of the generated variants in `gens/<ASSET>/`; each tile carries its file name (and so the model).
Writes a legend file next to the sheet.

Deps: Pillow. Docs: [03 Images and characters](../docs/03-images-and-characters.md), [02 Review loop](../docs/02-review-loop.md).

```bash
python tools/variant_sheet.py review/sheets/F-SH05.jpg F-SH05 --gens <project>/gens
python tools/variant_sheet.py review/sheets/anchors.jpg MARA-1 TOMAS-1 --gens <project>/gens --cols 4
```

---

## Planning and script

### build_script.py: the script as data

Turns one script JSON (`story/script.json`) into the shot list CSV, the script cards and the video prompts
(Seedance 2.5 timed, plus a 2.0 First/Then/Finally fallback), and fails when the layers disagree: a line quoted in a
title must appear word for word in `lines`; beats start at 0, run without gaps and end exactly at `gen_s`;
`gen_s >= dur_s` in whole seconds; speakers, face refs, cue shots and tracks must exist; kinds must be AI, REAL,
HYB, STILL or CARD. Exit 1 on any failure.

Deps: Python only. Example input: [`examples/pipeline/script.json`](examples/pipeline/script.json) (the same 23
shots as `examples/shotlist.csv`). Docs: [06, section 2](../docs/06-edit-and-delivery.md#2-script-as-data-one-source-of-truth), [video-prompts.md](../templates/video-prompts.md).

```bash
python tools/build_script.py --root <project> --script story/script.json   # writes shots/shot-list.csv, shots/script_cards.md, prompts/video_prompts.md + .json
python tools/shotlist_check.py <project>/shots/shot-list.csv --cards <project>/shots/script_cards.md --config <project>/shots/shotlist_config.json
```

The script JSON is the interchange file for the edit tools: `build_animatic`, `build_previz`, `build_roughcut`,
`build_temp_score` and `build_text_layer` read it, and shot starts flow through `timeline.json`. None of the tools
imports another; each is a standalone CLI.

### shotlist_check.py: time and validate the shot list

```bash
python tools/shotlist_check.py tools/examples/shotlist.csv \
  --config tools/examples/shotlist_config.json --cards tools/examples/script_cards.md
```

Deps: Python only. Docs: [06, section 2](../docs/06-edit-and-delivery.md#2-script-as-data-one-source-of-truth), [shot-list.csv](../templates/shot-list.csv).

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
Prompts generated by `build_script.py` carry the script's lines by construction; for hand-written prompts it is part
of the static prompt check in [04 Video generation](../docs/04-video-generation.md), done by the agent reading the
prompt files.

On [templates/shot-list.csv](../templates/shot-list.csv) (an 8-row excerpt) the runtime and shot-count checks fail
by design; every per-shot check passes.
Exit code 1 if any check fails, so an agent can run it after every change.

### make_logline_test.py: a blind logline test

Builds a blind test from a JSON of 2-6 ideas: two versions of the message (the second moves the last idea to the
top) and a separate `ANSWER_KEY.md` with the position table, who gets which version, and blank answer tables. The
concept letters appear only in the key.

Deps: Python only; python-docx optional (`--docx`). Docs: [01 Story development](../docs/01-story-development.md), [logline-test-kit.md](../templates/logline-test-kit.md).

```bash
python tools/make_logline_test.py <project>/story/loglines.json --out <project>/story/logline_test
python tools/make_logline_test.py <project>/story/loglines.json --out <project>/story/logline_test --docx
```

Input: `{"film": "about 5 minutes, ...", "ideas": {"A": "...", "B": "...", "C": "..."}, "questions": [optional]}`.

### project_index.py: a map of the project for agents

Writes a YAML (or JSON) index of a project folder: text files one by one (path, bytes, lines, title), media and bulk
folders summarized per directory (count, bytes, extensions). A new session or a subagent reads the map instead of
the whole tree. Only the root folder's name is written, never its absolute path.

Deps: Python only; PyYAML for YAML output (JSON without it, or with `--json`). Docs: [08 Working with AI agents](../docs/08-working-with-ai-agents.md).

```bash
python tools/project_index.py <project> --out <project>/FILE_INDEX.yaml
python tools/project_index.py <project> --out index.yaml --also-summarize archive/ --classification notes/classification.json
```

By default it summarizes the bulk folders of the AGENTS.md layout (`gens/ clips/ frames/ refs/ review/backup/
review/inbox/ edit/_build/`); `--summarize` replaces that list, `--also-summarize` adds to it.

---

## Previews and cuts

The builders follow the staged pipeline of [06, section 1](../docs/06-edit-and-delivery.md#1-the-staged-pipeline)
and share one source order per shot: accepted clip, real video, approved frame, still photo, reference photo, slate.
Frames and clips are found at the AGENTS.md paths (`frames/<SHOT>/<SHOT>_frame_APPROVED.png`,
`frames/<SHOT>/<SHOT>_clip_APPROVED.mp4`). `build_animatic`, `build_previz`, `build_roughcut` and `build_temp_score`
take `--root <project>`; `build_plates` and `beatmap` take plain paths; `range_server --root` is the folder it serves.
Rebuild when the human asks, not after every clip.

### build_plates.py: photomatic plates

16:9 plates, each photo fitted over a blurred, darkened copy of itself (blur 40, brightness 0.45); small photos are
enlarged to full height. Optional crop and push-in focus point per shot go into `plates.json`. Blur non-consenting
faces first (`blur_faces.py`, `mask_regions.py`); this tool does not.

Deps: Pillow. Docs: [06, section 1](../docs/06-edit-and-delivery.md#1-the-staged-pipeline), [03](../docs/03-images-and-characters.md).

```bash
python tools/build_plates.py --src <project>/refs/harbour --out <project>/edit/plates
python tools/build_plates.py --spec <project>/edit/plates.csv --out <project>/edit/plates     # shot_id,file,crop,focus
```

### build_animatic.py: browser animatic

Writes `edit/animatic/index.html` and `shots.js`. Each shot shows the best picture that exists (with its planned
camera move on a still), timed beats, stamps, cards, subtitles, scratch voices (speechSynthesis or the line's
recording) and music cues ducked under speech; a side panel shows the shot's video prompts. Approve the preview
before paying for the clip.

Deps: Python only, plus a browser. Docs: [06, section 1](../docs/06-edit-and-delivery.md#1-the-staged-pipeline).

```bash
python tools/build_animatic.py --root <project>                 # edit/animatic/index.html + shots.js
python tools/build_animatic.py --root <project> --serve 8770    # then open http://127.0.0.1:8770/edit/animatic/index.html
```

`--serve` starts its own Range-aware server on 127.0.0.1 (206 Partial Content), so video seeking works; the page
also re-sets `currentTime` after `loadedmetadata`.

### build_previz.py: previz video

One normalised segment per shot, joined into an mp4 the human can watch on a phone. Burns in a status label, timed
beats, stamps, cards and subtitles with drawtext. Optional scratch voices: Windows SAPI through PowerShell SSML,
`say` on macOS, or espeak; a line with a recording uses the recording. Writes its own `timeline.json`. Use it for
comprehension tests ([01](../docs/01-story-development.md)).

Deps: ffmpeg, ffprobe, a TTF font (`--font`, or a common system font). Docs: [06, section 1](../docs/06-edit-and-delivery.md#1-the-staged-pipeline).

```bash
python tools/build_previz.py --root <project> --tts auto --small
python tools/build_previz.py --root <project> --only SH05,SH07                  # rebuild two shots, reuse the rest
```

### build_roughcut.py: rough cut and edit data

One segment per shot in one format (default 1280x720, 30 fps, yuv420p, libx264 CRF 18, AAC 48 kHz stereo, a silent
track where the source has none), joined with `-c copy`. Approved clips keep their own sound; frames get a slow push
over a blurred copy (supersampled 2x); a shot with an `insert` gets the real footage laid over the given seconds.
Cards are blank unless `--card-text`. Writes `timeline.json`, `EDL.md` (ends with `Total: N s`), `<name>.cuts.txt`
and `<name>.en.srt` with **estimated** line times (`build_text_layer.py` writes the cleaned one).

Deps: ffmpeg, ffprobe; optionally a font for slates. Docs: [06, section 3](../docs/06-edit-and-delivery.md#3-the-ffmpeg-builder), [edit-data-formats.md](../templates/edit-data-formats.md).

```bash
python tools/build_roughcut.py --root <project> --small
python tools/build_roughcut.py --root <project> --only SH05 --card-text
```

`--only` and `--reuse` rebuild single shots; `--no-video` writes only the data files.

### build_temp_score.py: music under the cut

Places your music files on cues anchored to shot IDs (cue-sheet CSV via `--cues`, or the `cues` in `script.json`
via `--script`). Each cue fades in and out and gets its own gain; the music bus is levelled (loudnorm -24 LUFS),
resampled to 48 kHz and ducked under the cut's own sound with sidechaincompress (threshold 0.015, ratio 10, attack
15, release 450). `--dialogue-gain SH05=6` lifts a quiet line. Writes the mix plus a `.cues.md` cue sheet; `--bed`
also writes the music alone. Not loudness-mastered: use `master_loudness.py` for that.

Deps: ffmpeg, ffprobe. Docs: [05 Music and sound](../docs/05-music-and-sound.md), [music-cue-sheet.md](../templates/music-cue-sheet.md).

```bash
python tools/build_temp_score.py --root <project> --cut edit/roughcut/roughcut.mp4 --timeline edit/roughcut/timeline.json --script story/script.json
python tools/build_temp_score.py --root <project> --cues music/cues.csv --music-dir music --dialogue-gain SH05=6 --small
```

### beatmap.py: cut to the music

```bash
python tools/beatmap.py music --out music/beatmap.json
python tools/beatmap.py music/cue_M3.wav --beats-per-bar 3
```

Deps: numpy, librosa. Docs: [05 Music and sound](../docs/05-music-and-sound.md).

Prints BPM, bar count, first downbeat, section changes and the loudest bar of each track, and writes a JSON with
beat and downbeat times and a 0.5 s energy curve. Use downbeats as candidate cut points and section changes
for scene transitions. Beat tracking is a suggestion: on rubato or ambient scores, check by ear.

### range_server.py: serve previews so video can seek

A static file server that answers HTTP Range requests (206), so an HTML animatic or cut preview can seek;
`python -m http.server` cannot. Handles `bytes=a-b`, `bytes=a-`, suffix `bytes=-N`, and 416; sends
`Cache-Control: no-cache` so a re-rendered file is not served stale. Binds 127.0.0.1.

Deps: Python only. Docs: [06, section 1](../docs/06-edit-and-delivery.md#1-the-staged-pipeline).

```bash
python tools/range_server.py --root <project>/edit --port 8770
```

---

## Video, audio and media utilities

### convert_media.py: phone photos and videos into editable formats

HEIC to JPEG (rotated upright from EXIF, orientation tag reset, quality 92, ICC and EXIF kept) and phone MOV/HEVC to
H.264 MP4 (short side capped at 1080, never upscaled, AAC 192k). `--encoder auto` tries Intel Quick Sync and falls
back to libx264 CRF 20. Resumable: existing outputs are skipped. Writes `<dst>/jpg/`, `<dst>/mp4/`, `convert_log.json`.

Deps: Pillow + pillow-heif (images), ffmpeg (videos). Docs: [03](../docs/03-images-and-characters.md), [06](../docs/06-edit-and-delivery.md).

```bash
python tools/convert_media.py <project>/refs/phone_dump <project>/refs/phone_converted
python tools/convert_media.py <project>/refs/phone_dump <project>/refs/phone_converted --videos --encoder x264 --limit 5
```

### normalize_clips.py: same format, same loudness for real clips

Brings real clips to one picture format (default 1280x720, 30 fps, fill and centre-crop) and one loudness (-20 LUFS,
-2 dBTP, LRA 11), so no clip jumps out of the animatic or rough cut. A clip without audio gets a silent track. Clip
spec `PATH@START+DUR` cuts in seconds. The delivery level is set later by `master_loudness.py`.

Deps: ffmpeg, ffprobe. Docs: [06, section 3](../docs/06-edit-and-delivery.md#3-the-ffmpeg-builder).

```bash
python tools/normalize_clips.py refs/harbour_walk.mp4@3+5 refs/kitchen_tap.mov --out-dir edit/real_norm
python tools/normalize_clips.py edit/real/harbour.mp4 edit/real/lamp_room.mp4 --size 1920x1080 --fps 25 --lufs -23
```

### best_window.py: the usable seconds of a handheld clip

Finds the sharpest, steadiest window of a real clip (Laplacian sharpness minus 0.5 x motion, about 5 samples per
second), crops it to the film's frame and exports it, plus a 4-frame strip for a quick human check. Uses the
displayed size, so phone clips with a rotation tag crop correctly.

Deps: opencv-python, numpy, ffmpeg, ffprobe. Docs: [06 Edit and delivery](../docs/06-edit-and-delivery.md).

```bash
python tools/best_window.py refs/harbour_walk.mp4 edit/real/SH02_harbour.mp4 --dur 6
python tools/best_window.py refs/phone_portrait.mov edit/real/SH11_hands.mp4 --dur 4 --crop-y 0.6 --audio
```

### upscale.py: Real-ESRGAN on the CPU

Enlarges small reference photos or approved keyframes x2/x4 locally (no upload, no credits). Tiled with a 16 px
overlap, so no seams; lower `--tile` uses less RAM. Output `<stem>_x<scale>.png`; existing outputs are skipped.
For the film's own 720p-to-1080p step we used ffmpeg Lanczos instead (`master_loudness.py --height`).

Deps: torch, spandrel, numpy, Pillow; huggingface_hub unless `--weights` is given. Docs: [03](../docs/03-images-and-characters.md), [06, section 4](../docs/06-edit-and-delivery.md#4-encoding-settings).

```bash
python tools/upscale.py refs/tomas_old_photo.jpg refs/upscaled
python tools/upscale.py frames/SH05 refs/upscaled --scale 2 --tile 192
```

### extract_audio.py: audio for transcription

Pulls the audio of videos to WAV, by default 16 kHz mono 16-bit (what Whisper uses internally).

Deps: ffmpeg. Docs: [06, section 6](../docs/06-edit-and-delivery.md#6-subtitle-timing).

```bash
python tools/extract_audio.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --out-dir edit/audio
python tools/extract_audio.py edit/cut_v3.mp4 --rate 48000 --channels 2
```

---

## Speech, subtitles and text

The word-timing route for subtitles: `transcribe.py` (word times) -> `align_lines.py` (known lines to those times)
-> `build_subs.py` (SRT + ASS + review sheet) -> `burn_subs.py`. For the whole text layer of the film (stamps, name
cards, captions, cards and subtitles) use `build_text_layer.py`. Both split a subtitle into two balanced lines above
48 characters (`--split-at`), as [06, section 6](../docs/06-edit-and-delivery.md#6-subtitle-timing) documents.

### transcribe.py: offline transcription with word timestamps

One file or a whole folder, with faster-whisper. Writes `<out-dir>/<stem>.words.json` per file (segments plus words
`{w, s, e, p}`) and, for a folder, `transcripts.md`. Files with a JSON are skipped unless `--force`.

Deps: faster-whisper (decodes video itself; ffmpeg not needed). Docs: [06, section 6](../docs/06-edit-and-delivery.md#6-subtitle-timing), [04](../docs/04-video-generation.md).

```bash
python tools/transcribe.py clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4 --out-dir edit/words --language en --vad --offline
python tools/transcribe.py music/M3.wav --out-dir edit/words --prompt-file music/M3_lines.txt --no-speech-threshold 0.9
```

- `--vad --vad-threshold 0.2` for speech: at the library default of 0.5 a quiet off-screen line was dropped. VAD is
  off by default, for sung material.
- Pass the known text with `--prompt` or `--prompt-file` (section tags such as `[Verse]` are removed).
  `condition_on_previous_text` is off. `--offline` uses cached models only.
- `a.mp4` and `a.wav` in the same folder write the same JSON; the second is reported as cached.

### align_lines.py: time known lines to the words Whisper heard

Character-level difflib matching of script lines or lyrics to a `.words.json`. Each line gets `start`, `end`,
`coverage` and a label: `high` (coverage >= 0.75), `low` (lower, or interpolated), `manual` (from an override).
Lines under 0.35 coverage are spread between their timed neighbours. `--offset` moves one clip's times onto the
film timeline.

Deps: Python only. Docs: [06, section 6](../docs/06-edit-and-delivery.md#6-subtitle-timing), [edit-data-formats.md](../templates/edit-data-formats.md).

```bash
python tools/align_lines.py edit/lines_SH05.txt edit/words/SH05-take1.words.json --out edit/SH05.timed.json --offset 39.0
python tools/align_lines.py edit/lines.json edit/words/film.words.json --out edit/film.timed.json --overrides edit/overrides.json
```

Keep the overrides file (`{"2": [43.5, 44.0]}`, or `--override 2=43.5,44.0`) next to the run instructions so the
next run reproduces it.

### build_subs.py: subtitles only, from timed lines

Builds an SRT, a styled ASS (PlayRes 1920x1080, the style table of
[06, section 5](../docs/06-edit-and-delivery.md#5-all-on-screen-text-as-one-subtitle-layer)) and a Markdown review
sheet from timed lines. Rules, all adjustable: lead 0.15 s and tail 0.6 s (sung lines; about 0.3 s suits speech),
1.3-10 s on screen, each cue ends 0.08 s before the next, gaps under 0.7 s bridged, two balanced lines above 48
characters, a warning for any line over 42 characters. Problems left after the fixes (overlaps, short cues, long
lines, low-confidence timing) are listed, not hidden.

Deps: Python only. Docs: [06, sections 5-6](../docs/06-edit-and-delivery.md#6-subtitle-timing).

```bash
python tools/build_subs.py edit/film.timed.json --srt delivery/film.srt --ass edit/film.ass --sheet edit/subs_review.md
python tools/build_subs.py edit/film.timed.json --srt delivery/film.srt --lead 0.1 --tail 0.3
```

### build_text_layer.py: all on-screen text in one ASS file

Turns the script's stamps, two-line name cards, captions, cards (title, disclosure, end, credits) and spoken-line
subtitles into one `.ass` file, timed from `timeline.json`. Styles Sub, Stamp, Name, Caption, Card, Disc, End and
Credits, each event with its own fade. Subtitle hygiene: at most 2 lines, split above 48 characters, 1.2-10 s on
screen, 0.08 s before the next, gaps under 0.7 s bridged. Measured times in a line's `"sub": [from, to]` override
the estimate. Also writes `<name>.en.srt` and `text_review.md` (one review sheet, overlaps flagged);
`--check-video` renders one frame per text kind at 1080p, tiled.

Deps: Python only; `--check-video` needs ffmpeg with libass. Docs: [06, section 5](../docs/06-edit-and-delivery.md#5-all-on-screen-text-as-one-subtitle-layer).

```bash
python tools/build_text_layer.py --root <project> --script story/script.json --timeline edit/roughcut/timeline.json --out edit/text --check-video edit/roughcut/roughcut.mp4
# burn while mastering: run from the text folder and pass a relative name (Windows ass-filter path trap)
cd <project>/edit/text && python <repo>/tools/master_loudness.py ../roughcut/roughcut_tempscore.mp4 --out film_1080p.mp4 --height 1080 --vf "ass=film.ass"
```

### burn_subs.py: burn subtitles for delivery

Burns `.ass` or `.srt` subtitles into the final cut: libx264 CRF 17, preset slow, yuv420p, BT.709 tags, audio
stream-copied, faststart. Copies the subtitle file to a temp folder under an ASCII name and runs ffmpeg there, so
drive colons and non-ASCII paths do not break libass. `--test START DUR` renders an excerpt with the cues kept in
sync.

Deps: ffmpeg with libass. Docs: [06, sections 4-5](../docs/06-edit-and-delivery.md#4-encoding-settings).

```bash
python tools/burn_subs.py edit/cut_v3.mp4 edit/cut_v3.en.ass --out delivery/film_en.mp4
python tools/burn_subs.py edit/cut_v3.mp4 edit/cut_v3.en.ass --out edit/test_burn.mp4 --test 25 20
```

---

## Archives and photos

### ocr_docs.py: OCR for scans and PDFs

One `.txt` per document plus `ocr_summary.tsv` (group, file, method, pages, chars, first line). A PDF text layer of
80+ characters is used as it is; scanned PDFs are rendered (`--dpi 200`) and OCR'd up to `--max-pages 6`. OCR text
is a lead: check it against the image before a fact goes into `story/facts.md`.

Deps: Tesseract (on PATH or `--tesseract`, with language packs for `--lang`); PyMuPDF for PDFs. Docs: [01](../docs/01-story-development.md), [archive-mining-prompts.md](../templates/archive-mining-prompts.md).

```bash
python tools/ocr_docs.py archive/letters archive/programmes --out archive/text
python tools/ocr_docs.py archive/letters --out archive/text --lang eng+fra --dpi 300 --max-pages 20
```

### photo_catalog.py: caption and search a photo archive

`caption` writes a JSON catalogue with a small local vision-language model (default
`HuggingFaceTB/SmolVLM2-500M-Video-Instruct`; resumable, checkpointed); `build` loads catalogues into SQLite with
FTS5; `search` queries it. Captions describe what is visible; names and places go in the `notes` table, never taken
from the model. EXIF GPS is stored only with `--keep-gps`.

Deps: `caption`: Pillow, torch, transformers and a cached model; `build`/`search`: Python only. Docs: [03](../docs/03-images-and-characters.md), [01](../docs/01-story-development.md).

```bash
python tools/photo_catalog.py caption refs/archive refs/archive_captions.json --limit 20 --offline
python tools/photo_catalog.py build refs/archive_captions.json --db refs/photos.sqlite
python tools/photo_catalog.py search "harbour AND dawn" --db refs/photos.sqlite
```

### make_contact.py: numbered sheets of a large photo folder

Numbered (or `--letters`) contact sheets in a fixed grid of up to hundreds per sheet, plus a TSV index (label, sheet,
file). Show the sheet whenever you ask the human about a label.

Deps: Pillow. Docs: [03](../docs/03-images-and-characters.md), [01](../docs/01-story-development.md).

```bash
python tools/make_contact.py refs/archive review/sheets/archive --per 100 --cols 10
python tools/make_contact.py refs/harbour_shoot review/sheets/harbour --letters --per 12 --cols 4
```

### contact_sheets.py: see a folder of photos and videos at a glance

```bash
python tools/contact_sheets.py shoot/day1 sheets/day1 --cols 4 --per-sheet 12 --frames-per-video 3
```

Deps: Pillow; ffmpeg/ffprobe for videos. Docs: [03](../docs/03-images-and-characters.md), [08](../docs/08-working-with-ai-agents.md).

Photos become tiles labelled with their file names; each video becomes several tiles labelled `name @time/duration`.
Use the labels when you ask a human about images: "which of A, B, C" with the picture in front of them,
never "frame #12".

### make_picker.py: let the human tag photos and videos offline

An offline HTML page (no server) to tag photos and videos Use / Ref / Avoid with notes (keys 1, 2, 3, 0); an
"Export JSON" button hands the choices back. `--captions` shows captions, `--preset` pre-fills suggested tags,
`--proxy` makes 720p previews of HEVC phone footage. Links to originals are relative.

Deps: Pillow; ffmpeg and ffprobe for videos. Docs: [03](../docs/03-images-and-characters.md), [06](../docs/06-edit-and-delivery.md).

```bash
python tools/make_picker.py --src refs/harbour_shoot --out review/picker/harbour.html --title "Harbour shoot"
python tools/make_picker.py --src refs/archive --out review/picker/archive.html --captions refs/captions.json --preset review/picker/suggested.json --proxy
```

### blur_faces.py: keep consenting faces, blur everyone else

Before real photos go to an AI service, onto a shared board or into the film, keep only the faces of people who
signed a consent form recognisable. Detects faces with YuNet, recognises enrolled people with SFace (cosine >= 0.363,
the published threshold), and blurs every other face. Never overwrites originals (`<stem>_masked.jpg`).

Deps: opencv-python, numpy, Pillow; huggingface_hub to fetch the two small OpenCV models once (or `--detector` /
`--recognizer`). Docs: [07, section 9](../docs/07-provenance-consent-rules.md#9-privacy-strangers-faces), [03](../docs/03-images-and-characters.md).

```bash
python tools/blur_faces.py enroll --person MARA refs/mara/solo_*.jpg --person TOMAS refs/tomas/solo_*.jpg
python tools/blur_faces.py scan refs/harbour_day --apply --out-dir refs/harbour_day_masked
python tools/blur_faces.py one refs/ferry_crowd.jpg refs/ferry_crowd_masked.jpg
```

Look at every result: a face the detector misses (profile, tiny, covered) is not blurred; fix it with
`mask_regions.py`. `--out-dir` receives only images that had a stranger.

### mask_regions.py: blur chosen rectangles

Soft, feathered blur of rectangles you name (bystanders the detector missed, number plates, screens, logos). Rounded
corners and a feathered edge avoid a hard "censor box" that image models tend to copy as an object.

Deps: Pillow. Docs: [07, section 9](../docs/07-provenance-consent-rules.md#9-privacy-strangers-faces), [03](../docs/03-images-and-characters.md).

```bash
python tools/mask_regions.py refs/harbour_plate.jpg refs/harbour_plate_masked.jpg 820,310,990,560
python tools/mask_regions.py in.png out.png 10,10,200,120 400,50,520,300 --blur 40 --feather 15
```

---

## Provenance and QC

### provenance.py: who made every approved file

AI film contests often require keeping prompts and generation history and an AI disclosure (read your own
contest's terms; they differ). Rebuilding that at the end is painful; logging from day one (`save_generation.py`)
and running this script makes it a table.

Deps: Python only. Docs: [07, section 4](../docs/07-provenance-consent-rules.md#4-rebuild-the-provenance-table), [provenance-log.md](../templates/provenance-log.md).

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
using the review board cards. (The sample run writes `out/` into `tools/examples/provenance`; delete it afterwards,
or copy the examples elsewhere first.)

### qc_render.py: check a render before anyone watches it

Probes a rendered file, fails on wrong resolution, missing audio or a duration change against its source, and grabs
frames at subtitle cue midpoints (printed with the cue text). Exit code 1 on any failed check.

Deps: ffmpeg, ffprobe. Docs: [06, section 8](../docs/06-edit-and-delivery.md#8-clip-check-qc-and-delivery).

```bash
python tools/qc_render.py delivery/film_en.mp4 --source edit/cut_v3.mp4 --srt edit/cut_v3.en.srt
python tools/qc_render.py delivery/film_720p.mp4 --min-width 1280 --min-height 720 --frames 12
```

### master_loudness.py: the last step

```bash
python tools/master_loudness.py cut_with_mix.mp4 --out film_720p.mp4
python tools/master_loudness.py cut_with_mix.mp4 --out film_1080p.mp4 --height 1080 --vf "ass=texts.ass" --fps 30
python tools/master_loudness.py film_1080p.mp4 --qc-only --report qc.json
```

Deps: ffmpeg, ffprobe. Docs: [06, sections 4 and 8](../docs/06-edit-and-delivery.md#4-encoding-settings), [05](../docs/05-music-and-sound.md).

- Pass 1 measures loudness; pass 2 applies it in linear mode (no pumping). Defaults: -14 LUFS integrated,
  -1.5 dBTP true peak. Check the delivery spec of your contest or platform and change `--target-i` / `--true-peak`.
- `--height` upscales with Lanczos plus light sharpening; `--vf` adds any filter after scaling, typically burning
  an `.ass` text layer (titles, subtitles, credits) so all on-screen text is drawn at full resolution.
- QC reports integrated loudness, true peak, black stretches (default > 1 s) and frozen picture (default > 4 s).
  Fades and held cards will show up there; check each one rather than treating them as errors.

---

## Overlaps: which tool when

| Tools | They overlap in | Use |
|---|---|---|
| `range_server.py`, `build_animatic.py --serve`, `review_server.py` | all three serve video with HTTP Range (206) on 127.0.0.1 | `review_server` for the board; `build_animatic --serve` for the animatic it just built; `range_server` for any other folder of HTML and media |
| `build_subs.py`, `build_text_layer.py`, `build_roughcut.py` | all write subtitles | `build_text_layer` for the film's whole text layer from the script; `build_subs` for subtitles only from timed lines (one clip, lyrics, a translation); the rough cut's `.srt` has estimated times, for review only. The two style tables share style names, but a few numbers differ (margins, End size, Caption box), and so does the minimum time on screen (1.3 s vs 1.2 s) |
| `burn_subs.py`, `master_loudness.py --vf "ass=..."` | both burn an `.ass` file | `master_loudness` when you master anyway (text drawn after the upscale); `burn_subs` when the mix is final and you only add subtitles (audio is copied) |
| `qc_render.py`, `master_loudness.py --qc-only` | both check a final file | run both: `qc_render` checks format, duration and subtitle frames; `--qc-only` checks loudness, black and frozen stretches |
| `contact_sheets.py`, `make_contact.py`, `variant_sheet.py` | all make labelled sheets | `contact_sheets` for a mixed folder of photos and videos; `make_contact` for hundreds of photos with a TSV index; `variant_sheet` for "A, B or C?" across the generated variants of one asset |
| `check_downloads.py`, `check_clip.py` | both check generated clips | `check_downloads` for a batch against the shot list and the log; `check_clip` for one clip's motion sheet and spoken line |
| `normalize_clips.py`, `build_roughcut.py` | both normalise format and audio | `normalize_clips` for real clips before they go into the animatic or cut; the rough cut normalises its own segments |

---

## Not included, and why

Everything in the project pipeline that could be made generic is above. These parts were left out:

| Not included | What it did | Why | Where the method is described |
|---|---|---|---|
| Uploaders and downloaders for a generation platform | Built per-platform upload folders, sent reference files to one platform's upload links, turned its job lists into downloads, and a step-by-step guide page for one music service; one mode let the agent record a keep itself | Tied to one vendor account and its API; a delegated keep removes the human's verdict | [AGENTS.md, section 5](../AGENTS.md#5-how-one-generation-flows); `save_generation.py` takes the downloaded file or a plain URL |
| Shoot-day and family documents | Printable consent forms, a shoot-day plan and a reader's version of the script for the people involved (.docx) | Personal and specific to one film | [consent-form.md](../templates/consent-form.md), [07](../docs/07-provenance-consent-rules.md) |
| Third-party song mappings | Settings for subtitling specific published songs | Third-party material | [05 Music and sound](../docs/05-music-and-sound.md) |
| Voice-activity-span subtitle timing | Timed each cue to the speech spans a voice-activity detector found in each kept clip, kept the script text, and made a listening sheet (one 4-second snippet per line) | Not rebuilt as a tool yet; the word-timing route (`transcribe.py` -> `align_lines.py` -> `build_subs.py`) covers most cases | [06, section 6](../docs/06-edit-and-delivery.md#6-subtitle-timing) |
| Per-film effects and special cases | Snow and screen-glow effects in the player, an official intro clip, hand-made crops and joins for single shots | Specific to one film; the generic equivalents are the script's `insert`, `media_in` and per-line `audio` fields | [06](../docs/06-edit-and-delivery.md) |
