# Edit data formats (timeline, EDL, cut list, animatic data, on-screen text)

**Use it when** you assemble the film with scripts (ffmpeg + Python) instead of, or before, a manual editor, and need the data files that every stage reads: what plays when, what text appears, and how it looks.

Related: [06 Edit and delivery](../docs/06-edit-and-delivery.md) · [shot-card.md](shot-card.md) · [music-cue-sheet.md](music-cue-sheet.md) · [../tools/README.md](../tools/README.md)

All formats below are written by one builder pass from the same shot data, so they never disagree. Later stages anchor text and music to **shot IDs**, not seconds.

---

## 1. Edit plan (blank)

```markdown
# Edit plan: <PROJECT> (<DATE>)
What we have: rough cut <FILE>, clip folder, EDL, separate .srt, real-clip loudness, missing shots + stand-ins.

Steps, in this order:
1. Author watches the rough cut (each clip with its own sound) -> redo list with cost per shot.
2. Stamps, name cards, burned subtitles -> author review sheet.
3. Picture lock. After this, a redo must keep its shot's length.
4. Music from 1-fps contact sheets; cue map | Cue | From shot | To shot |; ducking levels.
5. Sound mix to loudness targets.
6. Cut details: J/L cuts from spare seconds; dissolves only in <WHERE>.
7. Upscale to the required resolution; draw text after the upscale.
8. Titles: disclosure card, end card, credits <= <N> s.
9. Final checks (see submission-checklist.md).
Cost so far: <LEDGER>.
```

## 2. timeline.json (one entry per segment)

```json
[
  {
    "start": 0.0,
    "dur": 0.0,
    "kind": "INTRO | CARD | CLIP | STILL | REAL",
    "shot": "<SHOT ID or DISCLOSURE / ENDCARD / CREDITS>",
    "asset": "<ASSET ID>",
    "label": "<SHOT + ASSET + TITLE>",
    "text": "<CARD TEXT IF ANY>"
  }
]
```

## 3. EDL.md (human-readable, parsed by later stages)

```markdown
| In (HH:MM:SS.s) | Shot (id · asset · title) | Kind | Length | Source file |
|---|---|---|---|---|
Total: <N> s
```

## 4. Cut list (.cuts.txt, one line per segment)

```text
<M:SS.s>  <SHOT ID>  <DUR>  <SOURCE KIND>  <TITLE>
TOTAL <N> s
```

## 5. Animatic data (a JS data file read by a browser player)

```js
window.FILM = {
  title: "<TITLE>", total: 0,
  music: { "<CUE>": "<RELATIVE PATH>" },
  disclosure: "<CARD TEXT>", endcard: "<CARD TEXT>",
  shots: [{
    id: "<SHOT ID>", act: 1, title: "<TITLE>", start: 0, dur: 0, kind: "AI | REAL | STILL | CARD",
    frame: "<RELATIVE PATH TO FRAME OR CLIP>",
    move: { cam: "push | pan | static", s0: 1.0, s1: 1.08 },
    beats: [[0, 3, "<BEAT CAPTION>"]],
    lines: [["<WHO>", "<DELIVERY>", "<TEXT>", 0.0, "<SCRATCH AUDIO PATH>"]],
    subs: [[0.0, 0.0, "<SUBTITLE>"]],
    stamp: "<STAMP TEXT OR EMPTY>",
    prompt25: "<SEEDANCE 2.5 PROMPT>", prompt20: "<SEEDANCE 2.0 PROMPT>"
  }]
};
```

## 6. On-screen text: cards spec and ASS styles

```json
[ { "shot": "<SHOT ID>", "at": 0.0, "dur": 0.0, "style": "stamp | name | caption | card | disc | end | credits", "lines": ["<LINE 1>", "<LINE 2>"] } ]
```
`at` is seconds from the shot's start; a negative value counts from its end.

| ASS style | Use | Position | Look |
|---|---|---|---|
| Sub | Spoken-line subtitles | bottom centre | sans-serif 54, white, outline 3, max 2 lines |
| Stamp | Place / time stamps | a top corner, away from subtitles | serif 46, white ~85%, soft shadow |
| Name | Name cards | same corner as stamps | two lines: name, then relation (smaller) |
| Caption | In-world text the viewer must read | top centre | white on a soft dark box |
| Card, Disc, End, Credits | Title, disclosure, end card, credits | centre | serif, larger; text only, no logos |

Same table as [06 Edit and delivery](../docs/06-edit-and-delivery.md). Every event fades, for example `{\fad(400,400)}`. Script resolution `PlayResX 1920`, `PlayResY 1080`.

## 7. Stamp and subtitle review sheet (for the author)

```markdown
| # | Shot | In the cut | On screen | Status (script / NEW, needs OK / already in) |
| # | From | To | Subtitle text | Overlap with next? |
Not shown as text, by design: <LIST>
```

## 8. Known lines for alignment (data)

```json
{ "input": { "lines": [ { "text": "<LINE>" } ] },
  "timed": [ { "i": 0, "text": "<LINE>", "start": 0.0, "end": 0.0, "coverage": 0.0, "confidence": "high | low | manual" } ] }
```

---

## Filled example: "The Keeper's Daughter"

**timeline.json (first entries):**

```json
[
  { "start": 0.0,  "dur": 3.0, "kind": "CARD",  "shot": "SH01", "asset": "CARD-TITLE", "label": "SH01 title", "text": "The Keeper's Daughter" },
  { "start": 3.0,  "dur": 8.0, "kind": "CLIP",  "shot": "SH02", "asset": "V-SH02", "label": "SH02 Tea misses the cup", "text": "" },
  { "start": 11.0, "dur": 9.5, "kind": "CLIP",  "shot": "SH03", "asset": "V-SH03", "label": "SH03 Mara sees it", "text": "" },
  { "start": 20.5, "dur": 4.0, "kind": "REAL",  "shot": "SH04", "asset": "REAL-01", "label": "SH04 Waves on the harbour wall", "text": "" },
  { "start": 24.5, "dur": 5.0, "kind": "STILL", "shot": "SH05", "asset": "F-SH05", "label": "SH05 Ticket under the sugar tin", "text": "" }
]
```

**Cut list:**

```text
0:00.0  SH01  3.0  CARD   Title card
0:03.0  SH02  8.0  AI     Tea misses the cup
0:11.0  SH03  9.5  AI     Mara sees it
0:20.5  SH04  4.0  REAL   Waves on the harbour wall
0:24.5  SH05  5.0  STILL  Ticket under the sugar tin
...
TOTAL 300.0 s
```

**Cards:**

```json
[
  { "shot": "SH02", "at": 0.4, "dur": 3.0, "style": "stamp", "lines": ["The island. Dawn."] },
  { "shot": "SH37", "at": 0.4, "dur": 3.0, "style": "stamp", "lines": ["Ferry, 6:00"] }
]
```

**Subtitle review sheet:**

| # | From | To | Subtitle | Overlap? |
|---|---|---|---|---|
| 1 | 0:14.2 | 0:16.1 | You missed the cup again. | no |
| 2 | 0:41.0 | 0:43.6 | Your ferry's at six. Don't miss it. | no |

---

## Notes from use

1. **A scripted builder beat a manual editor under deadline.** Assembling the whole cut from the script data took about 3 minutes per rebuild (later ~6-7 minutes with all layers), was reproducible, and used the same data as the script. But do not rebuild after every accepted clip: batch changes and rebuild when the human asks.
2. **Anchor to shot IDs.** Text and music pointed at shot IDs, so changing one shot's length moved everything after it automatically.
3. **All on-screen text in one ASS layer, drawn last.** Sizes, positions and fades live in the style table; a fix is one number and a re-render, not a picture rebuild. Render a check sheet of each text style at full resolution to review placement without watching the film.
4. **Subtitle hygiene.** The generated speech, not the script, sets the timing; keep the script text. Where no transcript timing exists, estimate max(1.4 s, words / 2.4 per second). End each subtitle about 0.08 s before the next starts, keep it at least 1.2 s on screen, and split two lines near the middle. Burn them into the master and also deliver a separate .srt.
5. **Normalise segments before joining.** One format for every segment (e.g. 1280x720, 30 fps, yuv420p, AAC 48 kHz, a silent track where the source has none) let ffmpeg's concat demuxer join with stream copy and no drift.
6. **Stills need care.** Fit the photo over a blurred, darkened copy of itself, then a slow 6-8% zoom; scale to 2x before the zoom to avoid jitter. A browser animatic needs a server that answers video range requests, or seeking breaks.
