# 05. Music and sound

This chapter covers everything the viewer hears: the score, the spoken lines, the room sound and the final mix. It explains what we planned, what we actually did, and the numbers that worked for a 5-minute drama made with an AI video model, an AI music generator (Suno) and ffmpeg.

All examples use the invented example film **"The Keeper's Daughter"**: MARA (28) must decide whether to leave the island where her father TOMAS (64), the lighthouse keeper, is losing his sight. Locations: LIGHTHOUSE KITCHEN, HARBOUR, LAMP ROOM, FERRY DECK.

Related: [04 Video generation](04-video-generation.md) (speech inside clips), [06 Edit and delivery](06-edit-and-delivery.md) (the cut the music sits on), [07 Provenance, consent, rules](07-provenance-consent-rules.md) (licence proof and voice consent), template [music-cue-sheet.md](../templates/music-cue-sheet.md).

---

## 1. Audio-first: what we planned and what we did

### The plan
The early plan was "audio first". Lock the soundtrack and a timing sheet before any picture is generated:

| Act | Section | Start | End | Shots planned | Mood |
|---|---|---|---|---|---|
| 1 | Morning routine | 0:00 | 0:45 | 5 | warm, small |
| 1 | The letter | 0:45 | 1:20 | 4 | unease |
| ... | ... | ... | ... | ... | ... |

Every shot would inherit its start and end from this sheet. The sum of shot lengths would be the paid video-seconds budget. The film's rhythm would come from the music, not from whatever clip lengths the video model returned. Gaps of 2-4 s of plain ambience would separate the acts.

### What we did instead
We locked the picture first and fitted the music to the locked cut. Reasons:

1. **The story changed after the first test clips.** A silent version was replaced by a version with short spoken lines. A score locked on day 2 would have been thrown away.
2. **Spoken lines set the clip length.** A line takes as long as it takes to say (about 1.5-2 words per second). You cannot stretch a line to fit a bar of music.
3. **Generated clips are material, not finished shots.** The model generates whole seconds (minimum 4-5 s). We cut each clip by emotion in the edit, so the real length was only known after the edit.
4. **Text overlays do not change shot lengths.** Once the picture was locked, stamps, name cards and subtitles were drawn on top. The music cue times stayed valid.

What survived from the audio-first idea:
- A **temp score** from day one. The previz and the animatic always played music (see section 6), so we judged pace with sound.
- **One tempo and one key** across all cues, so cues could be joined on bar lines later.
- **Deliberate silences** planned in the script, not left over.

> **If you are an agent:** do not ask the human to lock music before the picture when the film has dialogue. Keep a temp score in every preview. After picture lock, build the cue sheet from the locked timeline, and anchor each cue to shot IDs, not to seconds.

### The rule after picture lock
After lock, only overlays and sound may change. Any redo of a clip must keep its shot's length exactly. If a redo must be longer, the cue sheet is rebuilt, and the human is told which cues moved.

---

## 2. Suno: the instrumental recipe

### Settings for every track
| Setting | Value | Why |
|---|---|---|
| Mode | Custom | You need the Style and Exclude fields |
| Instrumental | ON | First line of defence against vocals |
| Exclude styles | `vocals, singing, lyrics, rap, spoken word` | "no vocals" written in Style is unreliable |
| Prompt enhancement | OFF | It rewrites your Style and adds things |
| Weirdness | at or slightly below centre | Fewer surprises |
| Style influence | centre to slightly above | Stays closer to your words |
| Model | the newest standard model; write its name down | Needed for the AI disclosure |
| Length | longer than the cue (60-120 s) | You cut in the edit, not in Suno |

### Style field
4-7 descriptors, most important first, in this order: genre, tempo (a BPM number plus a feel word), mood, 2-4 instruments, era or use. No artist names.

The Lyrics field holds only structure tags:

```
[Intro: <solo instrument>, the melody once]
[Verse: <lead> melody, <support> enters]
[Build]
[Chorus: <fuller texture>, the melody bigger]
[Outro: <solo instrument>, the melody once more]
[End]
```

### One theme, several costumes
1. **Master theme first.** Spend most of the music time here. Generate 6-10 takes until one is hummable after one listen. Example for the example film:

   ```
   Style: cinematic solo cello theme, soft piano, simple memorable 4-bar melody,
   tender and restrained, 84 BPM, slow, A minor, clean mix
   ```
2. **Cover the master for each section.** Open the master take, choose Cover, paste a new Style, keep the same BPM and key. The melody and structure persist; the instruments change. Example costumes:

   | Section | Style (same BPM and key) |
   |---|---|
   | LIGHTHOUSE KITCHEN at dawn | `solo piano, music box, warm, intimate, 84 BPM, A minor, instrumental` |
   | LAMP ROOM, the truth | `string quartet, slow swell, tense, 84 BPM, A minor, instrumental` |
   | FERRY DECK, the departure | `low strings pulse, sparse piano, uneasy, 84 BPM, A minor, instrumental` |
   | HARBOUR and LAMP ROOM finale | `full strings, piano, warm and open, 84 BPM, A major, instrumental` |

3. **Treat the theme as a character.** At a turn, change only one musical dimension (instrument, mode or density), not all of them.
4. **Two themes at most.** We moved from "one theme" to "two short themes in the same key and tempo". Same key and tempo mean a finale can combine them. Many unrelated tracks sound like a playlist.

Template: [music-cue-sheet.md](../templates/music-cue-sheet.md) has the settings block and a Style skeleton.

### Listening in place, downloading only winners
On our plan (late 2026) generation credits were plentiful but **downloads were scarce: 20 per period**. We ended the project with 9 left.

- Check how many downloads remain before you start.
- Listen to every take in the browser, or through a music MCP's listen tool, without downloading.
- Download only the chosen winner of each cue.
- Keep 3-4 downloads in reserve for fixes after the first cut.
- Screenshot each chosen song page (title, model, creation date) plus the plan page. That is the licence proof (see [07](07-provenance-consent-rules.md)).

> **If you are an agent:** never download while the human is choosing. Present takes as a short list with letters (A, B) and what to listen for, let the human listen, then download only the letter they pick.

### Hidden voices in "instrumental" takes
We decided late that the whole score would be instrumental: no words anywhere. Then we checked every take we already had.

- Many of our "instrumental" takes had a **wordless choir or a solo voice** somewhere: "ooh/aah" choirs, a soft humming line, a wordless solo voice under a melody.
- Often the voice was only in one range of the track (for example 41-67 s of a 90 s take).
- One new take was rejected because it hummed.

Fixes, cheapest first:
1. **Use a different offset range of the same track.** One cue moved its window from 40-50 s to 29-39 s and avoided the choir. Cost: nothing.
2. **Pick the other take** of the same generation.
3. **Regenerate** with Instrumental ON and `vocals` in Exclude.

Write the result into a vocal-check table: track, words sung, wordless voice (time range), note. The [cue sheet template](../templates/music-cue-sheet.md) includes it.

### Never upload music to the video model
Do not upload released songs, or music-like audio, as references to a video generator. Clips with music-like soundtracks can be flagged as copyrighted and held. Ask the video model for "dialogue and named ambience only, no background music". If music appears in a dialogue take anyway, pick another take: removing music from under a voice damages the voice.

---

## 3. The cue sheet, anchored to shots

Build the cue sheet from the **locked** picture. Look at 1-frame-per-second contact sheets of each clip (produced by the clip check in [04, section 8](04-video-generation.md#8-one-clip-at-a-time-with-automatic-checks) and `tools/check_clip.py`) to see pace and action, and at the timeline for lengths.

### Planning table (for the human)
| Cue | In-out | Length | Spoken s | Picture and mood | Track (offset range) | Fit |
|---|---|---|---|---|---|---|
| M1 | 0:05-1:08 | 63 s | 3 s | LIGHTHOUSE KITCHEN at dawn, TOMAS misses the cup (SH02-SH07) | Theme A piano (0-63 s) | good |
| M2 | 1:08-2:00 | 52 s | 7 s | LAMP ROOM, TOMAS cleans the lens by touch (SH08-SH11) | Theme B quartet (0-52 s) | check for loop |
| - | 2:00-2:08 | 8 s | 0 s | The beam sweeps the dark sea (SH12): silence | none | keep silent |
| ... | | | | | | |
| M5 | 3:26-4:40 | 74 s | 2 s | HARBOUR, the walk up to the light, two hands on one cloth, end card (SH19-SH23) | Finale (final chord at 72 s) | must end on the end card |

Deliberate silences are rows too. Generate new music only for cues where the temp track fails.

### Build table (for the script)
The builder needs cues anchored to shot IDs, so that a shot that changes length moves the music with it:

| Field | Example | Meaning |
|---|---|---|
| cue | M2 | cue ID |
| track | themeB_quartet | key into a track list |
| from shot | SH08 | cue starts where this shot starts |
| to shot | SH12 | cue ends where this shot starts (`END` = end of film) |
| offset s | 0.0 | where to start inside the track |
| gain dB | -3 | per-cue level before ducking |
| note | "lens by touch" | human-readable |
| start shift s | 0 | negative = start early |

Rules that worked:
- Fade in at most 1.5 s (or a quarter of the cue), fade out at most 2 s (or a third of the cue).
- Default cue gain -3 dB; -5 dB where a loud swell falls under real or important dialogue.
- **Start the finale early** so its final chord lands on the end card. Our last cue started 5 s before its shot, under the previous cue's fade.
- The longest cue (about 50 s) is the one most likely to loop audibly. Listen to it in place.

### Beat map
Do not ask Suno for exact seconds. Instead:

1. Generate each cue longer than needed, at the shared tempo and key.
2. Run a beat map per track (librosa): BPM, beats, downbeats (from low-frequency onset phase), bar length, energy curve every 0.5 s, novelty section boundaries, loudest bar.
3. Cut music on downbeats. Nudge shot lengths by up to 1 s so cuts land on beats, but only before picture lock.
4. Fix small tempo drift (up to about 3 %) with ffmpeg `atempo` before a crossfade.

Data format: see [edit-data-formats.md](../templates/edit-data-formats.md). Script: see [tools/README.md](../tools/README.md).

---

## 4. Silence and physical sound

Silence is a tool, not a gap.

- **Before each music entry**, leave 0.5-1 s of near-silence.
- **Before the low point**, use 1-3 s of silence as an event.
- **Hold silence over the hardest moment.** A long silence (9-13 s) over a hard line or a hard look can carry more than music, which would tell the viewer how to feel.
- **Give every shot a physical sound anchor**: the kettle in LIGHTHOUSE KITCHEN, rope creak at the HARBOUR, the lamp motor hum in the LAMP ROOM, the ferry engine on the FERRY DECK. Then the score is not a wall.

In the video prompt, name the ambience you want ("kettle starting to boil, wind against the window") and ask for no background music. See [video-prompts.md](../templates/video-prompts.md).

---

## 5. Dialogue from the video model

### How the lines were made
The on-screen lines were spoken by the video model itself (Seedance 2.5), in the clip, lip-synced. For a real person in the film, a **consented voice sample** was uploaded as an audio reference so the voice stayed the same across clips. The consent form covered likeness, voice and AI-generated speech (see [consent-form.md](../templates/consent-form.md)).

Prompt rules that worked (details in [04](04-video-generation.md)):
- One speaker per generation. Multi-speaker lip-sync was unreliable, especially on the older model.
- Line format: `MARA's line (quiet, firm), spoken in clear English: {The ferry leaves at six.} Speak exactly this line once. No other speaker. After the line, hold the silent reaction.`
- Listeners: "listens silently, mouth closed". Otherwise several faces lip-sync the same line.
- Phone voices: "off-screen, phone speaker".
- The voice sample is used "only for the sound of the voice; the character says only the written line, never the words of the sample".
- No music and no subtitles in the clip.

### Recording a voice sample
- Phone voice recorder, sent as a **file** (not a compressed messenger voice note).
- Quiet room with soft furnishings, one speaker.
- Phone 20-30 cm away, to the side of the mouth.
- 2 s of room tone first.
- Several takes of 10-15 s in different registers: calm, warm, joyful, quiet.
- Timbre and manner matter more than the words.
- If an audio reference is shorter than about 2 s, pad an upload copy with silence.

### Fixing a bad line without a new clip
| Problem | Fix | Cost |
|---|---|---|
| A line is too quiet | Boost it locally: `volume=6dB:enable='between(t,a,b)'`, with a and b taken from the subtitle file (pad 0.3 s each side) | free |
| An off-camera line is wrong | Replace it with text-to-speech in the speaker's consented cloned voice | a few credits |
| An on-camera line is wrong | Regenerate the clip with the corrected line | full clip |
| Speech failed on a closed mouth | Lip-sync the recorded line onto the silent take, or drop the line. Never put voice-over over a closed mouth | varies |

Scratch voices for previz (OS text-to-speech) are in [06](06-edit-and-delivery.md).

---

## 6. Temp score in previz

From day one, the animatic and previz played music:
- Downloaded takes laid on rough sections; a stand-in theme where the real one did not exist yet.
- Scratch voices for every line, so music and speech competed as they would in the film.
- Rebuilt from the best material per shot.

This let the human judge pace with sound, long before the final score. It cost no downloads beyond the takes we already had.

---

## 7. The mix

### Levels that worked
| Element | Target | How |
|---|---|---|
| Real-footage clips | -20 LUFS, true peak -2 dBTP, before editing | `loudnorm=I=-20:TP=-2:LRA=11` on each clip. One real clip peaked at 0 dB and made the opening painfully loud |
| Dialogue | -16 to -14 LUFS short-term | Real clips are brought up to this level in the mix |
| Generated room tone | low | Left as the model made it, not boosted |
| Music bus | normalised to about -24 LUFS, true peak -3, before ducking | `loudnorm=I=-24:TP=-3` after mixing the cues |
| Music under dialogue | about 14 dB below the voice | sidechain ducking |
| Music in silent montage | about 8 dB below the dialogue level | per-cue gain |
| Whole film | -14 LUFS integrated, -1.5 dBTP, LRA 11 | two-pass loudnorm on the master |

### Ducking under dialogue
Split the dialogue track; use one copy as the sidechain key for the music:

```
[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[dlg][key];
[mus][key]sidechaincompress=threshold=0.015:ratio=10:attack=15:release=450:makeup=1[duck];
[dlg][duck]amix=inputs=2:normalize=0[mix]
```

Ranges that worked: threshold 0.015-0.03, ratio 8-10, attack 15-20 ms, release 400-450 ms.

### `amix normalize=0`
By default ffmpeg's `amix` divides every input by the number of inputs. With ten cues, every cue silently drops by about 20 dB, and the dialogue drops when you mix it with music. Always write `normalize=0`, and set levels yourself.

### Two-pass master loudness
1. Measure: `loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json` to a null output.
2. Apply with the measured values: `measured_I`, `measured_TP`, `measured_LRA`, `measured_thresh`, `offset`, and `linear=true`.
3. Resample to 48 kHz; encode AAC 256 kbps stereo.
4. Verify with `ebur128=peak=true` on the finished file (see QC in [06](06-edit-and-delivery.md)).

-14 LUFS is a common streaming norm; check your contest's rules for a different target.

### Transitions
Cross-dissolves of 0.3-0.5 s only inside montages and the finale. Everywhere else, hard cuts. Spare generated seconds become J- and L-cuts: the next scene's sound starts under the last frames of the current one.

---

## What went wrong and what fixed it

| What went wrong | Effect | What fixed it |
|---|---|---|
| Score planned before picture | A locked score would have been discarded after the story changed | Temp score in previz; cue sheet built after picture lock, anchored to shot IDs |
| "Instrumental" takes had wordless choirs and solo voices | Voice under dialogue and under an "instrumental only" rule | A listen check of every take; a different offset range of the same track; the other take |
| Downloads were the scarce resource | Risk of running out before the final fixes | Listen in place, download winners only, keep a reserve |
| One real clip peaked at 0 dB | Painfully loud opening | Normalise every real clip to -20 LUFS, TP -2 before editing |
| `amix` default lowered every input | Music and dialogue too quiet, uneven | `amix ... normalize=0`, explicit gains, loudnorm after |
| A quiet off-screen line in one clip | Hard to hear; the speech check missed it too | Local +6 dB boost timed from the subtitle file; lower VAD threshold in the check (see [06](06-edit-and-delivery.md)) |
| Music appeared in some dialogue takes | Cannot be removed without damaging the voice | Prompt "no background music", pick another take |
| The finale chord landed after the end card | Weak ending | Start the finale cue early (negative start shift) |

---

## Checklist

**Before music**
- [ ] Picture is locked; any redo keeps its shot length.
- [ ] Temp score has been in the previz from the start.
- [ ] Cue sheet built from the locked timeline, with deliberate silences as rows.
- [ ] Remaining Suno downloads counted; reserve of 3-4 set aside.

**Generating**
- [ ] Custom mode, Instrumental ON, `vocals, singing, lyrics, rap, spoken word` in Exclude, enhancement OFF.
- [ ] Style: genre, BPM + feel, mood, instruments, use; no artist names.
- [ ] Master theme first; costumes as Covers at the same BPM and key; at most two themes.
- [ ] Every take listened to in place; vocal-check table filled in.
- [ ] Only winners downloaded; song page and plan screenshots saved; model name recorded.

**Fitting**
- [ ] Beat map per track; cuts on downbeats; atempo for small drift.
- [ ] Cues anchored to shot IDs with offset, gain, fades, start shift.
- [ ] Finale chord lands on the end card.
- [ ] 0.5-1 s near-silence before music entries; every shot has a physical sound anchor.

**Dialogue**
- [ ] Voice consent on file for every real voice used as a reference.
- [ ] No music, no subtitles in dialogue clips.
- [ ] Quiet lines boosted locally, not regenerated.

**Mix**
- [ ] Real clips at -20 LUFS, TP -2 before editing.
- [ ] Dialogue -16 to -14 LUFS short-term; music ducked about 14 dB under speech.
- [ ] `amix normalize=0` everywhere.
- [ ] Master two-pass loudnorm to -14 LUFS, -1.5 dBTP, LRA 11; 48 kHz AAC 256k.
- [ ] Final ebur128 check passed.
