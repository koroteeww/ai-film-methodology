# 04. Video generation

Each AI shot in the film is an image-to-video clip: an approved first frame (see [03-images-and-characters.md](03-images-and-characters.md)) plus a motion prompt, and for speaking shots a consented voice sample. Almost all clips were made with Seedance 2.5 at 720p, one card at a time, each checked by a script and then by the human. This doc covers the prompt structure, speech, the checks we ran before and after spending money, and the retake rules.

Examples use the repo's example film, "The Keeper's Daughter" (MARA, 28; her father TOMAS, 64, the lighthouse keeper). Copy-ready prompt skeletons are in [templates/video-prompts.md](../templates/video-prompts.md); the per-clip check is in [templates/clip-qa-checklist.md](../templates/clip-qa-checklist.md).

---

## 1. Models, resolution and cost

Prices below are platform credits per second of output, as quoted on the platform we used (Higgsfield) in late 2026. They are approximate and they change; read the price on the Generate button every time.

| Option | Credits/s (late 2026) | Face and voice references | What we used it for |
|---|---|---|---|
| Seedance 2.5, 720p | about 7 | Yes | Nearly every clip in the film |
| Seedance 2.5, 480p draft, then 720p final | about 3 + 7 | Yes | Considered; not used (see below) |
| Seedance 2.5 Flash, 720p | about 5 | Yes | Not used |
| Seedance 2.0 standard, 720p | about 4.5 | Yes | Not used |
| Seedance 2.0 fast, 720p | about 2.5 | No (first frame only) | Two early test takes that we kept |

**The plan vs. what we did.**
- We planned tiers: cheap drafts for motion, a mid model for silent shots, the newest model only for speech. We did one model for almost everything: Seedance 2.5, reference mode ("omni reference": first frame + face images + voice sample), 720p, 16:9, native audio on.
- Why: about half of the clips had speech, the face references kept likeness stable across clips, and the draft mode was not verified on our account. A draft is only worth paying for if a pilot proves the draft matches the final.
- One take per clip by default. In the pilot, two of three test shots were accepted on take 1; a blanket second take would have added about 25% to the bill.

**Budget numbers from the real run.**
- 45 clip prompts, 275 s to generate, priced up front at about 1,925 credits.
- On top of that we kept a reserve for redos: room for about 80 s, roughly one clip in four redone once. That turned out about right; plan a **25% reserve** on top of the priced plan (the same figure `tools/shotlist_check.py` prints).
- One late round of four fixes after the human's full watch cost about 166 credits.
- One harmless shot was refused twice by the platform's safety filter (refunded). We used the still frame with a slow push instead.
- Record the credit balance before and after every clip.

**Generate a little longer than the edit slot.** Each shot card holds two lengths: `gen_s` (what you generate) and `dur_s` (what the cut uses). Trim in the edit. Durations are generation settings, not prompt text (section 3).

---

## 2. Pilots before mass generation

Run a few cheap tests with written pass criteria before you generate the film. Our pilots cost about 5% of the budget and changed several decisions.

| Pilot | What it tests | Pass criterion | If it fails |
|---|---|---|---|
| Platform test (capped at about 60 credits) | One image, one image-to-video, one real-face reference | First-frame I2V works, the model you need is the one actually used, no watermark, the original file downloads | Only the failing part moves to another tool |
| Real-face moderation | Does the platform refuse a frame with a real face? | Accepted on the cheapest tier | More stylised look, or a still with a push-in |
| Speech | Does the model speak an English line in sync, with the voice sample? | The line is understandable and the lips match | Lip-sync the recorded line in post, or drop the line |
| Draft vs final | Does the cheap draft predict the final? | Same motion and framing | Skip drafts |

**What our platform test showed:**
- A frame rendered in about 1 minute; a clip in 2-4 minutes; up to 8 ran in parallel.
- First-frame I2V keeps the source picture. A 4:3 source gives a 4:3 clip, so crop to 16:9 first.
- Faces held with 1-3 reference images but drifted under strong camera orbits.
- A 4 s clip with a lot of action moved too fast. Generate at the scripted length (8-10 s).
- "Just stands and looks" gave too little motion. Give 2-3 small actions and one camera move.
- Unrequested religious buildings appeared in an outdoor shot. A negative helps; you still watch every clip to the end.

---

## 3. The Seedance 2.5 prompt structure

The vendor publishes two things we used: the official prompt guide ([Seedance 2.5 prompt guide, BytePlus ModelArk docs](https://docs.byteplus.com/en/docs/modelark/seedance-2-5-prompt-guide)) and a prompt-optimizer skill for AI agents called `sd25-pe`, distributed with the same docs. Read them there; we do not copy them. Our takeaways, in our own words:

- Fix the "story contract" first: who, how many, where, what happens, how it ends. Optimizing a prompt must not change it.
- Give each reference file one job, and say so.
- Put "Use @Image1 as the first frame." in a sentence of its own, and also fill the first-frame slot in the interface. Then list what that frame locks in place.
- Write the event as start, main event, **end state**.
- Mark sound by type: effects in angle brackets, speech in curly braces.
- Duration, aspect ratio and resolution are settings, not prompt text.
- Describe space by objects, not by left and right.

One caution: the skill told the agent to auto-update itself from the network at the start of each session. We did not run that; we updated only when the human asked.

### Our section layout

```
【Generation Goal】
One sentence: who, where, what happens.

【Reference Asset Roles】
Use @Image1 as the first frame.
It fixes <people and positions>, <set>, <light>, <camera position>.
<Name> is the <description of the person in @Image1, by clothing or position>.
Use @Image2 for <Name>'s face and hair only; the layout of @Image1 stays as it is.
@Audio1 is a sample of <Name>'s real voice: use it only for the sound of the voice.
<Name> says only the dialogue below, never the words of @Audio1.

【Event Script】
0-<a> seconds: <one change>.
<a>-<b> seconds: <one change>.
<b>-<end> seconds: <one change>. At the end <end state>.

【Camera】
<one move: move + subject + from + to>

【Sound】
<effect>, <effect>. No background music. No subtitles appear on screen.

【Maintain Consistency】
Keep <faces, clothes, set> exactly as in @Image1. Only <N> people on screen.
No text, letters, logos or flags anywhere. <shot-specific bans>
```

### A filled example (example film, SH13, LAMP ROOM, 15 s)

```
【Generation Goal】
In the lamp room at night, Tomas cleans the great lens by touch and misses a smudge;
Mara takes the cloth from his hand and cleans it herself.

【Reference Asset Roles】
Use @Image1 as the first frame.
It fixes Tomas at the brass lamp, Mara one step behind him, the night lamp room and the
camera at chest height.
Tomas is the older man in the dark-blue knitted sweater; Mara is the young woman in the
navy wool coat.
Use @Image2 for Tomas's face and hair only and @Image3 for Mara's face and hair only;
the layout of @Image1 stays as it is.

【Event Script】
0-4 seconds: Tomas wipes the lens in slow circles with the cloth; his hand passes a
smudge at the edge without stopping.
4-8 seconds: Mara steps to his side and lays her hand on the cloth.
8-12 seconds: Tomas stops; his fingers open, and Mara takes the cloth.
12-15 seconds: Mara wipes away the smudge; Tomas lowers his head slightly. At the end
Mara holds the cloth against the lens and Tomas stands beside her, both silent.

【Camera】
Slow straight push from a medium two-shot to a close two-shot, keeping both faces in frame.

【Sound】
<wind against the glass>, <low hum of the lamp motor>. No words. No background music.
No subtitles appear on screen.

【Maintain Consistency】
Keep both faces, the clothes and the lamp room exactly as in @Image1. Only two people on
screen. Both keep their mouths closed. No text, letters, logos or flags anywhere.
```

About 150 words of prompt body. For a simple shot, 70-140 words was enough; add words only to remove ambiguity, and put the essential event first.

---

## 4. Writing the event script

These rules came from our own tests, the vendor guide and a deep-research pass we ran on Seedance prompting. We treated research suggestions as untested until a clip proved them.

**Timing**
- Seedance 2.5: contiguous whole-second ranges (`0-3 seconds`, `3-6 seconds`), one change per range, summing to the generated length.
- End with an explicit end state: "At the end, the cloth is in his hand."
- Exact timing is still finished in the edit.

**Describe only what changes.** The first frame already shows the face, the clothes and the season. Describing a different face, outfit or season creates a conflict the model resolves badly.

**Motion density**
- "Slow" means fewer actions, not "very slow" with six actions. "One small step, then stands still" works.
- For normal acting ask for real-time, restrained movement, not slow motion.
- Too little is also a failure: a still character looks frozen. Give 2-3 small actions (breathing, a glance, a hand) plus environmental motion.

**Emotion:** a trigger event plus 2 visible cues (fingers stop, gaze lifts, breath catches), optionally a camera, light or sound change. Never tears, laughter, trembling and a smile in one clip. The first frame must already carry the emotion ([03](03-images-and-characters.md), section 9).

**Props:** say whose they are, which hand touches them and where they end up.

**Camera:** exactly one move per shot, written as move + subject + from + to. "Static, then a slow push" counts as one move.

**Multi-shot in one generation** only for a short continuous action in one place. Changes of time, emotional turns and changes of scene are separate clips. For a match cut, generate two clips and keep the hand position, prop size and direction the same in both; cut in the editor.

**Old still photographs:** minimal animation only (a breath, one blink, a slight glance). No head turns: the photo has no information about the side of the face. 6-8 s.

**Negatives go last and stay short.** Fixed ones: no text, logos or flags; no background music; no subtitles; plus content-rule bans (for example, no religious buildings). Add "Normal human eyes; no glowing eyes" if you see that artifact. Negatives lower the risk; they guarantee nothing.

### Suggested generation lengths

| Shot type | Generate |
|---|---|
| Hand or prop insert, establishing shot | 5-8 s |
| Still-photo micro-animation | 6-8 s |
| A face receiving news | 7-10 s |
| One spoken line | 8-12 s |
| Two dialogue turns | 12-18 s on 2.5 (split into two clips on 2.0) |
| Transition gesture | 4-6 s per side |

Generate material; cut by emotion in the edit.

---

## 5. Speech

The video model spoke all on-screen English lines. The rules:

- **`Use English.` as its own sentence**, then speaker + delivery + the exact line in braces:
  ```
  3-7 seconds: Use English. Mara speaks quietly, steady: {The ferry leaves at six.}
  Tomas keeps his mouth closed and listens.
  ```
  A lowercase "finally, use English" inside another sentence does not count; our static check flagged it.
- **Listeners keep their mouths closed.** Say it explicitly. Otherwise several people lip-sync the same line.
- **Silent characters:** put "mouth closed, not speaking" near the start of the prompt ("laughing, not speaking" for a laugh). If you must cut words to meet a length limit, cut the light and environment lines, never these.
- **One speaker per generation** where possible. For an exchange, generate the speaker and the listener as separate clips.
- **Pace:** about 1.5-2 words per second. A 6-word line takes 3-4 s inside an 8-10 s clip.
- **Exact text:** add "Speak exactly this line once. No other speaker." The line in braces must match the script word for word (section 7).
- **No voice-over over closed mouths.** If speech generation fails, lip-sync the recorded line onto the silent take, or drop the line. A voice laid over a face that is not speaking reads as a mistake.
- **No subtitles and no music in the clip.** Both are added in the edit, where they can change. Subtitles are drawn by the model if the reference shows text, so keep references clean.

### Voice references (consent first)

- A short, clean sample of a real person's voice was attached as `@Audio1` to every clip where that person speaks. The same sample everywhere keeps the voice consistent.
- **Only with documented consent** for likeness and voice ([07-provenance-consent-rules.md](07-provenance-consent-rules.md), [templates/consent-form.md](../templates/consent-form.md)).
- The prompt says the sample is used only for the sound of the voice, never for its words. Without that sentence the model may repeat the sample.
- Our platform needed audio references of at least about 2 s. Pad an upload **copy** with silence to about 2.2 s; never change the original.
- Invented characters were voiced by the model with no reference.
- **Off-camera line wrong?** Do not regenerate the video. Replace the audio with a text-to-speech line in the consented voice. If the speaker is on camera, regenerate the clip with the corrected line.

---

## 6. The Seedance 2.0 fallback

Keep a second version of every prompt for a cheaper model that ignores timestamps:

- Turn the timed ranges into **"First ... Then ... Finally ..."**.
- Use "Shot 1 / Shot 2" only where the clip really has a cut.
- On the fast tier, drop the face and voice references (it accepts only the first frame). Still upload the first frame in its slot.
- On 2.0, give face and outfit as separate images; no multi-view collages.

Example: `First, Tomas wipes the lens in slow circles and misses a smudge. Then Mara steps to his side and takes the cloth from his hand. Finally, she wipes the smudge away and he lowers his head.`

---

## 7. Static prompt check before spending

Before any paid run, an agent read every prompt file against the script and a fixed rule list, without generating anything. The first pass found 26 violations, all fixable in text.

### The mechanical pass

- Every line in `{}` matches the script word for word, punctuation included.
- Every motion prompt has `Use @Image1 as the first frame.`, an `At the end` state, and the ban line.
- Every frame prompt ends with the shared look line and the ban line, written out.
- Durations and shot IDs match the shot cards.
- Every referenced file exists at the stated path.
- The approved frames and references were **opened and looked at**, not just listed.

### The rule list

Our list had ten rules; nine survive in our notes and are below. Add your own project rules, for example the age guard for faces from [03](03-images-and-characters.md).

| # | Rule | Example violation we found |
|---|---|---|
| 1 | Shared look and ban line written out in full; no placeholders | 19 prompts ended with "+ shared look + ban line" |
| 2 | Real faces front three-quarter, not pure profile; wardrobe matches the costume sheet | Two frames with pure-profile faces and the wrong sweater |
| 3 | No real person inside a set reference | A set photo had a real person standing on the path; cropped out |
| 4 | Speech syntax: `Use English.` as its own sentence; no voice-over over closed mouths | Fallbacks that laid a line "in the edit" over a silent face |
| 5 | No readable text in frames or props (titles, labels, handwriting, screen digits) | An approved frame showed a readable book title; "writes a few words" would make readable handwriting |
| 6 | No brands or logos on clothing or objects in references | A brand word on a hat in a costume reference |
| 7 | Continuity: one costume reference per stretch of time; notes not stale against the script | Two coat references for the same night |
| 8 | References: valid paths, one job per `@Image`, every `@Image` used in the body, no reference that would copy a real object into an AI shot | One `@Image` naming two files; a listed-but-unused reference |
| 9 | Headings and shot lists consistent with the script | A character sheet heading listing the wrong shots |

### The report

- A violations table: `# | File | Shot | Rule | Problem | Fix`.
- Separate warnings for the author (decisions only a human can make).
- A verdict: **PASS** or **FAIL**. Shots that wait on an author decision stay FAIL until decided.

> **If you are an agent:** run this check every time prompt files change, before you put cards on the board. It costs nothing and it caught problems that would each have cost a paid take.

---

## 8. One clip at a time, with automatic checks

### The loop

1. **Card.** The review board shows the next clip card: the first frame, the face images, the voice sample (playable), the full prompt, the length and the price ([templates/review-board-card.md](../templates/review-board-card.md)).
2. **Human decides:** `Generate` / `Revise first` / `Not needed`. They can edit the prompt on the card.
3. **Agent generates** exactly what is on the card. One clip at a time. Credits noted before and after.
4. **Agent checks the clip** with a script (see [tools/README.md](../tools/README.md)):
   - a contact sheet of **one frame per second**, labelled with the second;
   - an **offline speech-to-text transcript** (Whisper large-v3, CPU) compared with the script line;
   - **duration, resolution and fps** against the card.
   Then the agent looks at the sheet: faces, extra people, text or logos, the first-frame emotion, the end state.
5. **Result on the card** with the sheet and the agent's notes; logged for provenance.
6. **Human reviews:** `Keep take N`, `Revise` (with notes) or `Not needed`.

**Whisper notes.**
- The default voice-activity threshold (0.5) dropped a quiet off-screen line. A lower threshold (0.2) caught it.
- Transcription was slow on our CPU. Later in the run the human preferred to listen to the clips directly, so the script got a `--no-transcribe` switch that skips Whisper and makes only the sheet.

**The sheets had a second use:** the music was written after the clips, from these one-frame-per-second sheets and the cut lengths ([05-music-and-sound.md](05-music-and-sound.md)).

**Batches, once the pattern was proven.** The early clips went through strictly one by one. When the remaining cards were routine and the human asked for it, the agent ran them in batches of five, with the same checks, and the human reviewed the batch. Batching was the human's call, not the agent's.

**Download every result straight away**, including bad takes; platform results can expire. Name files by shot and take, and never re-encode, trim or screenshot an original (see [07-provenance-consent-rules.md](07-provenance-consent-rules.md)).

---

## 9. Retakes and redos

### The retake rule

1. **One change per retake.** Once the face and references work, freeze them while you fix motion, then camera, then speech.
2. **Change only the failing part.** Rewrite one Event Script line and state "everything else as in the approved prompt".
3. **At most two retakes** (three takes in all). If the third take fails too, use the shot's pre-written fallback (often the still frame with a slow push, or a few seconds of a similar kept clip). Do not ask for a fourth take.
4. **Every retake is a new card.** The changed prompt and its cost go on the board, and the human approves it before it runs; the third take never runs on an earlier approval.

### Common failures and the one change that fixed each

| Failure | Change |
|---|---|
| A wrong word spoken | Regenerate with the same frame and references; only the line changes |
| A non-speaking character frozen, lips not moving on their line | Add breathing, small environmental motion (sea spray, wind on hair) and "lips clearly moving" |
| Face drifts | Attach the face anchor, add "keep face identical to the first frame", shorten the clip |
| Wobble, too much motion | "Static, locked-off camera, subtle, one action only" |
| Hands melt | Slower motion, frame the hands out, or make a separate insert |
| Text appears | Name the specific item in the negative and use a cleaner first frame |
| Wrong order of actions | Shorter beats with time markers |
| The model substitutes a different pose for the action | Describe the pose in physical terms; regenerate the first frame closer to it |
| Over-acted emotion | Two visible cues instead of four; "restrained" |
| Face blurred mid-clip | "Her face stays sharp and clear when she comes close"; less camera travel |
| A harmless shot refused twice by the safety filter | Do not fight it: still frame with a slow push, or reuse a similar clip |

### Batch the redos

The human watched the whole rough cut once, then listed all redos together. The agent costed them in one table (shot, what, how, credits) and ran them after approval. That is cheaper and calmer than redoing clip by clip during review ([02-review-loop.md](02-review-loop.md), section on costing every fix).

---

## What went wrong and what fixed it

| What went wrong | What fixed it |
|---|---|
| A 4 s pilot clip moved too fast; a "just stands" clip looked frozen | Generate at scripted length; 2-3 small actions plus one camera move |
| Several characters lip-synced one line | "Use English." + one named speaker; listeners "keep their mouths closed" |
| Fallbacks planned a voice-over over closed mouths | Lip-sync the recorded line onto the silent take, or drop the line |
| "finally, use English" hidden inside a sentence | `Use English.` as its own sentence; the static check looks for it |
| Prompt files had placeholders instead of the ban line | Static check before any spend: 26 violations fixed in text, zero credits |
| A voice sample under 2 s was rejected | Pad an upload copy with silence to about 2.2 s |
| A quiet off-screen line missing from the transcript | Lower Whisper's voice-activity threshold to 0.2 |
| A smiling first frame for a fearful or angry shot | New first frame with the emotion on the face |
| Faces drifted under a strong camera orbit | One gentle move; face anchor attached |
| One harmless shot refused twice | Still frame with a push-in; refused jobs were refunded |
| Religious buildings appeared unasked | Explicit negative; every clip watched to the end |

---

## Checklist

- [ ] Pilots run with written pass criteria and fallbacks (platform, real-face moderation, speech, draft vs final).
- [ ] Whole-plan cost priced per model; a 25% reserve on top for redos; balance logged before and after every clip.
- [ ] Every prompt has: Generation Goal, Reference Asset Roles with `Use @Image1 as the first frame.`, Event Script in whole seconds ending in an end state, one Camera move, Sound, Maintain Consistency with the ban line.
- [ ] Only changes from the first frame are described; 70-140 words for a simple shot.
- [ ] Duration, aspect ratio and resolution set as generation settings, not written in the prompt; `gen_s` slightly longer than `dur_s`.
- [ ] Speech: `Use English.` + speaker + delivery + `{exact line}`; listeners' mouths closed; no voice-over; no music or subtitles in the clip.
- [ ] Voice references only with documented consent; "timbre only, never its words"; short samples padded on a copy.
- [ ] A 2.0 "First / Then / Finally" version exists for every prompt.
- [ ] Static prompt check passed (mechanical pass + the rule list) before cards go on the board.
- [ ] Each clip: human approved the card; one-frame-per-second sheet, transcript vs script line, duration/resolution/fps checked; human verdict recorded.
- [ ] Retakes: one change per retake, only the failing part, each retake a new approved card; at most two retakes (three takes), then the fallback.
- [ ] Every result downloaded at once and logged; originals never re-encoded.
