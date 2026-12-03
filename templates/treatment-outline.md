# Treatment outline (and the "read this first" header for prompt writers)

**Use it when** you want two or three competing treatments of the same chosen concept, written in identical outlines by different writers (human or AI subagents), so a review panel can compare them; and when you hand a finished scenario to an LLM that will write prompts.

Related: [01 Story development](../docs/01-story-development.md) · [simulated-review-panel.md](simulated-review-panel.md) · [story-spine.md](story-spine.md)

---

## Blank template: treatment

```markdown
# Treatment <X>: <WORKING TITLE>
Writer: <HUMAN / AGENT ROLE>. Built from: <MATERIALS DIGEST VERSION>.
Tags: fact · staged image of a fact · own words · invented (labelled)

## 1. Core
- Logline (<= 40 words): <...>
- Dramatic question: <...>
- Want vs need: <...> / <...>
- What the hero risks: <...>
- Moral turn: <TIMECODE> because <CAUSE THE VIEWER SEES>
- Object-witness: <OBJECT>; meaning at each appearance: <...>

## 2. Beat outline (content <M:SS>)
| # | Time | What we see | Line (speaker: exact words) | Src (AI / REAL) | Tag |
|---|---|---|---|---|---|

- Real-footage ledger: <S> s = <N>% of content (cap <N>%)
- Line ledger: <N> lines, <N> words (<N> AI-generated, <N> recorded)
- First to cut if long: <BEATS IN ORDER>

## 3. Opening and closing images, and how they rhyme

## 4. Why it wins (against the jury criteria)

## 5. Honest weaknesses (written by this treatment's own writer)

## 6. For the author
- New lines to record: <...>
- Wording to approve: <...>
- Shots the author must film or photograph: <...>
- Voice samples needed: <...>
```

## Blank template: "read this first" header for a prompt-writing LLM

Put this at the top of the final scenario. A fresh agent reads it before writing any prompt.

```markdown
# READ THIS FIRST
- Pipeline: sheets <MODEL>, first frames <MODEL>, motion <MODEL(S)>.
- Overriding rules: speech policy <...>; never generate text; banned content <LIST>;
  stylised, not documentary; face and consent policy per person <...>; truth tags.
- Version overrides: | Old document says | Now |
- One-breath logline + central question.
- Acts: | Act | Verb | Time | Value change | Shots | Music |
- Motif: plant / develop / payoff shots.
- Looks registry: | Look ID | Identifiers (verbatim) | Reference file |
- Locations: | Set ID | Description | Plate file |
- Hero props: <OBJECT: EXACT DESCRIPTION>
- Style block (verbatim) and palette line per act.
- Frame and motion prompt formulas (link the templates).
- Post-text table (stamps, cards): what is added in the edit.
- Cut types allowed: hard, match, action relay, dissolve (montage only), sound bridge.
- Shot cards.
- Change log.
- Open questions, each with a default.
```

---

## Filled example: "The Keeper's Daughter", treatment B (abridged)

```markdown
# Treatment B: The Keeper's Daughter
Writer: treatment subagent 2. Built from: materials digest v1.

## 1. Core
- Logline: A daughter with a ferry ticket to a mainland job discovers her father, the lighthouse keeper, is losing his sight, and must decide whether leaving is betrayal or trust.
- Dramatic question: Will Mara get on the ferry?
- Want vs need: take the job / trust him to cope.
- What she risks: her father's safety, or her own life plan.
- Moral turn: 3:58, she finds him lighting the lamp by touch.
- Object-witness: brass key. Belt = his pride; her hand = his burden; table = her trust.

## 2. Beat outline (content 5:00)
| # | Time | What we see | Line | Src | Tag |
|---|---|---|---|---|---|
| 1 | 0:00 | Title card over black | - | card | invented |
| 2 | 0:03 | Tomas pours tea, misses the cup | - | AI | invented |
| 3 | 0:11 | Mara in the doorway; Tomas listens, back straight | MARA: "You missed the cup again." | AI | invented |
| 4 | 0:20 | Waves on the harbour wall | - | REAL | real |
| ... | | | | | |

- Real-footage ledger: 4 s = 1.3% (cap 15%, an example value; set it from your rules)
- Line ledger: 10 lines, 74 words (all generated speech; Mara's voice from the performer's consented sample)
- First to cut: the harbour gulls (SH12), the second ferry wide (SH16)

## 5. Honest weaknesses
- The harbour act has no spoken line; it may sag around 2:00.
- The lamp lit by touch needs a clear shot of his hand finding the switch, which video models may smear.
```

---

## Notes from use

1. **Three treatments from one digest.** We wrote two opposite spines plus a hybrid, in the identical outline, from the same materials digest. Side-by-side comparison was quick because every heading lined up.
2. **"Honest weaknesses" by the writer.** Each treatment ended with its own writer's weaknesses. Reviewers then confirmed or refuted them instead of hunting from scratch, which sped up the review round.
3. **Steal with a price tag.** After ranking, we listed costed "steals" from the losing treatments (what, where, seconds, real-share cost) instead of discarding them.
4. **Ledgers inside the treatment.** Real-footage seconds, line count and word count in the treatment itself kept every writer inside the hard limits before review, not after.
5. **Give fresh agents a "read this first" header.** A new chat or subagent starts with no memory of decisions. The header, plus one rolling hand-off file with the newest status on top, pointers to current versions, hard rules and open questions, lets it resume without trusting outdated documents.
6. **Keep a version-overrides table.** When an old document says one thing and the current decision says another, a two-column table at the top settles it for every reader.
