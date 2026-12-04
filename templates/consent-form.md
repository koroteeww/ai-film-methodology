# Consent form (likeness, voice and AI use) with the consent matrix and recording sheets

**Use it when** any identifiable real person appears in the film, or their photo, voice or performance is used as a reference or input for any AI tool, even if they never appear on screen.

Related: [07 Provenance, consent, rules](../docs/07-provenance-consent-rules.md) · [ai-disclosure.md](ai-disclosure.md) · [submission-checklist.md](submission-checklist.md)

> **This is not legal advice.** It is a working template from one small production. Laws on likeness, voice and AI-generated depictions differ by country, and contests set their own licence terms. Match the licence paragraph to your contest's actual terms, and have a qualified lawyer review the form if the stakes are real.

---

## 1. Likeness, voice and AI-use consent (blank)

```text
CONSENT TO USE OF LIKENESS AND VOICE WITH AI TOOLS

I, <FULL NAME>, born <DATE OF BIRTH>, agree that:

1. Photographs, video and voice recordings of me that I provide to <DIRECTOR>, or that <DIRECTOR>
   already holds with my permission, may be uploaded as reference material to these AI tools:
   <LIST OF TOOLS / PLATFORMS>.

2. Images, video and speech generated with these tools that depict me or imitate my voice may
   appear in the short film "<TITLE>", written and directed by <DIRECTOR>, in the role of
   <ROLE / CHARACTER NAME>.

3. My voice may be used to generate speech of these lines only: <LIST OR "THE LINES IN THE
   ATTACHED SCRIPT PAGES">. Any new line needs my further approval.

4. The film, including these depictions, may be submitted to <CONTEST OR FESTIVAL> and used
   by its organisers for <JUDGING / SCREENING / PROMOTION / ARCHIVE AS STATED IN THEIR TERMS>,
   and distributed by <DIRECTOR> after the contest for <SCOPE: FESTIVALS / ONLINE / NON-COMMERCIAL>.

5. I will not be depicted in a way that <LIMITS, e.g. "suggests real events about me">.
   I may ask for a credit as <CREDIT NAME> or to stay uncredited.

I am over 18, I have read the script pages that include me, and I give this consent freely.
<PAYMENT: "I do not require payment." / "Payment as agreed separately.">

Name: ______________________   Signature: ______________________   Date: __________
City / country: ______________________   Contact: ______________________
```

## 2. Director's self-declaration (for the disclosure)

```text
I, <DIRECTOR>, confirm that my own likeness and voice, where they appear in or were used to make
"<TITLE>", are used with my consent, and that every other identifiable real person has signed a
consent form held on file.
```

## 3. Real-footage declaration

```text
The real footage in "<TITLE>" (<LIST OF CLIPS, SECONDS>) was filmed by <WHO> on <DATES>. It contains
no identifiable people other than <NAMES, WITH CONSENT ON FILE> and no third-party music, logos or artwork.
```

## 4. Consent matrix

```markdown
| Person | Role (on screen / reference only / voice) | Consent needed? | Form sent | Signed | Stored at |
```

## 5. Voice sample recording sheet (for the person)

```markdown
How: phone voice recorder app (not a messenger voice note), sent as a file. Quiet room with soft
furnishings. Only you in the room. Phone 20-30 cm away, slightly to the side of your mouth.
2 seconds of silence at the start of each file. 10-15 s per take, 2-3 takes per line.
What: 3-4 short neutral sentences in four registers: calm, warm, joyful, quiet. Plus the film's
lines, one file per line, with the delivery note.
Where: one folder per person: refs/voice/<PERSON>/ (the project layout in AGENTS.md)

| # | Shot | Delivery | Line |
```

## 6. Reference photo request (for the person)

```markdown
| What | How many | Priority (must / very useful / nice) | Notes |
Rules: recent photos; daylight; face clearly visible, front and three-quarter; with and without
glasses if you wear them. Send originals, do not rename them. Never send photos with other people's
children, flags, political symbols or officials. You choose which photos may be used.
```

---

## Filled example: "The Keeper's Daughter"

**Consent (filled parts):**

```text
I, Jo Sample, born <date of birth>, agree that:
1. ... may be uploaded as reference material to: Nano Banana Pro, GPT Image 2.6, Seedance 2.5
   (via Higgsfield), and an AI voice tool used only for single-line fixes.
2. ... may appear in the short film "The Keeper's Daughter", written and directed by Alex Example,
   in the role of Mara.
3. My voice may be used to generate speech of these lines only: the six lines of Mara in the
   attached script pages (version 3).
4. ... submitted to an AI film contest and used by its organisers as stated in their terms, and
   distributed by Alex Example at festivals and online, non-commercially.
5. I will not be depicted in a way that suggests the story is about my own life. Credit as "Jo Sample".
```

**Consent matrix:**

| Person | Role | Needed? | Sent | Signed | Stored at |
|---|---|---|---|---|---|
| Jo Sample | plays Mara: face anchor, voice | yes | day 2 | day 3 | consents/ (scan + photo) |
| Alex Example (director) | films REAL-01, no likeness used | self-declaration | - | day 3 | disclosure |
| Retired keeper (research interviews) | not on screen, not a reference | no for the film; interview permission on file | - | - | research/ |
| Tomas | synthetic character | no | - | - | - |

**Voice sheet:**

| # | Shot | Delivery | Line |
|---|---|---|---|
| 1 | SH05 | quiet, flat | The ferry leaves at six. |
| 1b | SH10 | low, steady | How long have you been doing it blind? |
| 2 | sample | calm | Neutral sentence, 10-15 s, about the weather on the island. |

---

## Notes from use

1. **Consent covers references, not just appearances.** A person whose photo or voice only conditioned an AI tool still needs to consent. Blur or crop every other face in reference photos before upload; we used automatic face detection and recognition, with manual blur as a fallback.
2. **Name the tools and the lines.** A form listing the actual tools and the actual lines left no doubt later. New lines went back to the person for approval.
3. **Let the person choose the face references.** Our first face anchor, built from photos the agent picked, did not look like the person and was rejected; every frame built on it had to be re-faced. Their own chosen photos fixed it.
4. **A consented voice sample made speech possible.** With a signed voice consent and a clean sample, the video model spoke the lines in that voice. A clean phone recording beat a compressed messenger voice note.
5. **Leave out minors, officials and public figures.** Also keep readable brands and religious symbols out of references. Real third parties are not named or shown.
6. **Get it signed before you film or generate.** Consent forms first, then real-footage shoots and reference uploads. A late refusal costs every shot built on that face.

From a second film (see [docs/09, section 11](../docs/09-scenario-tournament.md#11-after-the-tournament-from-story-to-shoot-day)):

7. **Read the contest's terms before you write the form, and say which one it is.** The agent drafted a form from scratch and presented it without saying it was its own; the author had to ask "is this official?". The contest published no form. Its terms did require signed consent from every identifiable real person whose image, voice, name or likeness appears in the film or is used to prompt or condition an AI tool, and evidence of it in the AI disclosure. Quote those clauses in the form ("Basis: clauses ... of the terms, version of <date>"), and note that no official form exists as of the date you checked.
8. **Match the organiser's licence.** The terms gave the organiser a non-exclusive, perpetual licence to screen and promote a submitted film. A form that promises full withdrawal at any time contradicts that. Say plainly that withdrawal before submission removes the shots, and that after submission the organiser's licence stays.
9. **List voice for AI separately.** "Use my voice and lines" and "use my photos as AI references" don't cover generating speech in a person's voice. Name voice recordings as AI reference material, next to photos and video.
10. **Make it tickable and bilingual when needed.** One checkbox per permission, in the person's language and the contest's language side by side, a "not allowed" box, initials on every page, and a shorter blank form for friends or anyone else who may end up on camera. Photograph the signed pages right away and keep them out of git and shared folders.
