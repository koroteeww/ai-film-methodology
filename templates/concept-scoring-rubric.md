# Concept scoring rubric (10 criteria x 1-5)

**Use it when** you have two to four concept one-pagers (and maybe an existing script) and need to pick one with reasons you can show the author, before spending any generation credits.

Related: [01 Story development](../docs/01-story-development.md) · [concept-one-pager.md](concept-one-pager.md) · [simulated-review-panel.md](simulated-review-panel.md)

---

## Blank template

Score each criterion 1 (weak) to 5 (strong). Equal weights. The "Origin" column says where the criterion comes from, so nobody mistakes a house rule for a jury rule.

```markdown
# Concept scoring: <PROJECT> (<DATE>)

Scored by: <HUMAN / AGENT ROLE>. Scores are a judgement, not a measurement.

| # | Criterion | Origin | Current script | Concept A | Concept B | Concept C |
|---|---|---|---|---|---|---|
| 1 | Clear in one sentence by minute 1 | <JURY CRITERION / OWN RULE> | <1-5> | | | |
| 2 | Emotion for a stranger | <...> | | | | |
| 3 | Originality | <...> | | | | |
| 4 | Why AI is needed here | <...> | | | | |
| 5 | Character development (a visible change) | <...> | | | | |
| 6 | Face consistency risk (number of faces x looks) | own rule | | | | |
| 7 | Fit to the contest theme | <...> | | | | |
| 8 | Not a list of achievements | own rule | | | | |
| 9 | Enough material without inventing facts | own rule | | | | |
| 10 | Feasible by the deadline with the budget | own rule | | | | |
|   | **Total /50** | | | | | |

## Why each concept scored as it did
- Concept A: <ONE PARAGRAPH>
- Concept B: <...>
- Concept C: <...>

## Recommendation
<WHICH CONCEPT, AND WHICH SINGLE ELEMENTS TO BORROW FROM THE OTHERS, WITH COST IN SECONDS>

## Decisions only the author can make
1. <QUESTION> (default if no answer: <DEFAULT>)
2. ...

## Cheap test before spending
<E.G. BLIND LOGLINE TEST WITH 3-5 STRANGERS; 60-SECOND COMPREHENSION TEST>
```

---

## Filled example: "The Keeper's Daughter"

| # | Criterion | Origin | Current script | A: The Storm | B: The Keeper's Daughter | C: The Last Log |
|---|---|---|---|---|---|---|
| 1 | Clear in one sentence by minute 1 | jury: storytelling | 3 | 3 | 5 | 2 |
| 2 | Emotion for a stranger | jury: emotional impact | 3 | 4 | 4 | 3 |
| 3 | Originality | jury: originality | 2 | 3 | 4 | 4 |
| 4 | Why AI is needed here | jury: use of the model | 3 | 5 | 4 | 3 |
| 5 | Character development | jury: character | 3 | 2 | 4 | 3 |
| 6 | Face consistency risk | own rule | 3 | 2 | 4 | 3 |
| 7 | Fit to the theme (example theme: "connection") | jury: theme | 3 | 3 | 5 | 3 |
| 8 | Not a list of events | own rule | 3 | 4 | 4 | 2 |
| 9 | Enough material without inventing facts | own rule | 4 | 4 | 4 | 4 |
| 10 | Feasible by the deadline | own rule | 4 | 2 | 4 | 3 |
|   | **Total /50** | | **31** | **32** | **42** | **30** |

**Why.** A has the most spectacle (a storm at sea) but three looks per face and a rescue that needs crowds; it is the riskiest to finish. B states its question by minute 1 ("will she get on the ferry?") and needs two faces in four sets. C, told through the keeper's logbook, is original but the logbook needs readable text, which image models must not render.

**Recommendation.** Write B. Borrow one storm-lit lamp-room shot from A (about 8 s, one extra set plate). Drop C.

**Decisions only the author can make.**
1. Does Mara leave at the end? (Default: yes, she leaves, and the lamp lights behind her.)
2. Is the performer playing Mara willing to record ten short lines? (Default: yes; otherwise six lines.)

**Cheap test before spending.** Blind logline test with five strangers, two versions in swapped order ([logline-test-kit.md](logline-test-kit.md)).

---

## Notes from use

1. **Ten equal criteria were enough.** We derived them from the contest's published jury criteria plus our own production rules. Equal weights stop one favourite criterion from deciding everything quietly.
2. **Mark the origin of each row.** Separating "jury said this" from "we decided this" made it easy to explain the result to the author and to drop a house rule when it no longer applied.
3. **Score the current script too.** Our existing script scored 29/50 against a winning concept at 41/50. That gap was the argument for starting again rather than patching.
4. **Face consistency is a real criterion.** Every extra look of the same face (age, era, costume) multiplies the risk of drift. A concept with one face in two looks is cheaper and safer than one face in seven.
5. **Re-score after writing.** Score the full script on the same rubric once it exists (ours went from 41 to 43). Then list the three weakest rows with fixes that need no rewrite.
6. **End with a cheap test.** The rubric is a judgement. A 15-minute test with strangers checks it before any credits are spent.
