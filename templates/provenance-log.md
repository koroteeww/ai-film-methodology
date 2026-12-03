# Provenance log (generation log, download log, provenance table, AI-share table)

**Use it when** you start generating anything, on day one. Every generation is logged as it happens; a script later rebuilds a provenance table of every approved frame and clip, and the AI-share table for the disclosure.

Related: [07 Provenance, consent, rules](../docs/07-provenance-consent-rules.md) · [ai-disclosure.md](ai-disclosure.md) · [clip-qa-checklist.md](clip-qa-checklist.md)

Many AI film contests require you to keep prompts and generation history and to disclose AI use. Check your contest's own terms; the point here is to be able to answer any provenance question in minutes.

---

## 1. File naming and sidecars (blank)

```text
gens/<SHOT ID>/<ASSET ID>__<MODEL>__<JOB8>.<ext>         generated image, never edited (JOB8 = first 8 characters of the job ID)
gens/<SHOT ID>/<ASSET ID>__<MODEL>__<JOB8>.txt           sidecar: the exact prompt + reference list
clips/<SHOT ID>/<SHOT ID>-take<N>__<MODEL>__<JOB8>.mp4   video download (the asset ID carries the take), one folder per shot
frames/<ID>/<ID>_frame_APPROVED.png              approved copy (a copy, not the original)
```

## 2. Generation log line (log.jsonl, append-only, one line per job)

```json
{"file": "<RELATIVE PATH>", "model": "<MODEL REQUESTED>", "reported": "<MODEL THE JOB REPORTS>", "job_id": "<PLATFORM JOB ID>", "time": "<ISO TIME>", "cost": 0, "prompt": "<FULL PROMPT, OR FILE#VERSION>", "refs": ["<REF FILE>"], "note": "", "id": "<ASSET ID>", "shot": "<SHOT ID>", "mode": "<image | i2v | t2v>", "res": "<RES>", "dur_s": 0, "result": "<ok | bad: REASON>", "used": false}
```

Fields read by [`tools/provenance.py`](../tools/provenance.py):

| Field | Required | Meaning | Alias also accepted |
|---|---|---|---|
| `file` | yes | generated original, relative to the project root | |
| `model` | yes | model you requested | |
| `reported` | no | model the job reports (can differ) | |
| `job_id` | no | platform job ID | |
| `time` | no | when the job ran | |
| `cost` | no | credits or money spent on the job | `credits` |
| `prompt` | no | full prompt, or a pointer such as `prompts_act1.md#v3` | `prompt_file` |
| `refs` | no | list of reference files or IDs uploaded | `inputs` |
| `note` | no | free text; used as the prompt cell if there is no prompt | |

The last fields of the line (`id`, `shot`, `mode`, `res`, `dur_s`, `result`, `used`) are for your own filtering; the script ignores them. Use the canonical names in new logs; the aliases exist so older logs still trace.

Human-friendly variant for a notebook:

```text
<DATE TIME> | <SHOT> | take<N> | <MODEL> <RES> <LEN> s | <CREDITS> | <JOB ID OR HISTORY LINK> | ok / bad: <REASON>
```

## 3. Download check log (one line per downloaded file)

Written by a download checker, which is **not included** in this repo (see [tools/README.md, "Not included"](../tools/README.md#not-included-and-why)); fill it by hand or with your own script.

```json
{"shot": "<SHOT ID>", "file": "<RELATIVE PATH>", "bytes": 0, "checksum": "<SHA-256 OF THE ORIGINAL>", "dur": 0.0, "w": 0, "h": 0, "fps": 0, "audio": false, "tool": "<MODEL>", "settings": "<RES, LEN, AUDIO>", "cost": 0, "gen_id": "<PLATFORM JOB ID>", "when": "<ISO TIME>", "note": ""}
```

## 4. Provenance table (rebuilt by a script, CSV + Markdown)

`tools/provenance.py` writes `PROVENANCE.csv` with exactly these columns:

```csv
shot,approved_file,source,model,reported,job,date,cost,refs,prompt
<SHOT ID>,<APPROVED FILE>,<GENERATED ORIGINAL FROM THE LOG>,<MODEL OR DISPLAY NAME>,<REPORTED MODEL>,<JOB ID>,<TIME>,<COST>,<REF; REF>,<PROMPT OR PROMPT FILE>
```

`shot` is the approved file's folder name (or the file-name prefix with `--shot-from prefix`); `source` is the log's `file`; `refs` are joined with `; `. An approved file the script cannot match to a log line keeps only `shot` and `approved_file`. `PROVENANCE.md` is a short table (Shot, Model, Job, Date, Approved file) that ends with a **Not traced to the log** list: find the source of each of those (real footage, edited files, a missing log line) and note it by hand before you submit.

## 5. AI-share table (computed from the edit timeline by seconds)

```markdown
| Category | Seconds | % of content | Counts as <REQUIRED MODEL> output? |
|---|---|---|---|
| <REQUIRED MODEL> clips | | | yes |
| Other video model clips | | | no / declare |
| AI stills (with camera move) | | | <PER RULES> |
| Hybrid tools (performance transfer etc.) | | | declare |
| Real footage | | | no |
| Titles and cards | | | excluded if opening/closing, <PER RULES> |
| **Total content** | | 100% | |

Audio by source: music <TOOL>, native model audio <S>, SFX <SOURCE + LICENCE>, real sound <S>.
```

---

## Filled example: "The Keeper's Daughter"

**Log lines:**

```json
{"file": "gens/SH03/F-SH03__nano-banana-pro__demo0011.png", "model": "nano-banana-pro", "reported": "nano-banana-pro", "job_id": "<job id from the platform>", "time": "2026-05-06T10:14:00", "cost": 6, "prompt": "prompts_act1.md#v3", "refs": ["MARA-1", "TOMAS-1", "MARA-C1", "SET-1"], "note": "approved on board, round 2", "id": "F-SH03", "shot": "SH03", "mode": "image", "res": "2k", "dur_s": 0, "result": "ok", "used": true}
{"file": "clips/SH03/SH03-take1__seedance-2.5__demo0012.mp4", "model": "seedance-2.5", "reported": "seedance-2.5", "job_id": "<job id from the platform>", "time": "2026-05-08T16:40:00", "cost": 70, "prompt": "prompts_video_act1.md#v2", "refs": ["F-SH03", "MARA-1", "mara_voice_sample_calm.wav"], "note": "redo 6-10 s only", "id": "V-SH03", "shot": "SH03", "mode": "i2v", "res": "720p", "dur_s": 10, "result": "bad: Tomas looks straight at Mara", "used": false}
```

**PROVENANCE.csv (two rows; the second approved file is real footage, so it is not in the log):**

```csv
shot,approved_file,source,model,reported,job,date,cost,refs,prompt
SH03,frames/SH03/SH03_frame_APPROVED.png,gens/SH03/F-SH03__nano-banana-pro__demo0011.png,Nano Banana Pro,nano-banana-pro,<job id>,2026-05-06T10:14:00,6,MARA-1; TOMAS-1; MARA-C1; SET-1,prompts_act1.md#v3
SH04,frames/SH04/SH04_waves_APPROVED.mp4,,,,,,,,
```

`PROVENANCE.md` then lists `frames/SH04/SH04_waves_APPROVED.mp4` under **Not traced to the log**; you note by hand that it is real footage (phone camera, 2026-05-04).

**AI-share table:**

| Category | Seconds | % | Counts as Seedance output? |
|---|---|---|---|
| Seedance 2.5 clips (34 shots) | 266 | 88.7% | yes |
| Seedance 2.0 fast clips (3 fallback shots) | 15 | 5.0% | yes |
| AI stills with camera move (SH05, SH30) | 9 | 3.0% | no (AI image, declared) |
| Real footage (SH04) | 4 | 1.3% | no |
| Title and end cards | 6 | 2.0% | excluded |
| **Total content** | **300** | **100%** | Seedance 93.7% |

Audio: music Suno (instrumental, 4 tracks); dialogue native Seedance 2.5 audio conditioned on the performer's consented voice sample; ambience native model audio; real sound 4 s (waves).

---

## Notes from use

1. **Start on day one.** Model in the file name, a sidecar .txt with the prompt, a JSONL log line and the platform's request file with the job ID, from the very first test. Reconstructing provenance later is slow and incomplete.
2. **Requested model and reported model can differ.** Log both. A platform may route a job to another version than the one you picked.
3. **Trace approved files by content hash.** Approved copies get renamed; the provenance script matched them back to the original generation by checksum, then joined prompts and references from request files and the review queue, and listed untraced items explicitly.
4. **Never touch the originals.** Do not re-save, re-encode, trim, crop or screenshot them; work on copies. Contests may ask for raw generations after submission, and platform results can expire in about a week, so download everything immediately, bad takes included.
5. **Compute shares from the timeline, not from memory.** When a contest requires a minimum share of one model's output, count seconds per source from the edit and keep a margin. A late swap of one shot can move the share by several points.
6. **Write to a temporary name, then rename.** Logs, checkpoints and renders written as `.part` or `.tmp` and renamed only on success never look finished when they are half-written.
