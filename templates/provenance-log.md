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

Written by [`tools/check_downloads.py`](../tools/README.md#check_downloadspy-check-every-downloaded-clip-against-the-plan) to `review/downloads.jsonl` (rewritten on every run; the SHA-256 goes in `checksum`), or fill it by hand.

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
| Category | Seconds | % of content | Counts toward any required share? |
|---|---|---|---|
| <MAIN VIDEO MODEL> clips | | | <PER RULES> |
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
{"file": "gens/SH05/F-SH05__nano-banana-pro__demo0011.png", "model": "nano-banana-pro", "reported": "nano-banana-pro", "job_id": "<job id from the platform>", "time": "2026-05-06T10:14:00", "cost": 2, "prompt": "prompts_act1.md#v3", "refs": ["MARA-1", "TOMAS-1", "MARA-C1", "SET-1"], "note": "approved on board, round 2", "id": "F-SH05", "shot": "SH05", "mode": "image", "res": "2k", "dur_s": 0, "result": "ok", "used": true}
{"file": "clips/SH05/SH05-take1__seedance-2.5__demo0012.mp4", "model": "seedance-2.5", "reported": "seedance-2.5", "job_id": "<job id from the platform>", "time": "2026-05-08T16:40:00", "cost": 105, "prompt": "prompts_video_act1.md#v2", "refs": ["F-SH05", "MARA-1", "mara_voice_sample_calm.wav"], "note": "retake card: change 8-15 s only", "id": "V-SH05", "shot": "SH05", "mode": "i2v", "res": "720p", "dur_s": 15, "result": "bad: Tomas turns to face Mara", "used": false}
```

**PROVENANCE.csv (two rows; the second approved file is real footage, so it is not in the log):**

```csv
shot,approved_file,source,model,reported,job,date,cost,refs,prompt
SH05,frames/SH05/SH05_frame_APPROVED.png,gens/SH05/F-SH05__nano-banana-pro__demo0011.png,Nano Banana Pro,nano-banana-pro,<job id>,2026-05-06T10:14:00,2,MARA-1; TOMAS-1; MARA-C1; SET-1,prompts_act1.md#v3
SH02,frames/SH02/SH02_harbour_APPROVED.mp4,,,,,,,,
```

`PROVENANCE.md` then lists `frames/SH02/SH02_harbour_APPROVED.mp4` under **Not traced to the log**; you note by hand that it is real footage (phone camera, 2026-05-04).

**AI-share table:**

Same numbers as [docs/07, section 5](../docs/07-provenance-consent-rules.md#5-the-ai-share-table) (the 23-shot example in [tools/examples](../tools/examples/shotlist.csv)):

| Category | Seconds | % | Counts toward an AI-video share? |
|---|---|---|---|
| Seedance 2.5 clips (18 shots) | 231 | 82.5% | yes |
| Seedance 2.0 fast clip (SH06) | 6 | 2.1% | yes |
| Hybrid: real sea restyled by AI (SH12) | 8 | 2.9% | per rules; declared |
| Real footage (SH02; 4 s inside SH17) | 12 | 4.3% | no |
| Title, disclosure and credits cards (SH01, SH23) | 23 | 8.2% | per rules |
| **Total content** | **280** | **100%** | AI video incl. hybrid 87.5% |

Audio: music Suno (instrumental, 4 tracks); dialogue native Seedance 2.5 audio conditioned on the performer's consented voice sample; ambience native model audio; real sound 12 s (harbour and sea).

---

## Notes from use

1. **Start on day one.** Model in the file name, a sidecar .txt with the prompt, a JSONL line in `gens/log.jsonl`, a readable line in `gens/LOG.md` and the platform's request file with the job ID, from the very first test. Reconstructing provenance later is slow and incomplete.
2. **Requested model and reported model can differ.** Log both. A platform may route a job to another version than the one you picked.
3. **Trace approved files by content hash.** Approved copies get renamed; the provenance script matched them back to the original generation by checksum, then joined prompts and references from request files and the review queue, and listed untraced items explicitly.
4. **Never touch the originals.** Do not re-save, re-encode, trim, crop or screenshot them; work on copies. Contests may ask for raw generations after submission, and platform results can expire in about a week, so download everything immediately, bad takes included.
5. **Compute shares from the timeline, not from memory.** When a contest requires a minimum share of one model's output, count seconds per source from the edit and keep a margin. A late swap of one shot can move the share by several points.
6. **Write to a temporary name, then rename.** Logs, checkpoints and renders written as `.part` or `.tmp` and renamed only on success never look finished when they are half-written.
