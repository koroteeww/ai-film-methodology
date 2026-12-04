# 09. The scenario tournament: let many stories compete before you write one

The review loop in [02](02-review-loop.md) improves one script. The tournament answers an earlier question: **which story should the film be at all?** It takes every scenario idea you have and develops each to the same depth. It judges them against each other blind, in pairs, and evolves the best ones for a few generations. Only the two winners are turned into full scripts. It runs unattended on cheap LLMs, costs a few dollars, and can be resumed at any point.

It was built and run for a second AI film by the same author (a 5-7 minute entry for an AI film contest, at least 70% generated with Seedance). That film is private too. All examples here use the repo's invented film, **"The Keeper's Daughter"**. The code is in [tools/scenario_tournament/](../tools/scenario_tournament/README.md).

If you are an agent: a tournament is a **paid run**. Run the dry run (free) first and show the human the estimate. Start `--go` only on the human's explicit go-ahead, with a budget they named. See [section 9](#9-budget-cost-and-the-paid-run-rules).

## 1. When to use it

- You have **several story ideas** (plans, concepts, an older script) and can't tell which is strongest.
- You have a **big archive of real material** (a bio, a chat export, a book, notes), and the best story may be one nobody has written yet.
- You want an **honest benchmark**: does any new idea beat the script you already have?

Don't use it for polishing one chosen script. That is the review loop's job ([02](02-review-loop.md)).

## 2. The pipeline

```
ingest the archive -> the "brain" (SQLite: memories, weighted links, rules, prompts)
   |
seed generation 1:  every plan in the archive          -> a treatment in one fixed format
                    your existing script (the anchor)  -> summarized faithfully, then FROZEN
                    newcomers                          -> new stories from memories no plan uses
   |
hard gates:  deterministic (runtime, voiceover lines, generated share, TRUE must cite a fact)
             + an LLM fact/consent checker -> one repair attempt -> fail = out of the round
   |
blind pairwise judging:  every pair x 3 judge personas x 2 orders (X/Y swapped)
   |
one cumulative Bradley-Terry rating over all games so far
   |
next generation:  keep the top K families unchanged
                  + mutate each with the judges' reasons and fixes
                  + cross the top two
                  + one newcomer
   |
repeat until the top two are unchanged for 2 generations (or the generation / budget cap)
   |
finalists: the top 2 families -> full shot-by-shot scripts with the improve loop (writer + critic)
   |
report: leaderboard, why each won or lost, cost per generation, gate failures
```

### The brain

Everything lives in one SQLite file in the project folder:

- **nodes** are memories cut from the archive. Each has a kind: `bio_fact`, `memory` (chat export), `chapter` (book), `concept`, `plan`, `research`, `treatment`, `draft`. Each also gets entity tags (people, places, motifs) from a word list you write.
- **edges** are weighted links: shared person, place or motif; sequence inside a document; "derived from"; "cited in". Retrieval is full-text seeds plus **spreading activation** over edge weights.
- **rules** are the rulebook. It is seeded with dramaturgy, the contest rules and your house rules. Recurring judge reasons become new rules (source `lesson`).
- **prompts** are versioned writer and critic prompts. A new prompt is promoted only if it wins an A/B test.
- **runs** hold the scored drafts. Memories that a well-scored draft used get their links strengthened (Hebbian). Memories the critic says were missed get a `should_use` link.

Only three kinds can **prove** a TRUE claim: `bio_fact`, `memory` and `chapter`. Plans, concepts, treatments and research are ideas, never evidence.

### The treatment format

Every candidate is written in the same format, so judges compare stories, not formatting. The fields are TITLE, LOGLINE, AWARD THEME, VIEWER'S QUESTION, WHY WATCH, WANT / NEED / FLAW and PROFILE. Then come these sections:

- a beat sheet with the columns time | beat | on screen | value turn | source | generated s | real s | voiceover;
- a truth table;
- a faces table;
- setup and payoff;
- the final image.

See [templates/tournament-treatment.md](../templates/tournament-treatment.md).

The `generated s` and `real s` columns let a script check the runtime and the generated share without asking a model. The `source` column carries `TRUE [N45]`, `STAGED` or `INVENTED` for every beat.

## 3. Gates: what disqualifies a candidate

Gates run before any judging, so a judge never prefers a story that can't be made.

**Deterministic gates (free):**
- The runtime from the beat sheet is outside 5:00-7:00.
- The generated share is below the contest minimum (70% here).
- There are more voiceover lines than allowed.
- A TRUE claim cites a node that is not evidence (a plan beat, a concept).
- A required field is missing.

**The LLM gate** gets the treatment plus the evidence nodes it cites. It reports three lists:
- `invented_as_real`: a TRUE element whose core fact the evidence lacks;
- `consent`: a real face outside the cleared list;
- `excluded`: a topic the author keeps out, shown as real.

Two details made this gate usable:

- **Tell it what not to report.** Staged and invented elements, small details around a supported fact, and citation style are not violations. Without this list it flagged nearly everything.
- **Drop items the checker clears itself.** Checkers often write "... which the evidence does support, so this is acceptable" and still list it. A small filter removes those self-cleared items.

A failed candidate gets **one repair**. The writer must change as little of the story as possible: relabel unproven claims, cut voiceover, fix the seconds, replace faces that have no consent. If it still fails, it is out of that round.

In the real run, **4 of the 6 seed treatments failed the gates at first**: an unproven TRUE claim, too much voiceover, runtime arithmetic. The frozen anchor failed too, because the old script really did break a rule; it stays in as the benchmark and is never repaired. Two of the three repaired seeds passed; the third stayed out.

## 4. Judging

- **Blind.** Judges see "X" and "Y", never plan letters, lineage, generation or who wrote it. A `blind()` step strips those.
- **Three personas**, each a short phrase:
  - a festival juror for the contest;
  - an ordinary viewer scrolling short films on a phone at night;
  - a dramaturg trained on McKee, Truby and Chekhov.
- **Both orders.** Every pair is judged X/Y and Y/X. If the two orders disagree, the game counts as a **low-confidence tie**. That cancels the position bias LLM judges have.
- **Short JSON answer:** winner, confidence (0.5-1.0), one decisive reason, one fix for the loser.
- **One cumulative Bradley-Terry rating** over all games of the run, so a survivor's rating keeps its history across generations.
- **The anchor** is your existing script, summarized once into the treatment format and then frozen. It is never mutated, so it is a fixed benchmark. If its rating drifts by more than 150 points across generations, the report flags **judge drift**.

Example (invented): "The Last Light" beats "The Crossing" 5-1. The juror's decisive reason: "X's climax costs Mara something she can't get back (the job), Y's is resolved by the ferry schedule." Fix for the loser: "Make Mara's choice, not the timetable, end the story."

## 5. Evolution

After each generation:

1. **Keep the top K families** (K = 4), one per family, unchanged. The best version of a story never regresses because of a bad rewrite.
2. **Mutate** each survivor: the writer gets the treatment plus "what won (keep)" and "the judges' fixes (apply the most important one fully)". Applying one big fix works better than ten small ones.
3. **Cross** the leader with the best partner it hasn't been crossed with: the stronger conflict and question of one, the best set piece and final image of the other. "One coherent story, not a collage."
4. **Add a newcomer:** a new story from memories that no current candidate cites. It must differ from every candidate in at least two of genre, protagonist, conflict and theme, or it is rejected as a near-duplicate.
5. **Learn:** judge reasons that recur at least twice become general rules in the rulebook.
6. **Prompt A/B (optional):** if the leader hasn't changed for a generation, a candidate writer prompt is generated from the recurring complaints. Its rewrites are judged against the current prompt's, and it is promoted only if they win.

**Early stop:** when the top two families are unchanged for two generations. The real run stopped after generation 2 for this reason.

## 6. Finalists: from treatment to script

The top two families go into the improve loop: write, critique (strict JSON scores), reflect, rewrite, for 2 iterations each. This is where **the worst bug of the project** showed up.

### Script drift, and the five guards against it

The script writer received the winning treatment, but retrieval also gave it every other plan in the brain. It wrote a polished script of **a different story**, the one from another plan. The critic scored it well, because the critic judged craft, not faithfulness. Example (invented): the finalist was "The Last Light", and the script came back as "The Harbour".

The fixes, all needed:

1. **Bind the source.** The writer prompt starts with "SOURCE TREATMENT (binding: adapt THIS story only. Keep its title ...)", followed by the full treatment.
2. **Narrow retrieval in treatment mode.** Other plans, concepts, beats, drafts and critiques are capped at zero. Only facts and memories come in.
3. **Force the cited facts in.** Every `[Nid]` the treatment cites is loaded, whatever retrieval scores it. Without this, the writer missed a key true fact the treatment relied on.
4. **Check the title, retry once.** If the source's title is not in the first 1,500 characters of the script, it is off-story: rewrite once with a fresh nonce, then report "still off-story".
5. **Never cache an off-story answer.** The cache has an `accept` check. A rejected answer is not stored, so a resume doesn't replay it.

Also, **select the best script of this pass only**. Old off-story scripts of the same plan, from before the fix, had higher scores and were picked as "best" until the query was limited to runs after the pass began.

## 7. What the real run produced

| | |
|---|---|
| Candidates | 20 (5 plan seeds, 1 frozen anchor, 4 newcomers, repairs, mutations, 1 hybrid) |
| Generations | 2 (early stop: top two unchanged) |
| Judged games | 189 (3 personas, both orders) |
| Cost | $1.45 of a $3 cap, including the finalist scripts |
| Models | writer DeepSeek V4 Pro, judges DeepSeek V4.1 Flash (via OpenRouter, late 2026) |
| Result | 6 of 13 rated candidates beat the old script (the anchor at 1424); the winner rated 2172 with a 26-1-0 record |
| Writer prompt | v2 promoted (critic average 57.5 vs 51.5 for v1) |
| Finalist scripts | critic scores 41-61 / 100; the best (61) came from the truth-corrected treatment (section 8) |

The newcomers from unused memories all finished at the bottom. They were original, but thin: memories with no plan around them rarely carry a whole story. Newcomers are still worth one slot per generation as a check that no strong story is being missed.

## 8. Lessons from the run

**1. Blind judges reward drama, not truth.** The winning family's best "fix" from the judges was a concrete external deadline: a landlord's ultimatum that forced the climax choice. Judges loved it, but it was invented. The real stakes in the author's archive were already true and just as hard, with real dates that made a natural clock. The author chose the **real clock**. The rewritten treatment kept its story, passed the gates, and produced the best-scored script.
- Before scripting a winner, **the author reads its truth table**. Ask: "which of these stakes are real?"
- When the author rejects an invented device, **write the decision into the next mutation prompt as a locked line**. Otherwise the judges' feedback evolves the same invention back in.

**2. Save every fact the author confirms, the moment they confirm it.** Put it in a facts file the brain ingests: dates, who was where, what really happened. Asking the author again for a fact they already gave (a date, in the real run) costs trust fast. Correct facts also become evidence nodes the gates can check.

**3. Planned is not real.** A planned shoot is not footage, and a planned consent is not consent. Label it STAGED ("planned real shoot") and keep a fallback (a double, a back view) until it exists and is signed. This went into the hard truth rules every writer and checker sees.

**4. Don't feed the tournament its own reports.** Ingesting the leaderboard report put the judges' own sentences into the brain as "research", and they came back as evidence. The ingester skips `tournament_report_*` files.

**5. Judges must not think.** With a reasoning model, the judge spent its whole output budget thinking and returned no JSON. Turn reasoning off for judge and gate calls, and keep their answers short.

**6. Cache everything, but deliberately.**
- Every model answer is cached by the hash of its request, which is what makes a resume free.
- Add a **nonce** where you want a fresh attempt: a mutation in a later generation, a retry after drift, a second newcomer.
- Use an **`accept` check** so unparseable or off-story answers are never stored.

**7. Resumable by design.** The network dropped mid-run ("getaddrinfo failed"). The run stopped cleanly with an "interrupted" report. Re-running the same `--name` continued from the last finished step and paid nothing for finished work.

**8. Staged start.** `--stop-after gates` writes the seeds and runs the gates for about 1% of the cost, then stops. Look at what the seeds became before paying for judging.

**9. Know what the contest really requires.** The agent's prompts carried "themes: three known, list not verified" until someone read the official terms page. It listed five themes. It also allowed any spoken language with English subtitles, so the English-only lines planned for the shoot were not required. Put the verified rules in a file the brain ingests (see [07](07-provenance-consent-rules.md)).

**10. A shared API balance is a shared risk.** The paid round 2 could not start because another app had spent the OpenRouter balance. Check the balance right before `--go`. A key per project, with its own limit, avoids this.

## 9. Budget, cost and the paid-run rules

- **Dry run first, always.** `python agent.py tournament` (no `--go`) copies the brain and simulates the whole run with fake answers. It prices every call from its real prompt and a typical answer length, and prints the estimate per stage and per generation. Cached answers count as free.
- **The real cost is often far below the cap** with DeepSeek-class models. The run above spent $1.45 of its $3 cap. Still, set the cap: one runaway loop can cost more than the whole run.
- **A reserve for finalists.** Part of the budget (here $0.35 of $3) is held back so the finalist scripts always get written. If the cap is hit mid-generation, that generation is marked partial and the run goes straight to finalists and the report.
- **Paid-run rules** from the author's global agent instructions, worth adopting:
  - pilot about 50 calls first, then check cost, latency and the tail of output length (p95, max), not only the mean;
  - at most $5 per run;
  - read `finish_reason` on every answer, and stop after 3 answers cut by the token limit;
  - size the output limit to the expected answer (about 2,000 tokens for short JSON), not the model's maximum;
  - treat JSON that doesn't parse, or is much longer than expected, as a failure.

## 10. Round 2: how to run another round (designed, not yet run)

To settle the best story after a first run, don't simply rerun with a new name: the seeds would be rebuilt from the same plans, and rejected variants would come back. Seed round 2 from round 1 instead:

1. **Import the best version of each family** from round 1, as text, under a new origin `import`. For a family where the author rejected the winning variant (the invented deadline), import the author-corrected version instead.
2. **Re-gate imported candidates** in the new run, because node ids change when files are re-ingested. Identical gate prompts hit the cache, so this is nearly free.
3. **Reuse the frozen anchor's text.** Don't summarize it again. Keep each candidate's existing script link if its text is unchanged, so finalists aren't paid for twice.
4. **Add stories that never competed:** ideas found later in the archive (for example, research notes with film ideas) enter as new seeds.
5. **Make newcomers really new.** Count round 1's cited memories as used. Show round 1's candidates in the "differ from all of them" listing. Use a run-specific nonce.
6. **Carry the author's locked decisions** into the mutation and crossover prompts.
7. Fresh ratings: round 2 judges everything again from zero, so imported and new stories compete on equal terms.

## 11. After the tournament: from story to shoot day

The winner's script still has to meet reality: the consent forms and a plan for the day the real people film. Two lessons from the real shoot day:

- **Consent form:**
  - Before writing one, read the contest's official terms. In the real case, no official form existed, but the terms required signed consent from every identifiable real person whose face, voice or likeness appears in the film **or is used to prompt an AI tool**. They also gave the organiser a perpetual licence once the film is submitted.
  - Match the form to that: list voice and AI-reference use explicitly, say that withdrawal after submission can't revoke the organiser's licence, have initials on every page, and keep a short form for anyone else on camera.
  - The agent's first draft was its own invention and didn't say so. Always say whether a legal-looking document is official or yours. See [templates/consent-form.md](../templates/consent-form.md).
- **Shoot-day plan:** the first version was a set of tables (shot numbers, labels, columns), and the author found it unusable on the day. What worked is **scene by scene, in shooting order**:
  - where, where the camera stands, how many seconds;
  - what happens, in one or two sentences;
  - the lines **large and bold**, marked as prompts, not text to learn by heart;
  - a voice-sample list and a reference-photo list for the AI;
  - what to do with the files afterwards.

  See [templates/shoot-day-plan.md](../templates/shoot-day-plan.md).

## 12. Running it

```bash
cd <project>                                   # your archive: docs, txt, md files
cp <repo>/tools/scenario_tournament/project.example.json project.json   # fill it in; keep it private
cp <repo>/tools/scenario_tournament/.env.example .env                    # OpenRouter key; never commit it
python <repo>/tools/scenario_tournament/agent.py ingest
python <repo>/tools/scenario_tournament/agent.py search "lighthouse tomas"
python <repo>/tools/scenario_tournament/agent.py tournament --name t1                        # free dry run + estimate
python <repo>/tools/scenario_tournament/agent.py tournament --name t1 --go --budget 3 --stop-after gates
python <repo>/tools/scenario_tournament/agent.py tournament --name t1 --go --budget 3         # same name resumes
```

The report is `tournament_report_<name>.md` in the project folder. The candidate treatments are in `drafts/tournament/<name>/`.
