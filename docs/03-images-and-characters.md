# 03. Images and characters

Every AI shot in the film started as a still image: a first frame that the video model then animated. If the face, the set or the light is wrong in the still, no video prompt can fix it later. This doc covers how we chose image models, how we built faces and sets once and reused them, and the prompt rules that kept dozens of frames looking like one film.

All examples use the example film from this repo, "The Keeper's Daughter": MARA (28) and her father TOMAS (64), the lighthouse keeper, in four places: LIGHTHOUSE KITCHEN, HARBOUR, LAMP ROOM and FERRY DECK. The copy-ready prompt skeletons are in [templates/image-prompts.md](../templates/image-prompts.md).

---

## 1. The order of work

1. **Face anchors.** One approved face image per character.
2. **Costume sheets.** One per character per stretch of story time, built on the approved face.
3. **Set plates.** One empty image per location, approved once.
4. **First frames.** Every shot frame is built from the approved anchor, costume and plate.
5. **Approval.** The human approves each frame on the review board before any video money is spent (see [08, section 2](08-working-with-ai-agents.md#2-the-review-board-the-approval-gate-for-paid-work) and [templates/review-board-card.md](../templates/review-board-card.md)).
6. **Upscale** happens at the very end, on the edited film, not on the stills (section 10).

Nothing downstream is generated until the item it depends on is approved. A face that is "almost right" gets inherited by every frame built on it, so fix it at step 1.

---

## 2. Model choice: one model per job

We did not pick one image model for everything. We ran a side-by-side round on the review board and then assigned models by job.

| Job | Model we used (late 2026) | Why |
|---|---|---|
| One real person alone in a frame | GPT Image 2.6 | Best single-face likeness in our tests for most frames |
| Two real people in one frame | Nano Banana Pro | Held two identities at once better |
| Editing a real photo or a real video frame (remove a person, extend to 16:9, change one object) | Nano Banana Pro | Changes only what you ask; keeps the real face |
| Empty set plates and landscapes | Seedream v5 Pro | Clean, consistent light; no faces needed |
| Quick composition drafts | A free model, text only | Composition only; no face photos uploaded; the final is remade with references |

**How the comparison worked.** For each new face anchor we sent the same prompt and the same reference photos to two or three models, one image each, and put the results side by side on the review board as labelled pictures (A, B, C). The human picked the best likeness. A round of 2 anchors on 3 models cost about 12 platform credits. A round of about 30 frames was quoted at about 60 credits and up: about 2 credits per image on the platform we used (late 2026; some models cost more, prices change, check the button before you press it).

**No model wins every face.** On one shot the strongest model drew a real person's face badly twice in a row, with good references both times. The fix was not a third try: see section 8.

**Log the model the job reports, not only the one you asked for.** One platform returned results labelled with a different internal model name than the one selected. Write both into the provenance log (see [07-provenance-consent-rules.md](07-provenance-consent-rules.md)).

> **If you are an agent:** do not choose the model alone for a face. Put two or three candidates on the board, labelled A/B/C with the model name under each, and let the human pick. For plates and landscapes, one model is fine.

---

## 3. One image, one job

A reference image should do exactly one thing. We learned this the hard way:

- **No collages.** A "character sheet" with five views of a face on one canvas looked efficient. The video model read it badly. Every sheet became a single image: the face anchor is one portrait; the costume is one full-body image.
- **No reference with several jobs.** In one draft, a single image was supposed to give the place, the light, the coat and the scarf. The model mixed them up. We split it into two images: one crop for "place and light only", one crop for "coat collar and scarf only".
- **No two references for the same thing.** Two different images of the same coat let the coat change between two consecutive shots of the same night. Keep one costume reference per character per stretch of story time.

### Reference roles: say what to use and what to ignore

Every reference in a prompt gets a role and an ignore list. Upload the images in exactly the order you number them.

```
@Image1 = approved face anchor of MARA (face and hair only)
@Image2 = approved costume sheet MARA-COAT (clothes only; ignore the face and the background)
@Image3 = approved set plate HARBOUR-DUSK (set and light only; ignore everything else)
```

Then use every image in the prompt body. If an image is listed but never mentioned, someone will attach it anyway, and the model will copy things from it you never wanted. In one case a listed-but-unused set photo would have copied a real, recognisable object into an AI shot. We deleted the line.

### Crop references before upload

Crop each reference down to what its role needs. Remove:
- other people (and blur any face that is not a consenting person; see [07-provenance-consent-rules.md](07-provenance-consent-rules.md));
- brand words on clothes and bags, printed labels, readable signs;
- real objects that must not be copied into an AI shot.

We caught a brand word on a hat, a printed parcel label and a real person standing in a "set" photo, all inside references that had already been "approved". Open every reference at full size before upload.

---

## 4. The face anchor: approve it first, reuse it everywhere

The face anchor is the single most important image in the project.

**How to make it**
- Front view, head and shoulders, plain wall, 85 mm portrait lens, soft even light.
- Identity references: several recent real photos of the person, cropped to the face, chosen by that person (for real people) or by the author (for invented characters).
- Wording: "the same person as the reference photos ... keep exact facial features", then a short positive description of the features.
- Generate it on two or three models, put them on the board, approve one.

**How to use it**
- The approved anchor is `@Image1` for every costume sheet and every frame with that character.
- New angles are generated from the anchor, never from a previous generation. Drift accumulates if you copy a copy.
- Keep the identifier words identical in every prompt. Do not paraphrase "short dark hair, grey wool sweater" into "dark-haired, in knitwear".
- Save the approved file to one fixed path pattern, for example `frames/<ID>/<ID>_frame_APPROVED.png`, and refer to it by ID everywhere.

**Limit the number of looks.** Each extra age or era of the same face multiplies the consistency risk. Early plans with many looks per face were the riskiest; the final film used at most two per person.

Example anchor prompt for the example film:

```
Portrait of the same woman as in @Image1 and @Image2: about 28, oval face, straight dark-brown
hair tied back, grey-green eyes, a small scar through the left eyebrow. Keep exact facial
features. Head and shoulders, facing the camera, eye level, 85 mm lens. Plain warm-grey wall,
soft window light from the left. Calm, neutral expression, mouth closed.
<SHARED LOOK LINE>. <BAN LINE>
Size 3:4.
```

(`<SHARED LOOK LINE>` and `<BAN LINE>` must be written out in full in the real prompt. See section 6.)

---

## 5. Set plates: generate each location once

Generate each location as an **empty plate**, approve it, and reuse it as a reference in every frame set there. Walls, windows, props and the direction of light then match from shot to shot.

- No people in the plate.
- Name the key props and where they sit ("kettle on the stove, oilcloth on the table, the window over the sink").
- Fix the light direction and quality ("low evening sun through the window, from the right").
- If you build the plate from a real location photo, the role is "landscape and light only; ignore the people, the signs, the cars".
- Keep a set-to-shots table, so a plate change tells you exactly which frames to check.

| Set | Used in shots |
|---|---|
| KITCHEN-DAWN | SH03, SH04, SH05, SH06, SH07 |
| LAMP-ROOM-NIGHT | SH08, SH09, SH10, SH11, SH12, SH13, SH14 |
| FERRY-DECK-MORNING | SH15, SH16, SH17, SH18 |
| HARBOUR-MORNING | SH19, SH20, SH21 |
| LAMP-ROOM-DUSK | SH22 |

(Shot IDs follow the example shot list in [tools/examples/shotlist.csv](../tools/examples/shotlist.csv); SH02 is real footage and needs no plate.)

We used Seedream v5 Pro for plates, 16:9, 2K.

---

## 6. The shared look line and the ban line

Two fixed lines go at the end of **every** image prompt: sheets, plates and frames.

**Shared look line** (one style for the whole film; only an optional palette line changes per act):

```
cinematic, lightly stylised realism, soft painterly light, subtle 35mm film grain,
shallow depth of field, gentle colour grade, 16:9
```

A lightly stylised look did two jobs. It made frames from different models look like one film. It also keeps an AI image of a real person from being mistaken for documentary footage, which some contest rules forbid.

**Ban line** (content rules, in one place):

```
No text, letters, numbers, logos, brands, flags or signs.
```

Add any project-specific bans after it. For example, if your rules ban religious buildings, write that out in every outdoor prompt ("no church, no steeple, no religious buildings"): image models added such buildings to outdoor shots unasked.

**Write both lines out in full in every prompt.** Our prompt files once ended with the placeholder `+ shared look + ban line`. Pasted as-is, the model would have received the words "ban line". The static prompt check caught it in 19 prompts (see [04, section 7](04-video-generation.md#7-static-prompt-check-before-spending)).

### No text, ever

- Never ask an image model to render words. Screens, papers and book covers are "blank".
- All on-screen text, captions and real covers are added in the edit.
- If letters appear anyway: `Remove every letter, number and sign from the image. Change nothing else.` If they come back, regenerate.
- Look for tiny text: tick labels on a chart, digits on a phone, a title on a book in the background. We found a readable book title in a frame that had already been approved.

---

## 7. First frames

### What a first frame must show

- **The start of the motion, not the end.** If MARA will pick up the letter, the frame shows her hand near the letter, not holding it.
- **The target emotion already on the face** (section 9).
- **For a real person, the face.** Front or front three-quarter. No back views and no pure profiles unless the human asks. Pure-profile frames were rejected and regenerated.
- **For a speech shot:** face front or three-quarter, eyes visible, mouth closed.
- **A face and a readable phone screen cannot share one frame.** If the screen matters, make a separate insert shot.

### Prompt order

```
[shot size + lens + camera height]
[character: "the same <person> as @Image1" + identifiers word for word + emotion + action frozen at its first moment]
[location from the set plate + time + weather]
[composition: subject placement, foreground/background; props placed so they don't cover the face]
[light source + direction] [+ act palette line, if used]
[SHARED LOOK LINE] [BAN LINE]
Must NOT appear: <shot-specific bans>
```

Example (example film, SH16):

```
@Image1 = APPROVED MARA face anchor (face and hair only)
@Image2 = APPROVED MARA-COAT (clothes only; ignore the face and the background)
@Image3 = APPROVED FERRY-DECK-MORNING plate (set and light only)

The same woman as @Image1 stands at the rail of the ferry deck from @Image3, wearing the
navy wool coat from @Image2, one hand on the iron railing, her packed bag at her feet.
She looks back over her shoulder toward the island. Front three-quarter view, medium shot,
50 mm lens, eye level. Early morning, low cold light from the sea, the lighthouse small in
the background. Her brows are drawn together, jaw set, eyes on the lighthouse, mouth closed.
cinematic, lightly stylised realism, soft painterly light, subtle 35mm film grain, shallow
depth of field, gentle colour grade, 16:9. No text, letters, numbers, logos, brands, flags
or signs.
Must NOT appear: a printed ticket, boat names, harbour signs, other passengers' faces.
```

### Frames per shot

| Shot type | Images you need |
|---|---|
| Simple shot | 1 first frame |
| Planned transformation | First frame + last frame. Make the last frame image-to-image from the first, same camera and lens; change only what transforms. |
| Recurring character or place | First frame + the reference pack (anchor, costume, plate) |
| Short 2-3 cut sequence in one place | First frame + references + a multi-shot video prompt |

### Tag the frame source of every shot

Before generating, tag each shot so you can count the work and the cost:

| Tag | Meaning |
|---|---|
| REUSE | An approved frame, used as is |
| RE-FACE | An approved frame, face replaced with a new approved anchor |
| REFRAME | Same set, new first frame |
| NEW | Everything new |
| PHOTO-EDIT | A real photo or video frame, edited (section 8) |

A re-face prompt: `Same picture as the first reference image. Replace only the face and hair with the woman in the second image. Keep everything else exactly.`

---

## 8. The face-age failure and the fix

**What happened.** About a day into frame generation, a real person in the film rejected a batch of frames that made them look older. Every frame built on that face anchor had inherited the problem.

**Why.**
- The anchor prompt asked for age and fatigue cues: "tired eyes", "weathered skin", "realistic skin texture with pores, no beauty retouching". Each sounds like a harmless realism note. Together they aged the face.
- The identity references were poorly lit.
- The agent had generated the anchor and the frames without the person choosing the references or approving the anchor first.

**The fix.**
1. The person chose their own face references (warm, recent photos where they felt they looked like themselves).
2. Age and fatigue words were banned from face prompts. Instead: a positive age range and features (in the example film, for MARA: "looks late twenties, oval face, clear skin, bright eyes").
3. Emotion goes into action and posture ("shoulders drop", "she shuts her eyes"), not into a worn face.
4. Soft, flattering light even in night scenes.
5. A new anchor was made on three models side by side; the person approved one.
6. Every frame built on the old anchor was re-faced (tag RE-FACE).

**Edit real frames instead of redrawing faces.** For one shot there was a real video of the moment. The best image model drew the face twice; both were rejected ("awful", then worse). The fix that worked: take a still from the real video and use an editing model (Nano Banana Pro) to remove bystanders and extend the frame. The real face stayed real. Rule: when a real photo or video of a moment exists, edit that source; do not redraw the face.

**But never put an AI version next to the real thing.** Do not cut an AI face of a person into the same moment where the real footage of them appears, and do not show an AI copy of a real object before its real reveal. The audience notices the swap.

---

## 9. The first frame decides the emotion

Image-to-video models keep the first frame's expression. A smiling first frame reads as a smiling scene, even if the video prompt says "her face hardens".

Frames were rejected for this more than once. In the example film it would look like this: Mara's SH05 frame, where she says the ferry leaves at six, starts with a relaxed half-smile, so the line plays as small talk; Tomas's SH11 frame smiles, so "The light doesn't need my eyes" plays as a joke. When a prompt plans the change to happen during the motion, it usually does not.

**Rule:** for fear, anger or grief, write the target emotion into the image prompt with physical cues: brows, jaw, eyes, mouth. Start the motion from it. Never plan "polite, then hardens" when the point of the shot is the hard part.

| Weak (emotion planned for later) | Strong (emotion in the first frame) |
|---|---|
| "TOMAS listens to the doctor's letter, calm" | "TOMAS holds the letter at arm's length, brows drawn together, mouth pressed shut, eyes narrowed at the page" |
| "MARA smiles at her father" (in a goodbye shot) | "MARA's smile is strained, eyes wet but open, chin lifted" |

---

## 10. Upscaling

Our delivery target was a higher resolution than we generated at (1080p is a common requirement). We generated video at 720p and upscaled once, at the end.

- **What we planned:** an AI upscaler per clip. On our weak local GPU this would have taken hours, and AI upscalers can make faces look plastic.
- **What we did:** ffmpeg, Lanczos scaling plus light sharpening, applied once to the edited film during the final export:
  ```
  scale=1920:1080:flags=lanczos,unsharp=5:5:0.35:5:5:0.0
  ```
  On-screen text was drawn after the upscale, at full 1080p, so it stays sharp.
- **Test first.** Compare 2-3 shots with faces, foliage and sky both ways before deciding.
- **Disclose it** as a separate step in the AI disclosure ([templates/ai-disclosure.md](../templates/ai-disclosure.md)).
- **Keep the 720p originals untouched.** Contests may ask for the raw generated clips; a re-encoded copy would lose provenance data.

The same rule holds for stills: download the original file with the platform's button. No screenshots, no re-saving in an editor. Crops and fixes are new files next to the original.

---

## What went wrong and what fixed it

| What went wrong | What fixed it |
|---|---|
| A real person rejected frames that made them look older; every frame built on the anchor inherited it | Person chose the references; no age/fatigue words; anchor compared on 3 models and approved first; all frames re-faced |
| The best model drew a real face badly twice | Edited a still from the real video instead of drawing the face |
| Multi-view character collages confused the video model | One image per job: single portrait for the face, single image for the costume |
| One reference was asked to carry place, light, coat and scarf | Split into two cropped references, one job each |
| Two coat references let the coat change within one night | One costume reference per character per stretch of story time |
| Prompt files ended in the placeholder "+ shared look + ban line" | Lines written out in full; a static check looks for placeholders |
| A smiling first frame for a fearful or angry shot | Target emotion written into the image prompt with brows, jaw, eyes, mouth |
| Pure-profile frames of real people | Front three-quarter faces; regenerated |
| A readable book title, a brand on a hat, a real person in a set photo, all in "approved" images | Open every approved image at full size; crop or regenerate |
| Models added religious buildings to outdoor shots | Explicit negative in every outdoor prompt; inspect every image |

---

## Checklist

- [ ] Face anchors generated on 2-3 models, shown as labelled pictures, approved by the human before any frame.
- [ ] Real people chose their own face references; no age or fatigue words in face prompts.
- [ ] One image = one job; no collages; one costume reference per stretch of story time.
- [ ] Every `@Image` has a role and an ignore list, is used in the prompt body, and is uploaded in numbered order.
- [ ] References cropped: no other people, brands, labels, signs or real objects that must not be copied.
- [ ] Each location generated once as an empty plate, approved, listed in a set-to-shots table.
- [ ] Shared look line and ban line written out in full at the end of every prompt; no placeholders.
- [ ] No text requested anywhere; screens, papers and covers are blank.
- [ ] First frame shows the start of the motion and the target emotion; real faces front or three-quarter; mouth closed for speech shots.
- [ ] Where a real photo or video exists, it is edited instead of redrawn; no AI version next to the real footage.
- [ ] Every shot tagged REUSE / RE-FACE / REFRAME / NEW / PHOTO-EDIT.
- [ ] Approved files saved to one fixed path pattern; originals downloaded, never re-saved; requested and reported model logged.
- [ ] Upscale tested on 2-3 shots, done once at export, disclosed; 720p originals kept.
