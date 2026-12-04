# scenario_tournament: a self-improving scenario agent with a story tournament

A small Python package that reads a filmmaker's archive into a SQLite "brain". It develops every story idea into the same treatment format, filters candidates with truth and consent gates, judges them blind in pairs, and evolves the best for a few generations. It then writes full scripts for the two winners. The method, the real numbers and the lessons are in [docs/09](../../docs/09-scenario-tournament.md).

It talks to models through [OpenRouter](https://openrouter.ai), so any model there works. The real run used DeepSeek V4 Pro to write and DeepSeek V4.1 Flash to judge, and spent $1.45 of a $3 cap.

## Setup

```bash
# Python 3.10+, standard library only (docx files are read as zip + XML)
cd <project>                   # the folder with your archive (docx, txt, md)
cp <repo>/tools/scenario_tournament/project.example.json project.json   # fill it in; keep it private
cp <repo>/tools/scenario_tournament/.env.example .env                    # add your OpenRouter key; never commit it
```

The agent uses the current folder as the project, or `FILM_PROJECT_DIR` if set. It keeps everything there: `film_brain.sqlite`, `drafts/`, `drafts/tournament/<name>/` and `tournament_report_<name>.md`.

### project.json

| Key | What it is |
|---|---|
| `filmmaker`, `contest`, `contest_short`, `juror_persona` | Put into every writer, judge and checker prompt |
| `real_faces`, `cleared_today` | Whose real faces may appear (with consent), and whose are cleared right now |
| `excluded` | Topics that must stay out unless fictionalized; the gate checks them |
| `themes` | The contest's official themes. Copy them from the official rules page |
| `entities` | Regex per tag (`person:`, `place:`, `motif:`). Tags wire the links between memories. Leave the filmmaker out: they are in every memory |
| `routes` | Filename pattern -> reader: `facts_txt`, `bio_docx`, `memory_lines` (chat export: `[date] - text`), `book_docx`, `concepts_txt` (`CONCEPT n:` blocks), `scenario_docx`, `plans_md` (`### Plan A: ...` with beat tables), `prompt_md`, `research_md` |
| `contest_rules`, `house_rules` | Seed lines of the rulebook |
| `anchor_doc_like` | SQL `LIKE` pattern of your existing script's file name; it becomes the frozen benchmark (default `scenario%`) |

## Commands

```bash
python agent.py ingest                       # read the folder into the brain; unchanged files are skipped
python agent.py stats | search "..." | show <id> | rules | plans
python agent.py link --batch 20 [--dry-run]  # LLM labels links: setup_payoff, rhymes, contradicts, supports, cause (paid)
python agent.py improve --plan A --iterations 3 [--dry-run] "Develop plan A into a full shot-by-shot script"
python agent.py tournament --name t1                                  # FREE: simulate on a copy, print the estimate
python agent.py tournament --name t1 --go --budget 3 --stop-after gates   # seeds + gates only
python agent.py tournament --name t1 --go --budget 3                  # the paid run; the same name resumes
python agent.py tournament --name t1 --report                         # rewrite the report from what is stored
```

Options: `--generations` (4), `--keep` (4), `--newcomers` (3), `--max-vo-lines` (2). Environment overrides: `TOURNAMENT_WRITER_MODEL`, `TOURNAMENT_JUDGE_MODEL`, `TOURNAMENT_MIN_SEEDANCE`, `TOURNAMENT_FINALIST_ITERATIONS`, `TOURNAMENT_PROMPT_AB`. `MAX_USD_PER_RUN` caps one `improve` or `link` command.

## Files

| File | Role |
|---|---|
| `agent.py` | the command line |
| `film_agent/config.py` | loads `project.json` and fills prompts |
| `film_agent/db.py` | the SQLite schema: docs, nodes, edges, rules, prompts, runs; spreading activation; Hebbian updates |
| `film_agent/ingest.py` | readers per file kind, entity tags, link wiring, the seed rulebook |
| `film_agent/llm.py` | OpenRouter client: request cache with nonce and `accept` check, budget cap, prices, token counts |
| `film_agent/loop.py` | the improve loop: retrieve, write, critique, reflect, evolve the prompt; source binding for treatments |
| `film_agent/skills.py` | optional: loads craft skills from `<project>/.claude/skills` into the prompts |
| `film_agent/tournament.py` | the tournament: seeds, gates, judging, Bradley-Terry, evolution, finalists, report, cost estimate |
| `tests/test_tournament.py` | 31 tests, no network: scripted model answers |

Run the tests from this folder: `python -m pytest tests -q`.

## Craft skills (optional)

`skills.py` adds craft skills to the prompts if `<project>/.claude/skills/` has them. The author used two MIT-licensed collections: [jtydhr88/screenwriting-skills](https://github.com/jtydhr88/screenwriting-skills) (story structure, scene craft, dialogue and more) and [zenstory-ai/drama-skills](https://github.com/zenstory-ai/drama-skills) (AI short-drama pipeline, storyboard, Seedance prompts). They are not included here. The agent works without them.

## Safety

- Paid commands need `--go` (tournament) or omitting `--dry-run`, plus a key in `.env`. Every command has a USD cap.
- Keep `project.json`, `.env`, `film_brain.sqlite` and `drafts/` out of any public repository: they hold your archive.
