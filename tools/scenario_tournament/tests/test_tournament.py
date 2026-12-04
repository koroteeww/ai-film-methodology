"""Tournament tests. No paid calls: the network is blocked and every model answer is scripted."""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from film_agent import db, loop  # noqa: E402
from film_agent import tournament as T  # noqa: E402
from film_agent.llm import model_prices  # noqa: E402


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("tests must not touch the network")
    monkeypatch.setattr(urllib.request, "urlopen", boom)


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.setattr(loop, "DRAFTS", tmp_path / "drafts")
    con = db.connect(tmp_path / "brain.sqlite")
    doc = con.execute("INSERT INTO docs(path, kind) VALUES ('bio.docx','bio')").lastrowid
    pdoc = con.execute("INSERT INTO docs(path, kind) VALUES ('plans.md','plan')").lastrowid
    ids = {}
    for k, body in enumerate(["Mara moved to the mainland on 02.02.2026 with one bag.",
                              "Mara lit the lighthouse lamp on 14.03 for Tomas's 64th birthday.",
                              "Mara worked night shifts on the ferry in May 2026 to pay for his treatment.",
                              "Tomas won a photo contest on 07.11."]):
        ids[f"fact{k}"] = db.add_node(con, doc, "bio_fact", f"fact {k}", body, tags="person:mara")
    ids["planA"] = db.add_node(con, pdoc, "plan", "Plan A: THE CROSSING", "A nurse works the night ferry. A patient recognized her.", truth="plan")
    ids["planB"] = db.add_node(con, pdoc, "plan", "Plan B: THE LAST LIGHT", "She lights the lamp for his 64th.", truth="plan")
    ids["beat"] = db.add_node(con, pdoc, "beat", "Plan A beat", "invented beat", truth="staged")
    for a in ("fact0", "fact1", "fact2", "fact3"):
        db.add_edge(con, ids[a], ids["planB"], "shares_person", 0.6)
    con.commit()
    return con, ids


class Scripted(T.EstimatingSession):
    """Fake model: answers by phase. `judge` decides winners; `gate` decides truth checks."""

    def __init__(self, evidence_id, judge=None, gate=None, cost=0.0):
        super().__init__({}, evidence_id)
        self.judge, self.gate, self.cost = judge, gate, cost

    def _call(self, body, tag):
        out = super()._call(body, tag)
        out["cost"] = self.cost
        user = body["messages"][-1]["content"]
        if tag == "treatment" and "patient recognized her" in user:
            out["text"] = out["text"].replace("## Truth table\n| element | label | evidence |\n|---|---|---|\n",
                                              "## Truth table\n| element | label | evidence |\n|---|---|---|\n"
                                              f"| a patient from her ward recognized her on the ferry | TRUE | N{self.evidence_id} |\n")
        if tag == "gate" and self.gate:
            out["text"] = json.dumps(self.gate(user))
        if tag == "judge" and self.judge:
            out["text"] = json.dumps(self.judge(user))
        return out


def st(**kw):
    s = T.settings(budget=100, finalist_reserve=1, generations=2, newcomers=1, keep=2, finalist_iterations=1,
                   prompt_ab=False)
    s.update(kw)
    return s


GOOD = """TITLE: Lamp
LOGLINE: She keeps the light for him.
PROFILE: genre=family drama; protagonist=mara; conflict=distance; theme=human relationships
## Beat sheet
| time | beat | on screen | value turn | source | generated s | real s | voiceover |
|---|---|---|---|---|---|---|---|
| 0:00-3:00 | hook | hands on the lens | a -> b | TRUE [N{f}] | 150 | 30 | - |
| 3:00-6:00 | climax | arrival | b -> c | INVENTED | 160 | 20 | - |
## Truth table
| element | label | evidence |
|---|---|---|
| the lamp lighting | TRUE | N{f} |
"""


# ------------------------------------------------------------- R8 hard gates
def test_good_treatment_passes_deterministic_gates(brain):
    con, ids = brain
    assert T.deterministic_gates(con, GOOD.format(f=ids["fact1"]), st()) == []


@pytest.mark.parametrize("change, expect", [
    (lambda t: t.replace("3:00-6:00", "3:00-4:30"), "outside 5:00-7:00"),
    (lambda t: t.replace("TRUE [N{f}] | 150", "TRUE | 150"), "without a memory id"),
    (lambda t: t.replace("| 150 | 30 |", "| 20 | 160 |"), "Seedance-generated"),
    (lambda t: t.replace("| 30 | - |", "| 30 | I lost everything |").replace("| 20 | - |", "| 20 | And then |")
     .replace("| hook |", "| hook |"), None),   # 2 VO lines: allowed by default
])
def test_deterministic_gate_failures(brain, change, expect):
    con, ids = brain
    text = change(GOOD).format(f=ids["fact1"])
    reasons = T.deterministic_gates(con, text, st())
    if expect is None:
        assert reasons == []
    else:
        assert any(expect in r for r in reasons), reasons


def test_dash_voiceover_cells_and_staged_mentions_of_true_pass(brain):
    """Seen in the first paid run: en-dash VO cells counted as 13 lines; 'STAGED (based on TRUE ...)' read as TRUE."""
    con, ids = brain
    text = (GOOD.format(f=ids["fact1"]).replace("| 30 | - |", "| 30 | – |").replace("| 20 | - |", "| 20 | — |")
            .replace("| INVENTED |", "| STAGED (based on TRUE situation, but re-enacted) |"))
    assert T.deterministic_gates(con, text, st(max_vo_lines=0)) == []


def test_checker_items_it_cleared_itself_are_dropped(brain):
    """Seen in the first paid run: the checker listed INVENTED-labelled fiction and items it called acceptable."""
    assert T._self_cleared("Mara's ferry shifts shown as TRUE [N189], which does support it, so this is acceptable")
    assert T._self_cleared("Teen passenger presented as INVENTED but shown as real event")
    assert not T._self_cleared("Photo labelled STAGED but presented as a real family artifact")
    assert not T._self_cleared("Mara gives a talk at the harbour school (April 2026): not in N429")


def test_judge_model_is_called_with_reasoning_off(brain):
    con, ids = brain
    seen = []

    class Spy(Scripted):
        def _call(self, body, tag):
            seen.append((tag, body.get("reasoning")))
            return super()._call(body, tag)

    t = T.Tournament(con, Spy(ids["fact1"]), "spy", st(newcomers=0), log=lambda *a: None, out_dir=Path(loop.DRAFTS).parent)
    t.seed()
    t.gate_all(1)
    assert all(r == {"enabled": False} for tag, r in seen if tag == "gate") and any(tag == "gate" for tag, _ in seen)
    assert all(r is None for tag, r in seen if tag == "treatment")


def test_too_much_voiceover_fails(brain):
    con, ids = brain
    text = GOOD.format(f=ids["fact1"]).replace("| 30 | - |", "| 30 | line one |").replace("| 20 | - |", "| 20 | line two |")
    assert T.deterministic_gates(con, text, st(max_vo_lines=1))[0].startswith("2 voiceover lines")


def test_true_claim_citing_a_plan_beat_fails(brain):
    con, ids = brain
    text = GOOD.format(f=ids["fact1"]).replace(f"| the lamp lighting | TRUE | N{ids['fact1']} |", f"| x | TRUE | N{ids['beat']} |")
    assert any("not a source memory" in r for r in T.deterministic_gates(con, text, st()))


def test_ae1_invented_event_as_real_is_disqualified_and_not_judged(brain):
    con, ids = brain

    def gate(user):
        bad = ["a patient from her ward recognized her on the ferry"] if "patient from her ward" in user else []
        return {"invented_as_real": bad, "consent": [], "excluded": []}

    sess = Scripted(ids["fact1"], gate=gate)
    t = T.Tournament(con, sess, "ae1", st(generations=1), out_dir=Path(loop.DRAFTS).parent)
    t.seed()
    t.gate_all(1)
    t.judge_generation(1)
    a = t.existing("planA")
    assert a["gate"] == "fail"
    assert "invented event presented as real" in json.loads(a["gate_reasons"])[0]
    n = con.execute("SELECT COUNT(*) FROM t_matches WHERE a=? OR b=?", (a["id"], a["id"])).fetchone()[0]
    assert n == 0
    assert t.existing("planB")["gate"] == "pass"


# ------------------------------------------------------------- R5-R7 judging and ratings
def test_ae2_swapped_orders_that_disagree_are_a_low_confidence_tie():
    ms = [dict(a=1, b=2, persona="juror", kind="main", shown_first=1, winner=1, confidence=0.9),
          dict(a=1, b=2, persona="juror", kind="main", shown_first=2, winner=2, confidence=0.9)]
    assert T.pair_outcomes(ms) == [(1, 2, 0.5, 0.5)]
    ms[1]["winner"] = 1
    assert T.pair_outcomes(ms) == [(1, 2, 1.0, 0.9)]


def test_bradley_terry_orders_players():
    games = [(1, 2, 1.0, 1), (2, 3, 1.0, 1), (1, 3, 1.0, 1)] * 3
    r = T.bradley_terry(games, [1, 2, 3])
    assert r[1] > r[2] > r[3]


def test_judges_see_no_plan_letters_or_lineage():
    t = T.blind("TITLE: X\nPROFILE: genre=a\nRULES APPLIED: R1\nThis grew from Plan B in generation 2 (v2 anchor).")
    assert "Plan B" not in t and "PROFILE" not in t and "RULES" not in t and "v2" not in t and "generation 2" not in t


def test_ae5_anchor_drift_is_flagged():
    assert T.drift_flag([1500, 1580, 1660]) and "rose 160" in T.drift_flag([1500, 1580, 1660])
    assert T.drift_flag([1500, 1520, 1480]) is None


def test_near_duplicate_profiles():
    p = {"genre": "family drama", "protagonist": "mara nurse", "conflict": "distance", "theme": "human relationships"}
    q = dict(p, genre="love story drama")
    assert T.profile_distance(p, q) == 0
    assert T.profile_distance(p, dict(p, genre="comedy", theme="humans and ai")) == 2


# ------------------------------------------------------------- R11 prompt A/B
def test_ae4_new_prompt_rejected_when_its_rewrites_lose(brain):
    con, ids = brain
    t = T.Tournament(con, Scripted(ids["fact1"]), "ae4", st(), out_dir=Path(loop.DRAFTS).parent)
    old = loop.active_prompt(con, "treatment")
    pid = con.execute("INSERT INTO prompts(name, version, text, parent, active, note, created_at) VALUES ('treatment',2,'x',?,0,?,?)",
                      (old["id"], "candidate:ae4", db.now())).lastrowid
    for k in range(4):
        o = t.store(2, f"old{k}", "mutation", f"f{k}", "l", [], GOOD.format(f=ids["fact1"]), old["id"])
        n = t.store(2, f"new{k}", "ab", f"f{k}", "l", [], GOOD.format(f=ids["fact1"]) + " new", pid)
        a, b = sorted((o, n))
        for persona in T.PERSONAS:
            for first in (a, b):
                con.execute("INSERT INTO t_matches(run_id, gen, a, b, persona, shown_first, winner, confidence, reason, fix, kind)"
                            " VALUES (?,?,?,?,?,?,?,?,?,?, 'ab')", (t.rid, 2, a, b, persona, first, o, 0.8, "r", "f"))
    con.commit()
    assert "rejected" in t.decide_prompt()
    assert loop.active_prompt(con, "treatment")["id"] == old["id"]


def test_prompt_ab_runs_inside_a_generation(brain, tmp_path):
    con, ids = brain

    class Evolving(Scripted):
        def _call(self, body, tag):
            out = super()._call(body, tag)
            if tag == "evolve":
                out["text"] = T.TREATMENT_V1 + "\nExtra: make the climax a choice.\n"
            return out

    t = T.Tournament(con, Evolving(ids["fact1"]), "ab", st(prompt_ab=True), out_dir=tmp_path, log=lambda *a: None)
    t.seed(); t.gate_all(1); t.judge_generation(1); t.finish_gen(1, "done")
    t.next_generation(2); t.gate_all(2); t.judge_generation(2); t.finish_gen(2, "done")
    con.execute("UPDATE t_gens SET top2=? WHERE run_id=?", (json.dumps(["planB", "x"]), t.rid))   # leader stalled
    t.next_generation(3)
    assert con.execute("SELECT COUNT(*) FROM t_candidates WHERE run_id=? AND origin='ab'", (t.rid,)).fetchone()[0] >= 1
    assert con.execute("SELECT COUNT(*) FROM t_matches WHERE run_id=? AND kind='ab'", (t.rid,)).fetchone()[0] >= 6
    verdict = t.decide_prompt()
    assert verdict and ("promoted" in verdict or "rejected" in verdict)
    # A/B versions never enter the leaderboard population
    assert all(c["origin"] != "ab" for c in t.members(3))


def test_bad_writer_answer_is_not_stored_and_is_retried_on_resume(brain, tmp_path):
    con, ids = brain

    class Broken(Scripted):
        def _call(self, body, tag):
            out = super()._call(body, tag)
            if tag == "treatment":
                out["text"] = "TITLE: cut off mid-sent"
            return out

    t = T.Tournament(con, Broken(ids["fact1"]), "bad", st(newcomers=0), out_dir=tmp_path, log=lambda *a: None)
    t.seed()
    assert con.execute("SELECT COUNT(*) FROM t_candidates WHERE run_id=?", (t.rid,)).fetchone()[0] == 0
    t2 = T.Tournament(con, Scripted(ids["fact1"]), "bad", st(newcomers=0), out_dir=tmp_path, log=lambda *a: None)
    t2.seed()
    assert {c["code"] for c in t2.members(1)} == {"planA", "planB"}


def test_failed_candidate_gets_one_repair(brain, tmp_path):
    con, ids = brain

    def gate(user):
        return {"invented_as_real": ["patient"] if "patient from her ward" in user else [], "consent": [], "excluded": []}

    t = T.Tournament(con, Scripted(ids["fact1"], gate=gate), "fix", st(newcomers=0), out_dir=tmp_path, log=lambda *a: None)
    t.seed()
    t.gate_all(1)
    codes = {c["code"]: c["gate"] for c in t.members(1)}
    assert codes == {"planA-fix": "pass", "planB": "pass"}
    assert t.existing("planA")["gate"] == "fail"          # the original stays on record, out of the generation


def test_survivors_are_one_per_family(brain, tmp_path):
    con, ids = brain
    t = T.Tournament(con, Scripted(ids["fact1"]), "fam", st(newcomers=0), out_dir=tmp_path, log=lambda *a: None)
    for k, fam in enumerate(["A", "A", "B"]):
        cid = t.store(1, f"c{k}", "seed", fam, "l", [], GOOD.format(f=ids["fact1"]) + str(k), 1)
        con.execute("UPDATE t_candidates SET gate='pass' WHERE id=?", (cid,))
        t.add_member(1, cid)
    assert [c["family"] for c in t.top_families(1, 2)] in (["A", "B"], ["B", "A"])


def test_staged_start_stops_after_gates_then_continues(brain, tmp_path):
    con, ids = brain
    sess = Scripted(ids["fact1"])
    T.Tournament(con, sess, "stage", st(stop_after="gates"), out_dir=tmp_path, log=lambda *a: None).run_all()
    assert con.execute("SELECT status FROM t_runs WHERE name='stage'").fetchone()[0] == "paused"
    assert "judge" not in sess.by_tag and "gate" in sess.by_tag
    T.Tournament(con, Scripted(ids["fact1"]), "stage", st(), out_dir=tmp_path, log=lambda *a: None).run_all()
    assert con.execute("SELECT status FROM t_runs WHERE name='stage'").fetchone()[0] == "done"


# ------------------------------------------------------------- R12-R17 full runs
def test_full_run_writes_report_and_resumes_without_paying(brain, tmp_path):
    con, ids = brain
    sess = Scripted(ids["fact1"], cost=0.001)
    path = T.Tournament(con, sess, "full", st(), out_dir=tmp_path, log=lambda *a: None).run_all()
    text = path.read_text(encoding="utf8")
    assert "## Leaderboard" in text and "## Finalist scripts" in text and "Cost per generation" in text
    assert "not verified" in text
    assert con.execute("SELECT COUNT(*) FROM t_candidates WHERE script_node IS NOT NULL").fetchone()[0] == 2
    first_calls = sess.calls
    assert first_calls > 0
    # a re-run of the same name pays for nothing
    sess2 = Scripted(ids["fact1"], cost=0.001)
    T.Tournament(con, sess2, "full", st(), out_dir=tmp_path, log=lambda *a: None).run_all()
    assert sess2.calls == 0 and sess2.spent == 0


def test_ae3_budget_cut_stops_cleanly_and_reports(brain, tmp_path):
    con, ids = brain
    sess = Scripted(ids["fact1"], cost=0.01)
    s = st(budget=0.30, finalist_reserve=0.05, generations=3)
    sess.max_usd = s["budget"]
    path = T.Tournament(con, sess, "cut", s, out_dir=tmp_path, log=lambda *a: None).run_all()
    run = con.execute("SELECT * FROM t_runs WHERE name='cut'").fetchone()
    assert run["status"] == "cut_by_budget"
    assert run["spent"] <= s["budget"] + 0.011
    text = path.read_text(encoding="utf8")
    assert "cut by budget" in text
    assert con.execute("SELECT COUNT(*) FROM t_gens WHERE run_id=? AND status='partial'", (run["id"],)).fetchone()[0] == 1
    # resuming with a bigger budget continues where it stopped: no treatment is written (paid for) twice
    before = con.execute("SELECT COUNT(*) FROM t_candidates WHERE run_id=?", (run["id"],)).fetchone()[0]
    sess2 = Scripted(ids["fact1"], cost=0.01)
    t2 = T.Tournament(con, sess2, "cut", dict(s, budget=100), out_dir=tmp_path, log=lambda *a: None)
    t2.run_all()
    after = con.execute("SELECT COUNT(*) FROM t_candidates WHERE run_id=?", (run["id"],)).fetchone()[0]
    assert sess2.by_tag["treatment"]["calls"] == after - before
    assert con.execute("SELECT status FROM t_runs WHERE name='cut'").fetchone()[0] == "done"


def test_api_error_stops_cleanly_with_report(brain, tmp_path):
    con, ids = brain

    class Flaky(Scripted):
        def _call(self, body, tag):
            if self.n >= 5:
                raise T.LLMError("network down")
            return super()._call(body, tag)

    path = T.Tournament(con, Flaky(ids["fact1"]), "flaky", st(), out_dir=tmp_path, log=lambda *a: None).run_all()
    assert con.execute("SELECT status FROM t_runs WHERE name='flaky'").fetchone()[0] == "interrupted"
    assert "network down" in path.read_text(encoding="utf8")


def test_unparseable_answers_are_not_cached(brain):
    con, ids = brain

    class Empty(Scripted):
        def _call(self, body, tag):
            out = super()._call(body, tag)
            out["text"] = "not json"
            return out

    s = Empty(ids["fact1"])
    s.chat(con, "m", [{"role": "user", "content": "hi"}], json_mode=True, tag="judge")
    s.chat(con, "m", [{"role": "user", "content": "hi"}], json_mode=True, tag="judge")
    assert s.calls == 2 and s.cache_hits == 0


def test_prices_fall_back_offline():
    p = model_prices(["deepseek/deepseek-v4-pro", "unknown/model"])
    assert p["deepseek/deepseek-v4-pro"][0] > 0 and p["unknown/model"][0] > 0


# ---- finalist scripts stay on the treatment's story
TREAT = "TITLE: The Last Light\nLOGLINE: She lights the lamp for his 64th.\n## Beat sheet\n| time | beat |\n|---|---|\n| 0:00 | lamp |"


class ScriptFake(T.Session):
    """Writer drifts to another story on the first call, stays on story when asked again; critic scores 6/10."""

    def __init__(self):
        super().__init__(max_usd=100)
        self.writes = []

    def _call(self, body, tag):
        user = body["messages"][-1]["content"]
        if tag.endswith("-write"):
            self.writes.append(user)
            text = "# THE HARBOUR\nA grandfather in 1957." if len(self.writes) == 1 else "# The Last Light\nS01 Island."
        elif tag.endswith("-critic"):
            text = json.dumps({"scores": {"story": 6, "truth": 6}, "top_fixes": ["x"], "lessons": []})
        else:
            text = "{}"
        return {"text": text, "citations": [], "cost": 0.0}


def test_on_story_checks_the_treatment_title():
    assert loop.on_story("# The Last Light\n...", TREAT)
    assert loop.on_story("**Title:** THE LAST LIGHT", TREAT)
    assert not loop.on_story("# THE HARBOUR\n...", TREAT)
    assert loop.on_story("anything", None)


def test_treatment_retrieval_leaves_out_other_plans(brain):
    con, ids = brain
    tid = db.add_node(con, None, "treatment", "Treatment t1/x", TREAT, truth="plan")
    node = con.execute("SELECT * FROM nodes WHERE id=?", (tid,)).fetchone()
    kinds = {r["kind"] for r in loop.retrieve(con, T.SCRIPT_TASK, node)}
    assert not kinds & {"plan", "beat", "concept", "shot", "draft"}
    assert "bio_fact" in kinds


def test_script_writer_is_bound_to_the_treatment_and_retries_a_drift(brain):
    con, ids = brain
    tid = db.add_node(con, None, "treatment", "Treatment t1/x", TREAT, truth="plan")
    node = con.execute("SELECT * FROM nodes WHERE id=?", (tid,)).fetchone()
    sess = ScriptFake()
    loop.improve(T.SCRIPT_TASK, iterations=1, web=False, con=con, sess=sess, plan_obj=node)
    assert len(sess.writes) == 2                      # drifted once, rewritten once
    assert all("SOURCE TREATMENT" in w and "TRUTH LABELS" in w for w in sess.writes)
    draft = con.execute("SELECT n.body FROM runs r JOIN nodes n ON n.id=r.draft_node WHERE r.plan_node=?", (tid,)).fetchone()
    assert draft["body"].startswith("# The Last Light")
    cached = [json.loads(r[0])["text"] for r in con.execute("SELECT response FROM llm_cache")]
    assert not any("THE HARBOUR" in t for t in cached)   # the off-story draft is never cached


def test_facts_cited_by_a_treatment_always_reach_the_writer(brain):
    con, ids = brain
    tid = db.add_node(con, None, "treatment", "Treatment t1/y", TREAT + f"\n| contest win | TRUE | [N{ids['fact3']}] |",
                      truth="plan")
    node = con.execute("SELECT * FROM nodes WHERE id=?", (tid,)).fetchone()
    assert ids["fact3"] in [r["id"] for r in loop.retrieve(con, T.SCRIPT_TASK, node)]
