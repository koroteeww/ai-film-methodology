# Production plan (dated plan doc)

**Use it when** a step is bigger than one chat turn: a board round, a script rebuild, the edit, the submission. Chat scrolls away; a plan file stays, and the next session can pick it up. Name it `plans/YYYY-MM-DD-HHMM-<topic>-plan.md`.

Related: [08 Working with AI agents](../docs/08-working-with-ai-agents.md) (section 6) · [next-handoff.md](next-handoff.md) · [review-board-card.md](review-board-card.md) · [AGENTS.md](../AGENTS.md)

---

## Blank template

```markdown
# <TOPIC> plan · <YYYY-MM-DD HH:MM>
Status: <DRAFT | APPROVED BY <WHO> ON <DATE> | DONE>
Paid so far under this plan: <N> <UNIT> (or: "nothing paid ran; every number is a free price quote")

## Goal
<ONE PARAGRAPH>. Product authority: <WHO DECIDES TASTE AND TRUTH>.

## Inputs (current files)
- <FILE> (<VERSION>)

## Settled facts (do not reopen)
- <DECISION> (<DATE>, <WHO>)

## Steps
| # | Step | Who | Cost estimate | Time estimate | Done when |
|---|---|---|---|---|---|
| 1 | <STEP> | <AGENT / HUMAN / SUBAGENT> | <N UNIT or 0> | <MIN> | <CHECKABLE RESULT> |

## Board rounds
| Round | Cards | Order | Estimated cost |
|---|---|---|---|

## Generation loop
Approve on the board -> generate exactly the card -> save + log -> result on the card -> human verdict -> apply -> log spend.

## Rules for subagents
- Each track writes its own files; two agents never edit the same file.
- Facts only from project files; no publishing; no story changes without the human; never touch the human's originals.
- Done when: <LINE PER TRACK>

## Timeline (backward from <DEADLINE>)
| Date | Must be done |
|---|---|

## Risks
| Risk | Fallback |
|---|---|

## Open decisions for the human (default in brackets; "ok" accepts all)
1. <QUESTION> [<DEFAULT>]

## Not in this plan
- <WHAT IS DELIBERATELY LEFT OUT>
```

---

## Filled example: "The Keeper's Daughter"

```markdown
# Video round 1 plan · 2026-05-08 09:10
Status: APPROVED BY the director ON 2026-05-08
Paid so far under this plan: nothing paid ran; every number is a free price quote.

## Goal
Generate the 12 act-1 and act-2 clips whose first frames are approved, one card at a time,
at 720p with Seedance 2.5. Product authority: the director (Alex Example).

## Inputs (current files)
- shots/shot-list.csv (v3, checker OK), prompts/video_act1.md (v2, static check PASS)
- frames/*/..._frame_APPROVED.png (12 approved), refs/mara_voice_sample_calm.wav (consented)

## Settled facts (do not reopen)
- Tomas never looks straight at Mara's face (2026-05-03, director).
- One take per clip by default (2026-05-06, director).

## Steps
| # | Step | Who | Cost estimate | Time estimate | Done when |
|---|---|---|---|---|---|
| 1 | Put 12 video cards on the board, round "video round 1" | agent | 0 | 30 min | 12 cards with uploads, prompt, cost |
| 2 | Director reviews cards | human | 0 | 20 min | every card has a decision |
| 3 | Generate approved cards one at a time | human clicks, agent logs | ~70 credits per 10 s clip, ~800 total | 2-4 min per clip | each result on its card, logged |
| 4 | Clip check per take (check_clip.py + by-hand list) | agent | 0 | 2 min per clip | notes on each card |
| 5 | Verdicts; retakes as new cards, one change each, at most two per shot, then the fallback | human, then agent | 25% reserve on top of step 3 | | every card kept or dropped |

## Risks
| Risk | Fallback |
|---|---|
| Tomas lip-syncs Mara's line | "Tomas keeps his mouth closed" near the start; else the approved still with a slow push-in |
| Platform refuses a real-face frame | more stylised anchor; else still with push-in |

## Open decisions for the human
1. SH06 on Seedance 2.0 fast to save credits (silent insert). [yes]

## Not in this plan
- Music, subtitles and the rough cut (after this round).
```

---

## Notes from use

1. **Say what was not paid for.** One plan opened with "nothing paid ran: every number comes from free price quotes". That line saved a worried question.
2. **Settled facts stop re-litigation.** Writing down who decided what, and when, kept later sessions and subagents from reopening it.
3. **"Done when" for every step and every subagent track.** It made integration a check, not a judgement.
4. **Costs per step, often zero.** Pricing each step showed where the money actually went before any of it was spent.
