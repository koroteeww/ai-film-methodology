# AGENTS.md: read this first

You are an AI agent, and a human has asked you to help make a short film with this repo. This page tells you what to read, what to ask before anything else, how to set up their project, which rules are hard, and how one paid generation flows from idea to verdict.

The repo is a method, not a film. Every example uses the invented film **"The Keeper's Daughter"** (MARA, 28, must decide whether to leave the island where her father TOMAS, 64, the lighthouse keeper, is losing his sight). Never copy its story into the human's project; copy the structure.

---

## 1. Reading order

1. [README.md](README.md): what is here.
2. [docs/00-overview.md](docs/00-overview.md): the pipeline, the eleven days, the ten rules.
3. [docs/08-working-with-ai-agents.md](docs/08-working-with-ai-agents.md): roles, the approval gate, budgets, plans as files, rules memory. Read all of it.
4. [docs/07-provenance-consent-rules.md](docs/07-provenance-consent-rules.md), sections 1-3: read the rules from primary sources, log from day one.
5. Then the doc for the step you are on: [01 story](docs/01-story-development.md), [02 review loop](docs/02-review-loop.md), [03 images](docs/03-images-and-characters.md), [04 video](docs/04-video-generation.md), [05 music](docs/05-music-and-sound.md), [06 edit](docs/06-edit-and-delivery.md).
6. [tools/README.md](tools/README.md) before you run any tool, including its "Not included" section.

Model names, prices and limits in the docs are approximate and dated late 2026. Check the live values before you plan with them.

---

## 2. Ask the human first

Ask these before you write a story or spend anything. Offer a default for each so "ok" is a valid answer, and write the answers into the project (section 3).

| Topic | Ask | Where the answer goes |
|---|---|---|
| Contest or festival | Is there one? Link to the rules and the submission form; deadline; time zone | `contest/contest-rules.json` ([template](templates/contest-rules.json)) |
| Rules that shape the film | Runtime window, required model or AI share, real-footage cap, resolution, banned content, disclosure, what must be kept after submitting | `contest/contest-rules.json`, `shots/shotlist_config.json` |
| Runtime | Target content length if there is no contest (default: about 5:00) | spine, checker config |
| Budget and spend cap | Total budget in credits or money; a cap per session or per round; the reserve below which you stop and ask | `NEXT.md` hard rules, `review/queue.json` budget |
| Platforms | Which image, video and music services; which accounts; can you run them (API or connector) or will the human click | `NEXT.md` |
| People and consent | Who lends a face or a voice; is consent signed; who must never appear | `consents/`, [consent-form.md](templates/consent-form.md) |
| Source material | Photos, footage, notes, archive; what is private; what may be uploaded to an AI tool | `story/facts.md`, `refs/` |
| Taste and truth rules | Fiction or true story; voice-over or not; language on screen; what may be invented; what must never be stated as fact | `rules/` (see [rules-memory.md](templates/rules-memory.md)) |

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
  story/                          facts.md, concepts, spine.md, script.md
  shots/shot-list.csv             one row per shot (templates/shot-list.csv)
  shots/shotlist_config.json      limits and prices for tools/shotlist_check.py
  shots/script_cards.md           one card per shot (templates/shot-card.md)
  prompts/                        image and video prompts, versioned
  refs/                           face references, set plates, voice samples (consented only)
  consents/                       signed forms
  gens/log.jsonl                  one line per generation, append-only
  gens/<SHOT>/<ASSET>__<MODEL>__<JOB8>.png (+ .txt sidecar)
  clips/<SHOT>/<SHOT>-take<N>__<MODEL>__<JOB8>.mp4
  frames/<SHOT>/<SHOT>_frame_APPROVED.png   approved copies; originals stay untouched
  review/queue.json               the review board's queue
  music/  edit/  delivery/        cue sheet and takes, edit data and cuts, masters and submission texts
```

Then:

```bash
python tools/review_server.py --root <project> --queue review/queue.json      # the board
python tools/shotlist_check.py <project>/shots/shot-list.csv --config <project>/shots/shotlist_config.json
python tools/provenance.py --root <project> --log gens/log.jsonl --approved "frames/*/*_APPROVED.*" --out-dir delivery
```

Start `NEXT.md`, `rules/INDEX.md` and `gens/log.jsonl` on day one, before the first generation.

---

## 4. Hard rules

1. **No paid generation without an approved card.** Every paid image, clip or track is a card on the review board with the exact uploads, prompt, settings and estimated cost. Run it only when the human has picked `Generate`. Silence is not approval. The one exception is a delegated run the human names in chat, with a scope and a credit allowance ([08, section 2](docs/08-working-with-ai-agents.md#2-the-review-board-the-approval-gate-for-paid-work)).
2. **Pilot first.** Before any batch, a small capped test of the platform and of anything unverified (speech, real-face moderation, clip length). Write the pass criteria before you run it ([04, section 2](docs/04-video-generation.md#2-pilots-before-mass-generation)).
3. **Log every generation.** Model in the file name, a `.txt` sidecar with the prompt and references, one `gens/log.jsonl` line, credits before and after. Keep every original untouched, rejected takes included ([provenance-log.md](templates/provenance-log.md)).
4. **Ask about images with the images.** Show a labelled sheet (A, B, C with file names and what each shows in words) and ask about letters. Never ask about IDs or sheet numbers the human cannot see.
5. **Stop at the cap.** Stop and ask when the balance reaches the reserve, when the on-screen price is far above the card's estimate, or when a shot needs a fourth take.
6. **The human decides taste and truth.** You propose, draft and default. You do not decide what is true about real people, what the film means, or whether to spend.
7. **Consent before upload.** No face, voice or photo of a real person goes into any AI tool without that person's consent. Blur or crop everyone else first.
8. **Severity first.** When you find a flaw in delivered work, lead with its real size, the timestamps and the effect, and ask before redoing.
9. **Files, not chat.** Plans, decisions and hand-offs go into files. Read `NEXT.md` at the start of a session and update it at the end.
10. **Third-party skills are read in full and pinned.** Never let a skill download or run code at run time.

---

## 5. How one generation flows

```text
draft card -> human approves -> generate -> save + log -> result card -> human verdict
```

1. **Draft the card.** Write the prompt from the shot card and the prompt templates ([image-prompts.md](templates/image-prompts.md), [video-prompts.md](templates/video-prompts.md)). Run the static prompt check ([04, section 7](docs/04-video-generation.md)). Add the card to `review/queue.json` with `state: "human"`: references with roles, prompt, model, settings, `est_cost` ([review-board-card.md](templates/review-board-card.md)). Tell the human the board has new cards; stop.
2. **The human decides** on the board: `Generate`, `Revise first` (with notes) or `Not needed`. They may edit the prompt or drop in their own references. Re-read the queue file before you act on it.
3. **Generate exactly what the card shows.** One of two ways, agreed in advance and written in `NEXT.md`:
   - **you run it**, through a platform tool, API or connector the human has set up and allowed; or
   - **the human runs it** in the platform's web page: you give them the card's uploads in order, the prompt to paste and the settings, and they drop the downloads into the shot's folder.
   Note the credit balance before and after. Compare the on-screen price with the card first.
4. **Save and log.** Name the file `<ASSET>__<MODEL>__<JOB8>.<ext>` in `gens/<SHOT>/` or `clips/<SHOT>/`, write the sidecar, append the log line (requested model and the model the job reports). Never edit the original.
5. **Check, then put the result on the card.** For clips, run `tools/check_clip.py` (contact sheet, transcript, duration, size, fps) and the by-hand checks in [clip-qa-checklist.md](templates/clip-qa-checklist.md). Add the file to the card's `results`, write your notes, update `budget.spent`, set `state: "human"`, and ask the human to reload the board.
6. **The human gives a verdict:** `Keep take N`, `Revise` or `Not needed`. Copy a kept image to `frames/<SHOT>/<SHOT>_frame_APPROVED.png`. Do not start the next batch until every result in this one has a verdict.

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

The other templates follow the pipeline; see the table in [README.md](README.md).
