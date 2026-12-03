# Image prompts (style block, face anchor, costume, set plate, first frame)

**Use it when** you write prompts for any still image that will appear in the film or feed the video model: character anchors, costume references, empty set plates and first frames.

Related: [03 Images and characters](../docs/03-images-and-characters.md) · [shot-card.md](shot-card.md) · [video-prompts.md](video-prompts.md) · [review-board-card.md](review-board-card.md)

Order of work: **style block -> face anchors (reviewed on several models) -> costume refs -> set plates -> first frames.** Each step uses the approved output of the step before as a reference.

---

## 1. Style block and palette line (blank)

Pasted word for word at the end of every image prompt. Only the palette line changes, once per act. Write it out in full every time; never write "+ style block".

```text
SHARED LOOK: <RENDERING STYLE>, <LIGHT QUALITY>, <GRAIN>, <DEPTH OF FIELD>, <GRADE>, 16:9.
Palette: <ACT PALETTE>.
BAN LINE: No text, no letters, no numbers, no logos, no flags, no signage, no watermarks<, PROJECT BANS>.
```

## 2. Face anchor (blank)

One image, one job: a single portrait, never a multi-view collage.

```markdown
## <CHAR>-1 · <WHO>, face anchor (used by <SHOTS>)
- Refs: @Image1-@Image<N> = <RECENT REAL PHOTOS CHOSEN BY THE PERSON> (identity only; ignore clothes, background, other people)
- Prompt: Portrait of the same <person> as in the reference photos: <AGE RANGE>, <FACE SHAPE>, <HAIR>, <EYES>, <DISTINCTIVE FEATURES>. Keep exact facial features. Head and shoulders, facing the camera, eye level, 85 mm lens. Plain light-grey wall, soft even daylight. Neutral, relaxed expression. <SHARED LOOK>. <BAN LINE>
- Size: 3:4, 2K. Try on <2-3 MODELS>; the person picks.
```

For a fully synthetic character, replace the photo refs with a written description and lock the first approved result as the anchor.

## 3. Costume reference (blank)

```markdown
## <CHAR>-C<n> · <COSTUME NAME> (story time: <WHEN>)
- Refs: @Image1 = APPROVED <CHAR>-1 (face only); @Image2 = <CLOTHES PHOTO OR NONE> (clothes only; ignore face, background)
- Prompt: Full-body photo of the same person as @Image1, standing, facing the camera, wearing <COSTUME, EXACT>. <PROPS ON BODY>. Plain light-grey background, soft light. <SHARED LOOK>. <BAN LINE>
- Size: 16:9, 2K
```

## 4. Set plate (blank)

```markdown
| Set | Used in shots |
## SET-<n> · <LOCATION, TIME OF DAY>
- Refs: @Image1 = <LOCATION PHOTO, CROPPED> (landscape and light only; ignore people, signs, <OBJECTS>)
- Prompt: <LOCATION DESCRIPTION>, empty, <TIME / WEATHER>, <KEY PROPS AND WHERE THEY ARE>, <LIGHT DIRECTION AND QUALITY>. No people. <LENS>, <CAMERA POSITION>. <SHARED LOOK>. <BAN LINE>
- Size: 16:9, 2K. Generate once, approve, reuse as a reference in every frame on this set.
```

## 5. First frame (blank)

```markdown
### <SHOT ID> · <TITLE>
Gen: <N> s · Video model: <MODEL> · Fallback: <...>
- @Image1 = APPROVED <CHAR>-1 (face only)
- @Image2 = APPROVED <CHAR>-C<n> (clothes only; ignore face, background)
- @Image3 = APPROVED SET-<n> (set only)
Start of the motion: <THE EXACT MOMENT THE FRAME FREEZES>
Prompt: <SHOT SIZE>, <LENS>, <CAMERA HEIGHT>. The same <person> as @Image1 <POSE AND ACTION AT 0 s> in the <PLACE> from @Image3, wearing <COSTUME> from @Image2. <EMOTION ALREADY ON THE FACE: BROWS, EYES, JAW, MOUTH>. <MOUTH CLOSED if the shot has speech>. <PROPS AND WHERE THEY SIT, NOT COVERING THE FACE>. <COMPOSITION: SUBJECT PLACEMENT, FOREGROUND, BACKGROUND>. <LIGHT SOURCE AND DIRECTION>. Palette: <ACT PALETTE>. <SHARED LOOK>. <BAN LINE>
Must NOT appear: <SHOT-SPECIFIC BANS>
Size: 16:9
```

## 6. Fix prompts (blank)

```text
Face fix on an approved composition:
Same picture as the first reference image. Replace only the face and hair with the face of
the person in @Image2. Keep everything else exactly: pose, clothes, light, background.

Text removal:
Remove every letter, number and sign from the image. Change nothing else.
```

---

## Filled example: "The Keeper's Daughter"

**Style block:**

```text
SHARED LOOK: cinematic, lightly stylised realism, soft painterly light, subtle 35mm film grain,
shallow depth of field, gentle colour grade, 16:9.
Palette (act 3, lamp room): warm amber from the lamp, deep blue night through the glass, brass highlights.
BAN LINE: No text, no letters, no numbers, no logos, no flags, no signage, no watermarks,
no modern buildings.
```

**Face anchor:**

```markdown
## MARA-1 · Mara, face anchor (used by every Mara shot)
- Refs: @Image1-@Image4 = four recent daylight photos the performer chose (identity only; ignore clothes, background)
- Prompt: Portrait of the same woman as in the reference photos: late twenties, oval face, dark
  shoulder-length hair tied back, grey-green eyes, a small scar on the left eyebrow. Keep exact
  facial features. Head and shoulders, facing the camera, eye level, 85 mm lens. Plain light-grey
  wall, soft even daylight. Neutral, relaxed expression. Cinematic, lightly stylised realism, soft
  painterly light, subtle 35mm film grain, shallow depth of field, gentle colour grade. No text, no letters,
  no numbers, no logos, no flags, no signage, no watermarks, no modern buildings.
- Size: 3:4, 2K. Tried on Nano Banana Pro, GPT Image 2.6 and Seedream v5 Pro; the performer picked the GPT Image 2.6 result (one face: GPT Image 2.6 is our default, see docs/03).
```

**Set plate:**

```markdown
## SET-3 · LAMP ROOM, night
- Refs: @Image1 = scouting photo of a lamp room, cropped to the lens and rail (structure and light only; ignore the visitor sign and the people)
- Prompt: Round lamp room at the top of a lighthouse, empty, night, a large ribbed glass lens in the
  centre, a narrow work bench with a folded white cloth against the curved wall, brass rail, rain on
  the outer windows. Warm light from the lens, blue night outside. No people. 24 mm lens, camera at
  chest height by the door. Palette: warm amber from the lamp, deep blue night through the glass,
  brass highlights. Cinematic, lightly stylised realism, soft painterly light, subtle 35mm film grain,
  shallow depth of field, gentle colour grade. No text, no letters, no numbers, no logos, no flags, no
  signage, no watermarks, no modern buildings.
- Size: 16:9, 2K. Model: Seedream v5 Pro.
```

**First frame:**

```markdown
### SH05 · The ferry leaves at six
Gen: 15 s · Video model: Seedance 2.5 · Fallback: play the line off-screen over SH04
- @Image1 = APPROVED MARA-1 (face only)
- @Image2 = APPROVED TOMAS-1 (face only)
- @Image3 = APPROVED MARA-C1 (clothes only; ignore face, background)
- @Image4 = APPROVED SET-1 (set only)
Start of the motion: Mara is about to tell him the ferry time; she does not smile.
Prompt: Medium shot, 35 mm lens, eye level. The same woman as @Image1 stands at the window of the
kitchen from @Image4, front three-quarter to camera, wearing the navy wool coat from @Image3, one
hand on the strap of a packed bag. Brows drawn together, jaw set, mouth closed, eyes on her father.
At the table, the same man as @Image2 sits half turned away from her, wiping a cup with a cloth.
Mara on the left third, Tomas on the right third. Cold dawn light from the window on her face, warm
stove glow behind him. Palette: cold blue dawn, white enamel, worn wood. Cinematic, lightly stylised realism,
soft painterly light, subtle 35mm film grain, shallow depth of field, gentle colour grade. No text, no letters,
no numbers, no logos, no flags, no signage, no watermarks, no modern buildings.
Must NOT appear: readable writing on the bag, a smile, a third person.
Size: 16:9. Model: Nano Banana Pro (two faces in one frame).
```

---

## Notes from use

1. **No ageing or fatigue words for a real person's face.** "Tired eyes", "weathered skin", "realistic skin with pores, no retouching" and cold-light references made the face drift from the real person; the anchor carried it into every frame, and the round was rejected. Describe the age range and features neutrally, and let the person choose the reference photos.
2. **Faces go on the review board first, across several models.** One model was best for a single real person, another for two real people in one frame, a third for empty plates. The person picks the anchor before any frame is built on it.
3. **Real people face the camera.** Front or three-quarter, never a back view, unless the person asks. Pure profiles were rejected; a back view wastes the likeness.
4. **The first frame decides the mood.** Write the target emotion (brows, eyes, jaw, mouth) into the image prompt. For fear or anger, regenerate the frame with that face; a smiling first frame undermines the scene.
5. **One image, one job; every reference has an ignore list.** "@Image3 = clothes only; ignore the face, the background." Collages and multi-job references confused the video model. One costume reference per character per stretch of story time stopped coats from changing between shots.
6. **Never ask a model to write text.** Paper, screens and signs are "blank". Every name, date and caption is added in the edit. Crop reference photos to remove strangers, brand words and readable labels before upload, and inspect approved frames for tiny hidden text.
