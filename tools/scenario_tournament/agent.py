"""Film brain agent: a self-improving scenario writer over the filmmaker's own materials (see project.json).

  python agent.py ingest                      # read all files in this folder into film_brain.sqlite + wire synapses
  python agent.py stats                       # what the brain contains
  python agent.py search "lighthouse tomas"      # full-text search over memories
  python agent.py show 123                    # one memory node + its strongest synapses
  python agent.py plans                       # list scenario plans and drafts
  python agent.py rules                       # the evolving rulebook
  python agent.py link --batch 20             # LLM labels semantic synapses (setup_payoff, rhymes, contradicts...)
  python agent.py improve --plan B --iterations 3 "Develop Plan B into a full shot-by-shot script"
  python agent.py improve --plan B --dry-run "..."   # show prompts, no API calls
  python agent.py improve --stage storyboard --plan <draft id> "Storyboard with Seedance prompts"
  python agent.py skills                      # installed craft skills and which stage uses them
  python agent.py models                      # list Claude model ids on OpenRouter
  python agent.py tournament                  # dry run: simulate the scenario tournament and print the cost estimate
  python agent.py tournament --go --budget 3  # the paid run (resumes the same --name if it was cut off)
  python agent.py tournament --report         # rewrite the leaderboard report from what is stored
"""
from __future__ import annotations

import argparse
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from film_agent import db, ingest, loop, skills, tournament  # noqa: E402
from film_agent.llm import list_models  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest")
    sub.add_parser("stats")
    s = sub.add_parser("search"); s.add_argument("text"); s.add_argument("-n", type=int, default=12)
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    sub.add_parser("plans")
    s = sub.add_parser("rules"); s.add_argument("-n", type=int, default=40)
    s = sub.add_parser("link"); s.add_argument("--batch", type=int, default=20); s.add_argument("--rounds", type=int, default=1)
    s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("improve")
    s.add_argument("task", nargs="?", default="Develop the plan into a full shot-by-shot script for the AI Film Award 2027")
    s.add_argument("--plan", help="plan letter (A-E) or a draft node id to continue from")
    s.add_argument("--iterations", type=int, default=3)
    s.add_argument("--no-web", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--target", type=float, default=88.0)
    s.add_argument("--stage", choices=["script", "storyboard"], default="script",
                   help="script = dramaturgy skills; storyboard = Seedance shot list from a script draft (use --plan <draft id>)")
    sub.add_parser("models")
    sub.add_parser("skills")
    s = sub.add_parser("tournament", help="evolve scenarios by blind pairwise judging (see docs/plans)")
    s.add_argument("--name", default="t1", help="run name; re-running the same name resumes it")
    s.add_argument("--dry-run", action="store_true", help="simulate and estimate cost (the default without --go)")
    s.add_argument("--go", action="store_true", help="start the PAID run; needs --budget")
    s.add_argument("--budget", type=float, help="USD cap for the whole tournament (default 3)")
    s.add_argument("--generations", type=int)
    s.add_argument("--keep", type=int)
    s.add_argument("--newcomers", type=int)
    s.add_argument("--max-vo-lines", type=int, dest="max_vo_lines")
    s.add_argument("--report", action="store_true", help="only rewrite the report for --name")
    s.add_argument("--stop-after", choices=["gates"], dest="stop_after",
                   help="staged start: write the seed treatments and run the gates, then stop and report")
    a = ap.parse_args()

    if a.cmd == "ingest":
        print(json.dumps(ingest.ingest(), ensure_ascii=False, indent=2))
        con = db.connect(); loop.seed_prompts(con)
    elif a.cmd == "stats":
        print(json.dumps(db.stats(db.connect()), ensure_ascii=False, indent=2))
    elif a.cmd == "search":
        for r in db.search(db.connect(), a.text, a.n):
            print(f"N{r['id']:<5} {r['kind']:<9} {r['truth']:<7} {r['title']}")
    elif a.cmd == "show":
        con = db.connect()
        n = con.execute("SELECT * FROM nodes WHERE id=?", (a.id,)).fetchone()
        if not n:
            sys.exit("no such node")
        print(f"N{n['id']} [{n['kind']}, {n['truth']}] {n['title']}\ndate: {n['date_text']}  tags: {n['tags']}\nsource: {n['source_ref']}\n\n{n['body']}\n")
        print("strongest synapses:")
        for e in con.execute("""SELECT e.*, CASE WHEN e.src=? THEN e.dst ELSE e.src END AS other
                                FROM edges e WHERE e.src=? OR e.dst=? ORDER BY weight DESC LIMIT 15""", (a.id,) * 3):
            o = con.execute("SELECT title, kind FROM nodes WHERE id=?", (e["other"],)).fetchone()
            print(f"  {e['weight']:.2f} {e['rel']:<14} -> N{e['other']} ({o['kind']}) {o['title'][:60]}   [{e['evidence'] or ''}]")
    elif a.cmd == "plans":
        for r in db.connect().execute("SELECT id, kind, title FROM nodes WHERE kind IN ('plan','draft') ORDER BY id"):
            print(f"N{r['id']:<5} {r['kind']:<6} {r['title']}")
    elif a.cmd == "rules":
        for r in db.connect().execute("SELECT * FROM rules WHERE active=1 ORDER BY weight DESC LIMIT ?", (a.n,)):
            print(f"R{r['id']:<4} w={r['weight']:.2f} uses={r['uses']} wins={r['wins']} [{r['source']}] {r['text']}")
    elif a.cmd == "link":
        loop.link_llm(a.batch, a.rounds, a.dry_run)
    elif a.cmd == "improve":
        loop.improve(a.task, a.plan, a.iterations, web=not a.no_web, dry_run=a.dry_run, target=a.target, stage=a.stage)
    elif a.cmd == "tournament":
        st = tournament.settings(budget=a.budget, generations=a.generations, keep=a.keep, newcomers=a.newcomers,
                                 max_vo_lines=a.max_vo_lines, stop_after=a.stop_after)
        if a.report:
            con = db.connect()
            if not con.execute("SELECT 1 FROM sqlite_master WHERE name='t_runs'").fetchone() or                     not con.execute("SELECT 1 FROM t_runs WHERE name=?", (a.name,)).fetchone():
                sys.exit(f"no tournament named {a.name}")
            print(tournament.Tournament(con, tournament.Session(), a.name, st).report())
        elif a.go and not a.dry_run:
            if a.budget is None:
                sys.exit("A paid run needs an explicit cap, e.g.  python agent.py tournament --go --budget 3")
            con = db.connect()
            sess = tournament.Session(max_usd=st["budget"])
            tournament.Tournament(con, sess, a.name, st).run_all()
        else:
            tournament.print_estimate(tournament.estimate(a.name, st), st)
    elif a.cmd == "models":
        print("\n".join(list_models()))
    elif a.cmd == "skills":
        have = skills.available()
        print(f"{len(have)} skills installed in .claude/skills\n")
        for stage, roles in skills.STAGES.items():
            for role, names in roles.items():
                print(f"{stage:<11}{role:<7}" + ", ".join(n + ("" if n in have else " (MISSING)") for n in names))
        print()
        for n, s in have.items():
            print(f"  {n:<32} {s['description'][:90]}")


if __name__ == "__main__":
    main()
