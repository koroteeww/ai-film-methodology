# Shot card (and the shot-list CSV it feeds)

**Use it when** you turn an approved spine into a script: one card per shot, holding everything an image prompt, a video prompt, the edit and the checker need. The cards and [shot-list.csv](shot-list.csv) are two views of the same data.

Related: [01 Story development](../docs/01-story-development.md) · [04 Video generation](../docs/04-video-generation.md) · [06 Edit and delivery](../docs/06-edit-and-delivery.md) · [image-prompts.md](image-prompts.md) · [video-prompts.md](video-prompts.md)

---

## Blank template: production shot card

```markdown
### <SHOT ID> · <TITLE> · <START>-<END> · edit <N> s · gen <N> s · <AI | REAL | HYB | STILL | CARD> · <TAG>
- Who / where: <CHARACTER IDS> · <SET ID> · frame: <REUSE | RE-FACE | REFRAME | NEW | PHOTO-EDIT>
- Purpose: <ONE VERB SENTENCE: WHAT THIS SHOT CHANGES>
- First frame: <WHAT THE FRAME SHOWS AT 0 s, INCLUDING THE EMOTION ON THE FACE>
- Action: Start: <...>. Change: <...>. End: <END STATE>.
- Line: <SPEAKER> (<DELIVERY>), <TAG>: {<EXACT LINE>} (<WORDS> words ~ <SECONDS> s)
- Camera: <ONE MOVE: static | slow push-in | lateral track | tilt | crane>
- Sound: <AMBIENCE, ONE PHYSICAL SOUND ANCHOR>; music cue <ID | silence>
- Stamp / card (added in edit): `<TEXT>` or none
- Source: <FRAME FILE OR REFERENCE + PROVENANCE NOTE>
- Risk: <WHAT THE MODEL IS LIKELY TO GET WRONG>
- Success test: <YES/NO QUESTION A REVIEWER CAN ANSWER FROM THE CLIP>
- Fallback: <STILL + SLOW PUSH | LINE DROPPED | INSERT | REUSE OF A KEPT CLIP>
```

### Optional fields for hard shots

Add these when a shot carries a turn, a match cut or a tricky performance. They come from the shot-card fields recommended in our craft research, rewritten for our use.

| Field | What to write |
|---|---|
| Before -> after value | The emotional or story state change inside the shot |
| Subject lock | Identifiers that must not change (face, hair, the cloth in his hand) |
| Environment lock | Set elements that must not change (lens, window, rail) |
| Blocking / screen direction | Who is left/right; which way they move; matches the previous shot |
| Light | Source, direction, and any change during the shot |
| Performance | 2-3 micro-beats (fingers stop, gaze lifts, breath out) |
| Transition in / cut trigger | How we enter; the frame or sound that triggers the cut |
| Reference assignments | Which file is @Image1, @Image2, @Audio1, and what each does |

---

## The shot-list CSV

[shot-list.csv](shot-list.csv) has one row per shot. A checker script reads it.

| Column | Meaning | Values |
|---|---|---|
| shot_id | Stable ID, never reused | SH01, SH02, ... (new shots get new IDs) |
| act | Act number | 1-4 |
| start, end | Seconds from the start of the content (after any required opening clip) | decimals allowed |
| dur_s | Seconds in the edit (`end - start`) | decimals allowed |
| gen_s | Seconds to generate | whole number, >= dur_s for AI and HYB, 0 for REAL/STILL/CARD |
| insert_s | Seconds of real footage inside an AI shot | usually 0 |
| kind | What the shot is | AI (image-to-video), REAL (live footage), HYB (live footage restyled by AI), STILL (AI still with a camera move), CARD (text card) |
| tool | What makes it | model id, `real`, `image`, `card` |
| res | Generation or source resolution | 720p, 1080p |
| chars | Character IDs on screen | `-` if none |
| location | Set ID or name | |
| tag | Truth status | fact, staged-fact, own-words, invented, real |
| source | Frame ID + how the frame is made | `<ID> · REUSE / RE-FACE / REFRAME / NEW / PHOTO-EDIT` |
| fallback | What goes in the edit if generation fails | |
| title | Short name for humans | |
| speech | `yes` if someone speaks on camera | yes or blank |

**Checker.** Run [`tools/shotlist_check.py`](../tools/shotlist_check.py) after every change (details in [tools/README.md](../tools/README.md#shotlist_checkpy-time-and-validate-the-shot-list)). It fails when:
- total content seconds fall outside the window (default 270-330 s);
- the shot count is outside its range (default 20-60; our real ~5.5-minute film had 56 shots);
- the real-footage share exceeds the cap (example value 15%; set it from your rules), or the AI-video share (AI + HYB) is under the floor (off by default; set it from your rules, the example config uses 60%). STILL is reported separately and does not count toward the AI-video share;
- a `kind` is not one of the five values above;
- a shot lacks a `tag` or a `fallback`, a shot ID repeats, `gen_s` is shorter than the edit length, or `end - start` does not equal `dur_s`;
- with `--cards`, a card heading's edit seconds differ from `dur_s`, or a card and a CSV row do not match;
- the estimated budget (generated seconds x takes x price per second) exceeds the cap in the config.

All limits are example values in a JSON config; set them from your contest's or your own rules.

**Checked by hand, not by the script:** that every line in the script appears word for word in the shot's video prompt. That is part of the static prompt check ([04 Video generation](../docs/04-video-generation.md), section 7).

[shot-list.csv](shot-list.csv) is an 8-row excerpt of the 23-shot example in [tools/examples/shotlist.csv](../tools/examples/shotlist.csv) (same IDs, same shots), so the runtime and shot-count checks fail on it by design; the per-shot checks pass.

Write the exact checker command into the script header so every agent runs the same check.

---

## Filled example: "The Keeper's Daughter"

```markdown
### SH07 · Mara sees it · 60.0-68.0 · edit 8 s · gen 10 s · AI · invented
- Who / where: MARA, TOMAS · SET-1 LIGHTHOUSE KITCHEN · frame: NEW
- Purpose: Mara notices that her father cannot see.
- First frame: Mara by the window, front three-quarter, brows drawn together, mouth closed,
  eyes on Tomas's hand; Tomas at the table, the cup a hand's width from his fingers.
- Action: Start: Mara watches. Change: her bag strap slides off her shoulder and she does not
  catch it. End: the bag rests on the floor; Mara still looks at his hand.
- Line: none
- Camera: slow push-in on Mara.
- Sound: kettle ticking as it cools, gulls far off; music M1 continues under.
- Stamp / card: none
- Source: F-SH07 first frame (Nano Banana Pro: two faces in one frame; refs MARA-1 and TOMAS-1 face anchors, SET-1 plate); provenance row F-SH07.
- Risk: Mara smiles; the strap is caught instead of falling.
- Success test: Does the bag end on the floor with Mara's eyes still on his hand?
- Fallback: hold on Mara's face.

### SH09 · Tomas cleans the lens by touch · 78.0-93.0 · edit 15 s · gen 15 s · AI · invented
- Who / where: TOMAS · SET-3 LAMP ROOM · frame: REFRAME (same plate, new first frame)
- Purpose: show, without words, that Tomas works the light by touch.
- First frame: Tomas at the great lens in silhouette, the folded white cloth in his right hand, his face turned to the glass.
- Action: Start: he wipes the lens in slow circles. Change: his fingers find the rim and follow it.
  End: the hand stops, flat on the brass, still.
- Line: none
- Camera: static, locked-off.
- Sound: lamp motor hum, wind on the glass; M2 quartet.
- Fallback: wide with his silhouette.
```

The matching CSV rows are in [shot-list.csv](shot-list.csv).

---

## Notes from use

1. **Script as data.** We kept the script as one list of shot records in a builder script and generated everything else from it: the readable script, the CSV, the video prompts, the animatic data and the rough cut. Hand-edited copies drift; generated files carry "do not edit by hand". A generic version is [tools/build_script.py](../tools/README.md#build_scriptpy-the-script-as-data) (example input: [tools/examples/pipeline/script.json](../tools/examples/pipeline/script.json)); [tools/shotlist_check.py](../tools/shotlist_check.py) checks the CSV and the cards it produces.
2. **Edit seconds and generation seconds are different columns.** Generation length is whole seconds with a minimum of 4-5 s; edit length can be fractional. Generate a little longer and trim. Keeping both columns made the paid-seconds budget exact.
3. **Every card has a fallback.** Usually the approved still with a slow push-in. A shot that failed its third take never blocked the edit.
4. **Stable IDs.** We kept shot IDs stable across scenario versions so paid and approved clips stayed valid, gave new shots new IDs, and wrote "what changed and why" in each version.
5. **The source code budgets image work.** REUSE / RE-FACE / REFRAME / NEW / PHOTO-EDIT tells you exactly how many new frames a version costs before you generate any.
6. **Put the emotion in the first frame field.** The video model keeps the first frame's expression. A smiling first frame reads as a smiling scene even if the action says the face hardens.
