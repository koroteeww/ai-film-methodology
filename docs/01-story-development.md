# 01. Story development

This stage turns the author's material into a story that a stranger can follow in five minutes. It covers the fact base, research, three competing concepts, tests with real people, dialogue budgets and the spine page that sets the runtime. Nothing in this stage costs generation credits, and that is the point: story mistakes are cheap here and expensive later.

All examples use the invented example film **"The Keeper's Daughter"**: MARA (28) must decide whether to leave the island where her father TOMAS (64), the lighthouse keeper, is losing his sight. Locations: LIGHTHOUSE KITCHEN, HARBOUR, LAMP ROOM, FERRY DECK. Real numbers from the project this method comes from are marked as such.

## Where this stage sits

In the project, story work took about the first half of an eleven-day schedule, and it came back once more in the middle (see [02. Review loop](02-review-loop.md)). Day numbers match [00. Overview](00-overview.md).

| Day (approx.) | What happened |
|---|---|
| 1 | Contest rules read, the source material inventoried |
| 2-3 | The source archive mined into a fact base; first scenarios; a production plan |
| 4 | Jury research; three concepts written and scored; a blind logline test kit prepared; a capped platform pilot with three test clips ([04, section 2](04-video-generation.md#2-pilots-before-mass-generation)) |
| 5-6 | The author watched the test clips as a stranger and could not follow them; the script rewritten with spoken lines; deep research on model prompting and drama craft; a rules file distilled from it |
| 7 | Materials digest, treatment bake-off, simulated review rounds (doc 02) |
| 8 | The author's notes forced a spine rebuild |
| 9-11 | Frames approved, clips, score, edit, delivery |

If you are an agent: do the steps below in this order. Do not write a full script before the spine page is approved by the human author.

## 1. Build a fact base before you write anything

If the film is based on true events, the first job is a fact base: every true thing you might use, with a source and a status tag. Every later document cites it.

### Mining the source archive

If your film is based on true events documented in written notes, have an LLM mine them with strict rules. The prompt skeleton is in [templates/archive-mining-prompts.md](../templates/archive-mining-prompts.md). The rules that mattered:

- **Only what is written.** If the notes do not say it, the answer is `NOT FOUND`. No guessing, no filling gaps.
- **Cite every fact:** note name and date.
- **Quote the source exactly,** at most two sentences per quote, with a translation if needed.
- **Tag each item:** `REAL` (documented), `UNCERTAIN`, `FEELING` (a person's inner state, as written), and `PRIVATE` (money, health, legal matters, other people's private lives). Private items are listed so you know they exist, and they never go on screen.
- **Prefer sensory detail over summary:** weather, clothes, objects, exact words.
- **Mark AI summaries.** If a note is itself an AI summary, say so; it is weaker evidence.
- **End with a gaps list:** what only the people who were there can answer.

Run it in two rounds: first a timeline, turning points, drama material, the best quotes and a photo/video inventory; then numbered scene-detail questions for the people who were there (place, weather, clothes, objects, exact words).

### The materials digest

Before writing any treatment, compress the fact base into one materials digest: hard limits (length, AI share, real-footage cap, consent, banned content); people and their documented facts; the story line the author insists on; real footage with transcripts and in-points; approved AI assets; ideas from earlier drafts ranked by how often they won; and a "never on screen" list.

### Fact tags on every beat and every line

Every beat, shot and spoken line carries a tag, and the tag survives every rewrite. Reviewers use the tags to catch a reconstruction presented as fact.

| Tag | Meaning | Example ("The Keeper's Daughter", treated as if based on a real family) |
|---|---|---|
| `fact` | Documented, with a source | Tomas kept the light for 30 years (logbook) |
| `staged-fact` | A staged image or line for something that did happen | Tomas misreading the logbook at night (he did lose his sight; this exact moment is staged) |
| `own-words` | A line a real person actually said | Mara: "I'll come back every weekend." |
| `real` | Footage or audio we have | A phone clip of the real harbour |
| `invented` | Must be labelled in the disclosure | The ferry captain is a composite character |
| `private` | Fact base only; never on screen | Tomas's medical records, the family's finances |

The same tag names are used in the shot list, the shot cards and the checker ([shot-card.md](../templates/shot-card.md)). Two rules came out of using the tags:

- **A label can go on an image but not on a spoken line.** If a fact is uncertain, the dialogue uses the safer, less specific wording; the picture can carry a "reconstruction" caption.
- **A staged image is never a new event.** Keep the real chronology. Do not manufacture obstacles (invented refusals, arguments, accidents) about real people.

## 2. Research: craft, the jury, and checking the research itself

We used research agents three ways. Summarize their output in your own rules file; do not paste report text into your project.

### Deep research on screenwriting craft

A deep-research prompt on short-film craft for a film with little or no dialogue. Skeleton: [templates/deep-research-screenwriting-prompt.md](../templates/deep-research-screenwriting-prompt.md). What made the prompt work:

- a **role** (a team: dramaturg, editor, prompt engineer) and full project context, plus "do not research the people in the story";
- **the concrete problem you observed** (for us: a test viewer could not tell who anyone was);
- **named primary sources** to read first and **numbered questions** (show-don't-tell, montage, short structure, motifs, rhythm, music and silence, AI-film failure modes);
- **a strict output format:** a rulebook (rule / why / how / example), playbooks, a shot-card template, a traps list, a yes/no checklist;
- **evidence labels with dates** (official / platform / community) and a closing "what I could not verify".

A later three-track version added model prompting and the vendor's prompt-optimizer skill; see [04. Video generation](04-video-generation.md).

### Jury research

A research agent read the contest's official page, terms and FAQ, and any press about earlier editions. Lessons:

- **Separate confirmed criteria from third-party weightings.** The official pages listed about ten criteria (story, originality, character, structure, visual and technical craft, sound, theme fit, use of the tools). Percentage weights found on third-party sites were labelled unconfirmed and never treated as fact.
- **Check who sees your film first.** Terms may let screeners cut entries before the jury. If jury names are not published, design for a generic expert panel.
- **Study strong past entries for shape, not style.** The best-received films we studied shared a pattern: a small story, one main character, one moral turn, an object as a witness, and AI serving the story. None tried to cover years of events. This one finding made us drop our first script, a long chronicle told in chapters.

### Audit the research against your fact base

Reports are confident and sometimes wrong for your project. Ours repeated an unverified detail that had come from our own brief, reordered documented events for drama, and proposed back-view shots that broke a face rule. Keep a "what we do not take" table: claim, why it is rejected, the correction. Then write a short rules file with an explicit precedence order: **the author's hard rules > the research digest > earlier notes.** State in it that none of the proposed prompts had been rendered yet.

## 3. Three concepts and a rubric

Do not polish one idea. Write three contrasting concepts from the same fact base, in identical one-pagers, so they can be compared side by side. Template: [templates/concept-one-pager.md](../templates/concept-one-pager.md).

Each one-pager states: logline, the viewer's dramatic question, what the viewer gets, a ~130-word synopsis, a beat table (time, what happens, value before -> after), what to take or cut from the current draft, music, fact status per beat, risks, variants.

Before writing a concept from a true story, map each documented fact to the drama it carries (in the example film: a ferry timetable is a deadline, failing sight is a secret, a lens cleaned by touch is pride, a cloth changing hands is trust). **If the central conflict is not documented, the concept cannot be made honestly.** Score it low on "enough facts without invention", however good it sounds.

Example, "The Keeper's Daughter":

| Concept | Angle | Logline |
|---|---|---|
| A. The Last Watch | Duty | When her father can no longer see the lamp, Mara must choose between the job offer on the mainland and the light that has kept the harbour safe for 30 years. |
| B. Lamp Lessons | Role reversal | A father who taught his daughter to read the sea now needs her to read his logbook, and neither will say it aloud. |
| C. The Ferry Ticket | Rival offer | A mainland job will hold Mara's place until the end of the month; every ferry she does not take says something she cannot. |

### The rubric

Score 1-5 on ten equal-weight criteria, max 50. Template: [templates/concept-scoring-rubric.md](../templates/concept-scoring-rubric.md). Our criteria came from the jury research plus our own rules:

1. Understandable in one sentence by minute 1
2. Emotion for a stranger
3. Originality
4. Why AI is needed here
5. Character development
6. Face consistency (how many ages of one face must the models hold?)
7. Theme fit
8. Does not read like a list of achievements
9. Enough facts without invention
10. Feasible by the deadline

Real numbers from the project (scored by an LLM, so treat them as a structured opinion, not a measurement): the existing script scored **29/50**; the three new concepts scored **41, 38 and 38**. The winner was the only one where AI was irreplaceable: it showed things a camera could not film. The concept that scored highest on clarity and emotion scored lowest on originality, because juries have seen that premise many times. After the full scenario was written, a re-score on the same rubric gave **43/50**, and listed the three weakest spots with fixes that needed no rewrite.

**Merge pattern:** take the top concept as the spine; borrow only documented elements from the others; take at most one image-rhyme from the third rather than a parallel storyline; cut everything that reads as a list of events.

## 4. Test with real people, cheaply

Simulated reviewers (doc 02) read scripts; real people react to words and pictures. Two cheap tests, both before mass generation.

### Blind logline test (15 minutes)

Kit: [templates/logline-test-kit.md](../templates/logline-test-kit.md).

- **Who:** 3-5 people who do not know the story or that it is based on real events. Mix genders; at least one from outside film; at least one who matches the jury's language and background.
- **What they see:** one context line with the format only (length, style), then the loglines, numbered.
- **Three questions:** Which film would you watch first, and why (one sentence)? Which last, and why? What is the one you picked really about (one sentence)?
- **Counterbalance order.** Two versions of the sheet with the concepts in different positions, alternated per respondent. The answer key lives in a separate file that is never sent.
- **Never reveal** authorship, or which option the team or the AI assistant prefers.

**Reading the answers:** the winner is the one most often picked first; ties go to the one fewest people picked last. The "really about" answer matters more than the pick: if the retelling misses your meaning, fix the logline even if it won. Words like "touching" or "I recognised myself" reach the heart; "interesting" and "unusual" only reach the head. 3-5 answers are not statistics, but two of three independent picks for the same option is a strong signal.

Honest note: we prepared this kit on day 4, but the author chose the concept the same day and the answers were never recorded in the project. We would run it before choosing next time; it costs 15 minutes.

### The 60-second comprehension test

Kit: [templates/comprehension-test.md](../templates/comprehension-test.md).

Make a rough animatic of the first ~60 seconds: stills, name and relation captions, scratch dialogue (text-to-speech is fine). Show it to three people who know nothing, with no explanation, and ask factual questions. Fix every wrong answer before you generate in bulk. Optional passes: sound only, and muted.

For "The Keeper's Daughter", the questions would be: Who is the old man? Is he her father or her employer? Why can't he do the job any more? What is pulling her away?

What we actually did: we planned the 60-second test with strangers. Before it, the author watched the first three generated clips "as a stranger" and could not say who the people were or how they related to the hero. That single cold viewing did the test's job and forced the rewrite described next. Later, on the rough cut, the author again said the viewer "lacks details"; the cause was that name cards and date stamps in the script had been dropped by the edit script. Run the test on the animatic, and again on the rough cut.

## 5. Why the early versions failed

| Version | Shape | Why it failed | Fix |
|---|---|---|---|
| 1-2 | A long chronicle in chapters | Read like a list of events: one thing after another, several looks of the same face (consistency risk), weak on one-sentence clarity (29/50) | Concepts and rubric; pick a small story with one turn |
| 3 | Silent, wordless, images and music only | Beautiful, but a cold viewer could not tell who anyone was or how they were related | Short spoken English lines on the speaker's face; each person named aloud before their image moves; the two main characters established in the first 30 seconds |
| Later drafts | Spoken, but over budget | 155-177 spoken words against a 90-140 band; too many time jumps for five minutes | Word budget; cut words before seconds; fewer time jumps |

**Lesson:** a wordless film is hard mode. Wordless craft (changing motifs, mirrored opening and closing images, reactions instead of events) still applies, but with several people in five minutes, a stranger needs names and short lines.

### Exposition rules that came out of it

- In the first 30 seconds, establish who the hero is, who the other main person is, why the hero is alone, and what the hero wants.
- **Name each person aloud once, and caption them, before you animate them.** Matching faces or gestures do not explain family relations. Example: Mara, over an old photo: "My father, the year he took the light." Caption: `TOMAS - keeper since 1994`.
- Scope for 5-6 minutes: a handful of named people and two or three time layers. Return to one orienting anchor (the same logbook page, the same window) before each time change.
- If a close-up is meaningful only to someone who knows the backstory, the event in front of it is missing.

## 6. Drama and dialogue rules

### Drama

- **One central question** at the top of the script. Cut any shot that does not move its answer. Example: *Will Mara leave the island while her father still needs her?*
- **Every act has one value change** (state A -> state B), ideally one verb.
- **Emotion as a decision, not an adjective:** action verb plus resistance. "Reaches for the ferry ticket -> stops -> folds it -> puts it under the lamp."
- **Event -> reaction -> choice** in every important shot. A visible stimulus comes before every reaction.
- **Objects change meaning.** Plant plainly, develop in a new context, pay off through action. In five minutes only about three motifs get a full arc. Example: the lens cloth is Tomas's routine (SH09), the proof he can no longer see when Mara takes it from him (SH13), and the thing they hold together at the end (SH22).
- **The low point removes the old strategy,** not just the mood: Tomas's "The light doesn't need my eyes" (SH11) ends when Mara takes the cloth and he lets her (SH13-SH14).
- **End on changed behaviour, then stop.** No statistics or captions after the ending; those belong in the entry form.

### Dialogue

- Lines are **addressed to someone or something in the scene,** not to the lens. A line that lists facts to camera reads as a report or a lecture.
- **Clear on one hearing.** A metaphor that needs decoding fails in a short film. Offer the author A/B/C alternatives plus a free slot.
- **Short lines carry facts; actions carry subtext.** "Your turn to wind it." beats a speech about inheritance.
- **Tag every line** with the same tags: `own-words` (what a real person said), `staged-fact` (a dramatized line in a situation the author confirms happened), `invented` (only in a clearly marked imagined moment), `real` (a real recording). Keep a separate cut-first order.

### Budgets

| Budget | Value used | Notes |
|---|---|---|
| Spoken lines, whole film | 12-18 | For a 5-6 minute film |
| Spoken English words, whole film | 90-140 (later ceiling 150) | Count all speech, AI and real, on one basis |
| Pace inside a clip | 1.5-2 words per second | A 6-word line takes 3-4 s inside an 8-10 s clip |
| Pace ceiling | about 2.5 words per second of speaking time | Above this, generated speech gets rushed |
| Named people | about 4 | |
| Time layers | about 3 | |

Keep a "cut first" order for lines. When over budget, **cut words before seconds.** Our first full draft was at about 155 words, over the 150 ceiling; a dialogue pass brought it to 143.

Example line ledger, "The Keeper's Daughter" (tags shown as if the film were based on a real family; in [tools/examples](../tools/examples/shotlist.csv) it is fiction, so every shot there is `invented`):

| Shot | Speaker | Line | Tag | Words | ~Seconds |
|---|---|---|---|---|---|
| SH05 | MARA | "The ferry leaves at six." | own-words | 5 | 3 |
| SH11 | TOMAS | "The light doesn't need my eyes." | staged-fact | 6 | 3.5 |
| SH20 | TOMAS | "You forgot something?" | invented | 3 | 2 |

## 7. From spine to runtime

### The spine page

One page, approved by the author before anything is scripted in full. Template: [templates/story-spine.md](../templates/story-spine.md). It holds a one-breath logline and dramatic question; want vs need; a named structure (we used hero's journey stages); one physical motif and the shots it appears in; setup -> payoff rhymes; a timed shot map (act, shot, seconds, what we see and hear, reuse / new); the numbers checked by hand; an asset budget in credits; and rules and risks with their sources.

Example spine core:

| Field | "The Keeper's Daughter" |
|---|---|
| Want | Mara: take the mainland job. Tomas: keep the light himself |
| Need | Mara: stop choosing between leaving and loving. Tomas: let someone help |
| Lowest point | The night in the LAMP ROOM: he cleans the lens by touch and says the light doesn't need his eyes (SH09-SH11) |
| Choice | At the ferry horn, Mara picks up her bag and walks back down the gangway (SH18) |
| Opening / closing image | Tomas setting two cups by feel (SH04) / two hands on one cloth in the LAMP ROOM at dusk (SH22) |

Treatments (one level more detailed than the spine) use [templates/treatment-outline.md](../templates/treatment-outline.md); doc 02 explains how three of them competed.

### Getting to the runtime

- Give **turning-point shots 8-11 seconds** and everything else 3-8 seconds.
- **Verify the numbers by hand on the spine** before the full script is built: total content, shot count, real-footage share, AI share, words.
- Then validate the shot list with a script: runtime window, shot count, real-footage cap, minimum AI share, a fact tag and fallback per shot (see [06. Edit and delivery](06-edit-and-delivery.md)).
- **Trim montage shots first, never turning points.**
- Keep the content above the contest's minimum with a margin; one of our fixes could not be afforded because cutting one shot would have dropped the film below the contest's minimum runtime.

Real numbers: the rebuilt script came to 51 shots and 300 seconds of content; after the author's notes on the animatic the final cut was 56 shots and about five and a half minutes.

## 8. True-story ethics

These rules came from the author and from contest terms we read. Where a rule is a requirement, it is because the terms said so; check your own.

- **No invented facts presented as real.** Small dramatized lines are fine if the author confirms the situation happened.
- **Invented characters are tagged and disclosed.** Contest terms often require an AI disclosure. The disclosure card had to stay literally true, so it was updated each time the script added something staged or invented (see [07. Provenance, consent and rules](07-provenance-consent-rules.md)).
- **Real third parties are not named or shown.** Sensitive real events (money, legal matters, conflict) become a soft image or are dropped; any on-screen claim needs proof you could show.
- **Imagined words of real people who cannot confirm them** only in a clearly marked imagined moment, never presented as their real voice.
- **Stand-in locations and props, and AI touch-ups of real footage, are normal filmmaking.** They are not lies, as long as the event they show happened.
- **The people who lived the story have the last word on what is true.** See doc 02 for how that forced a spine rebuild.

## What went wrong and what fixed it

| What went wrong | Effect | Fix |
|---|---|---|
| First script was a long chronicle in chapters | Read like a list of events; 29/50 on our rubric | Three concepts scored on a jury-derived rubric; a small story with one turn |
| Silent version | The author, watching cold, could not tell who anyone was | Short spoken lines; name people before they move; establish the two main characters in 30 s |
| Script had name cards; the edit script dropped them | The viewer "lacks details" on the rough cut | Diff script vs cut; add stamps, name cards, burned-in subtitles at zero credit cost |
| Deep-research report took a detail from our own brief as fact, reordered events, broke a face rule | Risk of an untrue film | "What we do not take" table; precedence: author > research > notes |
| Drafts at 155-177 spoken words | Rushed generated speech; lecture feel | Word budget, cut-first order, cut words before seconds |
| Logline test prepared but not run before choosing | Concept chosen on internal scores only | Run the 15-minute test before choosing; it costs nothing |
| An important story thread silently dropped in a rewrite | Caught only by the author | Keep a separate list of story threads; check it on every rewrite |

## Checklist

- [ ] Archive mined with strict rules; every fact has a source and a tag; gaps list sent to the author
- [ ] Materials digest written; it has a "never on screen" section
- [ ] Jury research separates confirmed criteria from third-party claims
- [ ] Deep-research output audited against the fact base; rules file states precedence
- [ ] Three concepts in identical one-pagers, scored on a 10-criterion rubric
- [ ] Blind logline test run with 3-5 strangers, order counterbalanced, key kept separate
- [ ] Central question written at the top of the script
- [ ] Every person named aloud and captioned before their image moves
- [ ] Line and word budgets set; every line tagged and counted
- [ ] Spine page approved by the author, approval recorded on the page
- [ ] Numbers checked by hand on the spine, then by script on the shot list
- [ ] 60-second comprehension test on the animatic; every wrong answer fixed
- [ ] Ethics rules applied; every "must disclose" rule cites its source
