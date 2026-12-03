# Clip QA checklist (before and after each generation)

**Use it when** a prompt is about to be sent (static prompt check) and when a generated clip has been downloaded (clip check). The agent runs the mechanical checks; the human does the look.

Related: [04 Video generation](../docs/04-video-generation.md) · [02 Review loop](../docs/02-review-loop.md) · [review-board-card.md](review-board-card.md) · [provenance-log.md](provenance-log.md)

---

## A. Static prompt check (before any spend)

```markdown
# Prompt check: <ROUND / FILE> (<DATE>)

Mechanical
- [ ] Every {line} matches the script word for word.
- [ ] Every motion prompt has "Use @Image1 as the first frame.", an "At the end" state and the ban line.
- [ ] Every frame prompt ends with the full style block and ban line (no placeholders left).
- [ ] Beat times end exactly at the generated length; durations and shot IDs match the cards.
- [ ] Every referenced file exists; every @Image is used in the prompt body; one job per reference.
- [ ] Approved frames were opened and looked at, not just listed.

Rules
- [ ] Faces front or three-quarter; real people never from behind unless they asked.
- [ ] Wardrobe matches the costume reference for this stretch of story time.
- [ ] No real person inside set references (cropped out).
- [ ] No readable text in frames or props (titles, labels, handwriting, screen digits).
- [ ] No brands or logos on clothes or objects in references.
- [ ] Speech syntax: "Use English." as its own sentence; listeners' mouths closed; no voice-over over closed mouths.
- [ ] Shot lists and headings agree with the script.

## Violations
| # | File | Shot | Rule | Problem | Fix |
## Warnings for the author
## Verdict: PASS / FAIL (shots waiting on an author decision stay FAIL)
```

## B. Clip check (after download, before the human looks)

```markdown
# Clip check: <SHOT ID> take <N>

Automatic (tools/check_clip.py)
- [ ] Duration <S> s (>= gen_s), size <W>x<H>, fps <N> reported.
- [ ] 1-frame-per-second contact sheet made and labelled.
- [ ] Offline speech-to-text transcript vs expected line: <MATCH / DIFF: ...>.

By hand, or by your own download checker (not included in this repo; see tools/README.md, "Not included")
- [ ] File name follows <SHOT>-take<N>__<MODEL>__<JOB8>.mp4; original kept untouched (size and SHA-256 logged).
- [ ] Plays end to end; 16:9 within 0.03; >= 720p.
- [ ] Audio track: expected <YES/NO>; found <YES/NO> (ffprobe lists an audio stream).
- [ ] Credits before / after logged to provenance.

Human look
- [ ] Faces match the anchors through the whole clip (no blur or swap mid-clip).
- [ ] No extra people; no text, letters, logos, flags; no unrequested buildings.
- [ ] First-frame emotion is right; end state is reached.
- [ ] Only the speaker's lips move; non-speaking characters are alive (breath, blinks), not frozen.
- [ ] Action matches the script (the model did not swap in a different pose).
- [ ] No music under the dialogue.

Decision on the board: Keep take <N> / Revise (notes: <...>) / Not needed
```

## C. Check file written per clip (data)

```json
{
  "clip": "<RELATIVE PATH>",
  "duration": 0.0,
  "width": 0, "height": 0, "fps": 0,
  "audio": true,
  "sheet": "<RELATIVE PATH TO CONTACT SHEET>",
  "expected": "<EXPECTED LINE>",
  "speech": [ { "start": 0.0, "end": 0.0, "text": "<TRANSCRIBED TEXT>" } ]
}
```

---

## Filled example: "The Keeper's Daughter", SH03 take 1

```markdown
# Clip check: SH03 take 1

Automatic (check_clip.py)
- [x] SH03-take1__seedance-2.5__demo0012.mp4; 10.04 s; 1280x720; 24 fps.
- [x] Contact sheet: 10 frames, labelled SH03 t1 0s ... 9s.
- [x] Transcript (Whisper, offline): "You missed the cup again." MATCH.

By hand
- [x] File name follows the convention; SHA-256 logged; 16:9; 720p; audio yes (expected yes).
- [x] Credits 2,140 -> 2,070 (70). Logged.

Human look
- [x] Faces match MARA-1 and TOMAS-1.
- [x] No text; the ticket stays blank.
- [ ] Tomas looks straight into Mara's eyes at 7 s. The idea (he cannot find her face) is lost.
- [x] Only Mara's lips move.

Decision: Revise. Change only the 6-10 s line: Tomas's eyes stay unfocused, aimed at the door frame beside her.
```

**Static check violation found earlier the same day:**

| # | File | Shot | Rule | Problem | Fix |
|---|---|---|---|---|---|
| 1 | prompts_act3 | SH27 | references | @Image3 listed but never used in the prompt body | Remove @Image3 from uploads |

---

## Notes from use

1. **Machine first, human second.** The contact sheet, the transcript comparison and the file stats were ready before the human opened a clip. The human then looked only at what a machine cannot judge: faces, emotion, intent.
2. **Lower the voice-detection threshold for quiet lines.** Whisper's default voice-activity threshold (0.5) dropped a quiet off-screen line; 0.2 caught it. Allow skipping transcription by a switch when it is too slow.
3. **Common redo reasons.** A wrong word spoken; a non-speaking character frozen; a different pose substituted for the scripted action; a face blurred mid-clip; over-acted emotion. Plan the redo budget for about one clip in three or four.
4. **Look at the whole clip.** Negatives lower risk but guarantee nothing. Image models added unrequested religious buildings to outdoor backgrounds late in a clip; only a full watch caught it.
5. **The contact sheets get reused.** The same 1-fps sheets later drove music timing and the stamp review, so make them once and keep them.
6. **Fix off-camera lines without regenerating video.** When a wrong line was spoken off camera, text-to-speech in the speaker's consented cloned voice replaced it; on camera, regenerate with the corrected line.
