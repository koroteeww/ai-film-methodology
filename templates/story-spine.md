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
- Truth tag: fact / staged image of a fact / metaphor / invented (labelled)
```

---

## Filled example: "The Keeper's Daughter", spine v2

```markdown
# Spine v2: The Keeper's Daughter (status: APPROVED BY AUTHOR, day 3)

- Replaces: spine v1
- What changed and why: Mara now leaves (author's choice); the storm subplot is cut to one shot; the brass key replaces the logbook (no readable text needed).
- What the film is for: "Caring for someone can mean trusting them to cope."
- Approved: logline, ending, key motif, ten lines.

## The film in one breath
| Field | Answer |
|---|---|
| Logline | A daughter with a ferry ticket to a mainland job discovers her father, the lighthouse keeper, is losing his sight, and must decide whether leaving is betrayal or trust. |
| Dramatic question | Will Mara get on the ferry? |
| Theme | Letting someone go can be a form of care. |
| Hero and flaw | Mara, 28; she fixes things for people instead of asking what they want. |
| Want | To take the mainland job. |
| Need | To trust her father's own way of coping. |
| Helper / opponent | Tomas, 64, both: he hides his sight to protect her plan. |
| Lowest point | The lamp fails to light before dawn; her plan to "fix it" is gone. |
| Choice | She leaves the key on the kitchen table and boards the ferry. |
| Opening image | After the title card: Tomas's hand, pouring tea, misses the cup (SH02). |
| Ending image | Mara's hand, steady on the ferry rail, while the lighthouse beam turns behind her (SH41). |

## Acts
| Act | Time | Verb | Value | Motif (brass key) | Music |
|---|---|---|---|---|---|
| 1 Kitchen | 0:00-1:15 | notices | routine -> doubt | on Tomas's belt | M1 solo cello |
| 2 Harbour | 1:15-2:30 | hesitates | plan -> doubt | absent | M2 sparse piano |
| 3 Lamp room | 2:30-4:00 | learns | denial -> truth | given to Mara | M3 low strings, silence before the lamp fails |
| 4 Ferry deck | 4:00-5:00 | trusts | fear -> trust | left on the table | M5 full theme |

## Motif and rhymes
- Brass key: worn (SH02), handed over (SH27), left on the table (SH36), absent from Tomas's belt as he lights the lamp by touch (SH34).
- Setup -> payoff: tea misses the cup (SH02) -> Tomas pours tea for two without spilling, counting by touch (SH35).

## Numbers (checked by hand)
Content 300 s (window 270-330 s), 42 shots, 10 lines (74 words), real 4 s (1.3% vs cap 15%, an example value; set it from your rules).
```

**Scene card example:**

```markdown
### SC3 - LAMP ROOM, night (act 3)
- Purpose: Tomas admits the truth.
- Before -> after: denial -> truth.
- Visual motif: Tomas hands Mara the brass key.
- Characters: MARA (performer, consent signed), TOMAS (synthetic).
- Location + light: lamp room, warm lamp light from the lens, blue night outside.
- Music: M3 from 2:30; 2 s silence at 3:52.
- Shots: SH21 Tomas pats the bench for the cloth; SH22 Mara sees the cloth in front of him; SH24 his palm on the glass; SH27 the key.
- No words needed because: his hand searching past the cloth says he cannot see.
- Truth tag: invented (fiction).
```

---

## Notes from use

1. **The author approves the spine, then you build.** When the author said a draft misrepresented the story, we rebuilt the spine from scratch instead of patching scenes. We kept the old draft for traceability and listed exactly what he approved.
2. **One value change per act, ideally one verb.** Write the dramatic question at the top and cut any shot that does not move its answer.
3. **The low point removes the hero's old strategy.** Sadness is not a low point. Mara's plan to fix things fails when the lamp fails; that is what makes her choice meaningful.
4. **About three motifs get a full arc in five minutes.** Plant plainly, develop in a changed context, pay off through action. Everything else is decoration.
5. **Check numbers by hand on the spine.** Runtime, shot count, words and real share were wrong in one draft's own header. A hand count on the spine is cheaper than a broken script.
6. **Check that nothing important silently dropped out.** A recurring motif vanished between two versions and only the author caught it. A short arcs list on the spine makes this check easy.
