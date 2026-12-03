# Simulated review panel (jury, audience, script doctor)

**Use it when** you have a treatment, script or cut and want structured, repeatable criticism before spending credits or before picture lock. Three roles, usually run as AI subagents: a simulated jury, a simulated audience panel, and a script doctor.

Related: [02 Review loop](../docs/02-review-loop.md) · [comprehension-test.md](comprehension-test.md) · [treatment-outline.md](treatment-outline.md)

**All scores and votes from this panel are simulated.** They are an AI model's judgement of how a jury or audience might react. They are useful for finding problems and comparing versions on the same scale. They predict nothing about real results. Label them "simulated" wherever they appear.

---

## 1. Simulated jury (blank)

```markdown
# Simulated jury, round <N>: <WHAT IS REVIEWED> (<DATE>)
Stance: a panel for <AN AI FILM CONTEST>, theme "<THEME>". Read cold first, then check against the materials digest and rules.
Scale 1-10 per criterion, total /80. Same scale every round. SIMULATED SCORES.

| Criterion | Score | vs previous | Why (with timecodes) |
|---|---|---|---|
| Storytelling and emotional impact | | | |
| Creativity and originality | | | |
| Character development | | | |
| Structure | | | |
| Visual creativity and AI execution | | | |
| Use of <REQUIRED MODEL> | | | |
| Relevance to theme | | | |
| Overall impact | | | |
| **Total /80** | | | |

- Strongest moment: <TIMECODE + WHY> (exactly one)
- Biggest problem: <TIMECODE + WHY> (exactly one)
- 0:40 test: who, problem, goal known? Missing: <...>
- Weakest <N> beats, each with a fix costed in seconds / real share / credits
- Fixed-or-open table for previous notes: | Note | Round raised | Status | Evidence |
- Rule-risk register: | Risk | Where | Fix |
- Must-fix list (max 5)
```

## 2. Simulated audience panel (blank)

```markdown
# Simulated audience, round <N> (<DATE>). SIMULATED VIEWERS AND VOTES.

Ground rules: viewers see only the viewer-only track. No loglines, tags, notes or labels.
Names never spoken or shown on screen are unknown to them.

## Viewer-only track
| Time | On screen (frames, actions) | Audible lines | Subtitles / stamps / cards |
What is NOT on screen (but is in the script): <LIST>

## Per viewer: <NAME>, <AGE>, <JOB>, <CITY>; habits: <...>; trait: <e.g. reads subtitles in a second language>
| Time | Engaged / drifting | Why |
- Stop / phone moment: <TIMECODE, BEAT>
- Who the hero is and what she wants (their words): <...>
- Confused by: <LIST>
- Felt something at: <TIMECODE>
- Remembers: <ONE LINE>
- Vote: <YES/NO> + one sentence

## Summary
| Viewer | Vote this round | Vote previous round |
- Three biggest shared confusions (n of N viewers)
- The single change that would help all viewers most (check: it states no unconfirmed fact)
```

## 3. Script doctor notes (blank)

```markdown
# Script doctor, polish pass on <VERSION> (not a rewrite)
Counting basis: <HOW SECONDS AND WORDS ARE COUNTED>
Independent recount: content <S> s (slack above minimum <S>), real <N>% (headroom <S> s), lines <N>, words <N> (ceiling <N>)

## 1. Diagnosis (10 lines)
Dramatic question; want / need; the turn; each act's value shift (+/-); setup/payoff: works / missing / broken.

## 2. Notes
| ID | Shots | Problem | Fix (exact words) | Seconds | Priority MUST/SHOULD/COULD | Question for author + fact-only fallback |

## 3. Dialogue pass
| Shot | Speaker | Old line | Keep / rewrite / add | New line | Note |
Covered-names test: read lines without speaker names; are the voices distinct? Word ledger: <BEFORE> -> <AFTER>.

## 4. Cold-viewer clarity check
| Time | Sees / hears | Knows | Gap -> fix |

## 5. Runtime ledger and open questions
| State | Content s | Real % | Words | (v1, +MUSTs, +SHOULDs, +COULDs)
Open questions for the author, numbered; each fix names the answer it depends on.
```

---

## Filled example: "The Keeper's Daughter", script v1, round 2

**Simulated jury (SIMULATED SCORES):**

| Criterion | Score | vs previous | Why |
|---|---|---|---|
| Storytelling and emotional impact | 7 | +1 | The lamp lit by touch (3:58) lands; the harbour act sags (1:40-2:20). |
| Creativity and originality | 6 | 0 | Familiar premise; the touch-lighting turn is fresh. |
| Character development | 7 | +1 | Mara's shift from fixing to trusting is visible in SH36. |
| Structure | 7 | +1 | Four clean acts; low point at 3:52. |
| Visual creativity and AI execution | 7 | 0 | Lamp-room light is strong; one clip shows a six-fingered hand (SH27). |
| Use of AI tools | 7 | +1 | Speech shots hold lip-sync; silent listener stays still. |
| Relevance to theme | 8 | 0 | Connection across distance (the example theme), clearly. |
| Overall impact | 7 | +1 | |
| **Total /80** | **56** | **+5** | |

- Strongest moment: 3:58, Tomas's hand finds the switch without looking.
- Biggest problem: 1:40-2:20, harbour shots repeat one state (Mara looks at the ferry).
- Must-fix: (1) give the harbour a visible choice: she tears the ticket stub, then smooths it; (2) redo SH27 hand.

**Simulated audience (SIMULATED VIEWERS):** Viewer "Ana", 19, film student, reads English as a second language. Stop moment: 2:05 (third harbour shot). Retell: "She wants to leave but her dad is going blind." Confused by: "Why does she keep the key at the end?" Remembers: "Your ferry's at six." Vote: yes, "the ending with the light got me."

Summary: 3 of 4 viewers confused by the key on the table. Single change that helps most: Mara looks at the key, then at the lamp-room stairs, before she leaves it (SH36, +1 s, no new fact).

**Script doctor note:**

| ID | Shots | Problem | Fix | Seconds | Priority | Question |
|---|---|---|---|---|---|---|
| D3 | SH14-SH16 | Three shots, one state | Cut SH16; SH15 becomes the torn-stub beat | -6 s | MUST | none (fiction) |

---

## Notes from use

1. **Same scale every round.** We kept 8 criteria x 1-10 = /80 across all rounds, so deltas meant something (treatments 50-55, script v1 56, v2 59, all simulated). Changing the scale between rounds hides regressions.
2. **Exactly one strongest moment and one biggest problem.** This forces a priority instead of a list of complaints.
3. **Feed the audience only what is on screen.** A viewer-only track (frames, audible lines, subtitles, cards) stopped the panel from "knowing" names and backstory that a real viewer never sees.
4. **Cost every fix.** Each note states seconds gained or lost, real-share headroom, word budget and credits. Late in production, prefer zero-second, zero-credit fixes: recrop, re-time, retitle.
5. **Carry a fixed-or-open table.** Every note from the last round is listed with its status, so solved problems are not reopened and unsolved ones are not lost. When the author overrules a note, log it as NOT applied with the reason.
6. **Reviewers must see real frames.** Pulling stills from the actual clips exposed a continuity error and readable text that a script-only review missed. The jury and audience disagreed usefully: the audience favoured the clearest story, the jury the most original; the hybrid won on both.
