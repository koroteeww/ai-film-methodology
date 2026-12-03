# Deep-research prompt (screenwriting craft and model prompting)

**Use it when** you hit a problem you cannot solve from your own notes (a viewer did not understand the story, clips look wrong, you do not know a model's prompt rules) and want a deep-research tool to read primary sources and return rules you can apply shot by shot.

Related: [01 Story development](../docs/01-story-development.md) · [04 Video generation](../docs/04-video-generation.md) · [08 Working with AI agents](../docs/08-working-with-ai-agents.md)

This is the prompt you send. The research report that comes back belongs to you only as input: summarise what you learned in your own words, and do not paste the report into public material.

---

## Blank template

```text
ROLE
You are a team of <N> experts working together:
- <EXPERT 1, e.g. prompt engineer for the <VIDEO MODEL> family>
- <EXPERT 2, e.g. tooling analyst who reads vendor docs and skills>
- <EXPERT 3, e.g. dramaturg and editor of short films>

GOAL
Practical rules that an AI screenwriter and prompt writer can apply shot by shot.
No theory essays.

PROJECT CONTEXT (context only; do not research the people in the story)
- Film: <LENGTH> min, <ASPECT>, for <AN AI FILM CONTEST>, <SHARE>% generated.
- Clips: <MIN>-<MAX> s each, about <N> shots, image-to-video from approved first frames.
- Speech: <NONE / SHORT ENGLISH LINES SPOKEN ON CAMERA>. Music: instrumental, added in the edit.
- Story spine: <ONE SENTENCE>. Acts: <ACT LIST>. Motifs: <LIST>.
- Hard limits: <REAL-FOOTAGE CAP, BANNED CONTENT, CONSENT RULES, TRUTH RULES>.

THE PROBLEM WE OBSERVED
<WHAT WENT WRONG, CONCRETELY: "A test viewer could not tell who X was after 60 s";
"Characters who should be silent move their lips">

TRACK 1: <MODEL> PROMPTING
Read first: <OFFICIAL PROMPT GUIDE>, <MODEL RELEASE NOTES>, <PLATFORM DOCS>.
Questions:
1. Best prompt structure for image-to-video from a first frame.
2. How to describe motion and timing; how many actions per clip.
3. Camera moves: wording that works; how many per clip.
4. Emotion: how to make it visible without over-acting.
5. Dialogue and audio: one speaker, silent listeners, voice references.
6. Multi-shot generation: when it works, when to split.
7. Consistency of faces, costume and set across clips.
8. Negatives: what helps, what is ignored.
9. Differences between <VERSION A> and <VERSION B>.
Deliverables: a rulebook with a source per rule; fill-in templates per shot type;
before/after rewrites of these test prompts: <PASTE 2-3 OF YOUR OWN PROMPTS>.

TRACK 2: <VENDOR PROMPT-OPTIMIZER SKILL OR TOOL>
What it is, where its files live, its rules, inputs and outputs, limits, two examples.

TRACK 3: DRAMA CRAFT FOR A <LENGTH>-MINUTE FILM
Questions:
1. Exposition without voice-over: who is who in the first 40 s.
2. Dialogue economy: how many lines and words fit.
3. An active protagonist: decisions, not moods.
4. Emotion design: stimulus, reaction, choice.
5. Motifs and payoffs that fit into 5 minutes.
6. Ethics of dramatising true events (if relevant).
7. What juries of AI film contests reward and punish (slideshow feel, morphing,
   floaty cameras, inconsistent faces).

SOURCES
Primary sources first: craft authors, director interviews, juror statements, official docs.
Cite every claim with a link. Quote at most one short sentence per source.

OUTPUT FORMAT (strict)
A. Executive summary: the top 10 actions, most important first.
B. Rules: each as Rule / Why / How to apply / Example.
C. Templates and rewrites (Track 1 deliverables).
D. Evidence labels on every claim: Official / Platform / Community, with URL and date.
E. Contradictions between sources.
F. What you could not verify.
G. A 20-item yes/no checklist for a script.
Dense. No intro, no filler.
```

---

## Filled example: "The Keeper's Daughter" (abridged)

```text
ROLE
You are a team of three experts: a prompt engineer for the Seedance 2.5 and 2.0 video
models; a tooling analyst who reads vendor docs and prompt-optimizer skills; and a
dramaturg and editor of short films.

GOAL
Practical rules an AI screenwriter can apply shot by shot. No theory essays.

PROJECT CONTEXT (context only)
- Film: 5 min, 16:9, for an AI film contest, about 95% generated.
- Clips: 4-15 s, about 23 shots, image-to-video from approved first frames.
- Speech: five short English lines spoken on camera by two characters.
- Spine: a daughter decides whether to leave the island where her father, the
  lighthouse keeper, is losing his sight. Acts: kitchen, lamp room, ferry deck and harbour.
  Motif: the lens cloth.
- Hard limits: no text in generated images; no logos, flags or modern buildings;
  one real performer (signed consent) plays the daughter; the father is fully synthetic.

THE PROBLEM WE OBSERVED
Two of five test viewers read the father's missed cup handle as clumsiness, not failing
sight. In two test clips the father's lips moved while the daughter spoke.

TRACK 1: SEEDANCE PROMPTING
Read first: the official Seedance 2.5 prompt guide; BytePlus ModelArk model docs.
Questions 1-9 as in the template. Rewrite these test prompts: <SH05 prompt>, <SH13 prompt>.

TRACK 2: the vendor's Seedance prompt-optimizer skill (sd25-pe).

TRACK 3: questions 1-5 and 7 as in the template (question 6 does not apply: fiction).

SOURCES / OUTPUT FORMAT: as in the template.
```

---

## Notes from use

1. **Give the observed problem, not just the topic.** "A viewer could not tell who anyone was" produced specific fixes (name relations aloud once, caption them in the edit, return to an anchor image). A topic alone produced general essays.
2. **Ask for evidence labels and a "could not verify" list.** Official, platform and community claims carry different weight. Labels let you test the doubtful ones cheaply instead of trusting them.
3. **Audit the report against your own facts.** Our report repeated an unverified detail that came from our own brief, reordered documented events for drama, and proposed back-view shots that broke a face rule. Keep a "rejected claims" table with the reason for each.
4. **Digest it into a short rules file with a precedence order.** Owner's hard rules beat the research digest, which beats older notes. State in the digest that none of the proposed prompts were actually rendered.
5. **Say "do not research the people in the story".** For a film based on real events, the context section is context only. Otherwise the tool spends its budget on the people instead of the craft.
6. **Third-party output stays private.** Summarise what you learned in a few lines in your own words and name the source. Do not republish the report or the vendor's guide.
