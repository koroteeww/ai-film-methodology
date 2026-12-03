# Video prompts (image-to-video, Seedance 2.5 and a 2.0 fast fallback)

**Use it when** an approved first frame exists for a shot and you need the motion prompt, its cheaper-model variant, and a plan for retakes.

Related: [04 Video generation](../docs/04-video-generation.md) · [shot-card.md](shot-card.md) · [image-prompts.md](image-prompts.md) · [review-board-card.md](review-board-card.md) · [clip-qa-checklist.md](clip-qa-checklist.md)

The section layout below follows what worked for us with Seedance 2.5. Its section labels come from the vendor's Seedance prompt-optimizer skill (sd25-pe), published with the BytePlus ModelArk documentation; the official Seedance 2.5 prompt guide covers the model's own prompt rules. Read both at the source. What follows is our own template and our own lessons.

---

## 1. Seedance 2.5 motion prompt (blank)

```text
【Generation Goal】
<ONE SENTENCE: WHO, WHERE, WHAT HAPPENS>

【Reference Asset Roles】
Use @Image1 as the first frame.
It fixes <PEOPLE AND POSITIONS>, <SET>, <LIGHT>, <CAMERA POSITION>.
<NAME> is the <PERSON DESCRIPTION IN @Image1, BY CLOTHES OR POSITION>.
Use @Image2 for <NAME>'s face and hair only; the layout of @Image1 stays as it is.
@Audio1 is a sample of <NAME>'s voice: use it only for the sound of the voice.
<NAME> says only the dialogue below, never the words of @Audio1.

【Event Script】
0-<a> seconds: <ONE ACTION>.
<a>-<b> seconds: Use English. <SPEAKER> speaks <DELIVERY>: {<EXACT LINE>} <LISTENER> keeps <their> mouth closed and listens.
<b>-<END> seconds: <ONE ACTION>. At the end <END STATE>.

【Camera】
<ONE MOVE: move + subject + from + to>

【Sound】
<EFFECT>, <EFFECT>. No background music. No subtitles appear on screen.

【Maintain Consistency】
Keep <FACES, CLOTHES, SET> exactly as in @Image1. Only <N> people on screen.
No text, letters, logos or flags anywhere. <LOCATION-SPECIFIC BANS>
```

Duration, aspect ratio and resolution are **generation settings**, not prompt text.

## 2. Seedance 2.0 fast fallback (blank)

This model ignores timestamps and gets no face or voice references; upload only the first frame in its slot.

```text
<ONE-SENTENCE SUMMARY: SUBJECT + PLACE + EVENT + CAMERA>.
Image 1 is the first frame. Keep the same faces, clothes, setting and light as Image 1.
First, <BEAT 1>. Then, <BEAT 2>. <FOR SPEECH, AS ITS OWN SENTENCES: Use English. <SPEAKER> speaks (<DELIVERY>): "<LINE>"
Speak exactly this line once. No other speaker.> Finally, <BEAT 3 AND END STATE>.
Camera: <ONE MOVE>.
Sound: <AMBIENCE>.
Normal human eyes. No subtitles. No background music: only the dialogue named above and natural ambience. <BAN LINE>
```

For silent characters, put "Mouth closed, not speaking." at the very start.

## 3. Multi-shot prompt (blank, use rarely)

Only for one short continuous action seen from two or three angles.

```text
Shot 1 (0-3 s): <SIZE, SUBJECT, ACTION>. Shot 2 (3-6 s): <...>. Shot 3 (6-9 s): <...>.
Same characters, same light, continuous action.
```

## 4. Suggested generation lengths (from our research digest; generate as material, cut by emotion in the edit)

| Shot type | Length |
|---|---|
| Hand or prop insert | 5-8 s |
| Face receiving news, no line | 7-10 s |
| One spoken line | 8-12 s |
| Two dialogue turns (2.5 only; split on 2.0) | 12-18 s |
| Walking / travelling | 10-15 s |
| Old photo brought to life (breath, one blink, slight glance; keep the border) | 6-8 s |

## 5. Retake and redo tables (blank)

```markdown
## Retake: change one thing
| Problem | Single change for the next take |
|---|---|
| Face drifts | Attach the face anchor; add "keep the face identical to the first frame"; shorten |
| Wobble / floaty camera | "Static, locked-off camera"; one action only |
| Melting hands | Slower, smaller hand action, or frame the hands out |
| Text appears | Add the ban line; pick another take; never fix in the prompt only |
| Silent character's lips move | "<NAME> keeps <their> mouth closed and listens" at the start |
| Wrong action order | Fewer beats; one change per time range; explicit end state |
| The third take fails too | Stop. Use the fallback on the shot card; no fourth take. |

## Redo table
Balance before: <CREDITS>
| # | Shot | What is wrong / what to change | How (regenerate / new first frame / TTS in the cloned voice / crop) | Cost |
Then, per redo, only the changed prompt fragment and: "Everything else as in the approved prompt."
```

---

## Filled example: "The Keeper's Daughter", SH05

**Seedance 2.5 (gen 15 s, 720p, 16:9, audio on):**

```text
【Generation Goal】
In a lighthouse kitchen at dawn, Mara tells her father the ferry leaves at six, and he does not
turn round.

【Reference Asset Roles】
Use @Image1 as the first frame.
It fixes Mara at the window on the left, Tomas at the table on the right, the kitchen, the cold
dawn light and the camera position.
Mara is the woman in the navy coat at the window. Tomas is the grey-haired man at the table.
Use @Image2 for Mara's face and hair only; the layout of @Image1 stays as it is.
@Audio1 is a sample of Mara's voice: use it only for the sound of the voice.
Mara says only the dialogue below, never the words of @Audio1.

【Event Script】
0-4 seconds: Mara watches Tomas wipe a cup, her hand on the bag strap. Tomas keeps his mouth closed.
4-8 seconds: Use English. Mara speaks quietly and flatly: {The ferry leaves at six.} Tomas keeps his
mouth closed and listens; his hand stops on the cup.
8-15 seconds: Tomas does not turn; he goes on wiping the cup, more slowly. Mara's hand tightens on
the strap. At the end both are still, Mara looking at his back.

【Camera】
Slow push-in on Mara, from medium shot to medium close-up.

【Sound】
<kettle ticking as it cools>, <distant gulls>. No background music. No subtitles appear on screen.

【Maintain Consistency】
Keep faces, clothes and the kitchen exactly as in @Image1. Only 2 people on screen.
No text, letters, logos or flags anywhere. The bag has no writing.
```

**Seedance 2.0 fast fallback:**

```text
In a lighthouse kitchen at dawn, a young woman in a navy coat speaks quietly to her father at the table; slow push-in.
Image 1 is the first frame. Keep the same faces, clothes, setting and light as Image 1.
First, the woman watches the man wipe a cup. Use English. Then the woman speaks (quietly, flatly):
"The ferry leaves at six." Speak exactly this line once. No other speaker. The man keeps his mouth
closed. Finally, the man goes on wiping the cup without turning, and the woman grips her bag strap.
Camera: slow push-in on the woman.
Sound: a kettle ticking, distant gulls.
Normal human eyes. No subtitles. No background music: only the dialogue named above and natural ambience.
No text, letters, logos or flags.
```

**Retake (take 1 rejected):** Tomas turned to face Mara. Changed fragment: "8-15 seconds: Tomas keeps his back to her; his head does not turn; he goes on wiping the cup, more slowly." Everything else as in the approved prompt. A new card with this fragment and its cost (one 15 s run at 720p, about 105 credits) goes on the board for approval.

---

## Notes from use

1. **Describe only what changes.** The first frame already shows the picture. Redescribing a different face, outfit or season fights the frame and causes drift. Keep simple shots to about 70-140 words, essential event first.
2. **"Use @Image1 as the first frame." as its own sentence, plus the UI first-frame slot.** Then say what the frame fixes. Give every other reference exactly one job.
3. **Listeners keep their mouths closed, in words.** Without it, several characters lip-synced the same line. A voice sample must be declared as timbre only, or the model may speak its words. Pad audio references shorter than about 2 s with silence.
4. **No music or subtitles in generated clips.** Music comes from the edit, where it can be changed; if a take has music under the dialogue, pick another take, because removing it damages the voice. Never upload released songs as audio references.
5. **Slow means fewer actions, not "very slow".** A 4 s clip moved too fast; "just stands and looks" gave too little. Two or three small actions plus one camera move worked. For emotion: a trigger plus two visible cues (fingers stop, gaze lifts, breath catches), never tears, laughter and trembling in one clip.
6. **One change per retake, at most two retakes.** Default to one take (two of three test shots passed on take 1). Each retake is a new card the human approves. If the third take also fails, use the fallback; never a fourth take. If the model refuses a harmless shot twice, use the still with a slow push rather than fighting the filter.
