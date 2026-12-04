# Shoot-day plan (scene by scene, for the people in front of the camera)

The people filming real scenes for an AI film are usually not crew. They hold this sheet in one hand and a phone in the other. A plan built from tables (shot numbers, labels, columns) proved unusable on the day. What works is **scenes in shooting order**. Each scene says:

- where it is filmed and where the camera stands;
- how many seconds to film;
- what happens, in one or two sentences;
- the lines, **large and bold**.

Print it in the language of the people filming. Keep the spoken lines in the film's language. The lines are prompts, not text to learn: "better alive and a little clumsy than perfect and wooden". Film every scene once with the lines and once silent, so the edit can choose.

Before you write it:
- **Check the contest's language rule.** One contest allowed any spoken language with English subtitles, so forcing English lines on non-native speakers was unnecessary.
- **Get consent signed first.** Signed consent comes before the first frame of any real person ([consent-form.md](consent-form.md)).
- **Keep it off public channels.** Many contests bar public release before results, and the people filming may want to post on the day.

---

```text
<FILM TITLE> · shoot <date>
<places> · <who is filming>

Lines below are prompts, not text to learn. Short and in your own words is fine.
If a line doesn't come, film the scene silently: the film works without it.

CAMERA AND SOUND (FOR EVERY TAKE)
- Phone HORIZONTAL, 4K 30 fps, normal 1x lens, no beauty filter. Tripod, or elbows braced.
- Press record -> 3 s of silence -> action -> 3 s of silence -> stop. Film each scene 2-3 times.
- LIVE SOUND: phone close to whoever speaks (1-2 m), music off, back to the wind. Take turns, don't talk over each other.
- Faces front-on or three-quarter.
- Same clothes all day (or the shots won't cut together), unless a scene says otherwise.
- NOT in frame: logos, signs, readable text, number plates, flags, police, children, strangers' faces.
  Phone and laptop screens: black or white (the picture is added in the edit).

0. BEFORE FILMING (10 MIN)
[ ] <Person> signs the consent form and ticks each item. The filmmaker signs too.
[ ] Photograph both pages, flat, in good light.
[ ] Pack: <props>, power bank, tripod, lens cloth.

1. VOICE SAMPLES, INDOORS (10 MIN)
Quiet room, phone recorder 20-30 cm from the mouth. One file per line. These let the AI speak in your voices
(only with the voice item ticked on the consent form).
   <NAME>, calm:   "Hello. My name is ... <one neutral sentence, 10-15 s>"
   <NAME>, <mood>: "<a line from the film>"

2. <LOCATION 1>
S1 · <what the scene is> — <wide / close / medium>, <seconds>
<Where the camera stands. What happens, in one or two sentences.>
   <NAME>: "<line>"
   <NAME>: "<line>"  (quietly, during the hug)

References for the AI (photos, 5 min)
[ ] <Person>: face close-up front and three-quarter left and right, daylight by a window.
[ ] <Person>: full length in today's clothes.
[ ] Both together, shoulder to shoulder, faces visible.
[ ] Hands close-up (if the film has a hands shot).

3. <MAIN LOCATION> ★ (THE MAIN THING TODAY)
<Best light and the time to be done by. What to find there.>
M1 · ...
M2 · ...

AFTER FILMING
- Don't trim or compress anything. Originals to <project>/footage/<date>/, voice to <project>/footage/voice/.
- Consent photos to <project>/consents/ (never in git, never in a shared folder).
- Don't post any of this publicly until the contest results (check the rules' holdback clause).
```

## Filled example: "The Keeper's Daughter" (excerpt, invented)

```text
THE KEEPER'S DAUGHTER · shoot 14.03
Island harbour and the lighthouse · Mara and Tomas

3. THE LIGHTHOUSE ★ (THE MAIN THING TODAY)
Film before 15:00: the tower shades the gallery after that.

M3 · The cloth — close, 8 s
Only their hands, the lens and the cloth; the sea out of focus behind. He holds the cloth out
without looking at her. She takes it. No words.

M4 · "Your turn" — medium, both faces, 10 s
Camera on the gallery rail, both in three-quarter.
   TOMAS: "Your turn."
   MARA:  "Only if you stay up here with me."  (optional)
```
