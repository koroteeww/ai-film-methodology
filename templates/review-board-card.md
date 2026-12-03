# Review-board card (and the pilot gate and budget before round 1)

**Use it when** an agent is about to spend money on a generation. Every paid image or clip goes through a card on a local review board: the human sees the exact uploads, prompt, settings and cost, approves, and later judges each result.

Related: [02 Review loop](../docs/02-review-loop.md) · [08 Working with AI agents](../docs/08-working-with-ai-agents.md) · [clip-qa-checklist.md](clip-qa-checklist.md) · [provenance-log.md](provenance-log.md)

The board is a small local web page served by a tiny local server ([`tools/review_server.py`](../tools/review_server.py)) that reads and writes one `queue.json` file. The format below is the one the board reads; field details are in [tools/README.md](../tools/README.md#queue-format). Cards are grouped by round; each card waiting for the human is highlighted until a decision is recorded.

---

## 1. Card as the human sees it (blank)

```markdown
Round: <ROUND NAME> · Round total: <CREDITS> · Balance: <CREDITS> · Reserve floor: <CREDITS>

### <CARD ID> · <TITLE> · <image | video> · <MODEL>
Uploads (in this order):
- <THUMBNAIL> @Image1 = <FILE LABEL> (role: first frame)
- <THUMBNAIL> @Image2 = <FILE LABEL> (role: face only)
- <PLAY BUTTON> @Audio1 = <FILE LABEL> (role: voice timbre only)
Settings: <RESOLUTION> · <ASPECT> · <DURATION> s · audio <ON/OFF> · count <N>
Estimated cost: <CREDITS> (<CREDITS PER SECOND> x <SECONDS>, <MONTH YEAR> prices)
Preview: <FRAME CANDIDATES PLAYING THE PLANNED CAMERA MOVE WITH BEAT CAPTIONS>
Prompt (editable): <FULL PROMPT>
What to check in the result: <FIRST FRAME / WHO SPEAKS / ACTION PER SECOND>

Before generation:  [Generate]  [Revise first]  [Not needed]       Notes: <FREE TEXT>
After generation:   [Keep take 1] ... [Keep take N]  [Revise]  [Not needed]   Notes: <FREE TEXT>
```

## 2. Card as data in queue.json (blank)

The queue is one top-level object (no wrapper). Paths are relative to the server's `--root`. The server adds `updated` on every save.

```json
{
  "title": "<BOARD TITLE>",
  "budget": { "unit": "credits", "spent": 0, "total": 0 },
  "candidates": { "<GROUP>": [ { "path": "<RELATIVE PATH>", "label": "<LABEL>" } ] },
  "items": [
    {
      "id": "<CARD ID>",
      "round": "<ROUND NAME>",
      "title": "<TITLE>",
      "kind": "<image | video>",
      "model": "<MODEL ID>",
      "settings": { "resolution": "<720p | 1080p | 2k>", "aspect": "16:9", "duration_s": 0, "audio": false, "takes": 1 },
      "est_cost": 0,
      "state": "<human | agent | done>",
      "note": "<WHY THIS CARD EXISTS, WHAT TO CHECK IN THE RESULT>",
      "cand_group": "<GROUP>",
      "refs": [ { "path": "<RELATIVE PATH>", "label": "<LABEL>", "role": "<first frame | face only | voice timbre only>" } ],
      "prompt": "<EDITABLE PROMPT, SAVED FROM THE PAGE>",
      "prompt_agent": "<PROMPT AS THE AGENT FIRST WROTE IT; THE BOARD FILLS IT ON THE FIRST HUMAN EDIT>",
      "results": [ { "path": "<RELATIVE PATH>", "info": "<MODEL, LENGTH, CREDITS>" } ],
      "previous": [ { "path": "<RELATIVE PATH>", "info": "<WHY REJECTED>" } ],
      "decision": "<EMPTY | generate | revise | drop | keep:<N>>",
      "edits": "<HUMAN'S NOTES>",
      "approved": "<RELATIVE PATH OR EMPTY>"
    }
  ]
}
```

Field values the board understands:

- `state`: `human` = waiting for the human, `agent` = waiting for the agent, `done` = closed (a `done` card with `approved` shows only the chosen file). Picking a decision on the board sets `state` to `agent`.
- `decision`: `generate`, `revise`, `drop` (shown as "Not needed"), or `keep:<N>` to keep result N, counted from 0 (`keep:0` is "Keep take 1"). Empty until the human decides.
- `est_cost`: estimated cost in `budget.unit`; `est_credits` is read as an alias. `budget.spent` is updated by the agent from the account balance after each run.
- `settings`: free key-value pairs, shown on the card as written.

## 3. Before round 1: platform test gate and pilot table (blank)

```markdown
## Platform test gate (cap: <CREDITS>)
Known: <LIST> · Unknown (UNVERIFIED until tested): <MAX CLIP LENGTH, REFERENCE COUNT, PROMPT LIMIT, WATERMARK, RETENTION>
Test: 1 image, 1 image-to-video at the shortest length, 1 real-face reference.
Measure: credits per second, real resolution and fps, watermark, original-file download, moderation of real faces.
GO only if: <ALL CRITERIA>. NO-GO fallback per point: <...>.
Stop rules: balance under <RESERVE> -> stop and ask; every retake is a new card; a shot that fails its third take -> fallback, never a 4th take.

## Pilots
| Pilot | What it tests | Cost (quoted) | Pass criterion | If it fails (fallback) |

## Budget
Assumptions: generated share <N>%, average shot <N> s, image tries per frame <N>, retake multiplier <N>.
| Item | Quantity | Unit price (<MONTH YEAR>) | Total |
Reserve: 25% on top of the priced plan. Split of the plan: images <= 25%, video the rest.
```

---

## Filled example: "The Keeper's Daughter"

**Card for SH05 (as the human sees it):**

```markdown
Round: video round 1 · Round total: 410 credits · Balance: 2,140 · Reserve floor: 500

### V-SH05 · The ferry leaves at six · video · Seedance 2.5
Uploads (in this order):
- @Image1 = F-SH05 approved first frame (role: first frame)
- @Image2 = MARA-1 face anchor (role: face only)
- @Audio1 = refs/voice/MARA/mara_voice_sample_calm.wav, 12 s (role: voice timbre only)
Settings: 720p · 16:9 · 15 s · audio ON · count 1
Estimated cost: ~105 credits (about 7 credits/s x 15 s, Seedance 2.5 at 720p, late-2026 prices)
Preview: F-SH05 with a slow push-in, captions "0-4 watches / 4-8 line / 8-15 he does not turn"
Prompt (editable): see video-prompts.md, SH05
What to check: Tomas's lips stay still during the line; he does not turn round.

Before generation:  [Generate]  [Revise first]  [Not needed]
```

**The same card in queue.json** (the human has picked Generate; the agent has not run it yet):

```json
{
  "title": "The Keeper's Daughter - video round 1",
  "budget": { "unit": "credits", "spent": 460, "total": 2600 },
  "candidates": {},
  "items": [
    {
      "id": "V-SH05",
      "round": "video round 1",
      "title": "V-SH05 The ferry leaves at six",
      "kind": "video",
      "model": "seedance-2.5",
      "settings": { "resolution": "720p", "aspect": "16:9", "duration_s": 15, "audio": true, "takes": 1 },
      "est_cost": 105,
      "state": "agent",
      "note": "Check: Tomas's lips stay still during the line; he does not turn round.",
      "refs": [
        { "path": "frames/SH05/SH05_frame_APPROVED.png", "label": "F-SH05 approved first frame", "role": "first frame" },
        { "path": "refs/mara_face_A.png", "label": "MARA-1 face anchor", "role": "face only" },
        { "path": "refs/voice/MARA/mara_voice_sample_calm.wav", "label": "Mara voice sample, 12 s", "role": "voice timbre only" }
      ],
      "prompt": "See video-prompts.md, SH05 (full prompt pasted here on the real card).",
      "results": [],
      "previous": [],
      "decision": "generate",
      "edits": "",
      "approved": ""
    }
  ]
}
```

After the run the agent adds the take to `results`, sets `state` back to `human`, and the human picks `keep:0`, `revise` or `drop`.

**Pilot table:**

| Pilot | What it tests | Cost (quoted) | Pass criterion | If it fails |
|---|---|---|---|---|
| P1 | Seedance 2.5 speech with the performer's voice sample (10 s) | ~70 credits | Line word for word, listener's lips still | Seedance 2.0 fast + recorded line lip-synced in the edit |
| P2 | Real-face reference accepted by moderation | ~10 credits | Not refused | More stylised anchor |
| P3 | Lamp beam consistency across two 8 s clips | ~110 credits | Same beam width and colour | Beam added as a light overlay in the edit |

**Budget (late-2026 prices, approximate):** the 23-shot example in [tools/examples](../tools/examples/shotlist.csv): 245 s of AI video in the edit, 275 s generated with trims. Video: 275 s x about 7 credits/s x 1 take = about 1,925 credits (the figure `tools/shotlist_check.py` prints). First frames: ~20 x 2.5 tries x about 2 credits = about 100 credits. With a 25% reserve on top: about 2,530 credits (budget total 2,600), plus a music subscription. Check the platform's credit price before you convert to money.

---

## Notes from use

1. **This rule came from a mistake.** Early on, the agent ran a test alone: it used one weak reference photo, wrote a back-view prompt so the likeness was never used, and wasted credits. After that: no paid generation without the human's OK on a card that shows the exact uploads, prompt, settings and cost.
2. **One choice plus one notes field.** Generate / Revise first / Not needed before; Keep take N / Revise / Not needed after. More options slowed decisions; attention, not money, was the bottleneck.
3. **The prompt is editable on the card.** The human corrected prompts in place. Keep both `prompt` and `prompt_agent`: when cards are regenerated, never overwrite a card that has results or lose the human's edits.
4. **Faces first.** Round 1 was face anchors on two or three models; round 2 was frames built on the approved anchors. A rejected anchor otherwise forces re-facing every frame built on it.
5. **A free preview before paying.** Each card showed the frame playing its planned camera move, with beat captions identical to the prompt's event script and a scratch voice. The preview is the prompt, visualised: approving it approves the action, at zero cost.
6. **Check price and balance every run.** If the on-screen price is far above the card's estimate, stop: the resolution, model or length is wrong. Record spend from the account balance after each run, and stop when the reserve floor is reached.
