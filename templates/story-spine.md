# Story spine page (with scene cards)

**Use it when** a concept has been chosen and you need one page the author approves before anything is scripted in full, prompted or generated.

Related: [01 Story development](../docs/01-story-development.md) · [treatment-outline.md](treatment-outline.md) · [shot-card.md](shot-card.md)

Nothing is generated until the author approves this page. Record the approval on the page.

---

## Blank template

```markdown
# Spine <VERSION>: <TITLE> (<DATE>, status: <WAITING FOR AUTHOR OK / APPROVED BY AUTHOR ON DATE>)

- Replaces: <PREVIOUS VERSION>
- What changed and why: <3-5 BULLETS>
- What the film is for (author's words): "<...>"
- Approved by the author: <LIST OF ITEMS, OR "NOTHING YET">

## The film in one breath
| Field | Answer |
|---|---|
| Logline | <ONE SENTENCE> |
| Dramatic question | <YES/NO QUESTION> |
| Theme in one line | <...> |
| Hero and flaw | <...> |
| Want (outer goal) | <...> |
| Need (inner change) | <...> |
| Helper / opponent | <...> |
| Lowest point (old strategy removed) | <...> |
| Choice | <...> |
| Opening image | <...> |
| Ending image (mirror of the opening) | <...> |

## Acts
| Act | Time | One verb | Value before -> after | Visual motif state | Music section |
|---|---|---|---|---|---|

## Motif and rhymes
- Physical motif: <OBJECT>; appears in <SHOTS>; meaning at each appearance: <...>
- Setup -> payoff pairs: <SETUP SHOT> -> <PAYOFF SHOT>

## Shot map (<TARGET RUNTIME>, real share <N>%)
| Act | # | Shot | s | What we see / hear | Source (REUSE / REFRAME / NEW / REAL) |

## Numbers (checked by hand)
Content <S> s (window <MIN>-<MAX>), shots <N>, spoken lines <N> (<WORDS> words), real <S> s (<N>% vs cap <N>%).

## Asset budget
New character sheets <N>, set plates <N>, first frames <N> x <TRIES> tries, video seconds <S> x <TAKE MULTIPLIER> ~ <CREDITS> credits.

## Rules and risks, with sources
- Disclosure card text: <...>
- Invented elements (labelled): <...>
- Never shown: <...>
- Open fact conflicts: <...>
```

## Scene card (blank)

```markdown
### <SCENE ID> - <LOCATION, TIME OF DAY> (act <N>)
- Purpose: <WHAT THE SCENE DOES FOR THE STORY, ONE VERB>
- Before -> after: <VALUE CHANGE>
- Visual motif: <STATE OF THE MOTIF HERE>
- Characters: <IDS> (consent status: <SIGNED / SYNTHETIC>)
- Location + light: <...>
- Music: <CUE, TIMECODE OR SILENCE>
- Shots: <SH IDS, ONE LINE EACH>
- No words needed because: <WHAT THE PICTURE ALREADY SAYS>
- Truth tag: fact / staged-fact / own-words / real / invented (labelled)
```

---

## Filled example: "The Keeper's Daughter", spine v2

```markdown
# Spine v2: The Keeper's Daughter (status: APPROVED BY AUTHOR, day 3)

- Replaces: spine v1
- What changed and why: Mara now stays (author's choice); the storm subplot is cut; the lens cloth replaces the logbook (no readable text needed).
- What the film is for: "Caring for someone can mean letting them help you."
- Approved: logline, ending, cloth motif, five lines.

## The film in one breath
| Field | Answer |
|---|---|
| Logline | A daughter packed for a mainland job discovers her father, the lighthouse keeper, is losing his sight, and must decide at the ferry horn whether leaving is freedom or flight. |
| Dramatic question | Will Mara get on the ferry? |
| Theme | Staying can be a choice, not a duty. |
| Hero and flaw | Mara, 28; she leaves before anyone can ask her to stay. |
| Want | To take the mainland job. |
| Need | To let her father need her, and to choose it herself. |
| Helper / opponent | Tomas, 64, both: he hides his sight to protect her plan. |
| Lowest point | The LAMP ROOM at night: he cleans the lens by touch and says the light doesn't need his eyes (SH09-SH11). |
| Choice | At the ferry horn she picks up her bag and walks back down the gangway (SH18). |
| Opening image | After the title card and the real harbour: Tomas sets two cups by feel (SH04). |
| Ending image | Two hands on one cloth in the LAMP ROOM at dusk (SH22). |

## Acts
| Act | Time | Verb | Value | Motif (lens cloth) | Music |
|---|---|---|---|---|---|
| 1 Kitchen | 0:00-1:08 | notices | routine -> doubt | not yet seen | M1 piano |
| 2 Lamp room | 1:08-2:33 | learns | denial -> truth | in his hand, then taken by her | M2 quartet, silence over the beam |
| 3 Ferry deck and harbour | 2:33-4:40 | chooses | flight -> choice | held by both | M5 finale |

## Motif and rhymes
- Lens cloth: his routine (SH09), taken by Mara (SH13), held by both (SH22).
- Setup -> payoff: his hand misses the cup (SH06) -> two hands on one cloth (SH22).

## Numbers (checked by hand)
Content 280 s (window 270-330 s), 23 shots, 5 lines (23 words), real 12 s (4.3% vs cap 15%, an example value; set it from your rules). Same shots as [tools/examples/shotlist.csv](../tools/examples/shotlist.csv).
```

**Scene card example:**

```markdown
### SC2 - LAMP ROOM, night (act 2)
- Purpose: Tomas's secret comes out.
- Before -> after: denial -> truth.
- Visual motif: the lens cloth passes from his hand to hers.
- Characters: MARA (performer, consent signed), TOMAS (synthetic).
- Location + light: lamp room, warm lamp light from the lens, blue night outside.
- Music: M2 from 1:08; silence from 2:00 over the beam (SH12).
- Shots: SH08 Mara follows him up the stairs; SH09 he cleans the lens by touch; SH10-SH11 the two lines; SH12 the beam; SH13 she takes the cloth; SH14 he lets her.
- No words needed because: his hand working by touch says he cannot see.
- Truth tag: invented (fiction).
```

---

## Notes from use

1. **The author approves the spine, then you build.** When the author said a draft did not match the documented facts, we rebuilt the spine from scratch instead of patching scenes. We kept the old draft for traceability and listed exactly what the author approved.
2. **One value change per act, ideally one verb.** Write the dramatic question at the top and cut any shot that does not move its answer.
3. **The low point removes the hero's old strategy.** Sadness is not a low point. Tomas's plan to hide his sight fails when Mara takes the cloth; that is what makes her choice at the horn meaningful.
4. **About three motifs get a full arc in five minutes.** Plant plainly, develop in a changed context, pay off through action. Everything else is decoration.
5. **Check numbers by hand on the spine.** Runtime, shot count, words and real share were wrong in one draft's own header. A hand count on the spine is cheaper than a broken script.
6. **Check that nothing important silently dropped out.** A recurring motif vanished between two versions and only the author caught it. A short arcs list on the spine makes this check easy.
