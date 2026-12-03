# Rules memory (turning the human's corrections into rule files)

**Use it when** the human corrects you, or a mistake costs time or money. Feedback that is not written down is lost at the next session. Write each lesson as a short rule file the agent loads at the start of every session, and list it in one index file.

Related: [08 Working with AI agents](../docs/08-working-with-ai-agents.md) (sections 8-9) · [next-handoff.md](next-handoff.md) · [AGENTS.md](../AGENTS.md)

---

## Layout

```text
rules/INDEX.md            one line per rule: link, title, one-line summary
rules/<rule-name>.md      one rule per file: rule, why, how to apply
```

Tell your agent tool to load `rules/INDEX.md` at the start of every session (for example from its project instructions file), and to open the rule files that apply to the task.

## Blank template: index

```markdown
# Rules index (load every session)
- [<TITLE>](<rule-name>.md): <ONE-LINE SUMMARY> (<DATE ADDED OR CHANGED>)
```

## Blank template: one rule file

```markdown
# <RULE TITLE>
Rule: <WHAT TO DO, ONE OR TWO SENTENCES>.
Why: <WHAT WENT WRONG, BRIEFLY, NO BLAME> (<DATE>).
How to apply: <THE CONCRETE CHECK, PROMPT CHANGE OR WORKFLOW STEP>.
Scope: <ALL WORK | IMAGES | VIDEO | MUSIC | EDIT | COMMUNICATION>
```

Rules for rule files:

- **One rule per file**, a few lines long. If it needs a page, it is a plan, not a rule.
- **Record the incident**, so a later reader can tell when the rule applies and when it does not.
- **"How to apply" must be checkable**: a prompt line, a file, a question to ask, a step in the loop.
- **Update the same day** when a rule changes, and change the index line too. Delete rules that no longer apply.
- **Only the human's words make a rule about taste or truth.** You may add process rules from your own mistakes; mark them as yours.

---

## Filled example: "The Keeper's Daughter"

**rules/INDEX.md**

```markdown
# Rules index (load every session)
- [Approve before generating](approve-before-generating.md): uploads, prompt, cost on a card; generate only after Generate (2026-05-02)
- [Ask about images with images](ask-with-images.md): labelled A/B/C sheet, ask about letters (2026-05-03)
- [First frame carries the emotion](first-frame-emotion.md): write brows, jaw, eyes, mouth into the image prompt (2026-05-06)
- [No age or fatigue words for Mara](mara-face-words.md): the performer chose the references; no tired-eye cues (2026-05-05)
- [Tomas never finds her face](tomas-gaze.md): his gaze lands beside Mara, never on her eyes (2026-05-03)
- [Severity first](severity-first.md): size, timestamps, effect; ask before redoing (2026-05-09)
- [Don't rebuild the cut unasked](no-unasked-rebuild.md): batch accepted clips; rebuild on request (2026-05-09)
```

**rules/first-frame-emotion.md**

```markdown
# First frame carries the emotion
Rule: write the target emotion of the scene into the first-frame image prompt (brows, jaw, eyes, mouth).
Why: SH07 started from a frame where Mara half-smiled; the clip read as a warm moment although the
motion prompt said her face hardens (2026-05-06).
How to apply: every frame prompt has an expression line; the static check fails a speaking or
bad-news shot whose first frame has no expression line.
Scope: images
```

**rules/mara-face-words.md**

```markdown
# No age or fatigue words for Mara
Rule: the performer chooses her own face references; Mara's prompts carry no age or fatigue cues.
Why: "tired eyes" and cold-light references made the face anchor look older, and every frame built on
it inherited the look; the performer rejected the round (2026-05-05).
How to apply: grep Mara's prompts for tired, worn, wrinkles, pores, no retouching before cards go on
the board; express emotion through action and posture instead.
Scope: images
```

**rules/severity-first.md**

```markdown
# Severity first
Rule: when you find a flaw in something already delivered, lead with its real size, the timestamps
and the effect, then ask before redoing.
Why: a subtitle cue 0.3 s late was reported as "don't use these files", and the director stopped a
review session for nothing (2026-05-09).
How to apply: first line of any flaw report is "Severity: <cosmetic | visible | blocking>", then
"at <M:SS>, <effect>", then "Fix: <what, cost>. Shall I?".
Scope: communication
```

**rules/tomas-gaze.md** (a story rule from the director)

```markdown
# Tomas never finds her face
Rule: in every shot with both of them, Tomas's gaze lands beside Mara's face, never on her eyes.
Why: the film's idea is that he cannot see her; one take where he looked straight at her erased it (2026-05-03).
How to apply: every two-person video prompt says "his eyes stay unfocused, aimed beside her";
the clip check asks "does his gaze miss her face?".
Scope: images, video
```

---

## Notes from use

1. **Rule, why, how to apply.** The incident line is what lets a later session judge an edge case instead of following the rule blindly.
2. **The index is short on purpose.** One line per rule is cheap to load every session; the files are opened when they apply.
3. **Rules change late.** When the score became instrumental-only late in the project, the rule file and the index were updated the same day, and every older take was re-checked against it.
4. **Communication rules matter as much as craft rules.** Ask about images with images, severity first, don't rebuild unasked: these came from the human's feedback and saved more time than any prompt trick.
