# 07. Provenance, consent and contest rules

An AI film contest judges your paperwork as well as your film. You have to show which tools made which seconds, that every real person agreed, and that you can produce the prompts and generation history when asked. This doc covers the work that keeps a finished film eligible: reading the rules properly, logging every generation from the first one, building the disclosure, and handling likeness, voice and privacy.

Examples use the invented example film **"The Keeper's Daughter"** (MARA, 28, and her father TOMAS, 64, a lighthouse keeper who is losing his sight).

---

## 1. Read the rules from primary sources

Do this before you choose the story. A film you already have may fail several eligibility tests at once: too short, the wrong form, made with models the contest does not accept, or already published. Rules shape the story, the faces you may use and the footage you may include.

### Where the facts live

| Source | What it usually holds | Tag it as |
|---|---|---|
| Main contest page | Theme, length, format, deadline, required model | [M] |
| Submission page | Package, intro or branding rules | [S] |
| Terms and conditions | Rights, licence, exclusivity, disclosure, retention | [T] |
| The submission form itself | Field names, word limits, required uploads, steps after submitting | [F] |
| The platform you generate on | Prices, clip-length caps, upload limits, result expiry | [P] |
| The model vendor's own docs | What the model accepts (real faces, last frame, reference count) | [V] |

Tag every fact you write down with its source and the date you read it. Third-party pages (blogs, aggregators) are not sources. In our case some of them still showed an old deadline and one said submissions had closed.

### Read the form's source, not only its pages

The human-readable pages left out things the form enforced. We opened the submission form's JavaScript bundle (the browser loads it anyway; search it for `maxWords`, `required`, `accept=`) and found requirements the pages never mentioned, such as word limits on the text fields.

Read your own contest's rules (pages, terms and the form) for:

- minimum and maximum runtime, and what counts towards it (intro, credits);
- required or banned models, and any minimum share for a model;
- caps on real (non-AI) footage;
- word limits on every text field, and which fields exist at all;
- required intro or outro clips and their technical format;
- required uploads (poster, subtitles) and the accepted link type;
- how long you must keep prompts and generation history, and how fast you must hand them over;
- obligations after submitting (extra uploads, exclusivity, publication limits).

> **If you are an agent:** fetch the form page, list the script files it loads, and search them for field definitions. Quote each field's label, limit and required flag. Do not trust a summary page for limits.

### Mark what you cannot verify

Some limits are not public: maximum clip length on a given platform, whether a last-frame input exists, how many references a run accepts, prompt character limits, how long results stay online. Write each as `UNVERIFIED` and plan one cheap test to settle it before production. Never plan a whole shot list around an assumed limit.

### Watch the clauses that bite late

- **Exclusivity.** "Not previously released or submitted elsewhere" means the entry stays unpublished until the winner is announced. Keep a separate cut for other festivals.
- **Minimum share made by a named model.** If the contest says, for example, "at least N% generated with model X", compute it by seconds from the edit timeline (section 5). Keep a margin.
- **Music in generated clips.** Clips whose soundtrack sounds like a released song can be flagged and held. Turn native audio OFF on silent shots and add score and sound in the edit. See [05-music-and-sound.md](05-music-and-sound.md).
- **Real faces in references.** Some video models refuse reference images that contain real human faces. Run one early, cheap test with a frame that carries a real person's likeness.
- **Retention.** Terms may require you to keep prompts, project files, timelines and generation history for a fixed period and to hand them over within days of a request. Write the period and the response time into your rules file.

---

## 2. The rules re-check report

Re-read the rules shortly before production starts and again on submission day. Pages change, and your notes drift. Write the result as a short report, not a chat message.

**Structure we used:**

1. **Source tag table.** Tag, URL, date and time read.
2. **"What this changes for production".** Numbered findings. Each one has its source tags, the real severity in one line ("conditional risk, not a breach"), and one action.
3. **Per-page change check.** Download each page again and compare it with the copy you saved last time (byte compare or hash). Say what changed, even if only a script file name did.
4. **Requested facts table.** Question, answer, source. Write `UNVERIFIED` where no public source exists.
5. **Price table.** Live price against the number in your budget file. Check the vendor's formula against the site's own worked examples. We found our estimate for one tool counted input seconds twice and was about 1.7x too high.
6. **Web announcements check.** Any extension, any FAQ change.

Severity first matters here too. "A share might drop under a floor if some shot types are counted differently" is a conditional risk with a cheap fix. Do not write it as "we are ineligible".

---

## 3. Provenance logging from day one

Log every generation at the moment you download it. Doing it later does not work: results expire on the platform, approved copies get renamed, and you will not remember which of three models made a frame.

### File naming and sidecars

- **File name:** `<asset>__<model>__<job8>.<ext>`, where `job8` is the first 8 characters of the job ID. Example: `SH03__gpt-image-2.6__<job8>.png`. For a clip the asset ID carries the take: `SH03-take1__seedance-2.5__<job8>.mp4`. The same pattern is used in [../templates/provenance-log.md](../templates/provenance-log.md), [../templates/clip-qa-checklist.md](../templates/clip-qa-checklist.md) and the tool examples.
- **Sidecar:** a `.txt` next to each file with the model, job ID, credits, references used and the full prompt.
- **One folder per asset**, holding every variant, including rejected ones.
- **Originals stay untouched.** Never re-save, re-encode, crop or trim the downloaded file. Work on copies. Contests may ask for raw clips, and the originals may carry provenance metadata.

### The log line

An append-only `gens/log.jsonl`, one line per generation, plus a readable `gens/LOG.md` (one human-readable line per generation: time, file, model, cost, verdict; the project layout in [AGENTS.md](../AGENTS.md#3-set-up-the-humans-project) has both). [`tools/save_generation.py`](../tools/README.md#save_generationpy-save-and-log-every-generation) does all of this in one command: it copies the download under the conventional name, writes the sidecar and appends the `log.jsonl` line and the `LOG.md` row; `tools/provenance.py` reads the log.

| Field | Meaning |
|---|---|
| `time` | ISO time of download |
| `id` | Asset or shot ID (SH03, MARA-FACE) |
| `model` | The model you requested |
| `reported` | The model the job record reports (they can differ: one image model reported an internal name; log both) |
| `job_id` | Platform job ID |
| `cost` | Cost of the run, in credits (`credits` is accepted as an alias by `tools/provenance.py`) |
| `url` | Result link, if any |
| `file` | Local path, relative to the project |
| `note` | Settings, take number, anything odd |

Also log `prompt` (the full prompt, or a pointer such as `prompts_act1.md#v3`) and `refs` (the reference files). Worth adding for video: `mode` (text-to-video, image-to-video, reference), `res`, `dur_s` and `used` (yes/no). Field names match [../templates/provenance-log.md](../templates/provenance-log.md) and [../tools/provenance.py](../tools/provenance.py).

**If the platform shows no job ID,** log file name, time, model, settings, prompt and cost, and screenshot the history page once a day before results expire.

See [../templates/provenance-log.md](../templates/provenance-log.md) for a blank log and a filled example.

### A download checker

We used a small script that checked every take: file name follows the convention, the file plays, it is long enough for the shot, the aspect ratio is 16:9 within 0.03, it is at least 720p, and it has no unexpected audio track. It logged size and a content hash so you can later prove the original is untouched, and it summed the cost. The generic version is [`tools/check_downloads.py`](../tools/README.md#check_downloadspy-check-every-downloaded-clip-against-the-plan): it checks every take against the shot list and `gens/log.jsonl` and writes the download check log of [provenance-log.md, section 3](../templates/provenance-log.md#3-download-check-log-one-line-per-downloaded-file). `tools/check_clip.py` adds, per clip, a contact sheet and the transcript.

---

## 4. Rebuild the provenance table

Before you submit, produce one table: every approved frame and clip, traced back to its generation.

**How the trace works:**

1. Approved copies are usually renamed (`SH03_frame_APPROVED.png`). Hash every approved file and every original. Match by content hash, not by name.
2. Join the matched original to its log line, its job request file (prompt and references) and the review-board card it was approved on.
3. Write a CSV (full prompts) and a Markdown table (readable).
4. **List untraced items explicitly.** Our table had early frames with a model and date but no job ID, because they were made before we logged job IDs. Name them and say why. Do not claim "all traced" unless it is true.

| Column | Example (The Keeper's Daughter) |
|---|---|
| `shot` | SH03 |
| `approved_file` | `frames/SH03/SH03_frame_APPROVED.png` |
| `source` | Original file name |
| `model` | GPT Image 2.6 |
| `reported` | Model name from the job record |
| `job` | First 8 characters of the job ID |
| `date` | ISO date and time |
| `cost` | 2 |
| `refs` | `MARA-FACE.png; KITCHEN-DAWN.png` |
| `prompt` | Full prompt text (CSV only) |

These are the columns `tools/provenance.py` writes. Rebuild it with one command whenever approvals change. Never edit the table by hand.

---

## 5. The AI-share table

Compute shares by seconds of the final edit timeline, not by shot count. Every second goes in exactly one row, so the rows sum to 100% and composite shots are not counted twice.

**Example: "The Keeper's Daughter", 4:40 of content, the 23-shot example in [tools/examples/shotlist.csv](../tools/examples/shotlist.csv).** Cards count toward the runtime there, so they are a row here.

| Category | Seconds | % | Notes |
|---|---|---|---|
| Seedance 2.5 clips (18 shots), image-to-video, all dialogue | 231 | 82.5 | SH17 counted without its 4 s real insert |
| Seedance 2.0 fast clip (SH06) | 6 | 2.1 | Silent insert, cheaper model chosen to save credits |
| Hybrid: real night sea restyled by AI (SH12) | 8 | 2.9 | Real footage, AI-restyled; declared |
| Real footage (SH02 harbour at dawn, 8 s; real sea inside SH17, 4 s; no people) | 12 | 4.3 | Filmed by the director (Alex Example) |
| Title, disclosure and credits cards (SH01, SH23) | 23 | 8.2 | |
| **Total** | **280** | **100** | |

The same numbers appear in [../templates/provenance-log.md](../templates/provenance-log.md) and [../templates/ai-disclosure.md](../templates/ai-disclosure.md).

Rules that kept us safe:

- **Keep a margin over any floor.** A draft can sit barely above a required floor; counting hybrid shots or an intro differently can push it under.
- **Cap real footage before choosing takes.** Real clips chosen freely can push a required share well below its floor. Set a cap (from your rules, or your own hard ceiling) and check it every time the cut changes.
- **Run a shot-list checker after every change.** It checks runtime window, shot count, real-footage cap and model share. See [04-video-generation.md](04-video-generation.md) and [06-edit-and-delivery.md](06-edit-and-delivery.md).

---

## 6. The AI disclosure: long and short

Write the disclosure early and update it whenever the script adds invented or staged elements. Reviewers check that it stays literally true.

### Long form (kept ready, given on request)

Organise it by medium:

1. **Video.** Model, exact version, platform, mode, resolution, number of shots, seconds and % of runtime per tool.
2. **Still images.** Image models, plan, role (character sheets, location sheets, first frames).
3. **Voice.** Whose voice, how it was produced (recorded, model-spoken from a consented sample), consent status.
4. **Music and sound.** Tool and version, plan, whether takes are instrumental, real sound, effects source and licence.
5. **Supporting tools that put nothing on screen.** The LLM agent ("drafted prompts, scripts and edit code under the director's direction"), upscaler, speech-to-text, OCR, the non-AI editor. Say "no AI" where that is true. Fonts and their licences.
6. **Real material.** Each clip: what, who filmed it, seconds.
7. **Real people.** Each person: role, how the likeness was used, consent evidence. Then: "All other characters are synthetic." Faces of non-consenting people blurred in references. Originals kept for the required period.

### Short form (one form field, within its word limit)

Compress the long form into one dense paragraph: video models with seconds and %, image models, voice, music, script and prompt assistant, edit and upscale tools, non-AI material with seconds and %, real people with consent.

**Example (The Keeper's Daughter, 98 words):**

> Video: Seedance 2.5 image-to-video, 231 s (82.5%), all dialogue; Seedance 2.0 fast, 6 s (2.1%), one silent insert; real night sea restyled by AI, 8 s (2.9%). Stills: GPT Image 2.6, Nano Banana Pro and Seedream v5 Pro for sheets and first frames. Voice: MARA's lines spoken by Seedance from the consenting performer's voice sample; TOMAS is synthetic. Music: Suno, instrumental. Prompts and edit scripts: Claude Code under the director's direction. Edit, titles, upscale: ffmpeg, no AI. Real: 12 s phone footage of harbour and sea, no people (4.3%). Cards 23 s (8.2%). One real person, written consent.

Count the words with a script, not by eye. Trim to the live form's limit on submission day.

**On public uploads**, mark the video as altered or synthetic content where the platform offers it, and say which parts are real, AI-edited real material, AI-generated, or imagined.

See [../templates/ai-disclosure.md](../templates/ai-disclosure.md).

---

## 7. Consent for likeness and voice

**Who needs to sign:** every identifiable real person who appears in the film, **or** whose photo, voice or performance was used as a reference or prompt for any AI tool. Conditioning a model on someone's face counts, even if the result looks only "inspired by" them.

**What the consent covers:**

- image, likeness and appearance, including photos they provide or you already hold;
- voice, and AI-generated speech in that voice;
- the named tools (list them);
- the film by title and the director by name;
- a licence scope that matches the contest's licence clause, plus your own distribution after the contest;
- over 18, given freely, no payment;
- name, signature, date, city and country, contact.

For the director, write a short self-declaration paragraph inside the disclosure. If you use real footage, add a declaration of who filmed it and when. Keep a **consent matrix** (person, role, needed?, status) and keep the signed copies in a proof folder.

Promise each consenting person a look at the final cut and at every line their AI likeness speaks. It costs one message and prevents the worst conversation of the project.

**Voice.** In our project a consented voice sample let the video model speak the performer's lines directly. That is powerful, and it is exactly why the consent must name AI-generated speech. In the example film, the performer who lends MARA her face also records a short sample; TOMAS's voice is synthetic.

**Likeness rule from practice:** a prompt that uses a real person's likeness must show the face. A back-view prompt wastes the likeness and the credits. More on faces in [03-images-and-characters.md](03-images-and-characters.md).

**If the rules also cover people who are no longer alive,** consent may be needed from the person's family or estate, in writing.

See [../templates/consent-form.md](../templates/consent-form.md).

---

## 8. Real third parties and invented characters

- **Real third parties are not named or shown.** If someone mattered to the story but has not consented, show a non-identifiable figure (from behind, out of focus) and use no photos of them as references. Name roles, not people.
- **No minors, officials, public figures, readable brands or religious sites** in references or frames. Use synthetic people instead.
- **Other people's artwork** (a venue show, a screen, a poster) is a private mood note only. Do not put it in the film and do not upload it as a reference. Rewrite the idea in your own words and look.
- **Invented characters are tagged.** Every character and every beat carries a tag: `fact`, `staged-fact`, `own-words`, `real` or `invented` (the same names as in the shot list). Keep the tag through every draft. In the example film TOMAS's failing sight is invented drama; if this were based on a real family, the shot list would say so and the disclosure would name him as an invented character.
- **No invented facts presented as real.** Small dramatised lines are fine. A reconstruction stated as fact is not.
- **Stand-in locations, props and AI touch-ups of real footage are normal filmmaking.** Disclose them; do not apologise for them.
- **Never state a "must disclose" rule without its source.** Quote the contest's terms. Do not present a rule as law if it is only the contest's.

---

## 9. Privacy: strangers' faces

Before any personal photo becomes AI input, blur every face that is not an enrolled, consenting person. [`tools/blur_faces.py`](../tools/README.md#blur_facespy-keep-consenting-faces-blur-everyone-else) does steps 1-3 below and [`tools/mask_regions.py`](../tools/README.md#mask_regionspy-blur-chosen-rectangles) does step 4; you can also do the masking by hand in an image editor.

**What worked:**

1. **Enrol** each consenting person from solo photos only (take the largest face in each photo).
2. **Detect** faces with YuNet, **recognise** them with SFace, using the published cosine threshold (0.363). Keep enrolled faces sharp.
3. **Blur** every other face with a padded Gaussian blur.
4. **Fix by hand** what the detector misses (crowds, small or turned faces) with feathered rectangles.
5. **Crop** references to what you need. Remove other people, brand words, readable labels and real objects that must not be copied into AI shots.
6. **Check every masked file by eye** before it is uploaded.

For real crowd footage **in the film**, prefer faceless material (hands, wide shots, backs) over blurring. Blur looks like news or surveillance and breaks the mood.

Keep a **rule-risk register** per real clip: readable plates, brand text on clothes or bags, signboards, strangers' faces, unlicensed music in the audio. Fix each one by crop, blur or mute before submission. Reviewers must look at real frames, not only the script: pulling stills from our real clips found readable plates that a paper review had missed.

---

## 10. Keep the history, upload unlisted

**Keep for the period the terms require:**

- all generated originals, untouched (including rejected takes);
- `log.jsonl`, `LOG.md`, sidecars, job request files;
- the review board's queue file and its backups;
- the provenance table and the AI-share table;
- prompts with versions, the shot list, the edit timeline and project files;
- signed consents and the disclosure exactly as you sent it;
- a screenshot of the form's confirmation page.

Back them up off the working machine. Write the end date of the retention period into your project README.

**Steps after submitting.** If the contest asks for anything after submitting (for example, raw clips), check in the form itself whether that step stays open later; assume it does not. Do it straight away, with the untouched downloads (originals, not upscaled or graded copies).

**The link.** Upload as **unlisted**, not public. Test it logged out in a private window. Burn the subtitles in, because a soft subtitle track may never be switched on by a juror. Never replace the video behind the link after submitting. Do not post the film or its new music anywhere until the contest allows it.

See [../templates/submission-checklist.md](../templates/submission-checklist.md).

---

## What went wrong and what fixed it

| What went wrong | What fixed it |
|---|---|
| A rules digest built from the pages missed requirements that only the entry form enforced. | Read the submission form's script bundle and tag every fact with its source. |
| A third-party page showed an old deadline. | Only primary sources count; note conflicts in the re-check report. |
| A budget estimate for one tool was about 1.7x too high (input seconds counted twice). | Check vendor formulas against the site's own worked examples. |
| Early frames had a model and date but no job ID. | Log job IDs from the first generation; list untraced items in the provenance table instead of hiding them. |
| Approved copies were renamed, so names no longer matched the log. | Trace by content hash. |
| A required share sat barely above its floor in one draft; real clips chosen freely pushed another below it. | Share table by seconds, a real-footage cap, a checker run after every change. |
| A paper review missed readable plates in a real clip. | Review stills pulled from the real clips; keep a rule-risk register. |
| Stranger faces in real photos were about to become model input. | Automatic detect-recognise-blur, plus manual rectangles, plus an eye check. |
| A disclosure card risked going stale as the script added staged moments. | Update the disclosure whenever the script changes; tag every beat. |

---

## Checklist

**Before story work**
- [ ] Rules read from primary sources; every fact tagged with source and date.
- [ ] Submission form's source read for fields, limits, required uploads and post-submit steps.
- [ ] Unverifiable limits marked `UNVERIFIED`, each with a cheap test planned.
- [ ] Exclusivity, model-share floor, retention period and music rules noted.
- [ ] Consent matrix started: every real person whose face, voice or performance may be used.

**From the first generation**
- [ ] File names `<asset>__<model>__<job8>`, sidecar `.txt`, `log.jsonl` line, `LOG.md` line.
- [ ] Requested and reported model both logged.
- [ ] Originals never modified; work on copies.
- [ ] Stranger faces blurred in every reference before upload; checked by eye.
- [ ] Every character and beat tagged (`fact`, `staged-fact`, `own-words`, `real`, `invented`).

**Before submitting**
- [ ] Rules re-checked; report written with severity per finding.
- [ ] Provenance table rebuilt; untraced items listed.
- [ ] AI-share table by seconds, sums to 100%, margin over any floor.
- [ ] Long disclosure complete; short disclosure counted and within the form limit.
- [ ] All consents signed, stored, and each consenting person has seen the cut.
- [ ] Rule-risk register cleared for every real clip.
- [ ] Link unlisted, tested logged out, subtitles burned in.
- [ ] Raw clips uploaded if required; confirmation screenshotted.
- [ ] Everything kept and backed up until the retention period ends.
