# 60-second comprehension test (and the 0:40 check)

**Use it when** the first minute of your film exists in any rough form (stills, scratch voices, captions) and you need to know whether a stranger understands who is who and what the hero wants, before you generate the rest.

Related: [01 Story development](../docs/01-story-development.md) · [02 Review loop](../docs/02-review-loop.md) · [simulated-review-panel.md](simulated-review-panel.md)

---

## How to run it

1. **Build a rough animatic of the first ~60 s.** Approved or draft stills, simple camera moves, captions for names and relations, scratch dialogue (text-to-speech is fine), temp music or none. Cost: zero generation credits.
2. **Show it to 3 viewers who know nothing** about the project. Do not explain anything before or during.
3. **Ask factual questions right after**, in the order below. Write down their words.
4. **Fix every wrong answer** in the script, captions or first frames before mass generation.
5. Optional passes: **sound only** (does the audio alone carry the situation?) and **muted** (does each reaction have a visible cause?).

---

## Blank template

```markdown
# Comprehension test: <PROJECT>, animatic <VERSION> (<DATE>)

Clip: first <N> s (<WHAT IT CONTAINS: STILLS / CLIPS / CAPTIONS / SCRATCH VOICES>)
Viewers: V1 <AGE, FIELD>, V2 <...>, V3 <...> (none know the project)

## Questions (ask in this order, no hints)
1. Who is <PERSON 1>? (expected: <ANSWER>)
2. Who is <PERSON 2>, and how are they related to <PERSON 1>? (expected: <ANSWER>)
3. Where are they? (expected: <ANSWER>)
4. What does <HERO> want? (expected: <ANSWER>)
5. What is the problem between them? (expected: <ANSWER>)
6. What do you expect to happen next? (no expected answer; listen)

## Answers
| Q | V1 | V2 | V3 | Right? (n/3) |
|---|---|---|---|---|
| 1 | | | | |

## Fixes (one per wrong answer)
| Q | What they got wrong | Cause in the cut | Fix | Cost (s / credits) |
|---|---|---|---|---|

## 0:40 check (repeat on every later cut)
By 0:40 a cold viewer knows: who the people are <Y/N>, the problem between them <Y/N>,
the object or goal <Y/N>. Missing at 0:40: <LIST>.
```

---

## Filled example: "The Keeper's Daughter", animatic v1

Clip: first 60 s (SH01-SH06: title card, the real harbour shot, approved first frames with slow push-ins, a scratch voice for one line, no captions).
Viewers: V1 45, accountant; V2 19, student; V3 60, retired pilot.

| Q | V1 | V2 | V3 | Right? |
|---|---|---|---|---|
| 1 Who is the old man? | "A fisherman?" | "Her dad" | "Lighthouse guy" | 1/3 fully |
| 2 Who is the woman, how related? | "His daughter" | "Daughter" | "Nurse or daughter" | 2/3 |
| 3 Where are they? | "A house by the sea" | "Island" | "Lighthouse" | 1/3 |
| 4 What does she want? | "No idea" | "To leave?" | "To look after him" | 0/3 |
| 5 What is the problem? | "He's clumsy" | "He's old" | "He can't see well" | 1/3 |

| Q | What they got wrong | Cause in the cut | Fix | Cost |
|---|---|---|---|---|
| 1, 3 | Did not see it is a lighthouse | The real harbour shot (SH02) frames the ferry, not the light | Re-crop SH02 so the lighthouse is in frame | 0 s, 0 credits |
| 4 | Packed bag not noticed | The bag is in frame for 2 s, no stimulus | Mara's hand on the bag strap in the SH05 first frame; hold SH03 on the bag 2 s longer | +2 s, one regenerated first frame |
| 5 | Read as clumsiness | The missed cup handle (SH06) is ambiguous | Tomas's hand searches along the table before it misses the handle | one new first frame |

0:40 check after fixes: who the people are Y, the problem Y (his eyes), the goal Y (the ferry at six).

---

## Notes from use

1. **Watch your own clips as a stranger first.** After our first three test clips the director could not say who the side characters were or how they related to the hero. Beautiful clips did not make the story readable.
2. **A rough animatic is enough.** Stills, name and role captions and scratch voices answer the comprehension question at zero cost. Build it before mass generation, not after.
3. **Ask facts, not opinions.** "Who is he?" exposes a gap; "Did you like it?" does not. Every wrong factual answer maps to one missing piece of information on screen.
4. **Prefer zero-cost fixes.** Many confusions were fixed by reordering shots, a place stamp or a name card. Regenerate only when the picture itself lacks the stimulus.
5. **Keep the 0:40 check on every cut.** Our review panel ran the same three questions at forty seconds on each new version and recorded what was still missing. Repeating it is how you notice when a change breaks the opening.
6. **Put a visible cause before every reaction.** If a close-up is meaningful only to someone who knows the backstory, the event that causes it is missing from the cut.
