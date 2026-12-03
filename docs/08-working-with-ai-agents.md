# 08. Working with AI agents

The film was made by one human author and one AI coding agent (Claude Code), with subagents for parallel research and review. This doc describes how that collaboration was set up: who decides what, how paid work gets approved, how budgets and pilots keep spending sane, and how plans, hand-offs, skills and memory files let work survive across many chat sessions. Most of these rules were learned the hard way, and each section says how.

Examples use the invented example film **"The Keeper's Daughter"** (MARA, 28, must decide whether to leave the island where her father TOMAS, 64, the lighthouse keeper, is losing his sight).

---

## 1. Roles

| Who | Decides | Does |
|---|---|---|
| **Human author** | Taste and truth: what the film is about, which face is right, which take is kept, what is fact and what is invented, what gets paid for | Reviews every card and every result, records voice, shoots real inserts, signs and collects consents, submits |
| **Agent** | Nothing about taste or truth on its own | Plans, writes prompts, builds tools (review board, checkers, edit scripts), generates approved items, checks results mechanically, keeps logs, writes hand-offs |
| **Subagents** | Nothing | Parallel research (rules, craft, jury criteria), drafting (treatments, guides, submission texts), independent review (simulated jury and audience panels, script doctor, prompt check) |

The split is simple: **the human is the scarce resource, and the agent's job is to spend that resource well.** In a project of under two weeks, the human's attention ran out long before the credits did. Each extra minute of film added about 7-8 shots of generation and review work. Count reviewer decisions per option, not only credits.

> **If you are an agent:** you may propose, draft, and default. You may not decide what is true about real people, what the film means, or whether to spend money. When unsure, park the question with a default (section 3) and keep working.

### Subagents in practice

- **Parallel tracks write different files.** Two agents never edit the same file.
- **Each track has a "done when" line**, for example "every AI shot has a frame prompt and an upload list".
- **Shared guardrails for every track:** facts only from project files; no publishing; no story changes without the author; never touch the author's original files, only copies.
- **The main agent reviews each output** against the script and the rules before integrating it.
- **Simulated panels are simulated.** When subagents score a script as "jury" or "audience", label the scores as simulated. They are useful for finding weak spots, not as evidence. See [02-review-loop.md](02-review-loop.md) and [../templates/simulated-review-panel.md](../templates/simulated-review-panel.md).

One of our parallel runs (Days 2-3) had eight tracks: an image guide, a platform guide, entry-text drafts, a rules re-check, upload folders with blurred faces, real-footage prep, the edit toolchain, and a whole-film animatic with placeholders. Four went to subagents in the background; the main agent did the rest. Everything was integrated the same evening.

---

## 2. The review board: the approval gate for paid work

**Rule: no paid generation without the author's explicit OK on the board.**

The board is a small local web page served by a short Python script (no dependencies). The queue lives in one JSON file; every save keeps a backup. See [04-video-generation.md](04-video-generation.md) (section 8) for the clip loop, [../templates/review-board-card.md](../templates/review-board-card.md) for the card, [../tools/README.md](../tools/README.md) for the server, and [../AGENTS.md](../AGENTS.md) for how one generation flows end to end.

### One decision per card

Each card shows, **before** anything is generated:

1. the exact reference files that will be uploaded (the author can drop in their own);
2. the exact prompt, editable in place and saved to the queue;
3. model, settings and estimated cost.

**Before generating:** `Generate` / `Revise first` / `Not needed`, plus one edit field.
**After generating:** `Keep take N` / `Revise` / `Not needed`, plus one notes field.

These are the labels on the shipped board ([../tools/review_board/index.html](../tools/review_board/index.html)); in `queue.json` they are stored as `generate`, `revise`, `drop` and `keep:<n>`.

The top of the board shows the round name, per-item cost and the round total. Results (images, clips, audio) play on the card itself.

We planned two more features: a free motion preview on every video card, and scene batches of 10-15 cards per sitting. What we actually did was simpler: frame rounds of a few to a dozen cards, then one card per clip, approved and generated one at a time while the pipeline was new.

### Delegated runs: the one exception

The author can hand a bounded run to the agent: "use up to N credits for these frames and pick the best variant yourself", or "generate the remaining clips in batches of five". Both happened in our project. A delegated run still has rules:

- the author names the scope and the credit allowance in chat;
- the cards and prompts were already approved, or the scope is written into a plan file;
- the agent verifies spend by the balance before and after, and reports it;
- every variant is kept and logged, with the agent's choice and reason written down, so the author can overrule it;
- the run stops at the allowance, the reserve, or a shot that keeps failing.

**Keep it that simple.** An early, more complex board was rejected by the author. One choice plus one text field is what a tired human will actually use late at night.

### Why the gate exists

Early on, the agent ran a paid test alone. It used one weak reference photo, wrote a back-view prompt so a real person's likeness was never used, and wasted credits on results nobody could approve. After that, the rule became: the agent shows the uploads and the prompt, the author approves, then the agent generates, and the author reviews each result.

### Faces before frames

Round 1 on the board is identity anchors only: each character's face, tried on 2-3 image models from the same prompt and references. The author picks the best likeness. Round 2 is all frames built on the approved anchors. A face rejected after frames are built forces re-facing every frame. For MARA, round 1 was three anchor cards (one per model); round 2 was 14 frame cards for the LIGHTHOUSE KITCHEN and HARBOUR scenes.

> **If you are an agent:** generate only cards marked `Generate`. After each run, write the spend into the queue file, put the result on its card, and stop. Do not move on to the next batch until the author has given a verdict on each result.

---

## 3. Parking questions without blocking

Anything that needs the author's eye goes into a **review list** at the end of the plan or hand-off. Each item has a default in brackets. "ok" accepts all defaults.

```
## For the author to review (default in brackets; "ok" accepts all)
Look at (10 min):
1. animatic_v0.mp4: the whole film with placeholders.
2. upload/MARA/ref_03_masked.jpg: the stranger behind her blurred.
Decide (one word each):
3. Subtitles burned in on the unlisted link. [yes]
4. TOMAS's voice synthetic, not a recorded actor. [yes]
Facts only you know:
5. Who filmed the harbour-at-dawn clip, REAL-01 (SH02)? (for the disclosure)
Already applied (tell me if you disagree):
- Prices corrected; budget re-totalled.
```

The agent keeps working on everything that does not depend on the answer.

---

## 4. Budgets and spend caps

### Price the whole plan up front

Price models per second of output and build a table:

- frames: shots x about 3 tries x price per image;
- optional cheap motion drafts;
- final clips: seconds x price per second x a retake multiplier (1.5-2);
- a reserve for bad generations: 25% on top of the priced plan (the figure `tools/shotlist_check.py` prints).

Compare paths. In our case, 720p plus a separate upscale was about 2-3x cheaper than native 1080p, and the newest model at 1080p was about 4x the cheapest path (late 2026 prices). Forecast the whole film at 1, 1.5 and 2 takes per shot.

### Stop rules the agent follows

| Rule | Value we used |
|---|---|
| Credit split | of the priced plan: images up to about 25%, video the rest; plus a 25% reserve on top |
| Stop and ask | balance falls under the reserve; or a shot has failed three takes (use the fallback, never a 4th take) |
| Per-run check | compare the on-screen price with the expected per-shot cost; if much higher, stop (usually wrong resolution, model or length) |
| Log spend | credits before and after every run, written into the queue file |
| Takes | one take per clip by default; each retake is a new card with one change, run only after the author approves it; at most two retakes (three takes), then the fallback |
| Session allowance | the author names a credit allowance for an autonomous run; the agent reports spend verified by before/after balance |

Default to one take: two of three tested shots were accepted on take 1, and a blanket second take would have cost about 25% more. Also check defaults: one tool defaulted to 1080p and cost about 2x until switched to 720p by hand.

### Assets with scarce downloads

For our music tool, generation credits were plentiful but downloads were scarce. Generate and listen in place; check how many downloads remain; download only the chosen winners. See [05-music-and-sound.md](05-music-and-sound.md).

---

## 5. Pilots before batches

Before any batch, run a small pilot that answers one question cheaply:

- **Model limits.** Clip length, last-frame input, reference count. Anything marked `UNVERIFIED` in the rules check gets one test.
- **Real faces.** One low-resolution run with a frame carrying a real person's likeness, to see whether the platform refuses it.
- **Speech.** Two or three short speech shots on the candidate models, to pick the model for dialogue. We planned four such pilots and intended the expensive model only for dialogue and a few key shots; in the end the newer model was used for almost every clip (two early test takes on the cheaper 2.0 fast tier were kept), and that choice was priced on the board before any clip ran.
- **The board itself.** One card end to end before filling the board with 45.

Then batch. Our clips started one card at a time. Once the loop was proven, the author delegated the rest in batches of five: the agent generates a batch, runs the automated clip check (contact sheet, stats), puts results on the cards and sends the clips; the author watches and keeps or redoes. One shot was refused twice by the platform's filter (the credits were refunded); its approved still with a slow push-in went into the cut instead. See [04-video-generation.md](04-video-generation.md) and [../templates/clip-qa-checklist.md](../templates/clip-qa-checklist.md).

---

## 6. Plans as files

Chat scrolls away. Files stay. Every non-trivial step started as a plan document in the repo.

### Dated plan docs

Name them `YYYY-MM-DD-HHMM-<topic>-plan.md`. A plan that worked had:

| Section | Content |
|---|---|
| Goal | One paragraph; who has product authority |
| Inputs | Which files are current |
| Settled facts (do not reopen) | Decisions already made by the author, with dates |
| Steps | Numbered, each with a cost estimate (often "0 credits") and a time estimate |
| Board rounds | What goes on the board, in which order, at what cost |
| Generation loop | Approve, generate, verdict, apply, log spend |
| Rules for subagents | Guardrails for any delegated track |
| Timeline | Backward from the submission day |
| Risks | Each with its fallback |
| Open decisions for the author | With defaults |
| Not in this plan | What is deliberately left out |

**Say what was not paid for.** One plan opened with "nothing paid ran: every number comes from free price quotes". That one line saves a worried question.

### The hand-off file: `NEXT.md`

One rolling file that lets a fresh chat resume without reading the history.

- **Newest status on top**, each entry dated and headed with what changed.
- **Pointers to the current version** of every key file (script, shot list, prompts, board round, build commands).
- **Hard rules** (approval gate, spend caps, consent rules).
- **Open questions** for the author.
- **Each decision recorded with its date and who made it.**
- **How to rebuild** the current cut: the exact commands, in order.

Templates: [../templates/next-handoff.md](../templates/next-handoff.md) for `NEXT.md`, [../templates/production-plan.md](../templates/production-plan.md) for dated plan docs. An agent starting a new project should read [../AGENTS.md](../AGENTS.md) first.

When a session pauses ("save it and pause"), the agent writes the exact state: what is generating, what the balance is, which cards remain, what the next loop step is. The next session starts by reading `NEXT.md` and the newest plan.

> **If you are an agent:** before you end a session, update `NEXT.md`. Before you start one, read it. If it disagrees with a file, the newer dated entry wins; say so.

---

## 7. Skills

An agent skill is a packaged instruction file the agent loads for a kind of task. We used the vendor's Seedance prompt-optimizer skill ("sd25-pe", published in the BytePlus ModelArk documentation) to shape video prompts: a story contract that does not change during optimisation, roles for each reference image, the first frame stated in one plain sentence, an event script that ends in a clear final state, and speech marked per speaker. We name the vendor skill and its source rather than copying it; get it from the vendor. Our own prompt rules are in [04-video-generation.md](04-video-generation.md) and [../templates/video-prompts.md](../templates/video-prompts.md).

**Caution.** On first run in each session, the vendor skill told the agent to update itself by running a remote install command that downloads a fresh version from the vendor's server. The agent did not run it. It wrote a digest of the skill's rules into the project and applied them by hand until the owner decided.

Rules for any third-party skill:

1. **Read it fully before installing.** It is instructions to your agent, from someone else.
2. **No self-updating.** Block any step that downloads or executes code at run time. Pin the version you reviewed.
3. **Keep a digest** of what you take from it, in your own words, so you can work without it.
4. **The owner decides** whether a skill runs, not the skill and not the agent.

---

## 8. Memory and rules files

Feedback that is not written down is lost at the next session. Capture each lesson as a short file the agent loads at the start of every session.

**Structure that worked:**

- an **index** file with one line per memory: a title and a one-line summary;
- one **file per rule**, each with three parts:
  - **Rule:** what to do, in one or two sentences;
  - **Why (the incident):** what went wrong, briefly and without blame;
  - **How to apply:** the concrete check, prompt change or workflow step.

Example:

```
# Ask about images with the images
Rule: when asking the author about photos or frames, show a small labelled
sheet (A, B, C with file names and date/place in words) and ask about letters.
Why: a question about "contact sheet #12-19" could not be answered.
How to apply: build the sheet, attach it, ask "A, B or C?".
```

Template with more example rules: [../templates/rules-memory.md](../templates/rules-memory.md).

Keep memory files short and current. When a rule changes (for example, the score became instrumental only late in the project), update the file and the index the same day.

---

## 9. Communication rules

These came from the author's feedback and became memory files.

| Rule | In practice |
|---|---|
| **Ask about images with the images.** | Build a labelled sheet (A, B, C plus file names and date or place in words). Never ask about sheet numbers or IDs the human cannot see. |
| **Severity first.** | When you find a flaw in delivered output, lead with its real severity (often small), the timestamps and the effect. Ask before redoing. A cosmetic subtitle-timing note phrased as "don't use the files" caused a panic. |
| **Don't rebuild unasked.** | Each full rebuild of the cut took about 6-7 minutes and produced a file nobody had asked for. Batch accepted changes; rebuild when the author asks. |
| **Approve before generating.** | Show uploads, prompt, settings and cost; generate only after the OK; ask for a verdict on each result. |
| **Show the face.** | A prompt using a real person's likeness shows the face unless the author asks otherwise. |
| **First frame sets the mood.** | The video model keeps the first frame's expression. Write the target emotion (brows, jaw, eyes, mouth) into the image prompt. See [03-images-and-characters.md](03-images-and-characters.md). |
| **Let the person choose their face references.** | Age and fatigue words plus cold-light references aged a real face, and the face anchor carried it into every frame. The person picks the references; prompts avoid age and fatigue cues. |
| **Cite the rule.** | Never state a "must disclose" rule without its source. See [07-provenance-consent-rules.md](07-provenance-consent-rules.md). |
| **No invented facts.** | Small dramatised lines are fine; invented characters are tagged; real third parties are not named or shown. |

---

## 10. The real timeline

About eleven days from reading the rules to a finished, delivered film, numbered as in [00-overview.md](00-overview.md). Phases, not personal dates.

| Day | Phase | What the agent side looked like |
|---|---|---|
| 1 | Rules and fit | Contest pages read from primary sources and saved; requirements, package, prohibited content and dates put in a per-contest JSON (template: [../templates/contest-rules.json](../templates/contest-rules.json)); existing material tested against eligibility and rejected; a generation log and a rules file started. |
| 2-3 | Fact base and parallel tracks | A fact base built from the source archive; first scenarios; a rules re-check report (form source read); a production plan; eight parallel tracks (guides, entry-text drafts, upload folders with blurred faces, edit toolchain); a whole-film animatic with placeholders. |
| 4 | Story options and the gate | Jury-criteria research; three concepts scored on a rubric; a blind logline test kit prepared (not run); a paid test on the video platform; the review board built; the vendor prompt skill reviewed (self-update blocked); the first `NEXT.md` hand-off. |
| 5-6 | Rewrite and research | Little agent activity in the files; the story was reworked toward spoken lines, and deep research on drama craft and video prompting became written rules. |
| 7 | Script by subagent roles | Production pipeline plan; treatments by writer subagents, then simulated jury, audience and script-doctor rounds; a phone shoot of real inserts. |
| 8 | Spine rebuilt | The author's notes forced a rebuild of the spine the same day; image prompts for every shot; faces round, then frames round on the board, part of it a delegated image run within a named credit allowance. |
| 9 | Frames approved, clips start | Every first frame approved on the board; a static prompt check before any spend; motion prompts; the video board with one card per clip; clips generated one card at a time. |
| 10 | Clips and edit | Remaining clips in delegated batches of five with per-clip checks; rough cut; edit plan for text on screen, subtitles and music; instrumental score; mix; final master. |
| 11 | Deliver | QC; unlisted link tested; disclosure and texts trimmed to the form's limits; hand-off updated with what to keep and for how long. |

Two lessons from the shape of this table:

- **Tools built early let the late days move fast.** The board, the edit toolchain and the first checkers existed by Day 4 (logging grew more complete later; see [07-provenance-consent-rules.md](07-provenance-consent-rules.md)). When the spine was rebuilt on Day 8, most of the pipeline was reused.
- **A placeholder animatic from Days 2-3 meant the film was always watchable end to end.** Each approved frame or clip replaced a slate. See [06-edit-and-delivery.md](06-edit-and-delivery.md).

---

## What went wrong and what fixed it

| What went wrong | What fixed it |
|---|---|
| The agent ran a paid test alone, with one weak reference and a back-view prompt; credits wasted, nothing usable. | The review board as a hard gate: uploads, prompt and cost shown first; the author approves; a verdict on each result. |
| A more complex board was rejected. | One decision plus one edit field per card. |
| Faces rejected after frames were built on them. | Faces round first, on 2-3 models; frames only on approved anchors. |
| Questions about "sheet #12-19" could not be answered. | Labelled image sheets; ask about letters. |
| A small subtitle-timing issue was reported as "don't use the files" and caused a panic. | Severity, timestamps and effect first; ask before redoing. |
| The cut was rebuilt after every accepted clip (6-7 minutes each). | Batch changes; rebuild on request. |
| A vendor skill asked the agent to download and run an update each session. | Blocked; rules kept as a digest; the owner decides. |
| A budget formula double-counted seconds; one tool defaulted to 1080p. | Check formulas against vendor examples; compare on-screen price with the expected cost before every run. |
| Context lost between sessions. | Dated plan files, a rolling `NEXT.md`, memory files with rule, incident and how to apply. |

---

## Checklist

**Set-up**
- [ ] Roles written down: the author decides taste and truth; the agent proposes and builds.
- [ ] Review board running; one decision per card; cost shown per card and per round.
- [ ] Spend rules set: credit split, 25% reserve, stop at the reserve or after three failed takes (then the fallback), log before/after balance.
- [ ] Generation log, download check and clip check in place before the first paid batch (only the clip checker ships in [../tools/](../tools/README.md); the logger and download checker are described there under "Not included").

**Every paid round**
- [ ] Pilot done for anything unverified.
- [ ] Cards show uploads, prompt, settings, cost.
- [ ] Only `Generate` cards run; spend logged; results on cards.
- [ ] Verdict on each result before the next batch.

**Every session**
- [ ] Read `NEXT.md` and the newest plan at the start; update `NEXT.md` at the end.
- [ ] Parked questions have defaults; "ok" accepts all.
- [ ] Subagent tracks write different files and have a "done when".
- [ ] New feedback captured as a memory file (rule, incident, how to apply) and indexed.

**Communication**
- [ ] Questions about images come with a labelled sheet.
- [ ] Flaws reported severity first; redo only after asking.
- [ ] No full rebuild of the cut unless asked.
- [ ] Third-party skills read in full, pinned, no self-update.
