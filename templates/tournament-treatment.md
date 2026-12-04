# Tournament treatment (one fixed format for every candidate)

Every candidate in the scenario tournament ([docs/09](../docs/09-scenario-tournament.md)) is written in exactly this format, so judges compare stories, not layouts. Scripts check the beat sheet's seconds and labels, so keep the columns.

Labels:
- **TRUE [Nid]**: it really happened, and the cited fact (a `bio_fact`, `memory` or `chapter` node) says so.
- **STAGED**: a real thing re-enacted, or a planned real shoot that is not filmed yet.
- **INVENTED**: fiction.

A plan, concept or treatment is never evidence.

```text
TITLE: ...
LOGLINE: one sentence
AWARD THEME: one of the contest's official themes
VIEWER'S QUESTION: the question the viewer carries from 0:30 to the climax
WHY WATCH: "When I watch this, it helps me ___, so I can ___."
WANT / NEED / FLAW: ...
PROFILE: genre=...; protagonist=...; conflict=...; theme=...
RULES APPLIED: R.., R..

## Beat sheet
| time | beat | on screen | value turn | source | generated s | real s | voiceover |
|---|---|---|---|---|---|---|---|
(one row per beat; m:ss-m:ss; the last row ends between 5:00 and 7:00;
 generated s + real s = the beat's length; voiceover is the exact line or "-")

## Truth table
| element | label | evidence |

## Faces
| character | real or synthetic | consent basis |

## Setup and payoff
- ... -> ...

## Final image
...
```

## Filled example: "The Keeper's Daughter" (invented)

```text
TITLE: The Last Light
LOGLINE: A nurse with a mainland job offer has one week to decide whether to leave the island where her father, the lighthouse keeper, is losing his sight.
AWARD THEME: Human Relationships
VIEWER'S QUESTION: Will Mara get on the Sunday ferry?
WHY WATCH: "When I watch this, it helps me ask my parent what they need instead of deciding for them, so I can call them tonight."
WANT / NEED / FLAW: Want: take the job and save her father from the tower. Need: let him choose. Flaw: decides for others to feel in control.
PROFILE: genre=family drama; protagonist=mara nurse; conflict=duty vs. her own life; theme=letting go

## Beat sheet
| time | beat | on screen | value turn | source | generated s | real s | voiceover |
|---|---|---|---|---|---|---|---|
| 0:00-0:20 | Hook | Tomas climbs the tower by touch, counting steps | routine -> danger | TRUE [N12] (he still climbs); STAGED (the shot) | 15 | 5 | - |
| 0:20-1:10 | Setup | Mara reads the job letter on the ferry | home -> escape | INVENTED (the letter) | 45 | 5 | - |
| ... | ... | ... | ... | ... | ... | ... | ... |
| 5:40-6:20 | Final image | Two hands on the lens cloth | one keeper -> two | STAGED | 35 | 5 | - |

## Truth table
| element | label | evidence |
|---|---|---|
| Tomas lost most of his sight in 2025 and still climbs the tower | TRUE | [N12] |
| The mainland job letter | INVENTED | the film's device |
| The Sunday ferry departure | STAGED | real route, dramatized day |

## Faces
| character | real or synthetic | consent basis |
|---|---|---|
| Mara | real | herself |
| Tomas | real only after signed consent (planned for the shoot day); until then a double or seen from behind | pending |

## Setup and payoff
- The lens cloth he won't let her touch -> he hands it to her.

## Final image
Two hands polishing the lens, mirroring the opening's one hand on the rail.
```
