# Submission checklist (rules recheck, final QC, upload, poster, author to-do)

**Use it when** the film is close to final and you are preparing to submit: recheck the rules from primary sources, run the final file checks, prepare the private video link, poster and texts, and collect what only the author can do.

Related: [06 Edit and delivery](../docs/06-edit-and-delivery.md) · [07 Provenance, consent, rules](../docs/07-provenance-consent-rules.md) · [ai-disclosure.md](ai-disclosure.md) · [consent-form.md](consent-form.md)

---

## 1. Rules recheck report (blank)

Run it at the start of production and again a few days before submitting.

```markdown
# Rules recheck: <CONTEST> (<DATE>)

Source tags: [M] main page · [S] submit page · [T] terms and conditions · [F] submit form (including its script bundle) · [P] platform docs · [V] model vendor docs

## What this changes for production
1. <FINDING> [<TAGS>] · severity: <LOW / MEDIUM / HIGH> · action: <...>

## Page change check
| Page | Saved copy date | Changed? | What changed |

## Facts we asked for
| Question | Answer | Source (or UNVERIFIED if not public) |

## Prices: live vs our budget file
| Item | Live price (<DATE>) | Our file | Difference |
```

## 2. Final file QC (blank)

```markdown
## Rules
- [ ] Content runtime <M:SS> inside the window <MIN>-<MAX> (excluding whatever your rules exclude: titles, credits, a required intro); whole file under <CAP>.
- [ ] Any required opening clip placed and probed (length, resolution, fps, alpha), if the rules ask for one.
- [ ] Resolution <RES>, aspect <16:9>, container <MP4>; plays end to end.
- [ ] Subtitles burned in and readable on a phone; separate .srt prepared.
- [ ] Rating scan, including backgrounds: no flags, political symbols, officials, logos, brands, religious buildings, readable plates or strangers' faces.
- [ ] Required-model share >= <FLOOR>% (from the AI-share table).
- [ ] Not mistakable for documentary footage of real people.
- [ ] Consents on file for everyone in the consent matrix.
- [ ] Disclosure: no <PLACEHOLDER> or [TODO] left; numbers match the provenance log.

## Technical (ffmpeg)
- [ ] blackdetect (> 1 s) and freezedetect (> 4 s): none unintended.
- [ ] ebur128: integrated <TARGET> LUFS, true peak <= <TARGET> dBTP; no clipping.
- [ ] ffprobe: duration, size, codec, fps constant, colour tags.

## Link and texts
- [ ] Video uploaded as unlisted (or private as the rules say), tested logged out at full resolution.
- [ ] The file behind the link is never replaced after submission.
- [ ] Texts trimmed to the live form's limits (count them).
- [ ] Nothing posted publicly before the contest allows it.
```

## 3. Unlisted upload settings (blank)

```markdown
Title (<= 100 chars): <FILM> | AI short film
Description: <LOGLINE>. What is real, what is AI-edited, what is AI-generated. Credits. "Made with AI": <TOOLS>. Subtitles burned in.
Visibility: Unlisted · Audience: not made for kids · Altered or synthetic content: Yes
Captions: <.srt optional> · Thumbnail: <POSTER> · Category / language: <...>
```

## 4. Poster prompt (blank)

```text
Cinematic movie poster, <16:9 horizontal | 2:3 vertical> composition, for a <GENRE> film.
<CENTRAL SUBJECT WITH IDENTIFIERS>. Foreground: <...>. Middle: <...>. Top: <EMPTY SKY FOR THE TITLE>.
Symbolic element: <MOTIF>. Colour palette: <...>. <LIGHT, GRAIN>. No text, no letters, no logos.
```
Attach 2-3 approved frames as face references. Add the title, credits and laurel space in an editor.

## 5. Author to-do (only the author can do these)

```markdown
!!! = only the author can do it.
!!! 1 <TASK: WHY, HOW, WHERE TO SAVE>
!!! 2 ...
Nothing needed from the author for: <LIST>
Questions (numbered, each tied to a shot): <...>
Paperwork: <CONSENTS, FORM ACCOUNTS, FINAL SIGN-OFF>
```

---

## Filled example: "The Keeper's Daughter"

All rules, limits and numbers in this example are invented example values for the example film, not those of any real contest.

**Rules recheck, one finding:**

1. The submit form asks for a separate .srt even though the rules page says subtitles may be "embedded or supplied" [S][F]. Severity: low. Action: burn subtitles in (jurors may never switch soft tracks on) and also export the .srt.

**Final QC (filled lines):**

- [x] Content runtime 4:40 inside 3:00-8:00 (example window); whole file 4:40 including the 18 s disclosure and credits card, under the 10:00 cap.
- [x] ebur128: integrated -14.1 LUFS, true peak -1.6 dBTP.
- [x] freezedetect: one hit at 4:22.0 (SH23, 18 s) = the intended disclosure and credits card. OK.
- [x] AI-video share 87.5% vs a 60% floor (example value, as in tools/examples/shotlist_config.json).

**Upload:** "The Keeper's Daughter | AI short film" · Unlisted · not for kids · altered content: Yes · tested logged out at 1080p.

**Poster prompt:**

```text
Cinematic movie poster, 2:3 vertical composition, for a quiet family drama.
A young woman with dark hair tied back, navy wool coat, standing at the rail of a ferry deck, looking
back over her shoulder. Middle: a small island with a white lighthouse at dawn, its beam turning.
Top: wide empty pale sky. Symbolic element: a folded white cloth in her closed hand. Colour palette: cold
blue dawn, warm amber beam. Soft light, subtle film grain. No text, no letters, no logos.
```

**Author to-do:**

```markdown
!!! 1 Watch the final master once on a phone and once on a TV; note any line you cannot follow.
!!! 2 Sign the self-declaration and check Jo Sample's signed form is scanned into consents/.
!!! 3 Log into the submission form and paste the short disclosure (99 words).
Nothing needed from the author for: music, subtitles, poster, QC report.
```

---

## Notes from use

1. **Read the form, not only the rules page.** The submit form's script bundle held facts missing from the human-readable pages, such as word limits. Tag every fact with its source and recheck shortly before submitting.
2. **Burn subtitles in.** When the rules allow embedded or supplied subtitles but jurors watch a private link, soft tracks may never be switched on.
3. **The link is part of the film.** Unlisted, tested logged out at full resolution, never replaced after submitting. Keep a separate cut for other festivals if the contest has exclusivity terms, and post nothing publicly before it allows.
4. **QC with numbers.** One ffmpeg pass for loudness, true peak, black and frozen frames, then a human look on a phone. Investigate every detector hit, but report each one with its real severity: most hits are intended stills, not defects.
5. **Report flaws calmly.** A cosmetic subtitle-timing note phrased as "don't use the files" caused a panic. Lead with the real severity, the timestamp and the effect, and ask before redoing anything.
6. **Prepare the poster early.** It is often a required upload. Generate it without text, leave empty sky for the title, and add all text in an editor.
