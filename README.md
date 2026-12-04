# AI Film Methodology

How to make a short film with AI, written down from a real production.

One human author and an AI coding agent (Claude Code, with subagents) made a finished ~5.5-minute drama for an AI film contest in about eleven days. It has 56 shots, AI keyframes, image-to-video clips with spoken lines, an AI instrumental score and a fully scripted edit. The film and its story stay private. This repo keeps the parts anyone can reuse: the order of work, the rules that kept quality up and costs down, the failures and what fixed them, fill-in templates, and 38 command-line tools that cover the pipeline from story to provenance.

It is written for two readers:

- **Filmmakers** who want a tested process instead of a pile of prompts.
- **AI agents** helping someone make a film. The docs carry "If you are an agent" notes, the templates are made to be filled in, and [docs/08](docs/08-working-with-ai-agents.md) holds the working rules (approval gates, budgets, how to ask a human about images).

## Start here

1. Read [docs/00-overview.md](docs/00-overview.md): the pipeline, the eleven days, and the ten rules that mattered most.
   **If you are an AI agent** asked to help make a film, read [AGENTS.md](AGENTS.md) first: reading order, the questions to ask the human, the project folder layout, the hard rules, and how one generation flows.
2. Follow the steps in order:

| # | Doc | What you get |
|---|---|---|
| 01 | [Story development](docs/01-story-development.md) | fact base, research, 3 concepts, rubric, stranger tests, spine |
| 02 | [Review loop](docs/02-review-loop.md) | treatments, simulated jury / audience / script doctor, author notes |
| 03 | [Images and characters](docs/03-images-and-characters.md) | face anchors, set plates, first frames that carry the emotion |
| 04 | [Video generation](docs/04-video-generation.md) | Seedance prompt structure, speech, static checks, clip QA, retakes |
| 05 | [Music and sound](docs/05-music-and-sound.md) | cue sheet on the locked cut, instrumental score, mix, loudness |
| 06 | [Edit and delivery](docs/06-edit-and-delivery.md) | photomatic to final master, ffmpeg settings, subtitles, QC |
| 07 | [Provenance, consent, rules](docs/07-provenance-consent-rules.md) | generation logs, AI disclosure, consent, contest rules |
| 08 | [Working with AI agents](docs/08-working-with-ai-agents.md) | review board, budgets, plans as files, rules memory |
| 09 | [Scenario tournament](docs/09-scenario-tournament.md) | many stories compete blind in pairs and evolve; truth gates; the winners become scripts; shoot-day plan |

3. Copy what you need from [templates/](templates/) and [tools/](tools/README.md).

Every example uses one invented film, **"The Keeper's Daughter"**: MARA (28) must decide whether to leave the island where her father TOMAS (64), the lighthouse keeper, is losing his sight.

## What is in the repo

```
docs/        the method, step by step (00-08), plus 09: the scenario tournament
AGENTS.md    read-this-first for AI agents: intake questions, project layout, hard rules
templates/   25 fill-in templates: concept rubric, logline test, story spine, shot list,
             image and video prompt skeletons, review panel, review-board card, clip QA,
             cue sheet, edit data formats, provenance log, AI disclosure, consent form,
             submission checklist, and for running the project: NEXT.md hand-off,
             production plan, rules memory, contest rules (JSON); and tournament treatment,
             shoot-day plan
tools/       38 Python tools: review board and card writer for paid generations, generation
             logger, download and clip checkers, script-as-data builder, animatic, previz,
             rough cut, temp score, subtitles and text layer, face blurring, archive OCR
             and photo search, loudness master, QC, provenance table;
             and scenario_tournament/, a self-improving scenario agent that runs the tournament
```

## What is not here

- The film, its script, its characters and its story.
- Third-party material. We link to it instead: the official Seedance 2.5 prompt guide and the vendor's prompt-optimizer skill (BytePlus ModelArk docs), contest rules pages, and research reports. The docs keep only our own takeaways from them.
- Prices and model versions you can rely on. Every number is as of late 2026; check current pricing before you budget.

## Tools named in the docs

Claude Code, Seedance 2.5 / 2.0 (via Higgsfield), GPT Image 2.6, Nano Banana Pro, Seedream v5 Pro, Suno, Whisper, ffmpeg, Python. None of them endorsed or paid for this, and the method does not depend on any one of them.

## License and credit

Everything in this repo, text and code, is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE). You may copy, adapt and use it for any purpose, including commercial, if you give credit.

Suggested credit line:

> "AI Film Methodology" by Ivan Koroteev (also known as Aivan Karade, AI musician), CC BY 4.0, https://github.com/koroteeww/ai-film-methodology

The methodology was developed and written together with Claude (Anthropic) working as a coding agent.

## Contributing

Issues and pull requests are welcome, especially reports from your own AI film: what worked, what broke, and what fixed it. Keep examples on the invented example film, or your own, never someone else's private material.
