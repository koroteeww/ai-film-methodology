# 06. Edit and delivery

This chapter covers how the film was assembled, finished and delivered: a staged pipeline that keeps the whole film watchable at every step, a script that is data, an ffmpeg builder instead of a manual editor, one text layer for every word on screen, and the checks before upload. Everything here was used on a real 5.5-minute film with about 56 shots, built by one author and an AI coding agent.

All examples use the invented example film **"The Keeper's Daughter"**: MARA (28) must decide whether to leave the island where her father TOMAS (64), the lighthouse keeper, is losing his sight. Locations: LIGHTHOUSE KITCHEN, HARBOUR, LAMP ROOM, FERRY DECK.

Related: [04 Video generation](04-video-generation.md), [05 Music and sound](05-music-and-sound.md), [07 Provenance, consent, rules](07-provenance-consent-rules.md). Templates: [edit-data-formats.md](../templates/edit-data-formats.md), [shot-list.csv](../templates/shot-list.csv), [clip-qa-checklist.md](../templates/clip-qa-checklist.md), [submission-checklist.md](../templates/submission-checklist.md). Cleaned scripts: [tools/README.md](../tools/README.md).

---

## 1. The staged pipeline

Build the film in rising fidelity from one shot list. Each stage picks the best source available per shot, so there is always one watchable cut from day one.

| Stage | What each shot shows | Sound | Cost | Purpose |
|---|---|---|---|---|
| 1. Photomatic | A reference photo or a slate | none | free | Order, length, coverage |
| 2. Animatic (browser page) | Approved first frame with a preview camera move and timed beat captions | scratch voices, temp music | free | Approve action before paying |
| 3. Previz (video file) | Same, rendered with ffmpeg | scratch voices, temp music, burned subtitles | free | Watch the whole film as a stranger |
| 4. Rough cut | Real generated clips, trimmed | each clip's own sound | already paid | Picture lock |
| 5. Final | Rough cut + one text layer + mix + upscale | full mix | free | Delivery |

Per-shot source priority in every stage: **real footage > accepted take > approved first frame with a slow push > reference photo > text slate**.

### Photomatic
For each shot with no frame yet, fit a reference photo into 16:9 over a blurred, darkened copy of itself (no AI fill), and mask the faces of people who have not consented (see [07](07-provenance-consent-rules.md)). Join the plates in shot-list order. It shows gaps in coverage before any generation.

### Animatic in the browser
A plain HTML page with a small JS player and a generated data file (one record per shot). For each shot it plays:
- the first frame with the planned camera move (push-in, pan, tilt) as a CSS/canvas transform;
- timed beat captions identical to the prompt's event script;
- the line as a subtitle with a scratch voice;
- the temp music for that section;
- the video prompt itself in a side panel.

**The preview is the prompt, visualised.** Approving the preview approves the action, so the paid generation has fewer surprises. The board for approving paid generation is described in [08 Working with AI agents, section 2](08-working-with-ai-agents.md#2-the-review-board-the-approval-gate-for-paid-work) and [templates/review-board-card.md](../templates/review-board-card.md).

We chose plain HTML/JS plus ffmpeg over video frameworks that need npm installs and a headless browser download. Under a deadline, zero setup wins; heavier tools are an optional upgrade.

Two traps:
- **Python's `http.server` cannot seek video.** It always answers 200 with the whole file. Serve the page with a small Range-aware server that answers 206 Partial Content (`tools/range_server.py`, or `tools/build_animatic.py --serve`).
- **A seek before load is lost.** Set `video.currentTime` again in `onloadedmetadata`.

### Previz with scratch voices
Render the animatic to an mp4 so the human can watch it on a phone. Scratch dialogue comes from OS text-to-speech (Windows SAPI voices through PowerShell SSML, or the Web Speech API in the browser) with a per-character pitch and rate. Replace scratch voices with real recordings where they exist. One lesson: a speaking rate set too slow made one character hard to follow; keep scratch voices at natural speed, because they set timing.

Use the previz for comprehension tests: show it to people who do not know the story (see [01 Story development](01-story-development.md)).

### Rough cut
Every shot becomes one normalised segment, then the segments are joined (section 3). Each clip keeps its own sound; no music yet. Text cards are left blank (section 5). The rough cut is what the human watches to write the redo list and then to lock the picture.

### Final
The final pass draws all text, lays the mix under the picture, upscales, and exports the masters (sections 5-7).

### Don't rebuild after every clip
A full rebuild took about 3 minutes for the rough cut and 6-7 minutes for the full chain. Rebuilding after every accepted clip produced files nobody asked for. Batch the accepted clips and rebuild when the human asks.

> **If you are an agent:** keep a list of what changed since the last build. Rebuild only when the human asks, or when a batch is complete. Say what changed in the new build in one line.

---

## 2. Script as data: one source of truth

Generic versions of the builders we used for this section and the next are in [tools/](../tools/README.md#previews-and-cuts): `build_script.py` (script JSON to shot list, script cards and video prompts, with the consistency checks below), `build_plates.py` (photomatic), `build_animatic.py`, `build_previz.py`, `build_roughcut.py`, `build_temp_score.py` and `build_text_layer.py`. An example script is [tools/examples/pipeline/script.json](../tools/examples/pipeline/script.json); the data formats are in [edit-data-formats.md](../templates/edit-data-formats.md). Per-film special cases were left out (see [tools/README.md, "Not included"](../tools/README.md#not-included-and-why)).

Keep the script as code: one list of shot records. Generate everything else from it:
- the readable script (Markdown);
- the shot list CSV ([template](../templates/shot-list.csv));
- the video prompts;
- the animatic data file;
- the rough cut and its timeline.

Generated files carry a "generated, do not edit by hand" header. Hand-edited copies drift.

Make the build fail when layers disagree:
- every quoted line in the script must appear word for word in the motion prompt's dialogue;
- the last beat of the event script must end exactly at the generated length;
- every referenced file must exist.

A shot record for the example film:

```
{ "id": "SH11", "loc": "LAMP ROOM", "kind": "AI", "dur_s": 13, "gen_s": 15,
  "beats": [[0, 5, "TOMAS runs his fingers along the lens rim"],
            [5, 15, "he stops, finds the smear by touch, {SAY}"]],
  "talk": [["TOMAS", "quiet, matter-of-fact", "The light doesn't need my eyes."]],
  "cam": "slow push-in", "sound": "lamp motor hum", "stamp": null }
```

**Generate longer than you cut.** Generation length is a whole number of seconds (minimum 4-5 s); edit length can be fractional. Generate `gen_s`, trim to `dur_s` in the edit, and keep the spare seconds for J/L cuts. For the animatic, scale beat times by `dur_s / gen_s`.

A machine-readable shot list (one row per shot: kind AI/REAL/HYB/STILL/CARD, edit vs generated seconds, tool, resolution, truth tag, source, fallback, speech flag) lets a checker compute runtime, shot count and the AI/real share automatically: see [templates/shot-list.csv](../templates/shot-list.csv) and [tools/shotlist_check.py](../tools/README.md#shotlist_checkpy-time-and-validate-the-shot-list).

---

## 3. The ffmpeg builder

### Why a script, not a manual editor
An ffmpeg/Python builder that assembles the whole cut from the script data beat a manual editor under deadline: it is reproducible, it reads the same data as the script, and a rebuild takes minutes. We gave a GUI editor a time-boxed one-hour trial with explicit pass criteria: it imports the clips and the SRT, plays smoothly, and exports 1080p with loudness matching ffmpeg `ebur128`. It passed, but its CPU export of the whole film took 20-27 minutes and 720p clips needed an explicit fill-frame setting. It became an optional place for the human to see a timeline; the main path never waited for it.

### Normalise every segment
Make every segment the same format so the concat demuxer can join them with `-c copy` and no drift:

| Property | Value |
|---|---|
| Resolution | 1280x720 for the edit (upscale at the end) |
| Frame rate | constant 30 fps |
| Pixel format | yuv420p |
| Video codec | libx264, CRF 18, preset veryfast (intermediate) |
| Audio | AAC, 48 kHz, stereo |
| No audio in source | add a silent track: `-f lavfi -i anullsrc=r=48000:cl=stereo` |

Fit filter: `scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1,fps=30`.

Clips are trimmed from their start to the edit length.

### Stills in a video timeline
Fit the photo over a blurred, darkened copy of itself (no AI fill), then a slow 6-8 % zoom. Supersample to avoid jitter: scale to 2x before `zoompan`, output at 1x.

### Clips you did not make (intros, logos)
If your rules require an official intro or outro clip, it may come in a professional codec with transparency and no sound. Probe it first (length, resolution, fps, alpha). Composite it over the film's first background colour rather than assuming a plain clip. Strip timecode and metadata before the concat: `-map_metadata -1 -dn -write_tmcd 0`.

### timeline.json and the EDL
The same pass that assembles the cut writes:
- `timeline.json`: one record per segment: start, dur, kind, label, shot, asset, text;
- `EDL.md`: a Markdown table `| In | Shot | Kind | Length | Source |` ending with `Total: N s`.

Later stages read these. Text and music are **anchored to shot IDs, not seconds**, so changing a shot length moves them automatically. Formats: [edit-data-formats.md](../templates/edit-data-formats.md).

### Edit order
1. Rough cut with each clip's own sound.
2. The human watches and writes a redo list (cost per second next to each redo).
3. Stamps, name cards and subtitles (zero cost).
4. Picture lock. After this, only overlays and sound change; a redo keeps its length.
5. Music from the frame sheets and locked lengths ([05](05-music-and-sound.md)).
6. Mix.
7. Upscale.
8. Titles, disclosure card, end card, credits.
9. QC and compliance checks.

### "The viewer lacks details"
When the human said the rough cut was hard to follow, we diffed the script against the cut. The script had the facts; the cut dropped them: date and place stamps, name cards and burned-in subtitles had never been drawn. Fix with zero-cost text first. Consider voice-over only after that, only over silent stretches, and only to repeat a verified fact. A place stamp often fixes a confusion that would otherwise need a new shot. Use stamps as a visible clock ("Three days to the ferry") rather than dates the viewer must subtract.

---

## 4. Encoding settings

### Masters
| Setting | Value |
|---|---|
| Codec | libx264, preset slow, CRF 17 |
| Pixel format | yuv420p |
| Frame rate | constant 30 fps (`-r 30`) |
| 1080p profile | high, level 4.2 |
| Container flag | `-movflags +faststart` |
| Audio | AAC 256 kbps, 48 kHz, stereo |
| Colour tags | `-color_primaries bt709 -color_trc bt709 -colorspace bt709` |

The colour tags matter when burning subtitles into 1080p: untagged files can be shown with shifted colours by some players.

### 720p to 1080p
Generate at 720p and upscale at the end, once. Our upscale was ffmpeg, not AI:

```
scale=1920:1080:flags=lanczos,unsharp=5:5:0.35:5:5:0.0
```

Draw text **after** the upscale, at full 1080p, so it stays sharp. Test 2-3 shots with faces, foliage and sky if you consider an AI upscaler: they can make faces look plastic. Keep the 720p originals untouched (see [07](07-provenance-consent-rules.md)).

### Write to .part, then rename
Encode to `<name>.part.mp4` and rename only when ffmpeg exits with success. A half-written file never looks finished. Same for JSON checkpoints: write `.tmp`, then `os.replace`.

### Small copy for the phone
After each requested build, also make a 360p copy (`scale=-2:360`, CRF 30) so the human can watch on a phone.

---

## 5. All on-screen text as one subtitle layer

Never ask an image or video model to write text. Every on-screen word (names, dates, captions, title, cards, end card) is added in post. In frame prompts write "blank page", "blank screen", "no text". "No subtitles" in a video prompt is not a reliable switch, so check clips for drawn text.

### One ASS layer
Leave all cards blank in the rough cut. Draw every text at the end in one ASS subtitle file, burned by libass in ffmpeg. Sizes, fonts, positions and fades live in a style table. A wrong size is one number and a re-render, not a picture rebuild.

Style table (PlayResX 1920, PlayResY 1080):

| Style | Use | Position | Look |
|---|---|---|---|
| Sub | spoken lines | bottom centre | sans-serif 54, white, outline 3 |
| Stamp | date and place | a top corner, away from subtitles | serif 46, white ~85 %, soft shadow |
| Name | name cards | same corner as stamps | two lines: name, then relation (smaller) |
| Caption | in-world text the viewer must read | top centre | white on a soft dark box |
| Card, Disc, End, Credits | title, disclosure, end card, credits | centre | serif, larger |

Each event carries its own fade, for example `{\fad(400,400)}`.

### Stamps and name cards
- Fade in 0.4 s after the cut, hold about 3 s, fade out.
- Small, in a corner, never colliding with two-line subtitles. (We first planned lower-left; the final layer used a top corner so stamps and subtitles never meet.)
- Name cards are two lines: `MARA` / `his daughter, home for a week`.
- No brand or platform names.
- Drawn as overlays, so no shot changes length and music cue times stay valid.

Give the human **one review sheet**: every stamp (shot, cut time, text, status: from script / new, needs OK / already in) and every subtitle (in, out, text), with overlaps between consecutive subtitles flagged.

### Check sheets
Render one frame of every text kind (a few stamps, each name card, captions, cards, the five longest subtitles) at 1080p with a small label, and tile them with `xstack`. The human reviews size and placement without watching the film.

### Deliver both
Burned subtitles in the master, plus a clean `.srt` (spoken lines and captions) for the submission form. When the rules allow "embedded or supplied" subtitles but jurors watch an unlisted link, burn them in: a soft track may never be switched on.

---

## 6. Subtitle timing

### Rules
| Rule | Value |
|---|---|
| Lines | at most 2 |
| Characters per line | at most about 42 |
| Two-line split | balanced, near the middle, above about 48 characters (the default `--split-at` of `tools/build_subs.py` and `tools/build_text_layer.py`) |
| Minimum on screen | 1.2-1.3 s |
| Maximum on screen | about 10 s |
| Gap to the next cue | end 0.08 s before the next starts; no overlaps |
| Small gaps | bridge gaps under 0.7 s |
| Sung lines | 0.15 s lead, 0.6 s tail |
| Estimate without timing | `max(1.4 s, words / 2.4 per second)` |

### Time to the actual speech, not the script
The model does not always speak at the planned time, or say exactly the planned words.
1. Detect speech spans in each kept clip with a voice-activity detector.
2. Keep the **script text** as the cue text; take only the times from detection.
3. Give the human a **listening sheet**: one row per line, a 4-second audio snippet and the cue text. They mark lines where the model said something different; fix the text.
4. Fix any overlapping cues.

This voice-activity-span method is not a tool in this repo (see [tools/README.md, "Not included"](../tools/README.md#not-included-and-why)). The word-timing route below is: `tools/transcribe.py` (word timestamps) -> `tools/align_lines.py` (known lines to those words, with overrides and confidence labels) -> `tools/build_subs.py` (SRT, ASS and a review sheet).

### Transcription
For known text (lines, lyrics), recognise with word timestamps, then align the known text to the recognised words. Never use the recogniser's text.

- Model: faster-whisper large-v3, CPU, int8.
- `word_timestamps=True`, the known text as `initial_prompt`, `condition_on_previous_text=False`.
- Extract audio from the final video (not a separate audio file; durations differ) as 16 kHz mono.
- Align at character level (difflib). Lines with under about 35 % coverage are interpolated, then fixed by hand overrides.
- Whisper can skip long held notes or whole sections. A second pass without a prompt, or over a shorter excerpt, recovers them.
- Record manual overrides next to the run instructions, so the next run reproduces them.

**The VAD threshold.** Whisper's voice-activity filter at its default threshold (0.5) dropped a quiet off-screen line from one clip. The automated check reported "no speech". A threshold of 0.2 caught it:

```
model.transcribe(clip, language="en", vad_filter=True,
                 vad_parameters=dict(threshold=0.2))
```

Allow skipping Whisper when it is too slow (`tools/check_clip.py --no-transcribe`); the contact sheet and probe still run.

---

## 7. Windows ffmpeg quirks

| Problem | Fix |
|---|---|
| `drawtext` breaks on quotes, colons and non-ASCII in `text=` | Write the text to a file and use `textfile=` |
| Drive colon in a filter path breaks parsing | Escape it: `fontfile='<drive>\:/fonts/arial.ttf'` |
| The `ass` filter fails on drive colons or non-ASCII paths | Run ffmpeg with the subtitle's folder as the working directory and pass a relative ASCII filename: `ass=film.ass` |
| Fonts not found by libass | `ass=film.ass:fontsdir='<drive>\:/fonts'` |
| Test-rendering a slice with `-ss` puts subtitles out of sync | Wrap the filter: `setpts=PTS+START/TB,ass=film.ass,setpts=PTS-START/TB` |
| Console prints garbage for non-ASCII output | Set `PYTHONIOENCODING=utf-8` |
| Python path strings corrupt (`\t`, `\n`) | Raw strings or `pathlib` with forward slashes |

---

## 8. Clip check, QC and delivery

### Per-clip check before a human looks
For every downloaded clip, automatically produce:
- ffprobe stats: duration, resolution, fps;
- a 1-frame-per-second labelled contact sheet (it also drives music timing later);
- an offline transcript of the spoken line compared with the expected line.

Then the human checks faces, extra people, text or logos, the first-frame emotion and the end state. Template: [clip-qa-checklist.md](../templates/clip-qa-checklist.md).

Download every result immediately (platform results can expire), including bad takes. Never re-save, re-encode or trim originals: crops and upscales are new files beside them. See [07](07-provenance-consent-rules.md).

### Final-file QC in one pass

```
ffmpeg -i final_1080p.mp4 -af ebur128=peak=true \
  -vf "blackdetect=d=1.0:pix_th=0.05,freezedetect=n=0.001:d=4" -f null -
```

Read: integrated LUFS, true peak, black stretches over 1 s, frozen stretches over 4 s. Add ffprobe duration and file size. Also check for clipping, and watch the subtitles on a phone.

### Rules checks
- Content length inside the window, excluding whatever your rules exclude (titles, credits, a required intro); total file under the size cap.
- Resolution, aspect ratio and container as required; plays end to end.
- Subtitles visible without clicks, plus the `.srt`.
- Rating scan, including backgrounds: nothing your rules ban (for example logos, brands, flags).
- Consents on file; consenting people have reviewed the cut.
- AI share recomputed from the final timeline; provenance table rebuilt.
- AI disclosure card in the film and the disclosure text ready ([ai-disclosure.md](../templates/ai-disclosure.md)).

Full list: [submission-checklist.md](../templates/submission-checklist.md).

### Upload
- Upload as **unlisted** (if the contest asks for a link) and test it **logged out**, in a private window.
- Never replace the video after submitting; the link must stay as submitted.
- Do not post the film or its music publicly before the contest allows it.
- Keep the untouched raw clips, prompts, timelines and generation history: some contests ask for them after submission.

---

## What went wrong and what fixed it

| What went wrong | Effect | What fixed it |
|---|---|---|
| The rough cut drew no stamps, name cards or subtitles | The human, watching as a viewer, "lacked details" | Diff script vs cut; add zero-cost text before any voice-over |
| Rebuilding the whole cut after each accepted clip | 6-7 min per build, files nobody asked for | Batch changes; rebuild when asked |
| Text drawn into the picture in early builds | A size fix meant a picture rebuild | Blank cards in the rough cut; one ASS layer at the end |
| Subtitles timed to the script | Cues off from what the model actually said; overlaps | VAD spans, script text, listening sheet, overlap fix |
| Whisper VAD at 0.5 | A quiet off-screen line was missed by the clip check | VAD threshold 0.2 |
| Whisper skipped held notes and sections | Missing or mistimed cues | Second pass without prompt or over an excerpt; recorded overrides |
| Drive colons and non-ASCII paths in filters | `ass` and `drawtext` failed on Windows | `textfile=`, escaped colons, relative ASCII filename from the subtitle's folder |
| Subtitles out of sync in `-ss` test slices | Wrong test renders | `setpts` wrap around the `ass` filter |
| Python's simple server could not seek video | Animatic could not jump to a shot | Range-aware server returning 206; set `currentTime` after metadata loads |
| A half-written file looked finished | Risk of uploading a broken file | Write `.part`, rename on success |
| A supplied clip had alpha and odd streams | Concat failures, wrong background | Probe, composite over the first background colour, strip metadata and timecode |
| Scratch voice too slow | One character hard to follow in previz | Natural rate for scratch voices |

---

## Checklist

**Pipeline**
- [ ] One shot list drives every stage; the film is watchable end to end from day one.
- [ ] Animatic shows each shot's prompt next to its preview; previews approved before paid generation.
- [ ] Generated files marked "do not edit by hand"; build fails if layers disagree.
- [ ] Rebuilds batched; small phone copy after each requested build.

**Assembly**
- [ ] Every segment 1280x720, 30 fps, yuv420p, AAC 48 kHz stereo; concat with `-c copy`.
- [ ] `timeline.json` and `EDL.md` written by the same pass; text and music anchored to shot IDs.
- [ ] Any required intro or outro clip probed; metadata and timecode stripped.
- [ ] Picture locked before music; redos keep their length.

**Text**
- [ ] No text requested from image or video models.
- [ ] All text in one ASS layer, drawn after the upscale.
- [ ] Stamps and name cards reviewed on one sheet; check sheets rendered.
- [ ] Subtitles: 2 lines max, ~42 chars per line (split above ~48), >= 1.2 s, <= 10 s, no overlaps, timed to actual speech.
- [ ] Burned-in subtitles plus a clean `.srt`.

**Masters**
- [ ] libx264 preset slow, CRF 17, yuv420p, 30 fps, +faststart, BT.709 tags.
- [ ] 1080p via Lanczos + light unsharp; profile high, level 4.2.
- [ ] Audio two-pass loudnorm to -14 LUFS, -1.5 dBTP; AAC 256k 48 kHz.
- [ ] Encoded to `.part`, renamed on success.

**QC and delivery**
- [ ] ebur128, blackdetect, freezedetect, ffprobe passed; subtitles readable on a phone.
- [ ] Rules checks, consents, AI share, provenance and disclosure done.
- [ ] Unlisted upload tested logged out; never replaced after submitting.
- [ ] Raw clips and generation history kept untouched.
