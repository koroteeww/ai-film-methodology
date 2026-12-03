# 02. The review loop

Before any frame or clip is paid for, the script goes through a loop of reviewers that cost almost nothing: competing treatments, a simulated jury, a simulated audience panel and a script doctor, all run as LLM subagents. The loop finds confusions and weak turns while they can still be fixed with a word or a trim. It does not replace the human author, whose notes override every simulated score.

All examples use the invented example film **"The Keeper's Daughter"** (see [01. Story development](01-story-development.md)). Scores from the real project are **simulated**: an LLM playing a jury or an audience produced them. They are useful for comparing versions on a fixed scale, not as a prediction of results.

## The loop at a glance

```
materials digest
   -> 3 treatments (bake-off)
   -> jury + audience panel -> winner + costed steals
   -> full script v1
   -> script doctor + jury + audience (round 1)
   -> script v2
   -> jury + audience (round 2), checker run, real stills pulled
   -> human author's notes  --(misrepresents the story?)--> rebuild the spine
   -> quick pass: doctor + one cold viewer
   -> static prompt check
   -> production (frames, clips) on the review board
```

Reviewer prompts and output formats: [templates/simulated-review-panel.md](../templates/simulated-review-panel.md).

If you are an agent: subagents in this loop get file paths and a "settled facts, do not reopen" block. They never run paid tools. Each writes to its own file.

## 1. The treatment bake-off

Before writing a full script, write **three competing treatments from the same materials digest**, in an identical outline ([templates/treatment-outline.md](../templates/treatment-outline.md)): two opposite spines plus a hybrid. Each was written by a separate writer subagent.

The outline: core (logline of 40 words or fewer, dramatic question, want vs need, what the hero risks, the moral turn with timecode and cause, the object-witness and its meaning at each appearance); a beat table with timecodes, exact lines, source (AI or real) and fact tag; a real-footage ledger and a line ledger; opening and closing images; "why it wins"; **"honest weaknesses"**; and what the author must supply.

The "honest weaknesses" section is written by each treatment's own author. Reviewers then confirm or refute each one, which makes the review faster and sharper.

Example, "The Keeper's Daughter":

| Treatment | Spine | Honest weakness (own) |
|---|---|---|
| A | Duty: the light comes first | Tomas has the arc; Mara mostly reacts |
| B | Couple: the partner on the mainland | The father becomes background; little for AI to do |
| C | Hybrid: the logbook as object-witness, the partner as one call | Load: three time layers in five minutes |

### Ranking and costed steals

The jury and the audience panel both read all three. Then:

- **Rank** with one line per treatment.
- **List costed steals** from the losers into the winner: what, where, how many seconds, and what it does to the real-footage share and word count. "Take the harbour opening from B: +4 s, +0 % real, +6 words."
- **List the three things the winner must fix** before it becomes a full script.

Real numbers (simulated jury, /80): the three treatments scored **50, 51 and 55**. The hybrid won. The audience panel preferred a different one: the clearest small story got 3 of 3 yes votes, the hybrid 2 of 3, the most ambitious 1 of 3. **The jury favoured originality, the panel favoured clarity; the hybrid that combined them won overall.** That disagreement was the most useful output of the round.

## 2. The simulated jury

A subagent plays an expert jury using **the contest's own criteria** as the rubric.

- **Fixed scale:** we used 8 criteria, 1-10 each, total /80. The criteria were our contest's published ones, phrased as: storytelling and emotional impact, creativity and originality, character development, structure, visual creativity and AI execution, use of AI tools, relevance to the theme, overall impact. Use your contest's list.
- **Same scale every round,** and a "vs previous" column, so changes are meaningful.
- **Read cold first,** then check against the materials digest and the rules.
- **One strongest moment and one biggest problem,** each with timecodes. This forces a priority instead of a list of complaints.
- **The 0:40 test:** by forty seconds, does a cold viewer know who the people are, the problem between them, and the goal? Record exactly what is still missing at 0:40.
- **The N weakest beats,** each with a fix costed in seconds, real-footage share and credits.
- **A fixed-or-open table** for every note from the previous round.
- **A rule-risk register:** readable number plates, brand logos, strangers' faces, unlicensed music in real footage, anything the contest bans.
- **A shortlist estimate** (would it make the contest's shortlist?), stated as an estimate.

Example jury row for "The Keeper's Daughter", round 1:

| Criterion | Score | vs previous | Why (timecodes) |
|---|---|---|---|
| Structure | 6 | = | The logbook is planted at 0:20 but plays no part in the turn at 3:40; the turn is caused by a phone call instead |

## 3. The simulated audience panel

A subagent plays **3-4 distinct imagined cold viewers.** Make them differ: age, country, job, viewing habits, at least one second-language viewer, a film student, and someone who knows the world the story is set in. **Use the same panel every round** so their changes of mind mean something.

Example panel for "The Keeper's Daughter" (invent your own):

| Persona | Trait that matters |
|---|---|
| Priya, 31, nurse, watches on her phone during breaks | Swipes away if nothing happens in 10 s |
| Henrik, 58, retired ship's engineer | Will notice if the lighthouse routine is wrong |
| Sol, 20, film student | Hates being told the theme |
| Kenji, 40, reads English as a second language | Relies on subtitles; misses fast lines |

### Feed them only the viewer-only track

This is the rule that makes the panel useful. The audience gets **only what is on screen:** frames, actions, audible lines, subtitles, stamps, cards. Strip loglines, tags, notes and script labels. **A name never spoken or shown on screen is unknown to them.** Start the panel file with two lists: what IS on screen and what is NOT.

### What each viewer reports

- a minute-by-minute engaged / drifting table;
- where they would stop or pick up the phone (timecode);
- a retell: who these people are and what the hero wants, in their words;
- what confused them;
- where they felt something;
- the one line they remember;
- a yes/no vote with one sentence.

Aggregate into **the three biggest shared confusions** (n of N viewers) and **the single change that would help all viewers most.** Prefer a change to text already on screen, and check that it does not state an unconfirmed fact.

## 4. The script doctor

A separate subagent does **a polish pass, not a rewrite.** Base its method on a sourced research digest of script-doctoring practice that ends in a working checklist (one pass per problem type).

1. **Recount the hard limits independently:** runtime, real-footage share, number of AI lines, word counts. The draft's own counts were wrong in our project: one draft claimed "about 60" words of real speech where a reviewer counted 78.
2. **A 10-line diagnosis:** dramatic question, want vs need, the turn, whether each act turns (value +/-), setup/payoff split into works / missing / broken.
3. **Notes in one format:** shot IDs, problem, fix (the exact new words), seconds gained or lost, priority MUST / SHOULD / COULD, and a question for the author if the fix adds a staged fact.
4. **Every fix has a fallback** that uses only verified facts, so the author can refuse a staged line without breaking the scene.
5. **A dialogue pass:** a table of every line with keep / rewrite / add, plus a covered-names test (read the lines without speaker names; can you tell who is talking?).
6. **A cold-viewer clarity check** on the first 40 seconds and on the turn.

Example doctor note:

| Shots | Problem | Fix | Seconds | Priority | Author question |
|---|---|---|---|---|---|
| SH05, SH21 | Tomas's "I don't need help" is never said, so his later "Read it to me" breaks nothing | SH05 adds TOMAS: "I've done it alone for thirty years." | +2 | MUST | Did he say something like this? Fallback: he waves her hand off the logbook, no line |

## 5. The rounds that were run

| Round | Input | Reviewers | Simulated jury (/80) | Audience panel |
|---|---|---|---|---|
| Treatments | 3 one-page treatments | Jury + 3 viewers | 50 / 51 / 55 | Yes votes 3/3, 2/3, 1/3 (panel favourite was not the jury favourite) |
| 1 | Full script v1 (winner + steals) | Doctor + jury + 4 viewers | 56 | 3 yes / 1 no |
| 2 | Script v2 | Jury + audience; shot-list checker run; stills pulled from real clips | 59 | 3 yes / 1 no, but stronger: 4 of 4 understood the stakes before the turn (0 of 4 in round 1) |
| Author's notes | - | The human author | - | - |
| Rebuild | Script v3 on a new spine | One doctor + one cold viewer, in parallel | not scored | One viewer: "maybe" |
| Gate | All image and video prompts | Static prompt checker | - | - |

All scores are simulated. The 59 belongs to the version the author then rejected (section 7); the rebuilt script was not given an /80 score.

### How the scores moved, and why

- **Treatment winner to v1 (+1):** theme fit rose by 2 because the turn became a choice toward the other person instead of a gesture to outsiders (in example-film terms: Tomas pushing the logbook to Mara instead of telling the harbour master he will retire). Originality and visual creativity each fell by 1 because the richest AI material had been cut.
- **v1 to v2 (+3):** storytelling and character rose to 8 because the want was planted as a spoken promise early, so the later admission broke something. Structure stayed at 7: two objects (in example-film terms, the logbook and the brass key) still competed for the witness role.
- **The jury's own forecast:** "if the three remaining fixes land, about 62". We never checked it; the author's notes changed the film first.

### Review findings worth reusing

- **Backstory blocks lose younger viewers** unless they cause the turn. Keep them under about 30 seconds and tie them to the main relationship.
- **A gesture to outsiders is not a moral turn.** An announcement made to people outside the main relationship did not read as a turn for cold viewers. The turn must be a visible choice toward the other person, reversing something we saw the hero do earlier. Example: Tomas earlier pulls the logbook away from Mara; at the turn he pushes it across the table to her.
- **Plant the want on screen.** A late admission needs an earlier on-screen promise to break.
- **Check the real frames, not the script.** In round 2 the reviewer pulled stills from the real footage and found the picture contradicted a spoken line. The best fix of that round was a **2x crop of the 4K frame**: 0 seconds, 0 credits, and it also removed a readable number plate.

## 6. The fixed-or-open table, and costing every fix

### Fixed or open

Every note from the previous round is carried forward in one table, so solved problems are not reopened and unsolved ones are not lost.

| Previous note | Status | Where |
|---|---|---|
| Logbook plays no part in the turn | Open | SH21-SH24 |
| Tomas's refusal never said aloud | Fixed | SH05 new line |
| Ferry time card in the wrong place | Fixed | SH16 |
| Make the opening shorter | Not applied: author's decision (the routine stays on screen) | SH01-SH03 |

**When the author overrules a reviewer, log it as "Not applied" with the reason.** Otherwise the next reviewer raises it again.

### Costing every fix

Every proposed fix is costed against the hard budgets before it is accepted:

- **seconds** of slack above the minimum runtime (in v1 we had 12 s; cutting one optional shot would have left 4 s);
- **real-footage headroom** under the cap (we had only about 3 s of headroom);
- the **word ceiling** (v1 was at about 155 words against 150);
- **credits.**

Late in production, prefer fixes that cost **zero seconds and zero credits:** recrop, mute, retime a line, retitle a card. Regeneration is the last resort. If two fixes compete for the same seconds, the jury's "biggest problem" wins.

## 7. The human author overrides

Simulated reviewers judge a script. Only the people who know the real story can say whether it is true.

- **Gate:** nothing is generated, scripted in full or animated until the author approves the spine page. The approval, and the list of what exactly was approved, is written on the page.
- **Open questions are numbered and gate specific fixes.** Each fix says which answer it depends on. A separate to-do lists what only humans can do: record consented voice samples (with delivery notes), take reference photos, film real inserts.

### The rebuild

After round 2 (simulated 59/80, three of four simulated viewers voting yes), the author read the script and said it misrepresented the real story: it changed what happened and how it felt. **We rebuilt the spine instead of patching it.** The steps:

1. Keep the pre-notes spine as a separate file for traceability.
2. Write the author's corrections as facts, with their source (written notes).
3. Write a new spine with "what changed and why", "what the film is for" in the author's words, and "approved by the author: ..." as a list.
4. Get explicit approval before the full script.
5. Run one quick parallel pass (a doctor and one cold viewer), apply fixes, and list "not changed, for the author to decide" with the options.

The rebuild cost most of a day and lost the simulated score history. It was still right: a high simulated score on an untrue film is worthless, and the author must be able to stand behind every line.

For "The Keeper's Daughter", the equivalent would be the real Mara saying: "I never thought of leaving him. The question was whether he would let me stay." That is a different spine, not a note.

## 8. The stopping rule

**Planned:** stop the loop when the simulated jury gives storytelling 8/10 or more and the panel has no confusion about who, why, or what is at stake.

**What happened:** round 2 reached storytelling 8, but one simulated viewer still voted no and two structural notes stayed open. Then the author's notes reopened the story. After the rebuild we stopped after one quick pass, for three reasons: the author had approved the spine; the remaining notes were taste decisions he had already made; and the deadline left no room for another full round. A static prompt check came next, and after that the human review board took over (see [03. Images and characters](03-images-and-characters.md) and [templates/review-board-card.md](../templates/review-board-card.md)).

A practical rule from this:

- Stop when **the author has approved the spine**, **the 0:40 test passes**, **no shared confusion affects most of the panel**, and **every open note is either costed and scheduled or logged as the author's decision.**
- Do not chase the simulated score. Two or three rounds were enough; each round after that found smaller things.
- After the loop, comprehension is tested again on pictures, not scripts: the animatic and then the rough cut, with real viewers if you can get them ([templates/comprehension-test.md](../templates/comprehension-test.md)).

## What went wrong and what fixed it

| What went wrong | Effect | Fix |
|---|---|---|
| Draft's own counts of runtime, real share and words were wrong | Fixes were planned against false budgets | The doctor recounts the hard limits first, independently |
| Reviewers scored a script the author later called untrue | A full round of work and its score history were discarded | The author approves the spine before full scripting; rebuild, don't patch |
| Audience panel saw notes and tags in early drafts | Viewers "knew" names never said on screen | Viewer-only track: only what is on screen |
| Reviewers re-raised notes the author had already refused | Wasted review time | Log overrides as "Not applied" with the reason |
| A fix to the picture contradicted the real footage | Only found when real stills were pulled | Pull real frames into the review; prefer a crop or mute over regeneration |
| Jury and audience disagreed on the best treatment | Unclear winner | Use the disagreement: build a hybrid and list costed steals |
| Name cards in the script were dropped in the edit | The author, as a viewer, lacked details on the rough cut | Test again on the cut; diff the script against the cut |

## Checklist

- [ ] Three treatments from one materials digest, identical outline, each with "honest weaknesses"
- [ ] Jury rubric uses the contest's own criteria, fixed scale, same every round
- [ ] Jury names one strongest moment and one biggest problem, with timecodes
- [ ] 0:40 test recorded each round
- [ ] Audience panel: 3-4 distinct personas, same panel every round, viewer-only track
- [ ] Panel output aggregated into shared confusions and one single change
- [ ] Script doctor recounts the limits, then writes notes in the fixed format with fallbacks
- [ ] Every fix costed in seconds, real share, words and credits
- [ ] Fixed-or-open table carried between rounds; author overrides logged
- [ ] All scores labelled simulated wherever they appear
- [ ] Author approved the spine, and the approval is written on it
- [ ] Stopping rule met; static prompt check passed before any paid generation
