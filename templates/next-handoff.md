# NEXT.md hand-off (rolling status file)

**Use it when** a session ends or pauses, and at the start of every new one. `NEXT.md` lets a fresh chat, or another agent, resume without reading the history. One file per project, at the project root, newest entry on top.

Related: [08 Working with AI agents](../docs/08-working-with-ai-agents.md) (section 6) · [AGENTS.md](../AGENTS.md) · [production-plan.md](production-plan.md) · [rules-memory.md](rules-memory.md)

---

## Blank template

```markdown
# NEXT: <FILM TITLE>

## Hard rules (do not break; read before doing anything)
- No paid generation without `Generate` on the board card. Delegated runs only when named in chat with a scope and an allowance.
- Spend cap: <CAP> <UNIT> per <SESSION | ROUND>. Reserve: stop and ask under <RESERVE>.
- Consent: <WHO IS CLEARED FOR FACE / VOICE>; nobody else goes into an AI tool.
- Rules files: rules/INDEX.md (load every session).
- How generation runs: <AGENT VIA TOOL / CONNECTOR | HUMAN IN THE PLATFORM PAGE>.

## Current files (newest version of each)
| What | File | Version / date |
|---|---|---|
| Rules of the contest | contest/contest-rules.json | <DATE READ> |
| Spine | story/<FILE> | <vN> |
| Script / shot cards | shots/script_cards.md | <vN> |
| Shot list + checker config | shots/shot-list.csv, shots/shotlist_config.json | <vN> |
| Prompts | prompts/<FILE> | <vN> |
| Board | review/queue.json, round "<ROUND NAME>" | <N> cards waiting |
| Newest plan | plans/<YYYY-MM-DD-HHMM-TOPIC>-plan.md | |

## Status entries (newest on top)

### <YYYY-MM-DD HH:MM> · <WHAT CHANGED, ONE LINE>
- State: <WHAT IS GENERATING / WAITING / DONE>
- Balance: <N> <UNIT> (was <N>); spent this session <N>.
- Decisions (date, who): <DECISION> (<DATE>, <HUMAN | AGENT DEFAULT ACCEPTED>)
- Next loop step: <EXACT NEXT ACTION>

## Open questions for the human (default in brackets; "ok" accepts all)
Look at:
1. <FILE>: <WHAT TO LOOK AT> 
Decide:
2. <QUESTION> [<DEFAULT>]
Facts only you know:
3. <QUESTION>

## How to rebuild the current cut
1. <COMMAND>
2. <COMMAND>
```

Rules for writing it:

- **Newest entry on top**, dated, headed with what changed.
- **Pointers, not copies.** Name the current file; do not paste its content.
- **Every decision has a date and an owner.**
- **Pause means write the exact state:** what is generating, the balance, which cards remain, the next step.
- **If `NEXT.md` disagrees with a file, the newer dated entry wins; say so** in the next entry.

---

## Filled example: "The Keeper's Daughter"

```markdown
# NEXT: The Keeper's Daughter

## Hard rules (do not break; read before doing anything)
- No paid generation without `Generate` on the board card. Delegated runs only when named in chat.
- Spend cap: 600 credits per session. Reserve: stop and ask under 500 credits (the 25% reserve).
- Consent: Jo Sample (Mara) cleared for face and voice, form signed. Tomas is fully synthetic.
- Rules files: rules/INDEX.md (7 rules).
- How generation runs: the director clicks Generate in the platform page; the agent prepares uploads and prompt, then logs.

## Current files
| What | File | Version / date |
|---|---|---|
| Rules of the contest | contest/contest-rules.json | read 2026-05-01, re-checked 2026-05-07 |
| Spine | story/spine.md | v2, approved |
| Shot list + checker config | shots/shot-list.csv, shots/shotlist_config.json | v3, checker OK |
| Prompts | prompts/video_act1.md | v2 |
| Board | review/queue.json, round "video round 1" | 3 cards waiting |
| Newest plan | plans/2026-05-08-0910-video-round-1-plan.md | |

## Status entries

### 2026-05-08 17:05 · SH05 take 1 rejected; SH03 and SH06 kept
- State: V-SH05 retake card (take 2) on the board with one changed fragment (Tomas does not turn); it runs only after Generate. SH07 waiting for Generate.
- Balance: 2,035 credits (was 2,140); spent this session 105.
- Decisions: SH06 runs on Seedance 2.0 fast to save credits (silent insert) (2026-05-08, director).
- Next loop step: wait for the decision on the V-SH05 retake card; then SH07.

## Open questions for the human
Look at:
1. review/queue.json, card V-SH05: the changed prompt line.
Decide:
2. Subtitles burned in on the unlisted link. [yes]
Facts only you know:
3. Who filmed REAL-01 (the harbour at dawn, SH02)? (for the disclosure)

## How to rebuild the current cut
1. python tools/shotlist_check.py shots/shot-list.csv --config shots/shotlist_config.json
2. <your edit builder command; see docs/06>
```

---

## Notes from use

1. **One rolling file beat many hand-off notes.** A fresh session read one file and the newest plan, and was working in minutes.
2. **Hard rules sit at the top.** A new session sees the approval gate and the cap before anything else.
3. **"Ok accepts all defaults."** Parked questions with defaults kept the agent working while the human was away.
4. **Write it before the session ends, not after.** A session that stops mid-run without an entry leaves the next one to reconstruct what was generating from the platform's history.
