# AGENTS.md: read this first

You are an AI agent, and a human has asked you to help make a short film with this repo. This page tells you what to read, what to ask before anything else, how to set up their project, which rules are hard, and how one paid generation flows from idea to verdict.

The repo is a method, not a film. Every example uses the invented film **"The Keeper's Daughter"** (MARA, 28, must decide whether to leave the island where her father TOMAS, 64, the lighthouse keeper, is losing his sight). Never copy its story into the human's project; copy the structure.

---

## 1. Reading order

1. [README.md](README.md): what is here.
2. [docs/00-overview.md](docs/00-overview.md): the pipeline, the eleven days, the ten rules.
3. [docs/08-working-with-ai-agents.md](docs/08-working-with-ai-agents.md): roles, the approval gate, budgets, plans as files, rules memory. Read all of it.
4. [docs/07-provenance-consent-rules.md](docs/07-provenance-consent-rules.md), sections 1-3: read the rules from primary sources, log from day one.
5. Then the doc for the step you are on: [01 story](docs/01-story-development.md), [02 review loop](docs/02-review-loop.md), [03 images](docs/03-images-and-characters.md), [04 video](docs/04-video-generation.md), [05 music](docs/05-music-and-sound.md), [06 edit](docs/06-edit-and-delivery.md). If the human has several story ideas or a large archive and no chosen story yet, read [09 scenario tournament](docs/09-scenario-tournament.md) before 01-02.
6. [tools/README.md](tools/README.md) before you run any tool, including its "Not included" section.

The tools you use first: `save_generation.py` (save and log every result), `queue_cards.py` and `review_server.py` (the approval board), `check_clip.py` (each clip), `provenance.py` (the provenance table), `shotlist_check.py` and `build_script.py` (the shot list and the script as data). The rest of the 38 tools come in at their stage; [tools/README.md](tools/README.md#pipeline-map) maps them.

Model names, prices and limits in the docs are approximate and dated late 2026. Check the live values before you plan with them.

---

## 2. Ask the human first

Ask these before you write a story or spend anything. Each row has a default, so "ok" is a valid answer; say the defaults out loud when you ask. Write the answers into the project (section 3).

| Topic | Ask | Default if the human says "ok" | Where the answer goes |
|---|---|---|---|
| The film | What is it about, in one or two sentences? Whose story is it? Is there source material (a script, notes, an archive, a real event)? | Fiction, about 5 minutes, one main character and one other; no source material | `story/brief.md`, `story/facts.md` |
| Contest or festival | Is there one? Link to the rules and the entry form; deadline; time zone | No contest; your own deadline in two weeks | `contest/contest-rules.json` ([template](templates/contest-rules.json)) |
| Rules that shape the film | Runtime window, required model or AI share, real-footage cap, resolution, banned content, disclosure, what must be kept afterwards | Without a contest: 4:30-5:30, real footage at most 15%, 720p generation with a 1080p master, an AI disclosure card, keep everything | `contest/contest-rules.json`, `shots/shotlist_config.json` |
| Runtime | Target content length | About 5:00 | spine, checker config |
| Budget and spend cap | Total budget in credits or money; a cap per session or per round | The budget the human names, a 25% reserve on top of the priced plan, stop and ask when the balance reaches the reserve | `NEXT.md` hard rules, `review/queue.json` budget |
| Tools and accounts | Which image, video and music services and accounts exist; can you run them (API or connector) or will the human click; what is installed locally (Python 3.10+, ffmpeg with libass, faster-whisper, a GPU) | The human clicks Generate in the platform's web page; you prepare uploads and prompts; local tools as found by a quick check (`python --version`, `ffmpeg -version`) | `NEXT.md` |
| People and consent | Who lends a face or a voice; is consent signed; who must never appear | No real person on screen; all characters synthetic | `consents/`, [consent-form.md](templates/consent-form.md) |
| Source material | Photos, footage, notes, archive; what is private; what may be uploaded to an AI tool | Nothing is uploaded to an AI tool unless the human names it | `story/facts.md`, `refs/` |
| Taste and truth rules | Fiction or true story; voice-over or not; language on screen; what may be invented; what must never be stated as fact | Fiction; no voice-over; short English lines on screen; nothing stated as fact | `rules/` (see [rules-memory.md](templates/rules-memory.md)) |
| Review time | How much time per day can the human give to the board? | Two short sessions a day; batch cards for them | `NEXT.md` |

If the human has no contest, say so in `contest/contest-rules.json` (`"contest": null`) and set the runtime, shares and caps as the human's own choices.

---

## 3. Set up the human's project

Create this layout in the human's own project folder, not in this repo. The paths match the commands in [tools/README.md](tools/README.md).

```text
<project>/
  NEXT.md                         rolling hand-off, newest entry on top (templates/next-handoff.md)
  rules/INDEX.md                  one line per rule file (templates/rules-memory.md)
  rules/<rule-name>.md            rule, why, how to apply
  plans/YYYY-MM-DD-HHMM-<topic>-plan.md   dated plan docs (templates/production-plan.md)
  contest/contest-rules.json      the rules, each with a source (templates/contest-rules.json)
  contest/pages/                  saved copies of the rules pages and the form
  story/                          brief.md (intake answers), facts.md, concepts, spine.md, script.md, script.json (tools/build_script.py)
  shots/shot-list.csv             one row per shot (templates/shot-list.csv)
  shots/shotlist_config.json      limits and prices for tools/shotlist_check.py
  shots/script_cards.md           one card per shot (templates/shot-card.md)
  prompts/                        image and video prompts, versioned
  refs/                           face references and set plates (consented only)
  refs/voice/<PERSON>/            consented voice samples (templates/consent-form.md)
  consents/                       signed forms
  gens/log.jsonl                  one line per generation, append-only
  gens/LOG.md                     the same, one readable line per generation (docs/07, section 3)
  gens/<SHOT>/<ASSET>__<MODEL>__<JOB8>.png (+ .txt sidecar)   every image original, rejected ones included
  clips/<SHOT>/<SHOT>-take<N>__<MODEL>__<JOB8>.mp4             every clip original, rejected takes included
  frames/<SHOT>/<SHOT>_frame_APPROVED.png    approved first frame (a copy; the original stays in gens/)
  frames/<ASSET>/<ASSET>_APPROVED.png        approved face anchors, costume sheets, set plates (e.g. frames/MARA-1/)
  frames/<SHOT>/<SHOT>_clip_APPROVED.mp4     kept clip (a copy; the original stays in clips/<SHOT>/; kept under frames/ so one provenance glob covers it)
  review/queue.json               the review board's queue
  music/  edit/  delivery/        cue sheet and takes, edit data and cuts, masters and entry texts
  README.md                       the project's own notes, including the end date of the retention period
```

Create the folders and the day-one files first (bash; on Windows use Git Bash or WSL, or create the same folders by hand):

```bash
P=<project>
mkdir -p "$P"/{rules,plans,contest/pages,story,shots,prompts,refs/voice,consents,gens,clips,frames,review,music,edit,delivery}
touch "$P"/NEXT.md "$P"/rules/INDEX.md "$P"/gens/log.jsonl "$P"/gens/LOG.md "$P"/README.md
cp tools/examples/shotlist_config.json "$P"/shots/shotlist_config.json   # starter config; edit its limits and prices
cp templates/shot-list.csv "$P"/shots/shot-list.csv                       # header + example rows; replace the rows
```

Run every tool command **from the root of this repo** (the folder that holds `tools/`), and point it at the human's project with `--root` or full paths:

```bash
python tools/review_server.py --root <project> --queue review/queue.json      # the board
python tools/shotlist_check.py <project>/shots/shot-list.csv --config <project>/shots/shotlist_config.json
python tools/provenance.py --root <project> --log gens/log.jsonl --approved "frames/*/*_APPROVED.*" --out-dir delivery
```

The starter config is sized for the 23-shot example ([tools/examples/shotlist_config.json](tools/examples/shotlist_config.json)): set `content_s`, `shot_count`, the shares, `price_per_second` and `budget_cap` from the human's answers in section 2. The checker fails until the shot list has real rows; `provenance.py` needs `gens/log.jsonl` to exist (the `touch` above makes it).

Start `NEXT.md`, `rules/INDEX.md` and the logs on day one, before the first generation. If the agent tool supports a project instructions file (for Claude Code, the project's `CLAUDE.md`), add one line to it: "At the start of every session, read NEXT.md and rules/INDEX.md." Then the rules load every session without anyone asking.

---

## 4. Hard rules

1. **No paid generation without an approved card.** Every paid image, clip or track is a card on the review board with the exact uploads, prompt, settings and estimated cost. Run it only when the human has picked `Generate`. Silence is not approval. The one exception is a delegated run the human names in chat, with a scope and a credit allowance ([08, section 2](docs/08-working-with-ai-agents.md#2-the-review-board-the-approval-gate-for-paid-work)).
2. **Pilot first.** Before any batch, a small capped test of the platform and of anything unverified (speech, real-face moderation, clip length). Write the pass criteria before you run it ([04, section 2](docs/04-video-generation.md#2-pilots-before-mass-generation)).
3. **Log every generation.** Model in the file name, a `.txt` sidecar with the prompt and references, one `gens/log.jsonl` line, credits before and after. Keep every original untouched, rejected takes included ([provenance-log.md](templates/provenance-log.md)).
4. **Ask about images with the images.** Show a labelled sheet (A, B, C with file names and what each shows in words) and ask about letters. Never ask about IDs or sheet numbers the human cannot see.
5. **Stop at the cap.** Stop and ask when the balance reaches the reserve, or when the on-screen price is far above the card's estimate.
6. **One change per retake, at most two retakes.** Every retake is a new card with one change, approved before it runs; the third take never runs on an earlier approval. If the third take fails too, use the shot's fallback. Never a fourth take.
7. **The human decides taste and truth.** You propose, draft and default. You do not decide what is true about real people, what the film means, or whether to spend.
8. **Consent before upload.** No face, voice or photo of a real person goes into any AI tool without that person's consent. Blur or crop everyone else first.
9. **Severity first.** When you find a flaw in delivered work, lead with its real size, the timestamps and the effect, and ask before redoing.
10. **Files, not chat.** Plans, decisions and hand-offs go into files. Read `NEXT.md` at the start of a session and update it at the end.
11. **Third-party skills are read in full and pinned.** Never let a skill download or run code at run time.

---

## 5. How one generation flows

```text
draft card -> human approves -> generate -> save + log -> result card -> human verdict
```

1. **Draft the card.** Write the prompt from the shot card and the prompt templates ([image-prompts.md](templates/image-prompts.md), [video-prompts.md](templates/video-prompts.md)). Run the static prompt check ([04, section 7](docs/04-video-generation.md)). Add the card to `review/queue.json` with `state: "human"` (by hand or with `tools/queue_cards.py add-images` / `add-videos`): references with roles, prompt, model, settings, `est_cost` ([review-board-card.md](templates/review-board-card.md)). Tell the human the board has new cards; stop.
2. **The human decides** on the board: `Generate`, `Revise first` (with notes) or `Not needed`. They may edit the prompt or drop in their own references. Re-read the queue file before you act on it.
3. **Generate exactly what the card shows.** One of two ways, agreed in advance and written in `NEXT.md`:
   - **you run it**, through a platform tool, API or connector the human has set up and allowed; or
   - **the human runs it** in the platform's web page: you give them the card's uploads in order, the prompt to paste and the settings, and they drop the downloads into the shot's folder.
   Note the credit balance before and after. Compare the on-screen price with the card first.
4. **Save and log.** Name the file `<ASSET>__<MODEL>__<JOB8>.<ext>` in `gens/<SHOT>/` or `clips/<SHOT>/`, write the sidecar, append the log line (requested model and the model the job reports). `tools/save_generation.py` does all three in one command. Never edit the original.
5. **Check, then put the result on the card.** For clips, run `tools/check_downloads.py` on the batch (name, length, aspect, resolution, audio, log line), `tools/check_clip.py` on each clip (contact sheet, transcript, duration, size, fps) and the by-hand checks in [clip-qa-checklist.md](templates/clip-qa-checklist.md). Add the file to the card's `results` (`tools/queue_cards.py result`), write your notes, update `budget.spent`, set `state: "human"`, and ask the human to reload the board.
6. **The human gives a verdict:** `Keep take N`, `Revise` or `Not needed`. Do not start the next batch until every result in this one has a verdict.
7. **Close the card.** Re-read the queue file, then:
   - **Keep take N** (`keep:<n>`, counted from 0 within the card's current `results`): copy the kept file to its approved path (`frames/<SHOT>/<SHOT>_frame_APPROVED.png`, `frames/<SHOT>/<SHOT>_clip_APPROVED.mp4`, or `frames/<ASSET>/<ASSET>_APPROVED.png` for anchors, costumes and plates), set `approved` to that path and `state` to `"done"`, and add a line to `gens/LOG.md` (`tools/queue_cards.py keep` does this for every card with a recorded `keep:<n>`).
   - **Revise:** move the current `results` into `previous`, clear `decision`, write the one change into the prompt, update `est_cost`, set `state: "human"`. This is a retake card (hard rule 6): it waits for `Generate` again.
   - **Not needed:** set `state: "done"` with an empty `approved`; keep the files and log lines.
   - Write the verdict and the spend into `NEXT.md`.

---

## 6. Templates for running the project

| Template | Use |
|---|---|
| [templates/next-handoff.md](templates/next-handoff.md) | `NEXT.md`: the rolling hand-off between sessions |
| [templates/production-plan.md](templates/production-plan.md) | a dated plan doc for any non-trivial step |
| [templates/rules-memory.md](templates/rules-memory.md) | turning the human's corrections into rule files |
| [templates/contest-rules.json](templates/contest-rules.json) | the contest's rules as data, each with a source |
| [templates/review-board-card.md](templates/review-board-card.md) | the approval card and `queue.json` |
| [templates/provenance-log.md](templates/provenance-log.md) | file naming, log line, provenance table |

The other templates follow the pipeline: each doc links the templates for its step, and [templates/](templates/) holds all 25.
