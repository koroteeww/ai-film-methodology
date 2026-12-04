# 00 — Overview: the whole process on one page

This repo describes how one human author and an AI coding agent (Claude Code, with subagents) made a finished ~5.5-minute drama for an AI film contest in about eleven days. It has 56 shots, AI keyframes, image-to-video clips with spoken lines, an AI instrumental score and a scripted ffmpeg edit. The film itself stays private. What you get here is the method: the order of work, the rules that kept quality up and costs down, the templates and the tools.

All examples use one invented film, **"The Keeper's Daughter"**: MARA (28) must decide whether to leave the island where her father TOMAS (64), the lighthouse keeper, is losing his sight.

## The pipeline

```
 1 STORY            facts -> research -> 3 concepts -> rubric -> logline test -> spine
        |
 2 REVIEW LOOP      treatments -> simulated jury + audience + script doctor -> author notes -> script
        |
 3 IMAGES           face anchors + set plates (review board) -> first frames per shot
        |
 4 VIDEO            static prompt check -> pilot -> clips one by one -> auto checks -> retakes
        |
 5 MUSIC & SOUND    cue sheet on the locked cut -> instrumental takes -> mix, loudness
        |
 6 EDIT & DELIVER   photomatic -> animatic -> previz -> rough cut -> final -> QC -> upload
        |
 7 PROVENANCE       log every generation from day 1 -> provenance table -> disclosure, consents

 8 WORKING WITH AGENTS runs through all of it: approval gate, budgets, plans as files, rules memory
```

| Step | Doc | Main output | Key template |
|---|---|---|---|
| Story | [01](01-story-development.md) | one-page spine, fact-tagged | [story-spine](../templates/story-spine.md) |
| Choosing the story (optional) | [09](09-scenario-tournament.md) | the strongest of many stories, as a treatment and a script | [tournament-treatment](../templates/tournament-treatment.md) |
| Review loop | [02](02-review-loop.md) | shooting script | [simulated-review-panel](../templates/simulated-review-panel.md) |
| Images | [03](03-images-and-characters.md) | approved first frame per shot | [image-prompts](../templates/image-prompts.md) |
| Video | [04](04-video-generation.md) | approved clip per shot | [video-prompts](../templates/video-prompts.md) |
| Music & sound | [05](05-music-and-sound.md) | cue sheet, score, mix | [music-cue-sheet](../templates/music-cue-sheet.md) |
| Edit & delivery | [06](06-edit-and-delivery.md) | master file, subtitles | [edit-data-formats](../templates/edit-data-formats.md) |
| Provenance & rules | [07](07-provenance-consent-rules.md) | provenance table, disclosure | [provenance-log](../templates/provenance-log.md) |
| Agents | [08](08-working-with-ai-agents.md) | review board, plans, rules | [review-board-card](../templates/review-board-card.md) |

## How the eleven days actually went

| Days | What happened |
|---|---|
| 1 | Read the contest rules from the primary pages. Inventoried the source material. Started a generation log and a rules file. |
| 2–3 | Built a fact base from the source archive. Wrote first scenarios. Made a quick photo animatic to see the shape. |
| 4 | Generated three concepts and scored them on a rubric based on the jury criteria. Prepared a blind logline test kit. Ran a paid pilot of the video platform and built the review board. |
| 5–6 | Watching the pilot clips cold, the author could not follow the silent version. Rewrote with spoken lines and clear introductions. Deep research on drama craft and video prompting became written rules. |
| 7 | Three treatments, then rounds of simulated jury, audience and script doctor review. Filmed some real footage to mix in. |
| 8 | The author's notes forced a rebuild of the spine. Tightened it to the runtime. Wrote image prompts for faces, sets and every shot. |
| 9 | Every first frame was approved on the review board. The static prompt check fixed the video prompts before any spend. Clips started, one at a time. |
| 10 | Finished the clips with retakes. Wrote the cue sheet on the locked cut. Made the instrumental score, the mix, the subtitles and the final master. |
| 11 | QC, unlisted upload, AI disclosure, delivery package. |

## The ten rules that mattered most

1. **Story first, and test it on someone who has not read it.** One cold viewing of three pilot clips showed that the silent version could not be followed, and that forced the key rewrite. We prepared a blind logline test and a 60-second comprehension test for strangers, but chose the concept before running the logline test. Run both early; they cost minutes. ([01](01-story-development.md))
2. **Simulate the jury before you spend.** Treatments and scripts went through simulated jury, audience and script-doctor rounds, with every fix costed in seconds. The human author's notes override all of it. ([02](02-review-loop.md))
3. **Nothing paid runs without approval.** Each generation is a card on a local review board: the exact references, prompt, settings and cost. The human approves it, then reviews each result. ([08](08-working-with-ai-agents.md))
4. **Anchor faces and places once, then reuse them.** Approve a face anchor and an empty set plate per location before any shot is built on them. ([03](03-images-and-characters.md))
5. **The first frame decides the mood.** The video model keeps the first frame's expression, so put the scene's emotion in the image. ([03](03-images-and-characters.md), [04](04-video-generation.md))
6. **Check prompts statically, then check clips automatically.** A rule check caught 26 prompt violations before any money was spent. Every clip got a contact sheet, a transcript-vs-script check and a format check. ([04](04-video-generation.md))
7. **One change per retake, at most two retakes.** Change only the failing part of the prompt. After two failed retakes (three takes in all), use the shot's fallback. Every retake is a new card the human approves; the third take never runs on an old approval. ([04](04-video-generation.md#9-retakes-and-redos))
8. **The script is data.** One script file drives the shot list, the animatic, the previz, the rough cut and the subtitles, so a change lands everywhere. ([06](06-edit-and-delivery.md))
9. **Log provenance from the first generation.** Record the model, prompt, references and job for every file. The disclosure and any verification request depend on it. ([07](07-provenance-consent-rules.md))
10. **Write the lessons down where the agent will read them.** Every correction from the author became a rule file the agent loads in later sessions. ([08](08-working-with-ai-agents.md))

## Tools used

Claude Code (agent and subagents), Seedance 2.5 / 2.0 (image-to-video, via Higgsfield), GPT Image 2.6, Nano Banana Pro and Seedream v5 Pro (images), Suno (instrumental score), Whisper (transcription checks), ffmpeg (all editing and mastering), and Python scripts written during the project; 38 of them are in [tools/](../tools/README.md) as generic tools. Model names, versions and prices are as of late 2026 and will date quickly. The method should outlast them.
