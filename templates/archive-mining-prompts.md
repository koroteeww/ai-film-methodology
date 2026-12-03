# Archive-mining prompts (extract, follow-up questions, materials digest)

**Use it when** your story material lives in a large archive (a notes vault, interview transcripts, research notes, chat exports, a photo library) and you want an AI agent to pull out concrete, visual, sourced material without inventing anything.

Related: [01 Story development](../docs/01-story-development.md) · [07 Provenance, consent, rules](../docs/07-provenance-consent-rules.md) · [story-spine.md](story-spine.md)

Three prompts, run in order: **1. Extract** (broad pass), **2. Follow-up questions** (scene details), **3. Materials digest** (one file every writer works from).

---

## 1. Extract prompt (blank)

```text
ROLE
You are a documentary researcher and story editor with full read access to <ARCHIVE>.
The film has <NO VOICE-OVER / FEW LINES>, so it needs VISUAL, CONCRETE material.

RULES
- Use only what is written in the archive. If something is missing, write NOT FOUND.
- Cite every item: [[<NOTE NAME>]] + date.
- Quote the source's own words exactly, at most 2 sentences, plus a translation if needed.
- Tag each item: REAL (stated as fact) / UNCERTAIN / FEELING (opinion or mood).
- Tag [PRIVATE] for money, health, legal matters, other people's private information
  and politics. Include them in this report, but they never go on screen.
- Skip notes marked private. Note when a source is only an AI summary.
- Follow links between notes. Prefer sensory detail: place, light, weather, objects, gestures.

SECTIONS
A. Timeline table: date | place | event | who | feeling | source
B. 5-8 turning points: belief before -> exact moment -> belief after -> who caused it
   -> one visual image -> source
C. Drama material: flaw, want vs need, lowest point, restart trigger, who believed,
   recurring objects
D-<X>. One section per key relationship or theme: <LIST>
<X+1>. The 20 strongest quotes in the source's own words
<X+2>. Visual inventory: existing photos and videos (file, date, what is in it)
<X+3>. Gaps: what the film needs and the archive does not contain

FORMAT
Markdown, tables. No intro, no advice.
```

## 2. Follow-up questions prompt (blank)

```text
ROLE
Same researcher. Now I need scene details: place, time of day, weather, clothes,
objects, gestures, exact words, bodily feeling.

RULES
Same as before (archive only, NOT FOUND, cite note + date, REAL / UNCERTAIN / FEELING,
[PRIVATE]). Search daily notes and chat exports too. Answers <= 5 lines each.

QUESTIONS
Act 1
1. <ONE CONCRETE QUESTION>
2. ...
Act 2
<N>. ...

FORMAT
Numbered answers exactly 1..<N>, then "STRONGEST VISUAL DETAILS FOUND": top 10.
```

## 3. Materials digest (blank)

```markdown
# Materials digest: <PROJECT> (<DATE>)
Tags (same names as in the shot list): `fact` (sourced) · `staged-fact` · `own-words` · `real` (footage/audio we have) · `invented` (must be labelled) · `private` (never on screen)

## 1. Hard limits
Length, aspect, resolution, rating, subtitles, minimum AI share, real-footage cap, consent, banned content. What judges look for (with source).

## 2. People
| Who | Facts (tagged, sourced) | Look (wardrobe per period) | Consent status |

## 3. Fixed story lines the author insists on

## 4. Real footage and audio inventory
| ID | File | What | Sound | Usable seconds | In-point of the best line |

## 5. Approved AI assets so far

## 6. Ideas from earlier drafts, ranked by how often they survived, with weaknesses

## 7. Never on screen
<PRIVATE ITEMS, THIRD PARTIES, BANNED SYMBOLS>
```

---

## Filled example: "The Keeper's Daughter"

The archive here is the director's research vault: notes from two interviews with a retired lighthouse keeper (consented, used for detail only, never shown or named), location-scouting notes and a photo folder.

**Extract, section B (one turning point):**

| Before | Exact moment | After | Caused by | Visual image | Source |
|---|---|---|---|---|---|
| "The light was mine; nobody touched it." (REAL) | Keeper could not read the lens-cleaning log and asked his son to read it aloud (REAL) | Started doing rounds by touch and counting steps (REAL) | Failing sight | A hand counting brass rungs on the lamp-room ladder | [[interview-2]] 14 Mar |

**Follow-up question and answer:**

```text
7. What did the keeper do with his hands while waiting for the lamp to warm up?
-> REAL: "I always put my palm flat on the glass, to feel it warm." [[interview-2]] 14 Mar.
   FEELING: he called it "saying good evening to her".
```

**Digest, section 7 (never on screen):** the interviewee's name, his family, his town, his health records [PRIVATE].

The palm-on-the-glass gesture became Tomas's gesture in the lamp room (SH09) as an invented scene inspired by a real detail; the digest tags it "INVENTED, inspired by interview".

---

## Notes from use

1. **"NOT FOUND" is the most useful answer.** It stops the model from filling gaps with plausible fiction, and the gaps list tells you exactly what to ask the author.
2. **Tags travel.** Extraction tags (REAL / UNCERTAIN / FEELING and [PRIVATE]) say how sure the source is. In the digest each item also gets a truth tag from the shot-list set (`fact`, `staged-fact`, `own-words`, `real`, `invented`, `private`), and that tag was carried into the spine and every script draft. Reviewers later used it to catch a reconstruction presented as fact.
3. **Private items are listed, not shown.** Including [PRIVATE] items in the report lets the writer understand the story, while the "never on screen" list keeps them out of the film.
4. **Run a second, narrow pass.** The broad extract gives arcs; numbered follow-up questions give the gesture, the weather and the exact words a shot needs.
5. **One digest, many writers.** Every treatment writer and reviewer worked from the same materials digest, so disagreements were about drama, not about facts.
6. **For large photo archives, show numbered contact sheets.** Ask people about letters or numbers on a sheet they can see, with dates and places in words, never about file names.
