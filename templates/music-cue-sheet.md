# Music cue sheet (with the Suno instrumental recipe and the beat map)

**Use it when** picture is locked (or nearly) and you need instrumental score: one theme, a few cover variants, cues anchored to shots, and a check that "instrumental" takes really have no voices.

Related: [05 Music and sound](../docs/05-music-and-sound.md) · [edit-data-formats.md](edit-data-formats.md) · [06 Edit and delivery](../docs/06-edit-and-delivery.md)

---

## 1. Suno instrumental recipe (blank)

```markdown
## Global settings
Mode: Custom · Instrumental: ON · Exclude: vocals, singing, lyrics, rap, spoken word
Style enhancement: OFF · Weirdness: at or slightly below centre · Style influence: centre to slightly above
Record the model version for every take. Listen in place; download only winners.

## T0 master theme
Style: <GENRE>, <BPM> BPM <FEEL WORD>, <MOOD>, <2-4 INSTRUMENTS>, simple memorable 4-bar melody, <KEY>, clean mix
(4-7 descriptors, most important first, no artist names)
Lyrics field (structure tags only):
[Intro: <SOLO INSTRUMENT>]
[Verse: <MELODY ON INSTRUMENT>]
[Build]
[Chorus: <FULL THEME>]
[Outro: <SOLO INSTRUMENT>]
[End]
Takes until it is hummable after one listen: <N>

## T1..Tn covers of T0 (one per act or section)
| Cover | Style string (same BPM, same key, instrumental) | Structure tags | Length needed |
```

## 2. Cue sheet against locked picture (blank)

```markdown
| Cue | In-out | Length | Spoken s under it | Picture and mood | Track (+ offset range) | Fit |
|---|---|---|---|---|---|---|
| M1 | <M:SS>-<M:SS> | <S> | <S> | <...> | <TRACK> @ <A>-<B> s | good / weak / replace |
| (silence) | <M:SS>-<M:SS> | <S> | | <WHY SILENCE> | none | |

## Vocal check
| Track | Words sung? | Wordless choir / humming (time range) | Note |
```

## 3. Cue data anchored to shots (blank)

Cues point at shot IDs, not seconds, so a changed shot length moves the music with it.

```csv
cue,track,from_shot,to_shot,offset_in_track_s,gain_db,start_shift_s,note
<M1>,<TRACK FILE>,<SH ID>,<SH ID or END>,<S>,<DB>,<S>,<NOTE>
```

## 4. Beat map per track (blank)

```json
{
  "<TRACK>": {
    "bpm": 0,
    "duration": 0.0,
    "bar_s": 0.0,
    "beats": [0.0],
    "downbeats": [0.0],
    "sections": [0.0],
    "energy": [[0.0, 0.0]],
    "loudest_bar": 0.0
  }
}
```

---

## Filled example: "The Keeper's Daughter"

**Recipe:**

```markdown
## T0 master theme: "lamp theme"
Style: chamber film score, 84 BPM gentle, tender and restrained, solo cello, felt piano, low strings,
simple memorable 4-bar melody, A minor, clean mix
[Intro: solo felt piano]
[Verse: melody on solo cello]
[Build]
[Chorus: full theme, cello and strings]
[Outro: solo piano]
[End]
Takes until hummable: 8

## Covers
| Cover | Style string | Tags | Length |
|---|---|---|---|
| T1 departure | sparse ambient piano, 84 BPM gentle, uncertain, felt piano and soft pads, A minor, instrumental | [Intro: piano] [Verse] [Outro] [End] | 90 s |
| T2 lamp room | dark chamber strings, 84 BPM slow, tense, low strings and cello, A minor, instrumental | [Intro: low strings] [Build] [Breakdown] [End] | 120 s |
| T3 homecoming | warm orchestral, 84 BPM flowing, hopeful, cello lead, strings, piano, A major, instrumental | [Intro: cello] [Chorus: full theme] [Outro] [End] | 90 s |
```

**Cue sheet** (timings from the 23-shot example in [tools/examples/shotlist.csv](../tools/examples/shotlist.csv)):

| Cue | In-out | Length | Spoken s | Picture and mood | Track | Fit |
|---|---|---|---|---|---|---|
| M1 | 0:05-1:08 | 63 s | 3 | Harbour and kitchen at dawn, routine with a crack (SH02-SH07) | T0 @ 0-63 s | good |
| M2 | 1:08-2:00 | 52 s | 7 | Lamp room, truth comes out (SH08-SH11) | T2 @ 0-52 s | weak at 1:45 (too busy under the line) |
| (silence) | 2:00-2:08 | 8 s | | The beam sweeps the sea (SH12); silence is the event | none | |
| M3 | 2:08-2:33 | 25 s | 0 | Mara takes the cloth; he lets her (SH13-SH14) | T2 @ 60-85 s | good |
| M4 | 2:33-3:11 | 38 s | 0 | Ferry deck, boarding, looking back (SH15-SH17) | T1 @ 10-48 s | good |
| (silence) | 3:11-3:26 | 15 s | | The horn; she walks down the gangway (SH18) | none | |
| M5 | 3:26-4:40 | 74 s | 2 | Harbour, the walk up to the light, two hands on one cloth, end card (SH19-SH23) | T3 @ 0-74 s, final chord on the end card | good |

**Vocal check:**

| Track | Words sung? | Wordless voice | Note |
|---|---|---|---|
| T0 take 6 | no | none | keep |
| T2 take 3 | no | humming 1:42-2:05 | use offset 0-101 s only |
| T3 take 2 | no | soft choir 0:48-1:10 | replaced with take 4 |

**Cue data:**

```csv
cue,track,from_shot,to_shot,offset_in_track_s,gain_db,start_shift_s,note
M1,T0_lamp_theme_t6.mp3,SH02,SH08,0,-3,0,duck under the SH05 line
M2,T2_lamp_room_t3.mp3,SH08,SH12,0,-4,0,fade out 1.5 s before SH12
M5,T3_homecoming_t4.mp3,SH19,END,0,-2,-1.0,start 1 s early so the final chord lands on the end card
```

---

## Notes from use

1. **One theme, covered per act.** A hummable master theme first (plan for 6-10 takes; spend most of the music time here), then Cover variants at the same BPM and key per act. The melody stays; instruments and mood change. A finale can then combine themes.
2. **Instrumental ON plus "vocals" in Exclude.** "No vocals" in the style text alone was unreliable. Even so, a listen through every take found wordless choirs, humming or a solo voice in many "instrumental" takes, sometimes only in one stretch. Fix by choosing a different offset range of the same track.
3. **Credits were plentiful; downloads were scarce.** Generate and listen in place; check how many downloads remain before starting; download only chosen winners and keep a few in reserve for fixes after the first cut. Screenshot each song page and the plan as licence proof.
4. **Do not make Suno hit exact seconds.** Generate each cue longer (60-120 s), detect beats, cut on bar lines, and nudge shot lengths by about a second to land on beats. Small tempo drift is fixed with ffmpeg's atempo before crossfades.
5. **Decide "instrumental only" early.** Our score became instrumental-only late, which forced re-checking every take. Decide it before generating, and keep the vocal-check table anyway.
6. **Silence is a cue.** Leave 0.5-1 s of near-silence before a music entry and use 1-3 s of silence as an event before the low point. Give each shot a physical sound anchor (kettle, wind, motor hum) so the score is not a wall.
