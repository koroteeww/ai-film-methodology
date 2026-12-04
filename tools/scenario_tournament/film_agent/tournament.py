"""Scenario tournament: evolve a population of scenarios by blind pairwise judging.

  seed (plans A-E, the frozen anchor = your existing script, newcomers from unused memories)
  -> develop every candidate to the same treatment depth
  -> hard gates (runtime, voiceover, truth, consent, Seedance share)
  -> blind pairwise judging: 3 personas x 2 orders per pair
  -> one cumulative Bradley-Terry rating over all games
  -> keep top K, mutate them with the judges' fixes, cross the top 2, add a newcomer, repeat
  -> deepen the top 2 into full scripts with the improve loop
  -> one leaderboard report

Everything is stored in film_brain.sqlite (t_* tables) and every model answer is cached,
so a run cut by the budget, the network or the PC resumes without paying twice.
Method and lessons: docs/09-scenario-tournament.md in the ai-film-methodology repo.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import math
import re
import shutil
import tempfile
from pathlib import Path

from . import config, db, loop, skills
from .llm import BudgetExceeded, LLMError, Session, cfg, count_tokens, model_prices, parse_json

# ---------------------------------------------------------------- settings
EVIDENCE_KINDS = ("bio_fact", "memory", "chapter")      # the only nodes a TRUE claim may cite
CONTEXT_KINDS = EVIDENCE_KINDS + ("concept", "research", "web")
PERSONAS = {
    "juror": config.JUROR,
    "viewer": "an ordinary viewer scrolling short films on a phone at night",
    "dramaturg": "a dramaturg trained on McKee, Truby and Chekhov",
}
# The contest's official themes, from project.json. Check them on the contest's own rules page.
KNOWN_THEMES = config.THEMES


def settings(**over) -> dict:
    s = {
        "writer_model": cfg("TOURNAMENT_WRITER_MODEL", "deepseek/deepseek-v4-pro"),
        "judge_model": cfg("TOURNAMENT_JUDGE_MODEL", "deepseek/deepseek-v4.1-flash-1017"),
        "budget": float(cfg("TOURNAMENT_BUDGET_USD", "3")),
        "finalist_reserve": float(cfg("TOURNAMENT_FINALIST_RESERVE_USD", "0.35")),
        "generations": int(cfg("TOURNAMENT_GENERATIONS", "4")),
        "keep": int(cfg("TOURNAMENT_KEEP", "4")),
        "newcomers": int(cfg("TOURNAMENT_NEWCOMERS", "3")),
        "max_vo_lines": int(cfg("TOURNAMENT_MAX_VO_LINES", "2")),
        "min_seedance": float(cfg("TOURNAMENT_MIN_SEEDANCE", "0.70")),
        "real_faces": cfg("TOURNAMENT_REAL_FACES",
                          config.REAL_FACES),
        "finalist_iterations": int(cfg("TOURNAMENT_FINALIST_ITERATIONS", "2")),
        "prompt_ab": cfg("TOURNAMENT_PROMPT_AB", "1") == "1",
        # headroom: DeepSeek V4 may spend part of the output budget on reasoning; you pay only for tokens used
        "treatment_max_tokens": int(cfg("TOURNAMENT_TREATMENT_MAX_TOKENS", "12000")),
        "gate_repair": cfg("TOURNAMENT_GATE_REPAIR", "1") == "1",
        "stop_after": None,        # "gates": staged start, stop after seeds + gates of generation 1
        "script_max_tokens": int(cfg("TOURNAMENT_SCRIPT_MAX_TOKENS", "14000")),
    }
    s.update({k: v for k, v in over.items() if v is not None})
    return s


SCHEMA = """
CREATE TABLE IF NOT EXISTS t_runs (
    id INTEGER PRIMARY KEY, name TEXT UNIQUE, status TEXT, budget REAL, spent REAL DEFAULT 0,
    config TEXT, note TEXT, created_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS t_candidates (
    id INTEGER PRIMARY KEY, run_id INTEGER, gen INTEGER, code TEXT, origin TEXT,  -- seed|anchor|newcomer|mutation|hybrid|ab
    family TEXT, lineage TEXT, parents TEXT, source_node INTEGER, node_id INTEGER, text TEXT, profile TEXT,
    gate TEXT, gate_reasons TEXT, writer_prompt INTEGER, frozen INTEGER DEFAULT 0, script_node INTEGER,
    created_at TEXT, UNIQUE(run_id, code));
CREATE TABLE IF NOT EXISTS t_members (run_id INTEGER, gen INTEGER, cand INTEGER, PRIMARY KEY(run_id, gen, cand));
CREATE TABLE IF NOT EXISTS t_matches (
    id INTEGER PRIMARY KEY, run_id INTEGER, gen INTEGER, a INTEGER, b INTEGER, persona TEXT, shown_first INTEGER,
    winner INTEGER, confidence REAL, reason TEXT, fix TEXT, kind TEXT DEFAULT 'main',
    UNIQUE(run_id, a, b, persona, shown_first, kind));
CREATE TABLE IF NOT EXISTS t_gens (
    run_id INTEGER, gen INTEGER, status TEXT, cost REAL DEFAULT 0, ratings TEXT, top2 TEXT, note TEXT,
    PRIMARY KEY(run_id, gen));
"""

# ---------------------------------------------------------------- prompts
TREATMENT_V1 = """You are a senior screenwriter and dramaturg developing a 5-7 minute AI-generated short film
for %CONTEST%.
The filmmaker is %FILMMAKER%; you work from their real material, given as MEMORY nodes like [N123].

Non-negotiable:
- Follow the RULES (higher weight = more important; they were learned from earlier judging).
- A claim that something really happened is labelled TRUE and cites the MEMORY id that proves it: TRUE [N45].
  Only memories of kind bio_fact, memory or chapter can prove a TRUE claim. Everything else is STAGED
  (a real thing re-enacted) or INVENTED (fiction). Never present an invented event or person as real.
- Voiceover: at most {max_vo} short lines in the whole film, ideally none. Show, don't tell.
- Real faces only for: {real_faces}. Everyone else is a synthetic, original character.
  Keep these out unless clearly fictionalized: %EXCLUDED%.
- No logos, flags, officials, readable brands or app UIs; on-screen text is added in the edit.
- Give the viewer one burning question by 0:30 and answer it in the climax.

Write a TREATMENT (not a shot list) in exactly this format:

TITLE: ...
LOGLINE: one sentence
AWARD THEME: one theme
VIEWER'S QUESTION: ...
WHY WATCH: "When I watch this, it helps me ___, so I can ___."
WANT / NEED / FLAW: ...
PROFILE: genre=...; protagonist=...; conflict=...; theme=...
RULES APPLIED: R.., R..

## Beat sheet
| time | beat | on screen | value turn | source | generated s | real s | voiceover |
(one row per beat; time as m:ss-m:ss; the last row ends between 5:00 and 7:00; "source" is TRUE [Nid] / STAGED / INVENTED;
generated s + real s = the beat's length; voiceover is the exact line or "-")

## Truth table
| element | label | evidence |
(label is TRUE, STAGED or INVENTED; evidence for TRUE is the [Nid] list)

## Faces
| character | real or synthetic | consent basis |

## Setup and payoff
- ... -> ...

## Final image
...
"""

JUDGE_PROMPT = """You are {persona}.
You will read two 5-7 minute film treatments, X and Y, made from the same filmmaker's real life.
You don't know which is newer or who wrote them. Ignore length and polish; judge the story.
Ask yourself: which film would I still be thinking about tomorrow, and which would I share?
Check the viewer's question, the stakes, the turn of each scene, the climax choice and the final image.
Return ONLY JSON:
{{"winner": "X" | "Y" | "tie", "confidence": 0.5-1.0,
 "decisive_reason": "one plain sentence",
 "fix_for_loser": "the single change that would most improve the loser"}}"""

MUTATE_PROMPT = """Here is a film treatment and what the judges said about it. Keep what won, fix what lost.
Apply the single most important fix fully instead of many small ones. Keep every TRUE claim's [Nid] citation;
never turn an INVENTED or STAGED element into TRUE. Keep the same treatment format and runtime."""

CROSS_PROMPT = """Here are the two highest-rated treatments. Write one new treatment that keeps the stronger
central conflict and viewer question of one, and the strongest set piece, setup/payoff and final image of the other.
It must be a single coherent story with 2-3 characters and 1-2 locations, not a collage. Keep TRUE claims only
where a MEMORY id proves them."""

NEWCOMER_PROMPT = """From these memories that no existing candidate uses, find one true conflict with a present-tense
stake that a stranger at the festival would recognize as their own. Write a treatment that differs from every existing
candidate in at least two of: genre, protagonist, central conflict, award theme."""

GATE_PROMPT = """You are a fact checker and clearance lawyer for a short film made from a real person's life.
You get a TREATMENT and the EVIDENCE memories it cites. Report only real violations:
1. invented_as_real: an element the treatment labels TRUE (or shows as a genuine archival document/photo/video)
   whose CORE fact is not in the cited evidence. Do NOT list:
   - anything labelled STAGED or INVENTED, however dramatized: fiction and re-enactment are allowed;
   - small details around a supported fact (exact wording, a date or number the evidence also gives, camera staging);
   - citation style (one id too many, a figure given as "more than"); anything you judge acceptable.
2. consent: real, recognizable faces of people outside this list: {real_faces}. Synthetic or unrecognizable
   extras and crowds are fine.
3. excluded: any of these shown as real (fictionalized is fine): %EXCLUDED%.
Each item: quote the TRUE element and say in a few words what the evidence lacks.
Return ONLY JSON: {{"invented_as_real": ["..."], "consent": ["..."], "excluded": ["..."]}} (empty lists if clean)."""

LESSON_PROMPT = """These are the judges' decisive reasons from one round of a short-film scenario tournament.
Find up to 3 reasons that recur (at least 2 times, in any wording) and turn each into one general, reusable rule
for writing 5-7 minute films (not specific to one story). Return ONLY JSON:
{"lessons": [{"rule": "...", "count": n}]}"""

EVOLVE_TREATMENT = """You improve system prompts. Below is the current TREATMENT-writer prompt of a screenwriting agent and the
judges' recurring complaints about the treatments it wrote. Rewrite the prompt so the next treatments fix these
weaknesses. Keep every non-negotiable rule, the placeholders {max_vo} and {real_faces}, and the exact output format.
Return ONLY the new prompt text."""

REPAIR_PROMPT = """This treatment was disqualified by the hard rules below. Rewrite it so it passes, changing as little of the
story as possible: relabel unproven claims as STAGED or INVENTED (never invent proof), cut voiceover, fix the runtime
and the generated/real seconds, replace real faces without consent with synthetic characters. Keep the format."""

SCRIPT_TASK = ("Develop this treatment into a full shot-by-shot script for %CONTEST_SHORT% (5-7 min). "
               "Keep the story, the truth labels and every [Nid] citation.")


# ---------------------------------------------------------------- small helpers
def ensure_schema(con):
    con.executescript(SCHEMA)
    if not con.execute("SELECT 1 FROM prompts WHERE name='treatment'").fetchone():
        con.execute("INSERT INTO prompts(name, version, text, active, note, created_at) VALUES ('treatment',1,?,1,'seed',?)",
                    (TREATMENT_V1, db.now()))
    con.commit()


def _ids(text: str) -> list[int]:
    return [int(x) for x in re.findall(r"N(\d+)", text or "")]


def cited_ids(text: str) -> list[int]:
    return list(dict.fromkeys(int(x) for x in re.findall(r"\bN(\d+)\b", text or "")))


def field(text: str, name: str) -> str:
    m = re.search(rf"^\W*{re.escape(name)}\W*:\s*(.+)$", text or "", re.M | re.I)
    return m.group(1).strip() if m else ""


def valid_treatment(text: str) -> bool:
    """A usable treatment has a title and a beat sheet whose rows carry times (not empty or cut off)."""
    beats = _table(text, "Beat sheet")
    return bool(field(text, "TITLE")) and len(beats) >= 3 and any(re.search(r"\d+:\d\d", _col(r, "time")) for r in beats)


def profile_of(text: str) -> dict:
    raw = field(text, "PROFILE")
    out = {}
    for part in raw.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip().lower()] = v.strip().lower()
    return out


def _words(s: str) -> set[str]:
    return set(re.findall(r"\w{4,}", s.lower()))


def profile_distance(p: dict, q: dict) -> int:
    """How many of genre/protagonist/conflict/theme differ (word overlap below half)."""
    n = 0
    for k in ("genre", "protagonist", "conflict", "theme"):
        a, b = _words(p.get(k, "")), _words(q.get(k, ""))
        if not a or not b or len(a & b) / max(1, min(len(a), len(b))) < 0.5:
            n += 1
    return n


def blind(text: str) -> str:
    """What the judges see: no plan letters, lineage, rules or generation markers."""
    t = re.sub(r"(?im)^\W*(PROFILE|RULES APPLIED)\W*:.*$", "", text)
    t = re.sub(r"\bPlan\s+[A-E]\b", "this film", t)
    t = re.sub(r"(?i)\b(generation|gen)\s*\d+\b|\bv2\b|\banchor\b|\bhybrid\b|\bmutation\b", "", t)
    return t.strip()


def _table(text: str, heading: str) -> list[dict]:
    m = re.search(rf"^##\s*{heading}.*?$(.*?)(?=^##\s|\Z)", text or "", re.S | re.M | re.I)
    if not m:
        return []
    rows = [ln.strip() for ln in m.group(1).splitlines() if ln.strip().startswith("|")]
    if len(rows) < 2:
        return []
    split = lambda ln: [c.strip() for c in ln.strip().strip("|").split("|")]
    head = [h.lower() for h in split(rows[0])]
    out = []
    for ln in rows[1:]:
        cells = split(ln)
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        out.append({head[i] if i < len(head) else str(i): (cells[i] if i < len(cells) else "") for i in range(max(len(head), len(cells)))})
    return out


def _col(row: dict, key: str) -> str:
    for k, v in row.items():
        if key in k:
            return v
    return ""


def _secs(s: str) -> float:
    m = re.search(r"\d+(\.\d+)?", s or "")
    return float(m.group(0)) if m else 0.0


# ---------------------------------------------------------------- gates (R8)
def deterministic_gates(con, text: str, st: dict) -> list[str]:
    reasons = []
    beats = _table(text, "Beat sheet")
    if not beats:
        return ["no beat sheet table"]
    ends = []
    for r in beats:
        for a, b in re.findall(r"(\d+):(\d\d)", _col(r, "time"))[-1:]:
            ends.append(int(a) * 60 + int(b))
    end = max(ends) if ends else 0
    if not 300 <= end <= 420:
        reasons.append(f"runtime {end // 60}:{end % 60:02d} is outside 5:00-7:00")
    gen = sum(_secs(_col(r, "generated")) for r in beats)
    real = sum(_secs(_col(r, "real")) for r in beats)
    if gen + real == 0:
        reasons.append("beat sheet gives no generated/real seconds")
    elif gen / (gen + real) < st["min_seedance"]:
        reasons.append(f"only {gen / (gen + real):.0%} Seedance-generated (needs {st['min_seedance']:.0%})")
    # a voiceover cell counts only if it holds words ("-", "–", "—", "none", "n/a" are empty)
    vo = [r for r in beats if re.search(r"\w", _col(r, "voice"))
          and _col(r, "voice").strip().lower().strip(".()") not in ("none", "no", "n/a", "na", "no voiceover", "no vo")]
    if len(vo) > st["max_vo_lines"]:
        reasons.append(f"{len(vo)} voiceover lines (max {st['max_vo_lines']})")
    # TRUE claims must cite source memories, not plans, beats, shots or drafts
    cells = [_col(r, "source") for r in beats] + [
        _col(r, "label") + " " + _col(r, "evidence") for r in _table(text, "Truth table")]
    for c in cells:
        # the label is the cell's first word: "STAGED (based on a TRUE situation)" is not a TRUE claim
        if not re.search(r"\bTRUE\b", c) or re.match(r"\W*(STAGED|INVENTED)\b", c, re.I):
            continue
        ids = _ids(c)
        if not ids:
            reasons.append(f"TRUE claim without a memory id: '{c[:60]}'")
            continue
        for i in ids:
            row = con.execute("SELECT kind FROM nodes WHERE id=?", (i,)).fetchone()
            if not row:
                reasons.append(f"TRUE claim cites N{i}, which does not exist")
            elif row["kind"] not in EVIDENCE_KINDS:
                reasons.append(f"TRUE claim cites N{i}, a {row['kind']} node, not a source memory")
    return list(dict.fromkeys(reasons))


def llm_gates(con, sess, text: str, st: dict) -> list[str]:
    ids = [i for i in cited_ids(text)]
    ev = con.execute(f"SELECT * FROM nodes WHERE id IN ({','.join(map(str, ids)) or 0}) AND kind IN "
                     f"({','.join('?' * len(EVIDENCE_KINDS))})", EVIDENCE_KINDS).fetchall()
    for attempt in range(2):
        res = sess.chat(con, st["judge_model"], [
            {"role": "system", "content": GATE_PROMPT.format(real_faces=st["real_faces"])},
            {"role": "user", "content": f"EVIDENCE:\n{loop.memory_block(ev, 1500)}\n\nTREATMENT:\n{text}"},
        ], json_mode=True, temperature=0, max_tokens=1200, nonce=attempt or None, tag="gate")
        data = parse_json(res["text"])
        if data:
            break
    else:
        return ["truth check returned no answer (will retry on resume)"]
    keep = lambda items: [str(x).strip() for x in items or [] if str(x).strip() and not _self_cleared(str(x))]
    out = [f"invented event presented as real: {x}" for x in keep(data.get("invented_as_real"))]
    out += [f"real face without consent: {x}" for x in keep(data.get("consent"))]
    out += [f"excluded topic shown as real: {x}" for x in keep(data.get("excluded"))]
    return out


def _self_cleared(item: str) -> bool:
    """The checker sometimes lists an item and then clears it itself; such items are not violations."""
    if re.search(r"\b(is|are|seems|this is|so this is) (acceptable|fine|supported)\b", item, re.I):
        return True
    # "labelled INVENTED but dramatized" is allowed fiction; a STAGED thing passed off as a genuine
    # archival photo, document or footage is still a violation
    return bool(re.search(r"\b(labell?ed|presented|marked) (as )?(STAGED|INVENTED)\b", item, re.I)) and not \
        re.search(r"artifact|archiv|genuine|document|photo|footage|clipping", item, re.I)


def run_gates(con, sess, cand, st) -> tuple[str, list[str]]:
    reasons = deterministic_gates(con, cand["text"], st)
    reasons += llm_gates(con, sess, cand["text"], st)
    return ("pass" if not reasons else "fail"), reasons


# ---------------------------------------------------------------- ratings (R7)
def pair_outcomes(matches) -> list[tuple[int, int, float, float]]:
    """Collapse the two orders of one (pair, persona) into one game: (a, b, score_a, confidence).
    If the two orders disagree, it is a tie with low confidence (AE2)."""
    by = {}
    for m in matches:
        by.setdefault((m["a"], m["b"], m["persona"], m["kind"]), []).append(m)
    out = []
    for (a, b, _p, _k), ms in by.items():
        if len(ms) < 2:
            continue
        wins = [m["winner"] for m in ms]
        conf = sum(float(m["confidence"] or 0.5) for m in ms) / len(ms)
        if wins[0] == wins[1] and wins[0] in (a, b):
            out.append((a, b, 1.0 if wins[0] == a else 0.0, conf))
        else:
            out.append((a, b, 0.5, 0.5 if wins[0] != wins[1] else conf))
    return out


def bradley_terry(games, players, iters=200) -> dict[int, float]:
    """Cumulative Bradley-Terry fit (MM algorithm) on an Elo-like scale. Each player gets one virtual
    win and loss against a fixed 1500 reference so ratings stay finite."""
    p = {i: 1.0 for i in players}
    w = {i: 1.0 for i in players}          # virtual win vs reference
    opp = {i: [] for i in players}
    for a, b, sa, _c in games:
        if a in p and b in p:
            w[a] += sa
            w[b] += 1 - sa
            opp[a].append(b)
            opp[b].append(a)
    for _ in range(iters):
        new = {}
        for i in players:
            denom = 2 / (p[i] + 1.0) + sum(1 / (p[i] + p[j]) for j in opp[i])
            new[i] = w[i] / denom
        p = new
    return {i: round(1500 + 400 * math.log10(max(p[i], 1e-9)), 1) for i in players}


def records(games, i) -> tuple[int, int, int]:
    W = T = L = 0
    for a, b, sa, _c in games:
        if i not in (a, b):
            continue
        s = sa if i == a else 1 - sa
        W, T, L = W + (s == 1), T + (s == 0.5), L + (s == 0)
    return W, T, L


def drift_flag(anchor_history: list[float], limit=150.0) -> str | None:
    """AE5: the anchor never changes, so a large rise or fall of its rating means the judges drifted."""
    if len(anchor_history) < 2:
        return None
    d = max(anchor_history) - anchor_history[0]
    d2 = anchor_history[0] - min(anchor_history)
    if d > limit:
        return f"judge drift: the unchanged anchor rose {d:.0f} points across generations"
    if d2 > limit:
        return f"judge drift: the unchanged anchor fell {d2:.0f} points across generations"
    return None


# ---------------------------------------------------------------- the tournament
class Tournament:
    def __init__(self, con, sess: Session, name: str, st: dict, out_dir: Path | None = None, log=print):
        self.con, self.sess, self.st, self.log = con, sess, st, log
        self.out_dir = out_dir or db.ROOT
        sess.reasoning_off.add(st["judge_model"])   # judges/gates answer short JSON; thinking ate the whole answer
        ensure_schema(con)
        loop.seed_prompts(con)
        row = con.execute("SELECT * FROM t_runs WHERE name=?", (name,)).fetchone()
        if not row:
            con.execute("INSERT INTO t_runs(name, status, budget, config, created_at) VALUES (?,?,?,?,?)",
                        (name, "running", st["budget"], db.dumps({k: v for k, v in st.items()}), db.now()))
            con.commit()
            row = con.execute("SELECT * FROM t_runs WHERE name=?", (name,)).fetchone()
        self.run = row
        self.rid = row["id"]
        self.name = name
        self.spent_before = float(row["spent"] or 0)
        self.stop_reason = None
        self.paused = False
        self.cost_at_gates = None

    # ---- bookkeeping
    def spent(self) -> float:
        return self.spent_before + self.sess.spent

    def _save_spend(self):
        self.con.execute("UPDATE t_runs SET spent=? WHERE id=?", (round(self.spent(), 4), self.rid))
        self.con.commit()

    def cand(self, cid):
        return self.con.execute("SELECT * FROM t_candidates WHERE id=?", (cid,)).fetchone()

    def members(self, gen):
        return [self.cand(r["cand"]) for r in self.con.execute(
            "SELECT cand FROM t_members WHERE run_id=? AND gen=? ORDER BY cand", (self.rid, gen))]

    def all_cands(self):
        return self.con.execute("SELECT * FROM t_candidates WHERE run_id=? AND origin != 'ab' ORDER BY id", (self.rid,)).fetchall()

    def add_member(self, gen, cid):
        if not cid:
            return
        self.con.execute("INSERT OR IGNORE INTO t_members VALUES (?,?,?)", (self.rid, gen, cid))
        self.con.commit()

    def games(self, kind="main"):
        ms = self.con.execute("SELECT * FROM t_matches WHERE run_id=? AND kind=?", (self.rid, kind)).fetchall()
        return pair_outcomes(ms)

    def ratings(self, gen=None):
        ids = [c["id"] for c in (self.members(gen) if gen else self.all_cands())]
        allids = [c["id"] for c in self.all_cands()]
        r = bradley_terry(self.games(), allids)
        return {i: r[i] for i in ids}

    # ---- writing
    def writer_prompt(self, candidate_prompt=None):
        p = candidate_prompt or loop.active_prompt(self.con, "treatment")
        return p, p["text"].replace("{max_vo}", str(self.st["max_vo_lines"])).replace("{real_faces}", self.st["real_faces"])

    def context(self, seed_text: str, extra_ids=()):
        ctx, have = [], set()
        # 1) the proving memory for each claim the seed calls true ("TRUE: a, b, c" lists and TRUE-labelled cells)
        claims = []
        for seg in re.findall(r"TRUE\s*[:|]\s*(.+?)(?:INVENTED|STAGED|\n|$)", seed_text):
            claims += [c for c in re.split(r"[,;]|\s\|\s", seg) if len(c.strip()) > 8]
        for c in claims[:20]:
            for r in db.search(self.con, c, limit=2, kinds=list(EVIDENCE_KINDS)):
                if r["id"] not in have:
                    ctx.append(r)
                    have.add(r["id"])
        # 2) spreading activation over the synapses
        for n in loop.retrieve(self.con, seed_text[:1500], None, k_facts=60):
            if n["kind"] in CONTEXT_KINDS and n["id"] not in have and len(ctx) < 34:
                ctx.append(n)
                have.add(n["id"])
        # 3) full-text search reads only ~24 words per query, so search the whole seed in chunks
        for k in range(0, min(len(seed_text), 6000), 500):
            for r in db.search(self.con, seed_text[k:k + 500], limit=4, kinds=list(EVIDENCE_KINDS)):
                if r["id"] not in have and len(ctx) < 56:
                    ctx.append(r)
                    have.add(r["id"])
        extra = [i for i in extra_ids if i not in have]
        if extra:
            ctx += self.con.execute(f"SELECT * FROM nodes WHERE id IN ({','.join(map(str, extra))}) AND kind IN "
                                    f"({','.join('?' * len(CONTEXT_KINDS))})", CONTEXT_KINDS).fetchall()
        return ctx

    def write_treatment(self, instruction: str, material: str, ctx, prompt_row=None, nonce=None) -> tuple[str, int]:
        prow, ptext = self.writer_prompt(prompt_row)
        craft, _ = skills.block("script", "writer")
        rules = loop.top_rules(self.con)
        user = (f"TASK: {instruction}\n\nRULES:\n{loop.rules_block(rules)}\n\nMEMORY:\n{loop.memory_block(ctx)}"
                f"\n\n{material}")
        for attempt in range(2):
            res = self.sess.chat(self.con, self.st["writer_model"], [
                {"role": "system", "content": ptext + craft},
                {"role": "user", "content": user},
            ], temperature=0.7, max_tokens=self.st["treatment_max_tokens"],
                nonce=nonce if not attempt else f"{nonce}-retry", tag="treatment",
                accept=lambda t: valid_treatment(t.strip()))
            text = res["text"].strip()
            if valid_treatment(text):
                return text, prow["id"]
        self.log("  writer returned no usable treatment twice; skipped (a resume retries it)")
        return "", prow["id"]

    def store(self, gen, code, origin, family, lineage, parents, text, prompt_id, source_node=None, frozen=0) -> int:
        from .ingest import tag_text
        nid = db.add_node(self.con, None, "treatment", f"Treatment {self.name}/{code}: {field(text, 'TITLE')[:60]}",
                          text, db.now()[:10], tag_text(text), "plan", f"tournament {self.name}")
        for cid in cited_ids(text):
            if self.con.execute("SELECT 1 FROM nodes WHERE id=?", (cid,)).fetchone():
                db.add_edge(self.con, cid, nid, "used_in", 0.5, "cited in treatment", "llm")
        if source_node:
            db.add_edge(self.con, nid, source_node, "derived_from", 0.8, created_by="llm")
        cur = self.con.execute(
            "INSERT INTO t_candidates(run_id, gen, code, origin, family, lineage, parents, source_node, node_id, text,"
            " profile, writer_prompt, frozen, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (self.rid, gen, code, origin, family, lineage, db.dumps(parents), source_node, nid, text,
             db.dumps(profile_of(text)), prompt_id, frozen, db.now()))
        self.con.commit()
        d = self.out_dir / "drafts" / "tournament" / self.name
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{code}.md").write_text(text, encoding="utf8")
        return cur.lastrowid

    def existing(self, code):
        return self.con.execute("SELECT * FROM t_candidates WHERE run_id=? AND code=?", (self.rid, code)).fetchone()

    # ---- seeds (R1)
    def seed(self):
        plans = self.con.execute("SELECT * FROM nodes WHERE kind='plan' ORDER BY id").fetchall()
        for p in plans:
            m = re.search(r"Plan\s+([A-Z])", p["title"] or "")
            letter = m.group(1) if m else str(p["id"])
            code = f"plan{letter}"
            c = self.existing(code)
            if not c:
                ctx = self.context(p["body"])
                text, pid = self.write_treatment(
                    "Develop this scenario plan into the treatment format. Keep its story; replace vague truth claims "
                    "with TRUE [Nid] where a MEMORY proves them, otherwise label them STAGED or INVENTED.",
                    f"SCENARIO PLAN:\n{p['body']}", ctx)
                if not text:
                    continue
                cid = self.store(1, code, "seed", code, f"Plan {letter}", [], text, pid, p["id"])
                self.log(f"  seed {code}: {field(text, 'TITLE')[:60]}")
            else:
                cid = c["id"]
            self.add_member(1, cid)
        # the anchor = your existing script, converted once, then frozen (never mutated): a fixed benchmark
        c = self.existing("anchor")
        if not c:
            shots = self.con.execute("SELECT * FROM nodes WHERE doc_id=(SELECT id FROM docs WHERE path LIKE ?)"
                                     " ORDER BY id", (config.ANCHOR_DOC,)).fetchall()
            if shots:
                body = "\n\n".join(f"{s['title']}\n{s['body']}" for s in shots)[:30000]
                ctx = self.context(body)
                text, pid = self.write_treatment(
                    "Summarize this existing production script into the treatment format WITHOUT changing its story, "
                    "structure or ending. Do not improve it; report it faithfully.", f"EXISTING SCRIPT (v2):\n{body}", ctx)
                if text:
                    cid = self.store(1, "anchor", "anchor", "anchor", "existing script (fixed benchmark)", [], text, pid,
                                     shots[0]["id"], frozen=1)
                    self.add_member(1, cid)
        else:
            self.add_member(1, c["id"])
        for k in range(1, self.st["newcomers"] + 1):
            self.newcomer(1, f"new1-{k}")

    def unused_memories(self, n=24, slice_no=0):
        used = set()
        for c in self.all_cands():
            used.update(cited_ids(c["text"]))
        rows = self.con.execute(f"""
            SELECT n.*, COALESCE((SELECT SUM(weight) FROM edges e WHERE e.src=n.id OR e.dst=n.id), 0) AS strength
            FROM nodes n WHERE n.kind IN ({','.join('?' * len(EVIDENCE_KINDS))})
            ORDER BY strength DESC""", EVIDENCE_KINDS).fetchall()
        free = [r for r in rows if r["id"] not in used]
        start = (slice_no * n) % max(1, len(free))
        return (free[start:] + free[:start])[:n]

    def newcomer(self, gen, code):
        c = self.existing(code)
        if c:
            self.add_member(gen, c["id"])
            return c["id"]
        made = self.con.execute("SELECT COUNT(*) FROM t_candidates WHERE run_id=? AND origin='newcomer'", (self.rid,)).fetchone()[0]
        mem = self.unused_memories(slice_no=made)
        if not mem:
            return None
        others = [json.loads(x["profile"] or "{}") for x in self.all_cands()]
        listing = "\n".join(f"- {field(x['text'], 'TITLE')}: {field(x['text'], 'PROFILE')}" for x in self.all_cands())
        for attempt in range(2):
            text, pid = self.write_treatment(
                NEWCOMER_PROMPT, f"EXISTING CANDIDATES (differ from all of them):\n{listing or '-'}",
                list(mem) + self.context(" ".join(m["title"] or "" for m in mem[:10]))[:12], nonce=f"{code}-{attempt}")
            prof = profile_of(text)
            near = [o for o in others if o and profile_distance(prof, o) < 2]
            if text and not near:
                break
        if not text:
            return None
        cid = self.store(gen, code, "newcomer", code, "newcomer from unused memories", [], text, pid)
        if near:
            self.con.execute("UPDATE t_candidates SET gate='fail', gate_reasons=? WHERE id=?",
                             (db.dumps(["near-duplicate of an existing candidate (R4)"]), cid))
            self.con.commit()
        self.add_member(gen, cid)
        self.log(f"  newcomer {code}: {field(text, 'TITLE')[:60]}" + ("  (near-duplicate, rejected)" if near else ""))
        return cid

    # ---- gates
    def gate_all(self, gen):
        for c in self.members(gen):
            if c["gate"]:
                continue
            g, reasons = run_gates(self.con, self.sess, c, self.st)
            if reasons and reasons[-1].startswith("truth check returned no answer"):
                continue      # leave ungated so a resume retries it
            self.con.execute("UPDATE t_candidates SET gate=?, gate_reasons=? WHERE id=?", (g, db.dumps(reasons), c["id"]))
            self.con.commit()
            if g == "fail":
                self.log(f"  gate FAIL {c['code']}: {reasons[0]}")
                if self.st.get("gate_repair", True) and c["origin"] not in ("anchor", "ab") and not c["code"].endswith("-fix"):
                    self.repair(gen, self.cand(c["id"]), reasons)

    def repair(self, gen, c, reasons):
        code = f"{c['code']}-fix"
        r = self.existing(code)
        if not r:
            ctx = self.context(c["text"], cited_ids(c["text"]))
            text, pid = self.write_treatment(
                REPAIR_PROMPT, f"TREATMENT:\n{c['text']}\n\nWHY IT WAS DISQUALIFIED:\n- " + "\n- ".join(reasons), ctx, nonce=gen)
            if not text:
                return
            rid = self.store(gen, code, c["origin"], c["family"], f"{c['lineage']} → repaired", [c["id"]], text, pid, c["node_id"])
        else:
            rid = r["id"]
        self.con.execute("DELETE FROM t_members WHERE run_id=? AND gen=? AND cand=?", (self.rid, gen, c["id"]))
        self.add_member(gen, rid)
        rc = self.cand(rid)
        if not rc["gate"]:
            g, rs = run_gates(self.con, self.sess, rc, self.st)
            if not (rs and rs[-1].startswith("truth check returned no answer")):
                self.con.execute("UPDATE t_candidates SET gate=?, gate_reasons=? WHERE id=?", (g, db.dumps(rs), rid))
                self.con.commit()
                self.log(f"  repaired {code}: gate {g}")

    def eligible(self, gen):
        return [c for c in self.members(gen) if c["gate"] == "pass" or c["origin"] == "anchor"]

    # ---- judging (R5, R6)
    def judge_pair(self, gen, a, b, kind="main"):
        a, b = (a, b) if a["id"] < b["id"] else (b, a)
        for persona, desc in PERSONAS.items():
            for first, second in ((a, b), (b, a)):
                if self.con.execute("SELECT 1 FROM t_matches WHERE run_id=? AND a=? AND b=? AND persona=? AND shown_first=? AND kind=?",
                                    (self.rid, a["id"], b["id"], persona, first["id"], kind)).fetchone():
                    continue
                data = {}
                for attempt in range(2):
                    res = self.sess.chat(self.con, self.st["judge_model"], [
                        {"role": "system", "content": JUDGE_PROMPT.format(persona=desc)},
                        {"role": "user", "content": f"TREATMENT X:\n{blind(first['text'])}\n\n---\n\nTREATMENT Y:\n{blind(second['text'])}"},
                    ], json_mode=True, temperature=0, max_tokens=400, nonce=attempt or None, tag="judge")
                    data = parse_json(res["text"])
                    if str(data.get("winner", "")).strip().upper() in ("X", "Y", "TIE"):
                        break
                else:
                    continue      # no usable verdict: leave it unjudged so a resume retries it
                w = str(data.get("winner", "tie")).strip().upper()
                winner = first["id"] if w == "X" else second["id"] if w == "Y" else 0
                try:
                    conf = min(1.0, max(0.5, float(data.get("confidence", 0.5))))
                except (TypeError, ValueError):
                    conf = 0.5
                self.con.execute(
                    "INSERT OR IGNORE INTO t_matches(run_id, gen, a, b, persona, shown_first, winner, confidence, reason, fix, kind)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (self.rid, gen, a["id"], b["id"], persona, first["id"], winner, conf,
                     str(data.get("decisive_reason", ""))[:500], str(data.get("fix_for_loser", ""))[:500], kind))
                self.con.commit()

    def judge_generation(self, gen):
        el = self.eligible(gen)
        for i, a in enumerate(el):
            for b in el[i + 1:]:
                self.judge_pair(gen, a, b)
        self._save_spend()

    def feedback(self, cid, kind="main"):
        """Reasons it won and fixes it was given when it lost."""
        ms = self.con.execute("SELECT * FROM t_matches WHERE run_id=? AND kind=? AND (a=? OR b=?) ORDER BY gen DESC, confidence DESC",
                              (self.rid, kind, cid, cid)).fetchall()
        won = [m["reason"] for m in ms if m["winner"] == cid and m["reason"]]
        fixes = [m["fix"] for m in ms if m["winner"] not in (cid, 0) and m["fix"]]
        return won, fixes

    # ---- evolution (R9-R11)
    def rank(self, gen, include_anchor=False):
        r = self.ratings(gen)
        el = [c for c in self.eligible(gen) if include_anchor or c["origin"] != "anchor"]
        return sorted(el, key=lambda c: -r.get(c["id"], 0))

    def mutate(self, gen, parent, prompt_row=None, code=None):
        code = code or f"g{gen}-m{parent['id']}-{parent['family']}"
        c = self.existing(code)
        if c:
            return c["id"]
        won, fixes = self.feedback(parent["id"])
        notes = ("WHAT WON (keep):\n- " + "\n- ".join(won[:6] or ["-"]) +
                 "\n\nJUDGES' FIXES (apply the most important one fully):\n- " + "\n- ".join(fixes[:8] or ["-"]))
        ctx = self.context(parent["text"], cited_ids(parent["text"]))
        # nonce=gen: mutating the same survivor again in a later generation must be a fresh attempt, not the cached one
        text, pid = self.write_treatment(MUTATE_PROMPT, f"TREATMENT:\n{parent['text']}\n\n{notes}", ctx, prompt_row, nonce=gen)
        if not text:
            return None
        return self.store(gen, code, "mutation" if not prompt_row else "ab", parent["family"],
                          f"{parent['lineage']} → fix(g{gen})", [parent["id"]], text, pid, parent["node_id"])

    def crossover(self, gen, a, b):
        code = f"g{gen}-x{a['id']}x{b['id']}"
        c = self.existing(code)
        if c:
            return c["id"]
        ctx = self.context(a["text"][:800] + b["text"][:800], cited_ids(a["text"]) + cited_ids(b["text"]))
        text, pid = self.write_treatment(CROSS_PROMPT, f"TREATMENT 1:\n{a['text']}\n\nTREATMENT 2:\n{b['text']}", ctx, nonce=gen)
        if not text:
            return None
        return self.store(gen, code, "hybrid", f"{a['family']}×{b['family']}",
                          f"hybrid({a['lineage']} × {b['lineage']})", [a["id"], b["id"]], text, pid)

    def top_families(self, gen, k):
        out, seen = [], set()
        for c in self.rank(gen):
            if c["family"] not in seen:
                out.append(c)
                seen.add(c["family"])
            if len(out) >= k:
                break
        return out

    def next_generation(self, gen):
        prev = gen - 1
        top = self.top_families(prev, self.st["keep"])
        anchor = [c for c in self.members(prev) if c["origin"] == "anchor"]
        for c in top + anchor:
            self.add_member(gen, c["id"])          # survivors stay unchanged, so a bad fix can't regress the leader
        cand_prompt = self.maybe_new_prompt(gen, top)
        for c in top:
            mid = self.mutate(gen, c)
            if cand_prompt:
                mid = self.prompt_ab(gen, c, mid, cand_prompt)
            self.add_member(gen, mid)
        if len(top) >= 2:
            # cross the leader with the best partner it was not crossed with before (no repeat hybrids)
            done = {tuple(sorted(json.loads(c["parents"] or "[]"))) for c in self.all_cands() if c["origin"] == "hybrid"}
            partner = next((b for b in top[1:] if tuple(sorted((top[0]["id"], b["id"]))) not in done), top[1])
            self.add_member(gen, self.crossover(gen, top[0], partner))
        self.newcomer(gen, f"new{gen}-1")

    def maybe_new_prompt(self, gen, top):
        """R11: try a new treatment prompt once, when the leader did not change for a generation."""
        if not self.st["prompt_ab"] or gen < 3 or len(top) < 2:
            return None
        tops = [json.loads(r["top2"] or "[]") for r in self.con.execute(
            "SELECT top2 FROM t_gens WHERE run_id=? AND gen<? ORDER BY gen", (self.rid, gen))]
        if len(tops) < 2 or tops[-1][:1] != tops[-2][:1]:
            return None
        existing = self.con.execute("SELECT * FROM prompts WHERE name='treatment' AND note LIKE ?", (f"%:{self.name}",)).fetchone()
        if existing:
            return existing if existing["note"] == f"candidate:{self.name}" else None
        cur = loop.active_prompt(self.con, "treatment")
        fixes = [m["fix"] for m in self.con.execute("SELECT fix FROM t_matches WHERE run_id=? AND fix != '' ORDER BY confidence DESC LIMIT 20", (self.rid,))]
        res = self.sess.chat(self.con, self.st["writer_model"], [
            {"role": "system", "content": EVOLVE_TREATMENT},
            {"role": "user", "content": f"CURRENT PROMPT:\n{cur['text']}\n\nCOMPLAINTS:\n- " + "\n- ".join(fixes)},
        ], temperature=0.4, max_tokens=3000, tag="evolve")
        text = res["text"].strip()
        if len(text) < 400 or "{real_faces}" not in text:
            return None
        v = self.con.execute("SELECT MAX(version) FROM prompts WHERE name='treatment'").fetchone()[0] + 1
        pid = self.con.execute("INSERT INTO prompts(name, version, text, parent, active, note, created_at) VALUES ('treatment',?,?,?,0,?,?)",
                               (v, text, cur["id"], f"candidate:{self.name}", db.now())).lastrowid
        self.con.commit()
        self.log(f"  new treatment prompt v{v}: A/B on the same survivors")
        return self.con.execute("SELECT * FROM prompts WHERE id=?", (pid,)).fetchone()

    def prompt_ab(self, gen, parent, old_mid, cand_prompt):
        new_mid = self.mutate(gen, parent, cand_prompt, code=f"g{gen}-ab{parent['id']}-{parent['family']}")
        if not old_mid or not new_mid:
            return old_mid
        old, new = self.cand(old_mid), self.cand(new_mid)
        for c in (old, new):
            if not c["gate"]:
                g, rs = run_gates(self.con, self.sess, c, self.st)
                self.con.execute("UPDATE t_candidates SET gate=?, gate_reasons=? WHERE id=?", (g, db.dumps(rs), c["id"]))
        self.judge_pair(gen, old, new, kind="ab")
        return old_mid   # the population keeps the old-prompt version; decide_prompt() settles the prompt

    def decide_prompt(self):
        cand = self.con.execute("SELECT * FROM prompts WHERE name='treatment' AND note=?", (f"candidate:{self.name}",)).fetchone()
        if not cand:
            return None
        new_ids = {c["id"] for c in self.con.execute("SELECT id FROM t_candidates WHERE run_id=? AND writer_prompt=? AND origin='ab'",
                                                      (self.rid, cand["id"]))}
        new_w = old_w = 0.0
        for a, b, sa, _c in self.games("ab"):
            if a in new_ids:
                new_w, old_w = new_w + sa, old_w + 1 - sa
            elif b in new_ids:
                new_w, old_w = new_w + 1 - sa, old_w + sa
        if new_w + old_w == 0:
            return None
        if new_w > old_w:
            self.con.execute("UPDATE prompts SET active=0 WHERE name='treatment'")
            self.con.execute("UPDATE prompts SET active=1, note=? WHERE id=?", (f"promoted:{self.name}", cand["id"]))
            verdict = f"treatment prompt v{cand['version']} promoted ({new_w:.1f} vs {old_w:.1f} wins on the same survivors)"
        else:
            self.con.execute("UPDATE prompts SET note=? WHERE id=?", (f"rejected:{self.name}", cand["id"]))
            verdict = f"treatment prompt v{cand['version']} rejected ({new_w:.1f} vs {old_w:.1f} wins); the old prompt stays"
        self.con.commit()
        self.log("  " + verdict)
        return verdict

    # ---- learning (R10)
    def learn(self, gen):
        reasons = [m["reason"] for m in self.con.execute(
            "SELECT reason FROM t_matches WHERE run_id=? AND gen=? AND kind='main' AND reason != ''", (self.rid, gen))]
        added = []
        if len(reasons) >= 4:
            res = self.sess.chat(self.con, self.st["judge_model"], [
                {"role": "system", "content": LESSON_PROMPT},
                {"role": "user", "content": "\n".join(f"- {r}" for r in reasons[:150])},
            ], json_mode=True, temperature=0, max_tokens=800, tag="lessons")
            for l in (parse_json(res["text"]).get("lessons") or [])[:3]:
                rule = str(l.get("rule", "") if isinstance(l, dict) else l).strip()
                if len(rule) < 15:
                    continue
                if any(loop._overlap(r["text"], rule) > 0.6 for r in self.con.execute("SELECT text FROM rules")):
                    continue
                self.con.execute("INSERT OR IGNORE INTO rules(text, source, weight, created_at) VALUES (?,?,?,?)",
                                 (rule, "lesson", 1.1, db.now()))
                lid = db.add_node(self.con, None, "lesson", rule[:80], rule, db.now()[:10], "", "opinion",
                                  f"tournament {self.name} gen {gen} judges")
                added.append(rule)
                ranked = self.rank(gen)
                if ranked:
                    db.add_edge(self.con, lid, ranked[0]["node_id"], "derived_from", 0.5, created_by="llm")
        ranked = self.rank(gen)
        k = self.st["keep"]
        for i, c in enumerate(ranked):
            win = i < k
            for rid in _ids(field(c["text"], "RULES APPLIED").replace("R", "N")):
                self.con.execute("UPDATE rules SET uses=uses+1, wins=wins+?, weight=MIN(3, weight+?) WHERE id=?",
                                 (1 if win else 0, 0.05 if win else 0, rid))
            if win:
                ev = [i2 for i2 in cited_ids(c["text"]) if self.con.execute(
                    "SELECT 1 FROM nodes WHERE id=? AND kind IN ('bio_fact','memory','chapter')", (i2,)).fetchone()]
                db.hebbian_update(self.con, ev + [c["node_id"]], 0.5)
        self.con.commit()
        return added

    # ---- one generation
    def finish_gen(self, gen, status, note=""):
        r = self.ratings(gen)
        top2 = [c["family"] for c in self.top_families(gen, 2)]
        cost = self.spent() - sum(x["cost"] or 0 for x in self.con.execute(
            "SELECT cost FROM t_gens WHERE run_id=? AND gen<?", (self.rid, gen)))
        self.con.execute("INSERT OR REPLACE INTO t_gens(run_id, gen, status, cost, ratings, top2, note) VALUES (?,?,?,?,?,?,?)",
                         (self.rid, gen, status, round(cost, 4), db.dumps(r), db.dumps(top2), note))
        self._save_spend()

    def gen_done(self, gen):
        row = self.con.execute("SELECT status FROM t_gens WHERE run_id=? AND gen=?", (self.rid, gen)).fetchone()
        return row and row["status"] == "done"

    def stable(self, gen) -> bool:
        tops = [json.loads(r["top2"]) for r in self.con.execute(
            "SELECT top2 FROM t_gens WHERE run_id=? AND gen<=? AND status='done' ORDER BY gen", (self.rid, gen))]
        return len(tops) >= 2 and tops[-1] == tops[-2] and len(tops[-1]) == 2

    def run_generations(self):
        cap = self.st["budget"] - self.st["finalist_reserve"]
        self.sess.max_usd = max(0.0, cap - self.spent_before)
        gen = 1
        try:
            for gen in range(1, self.st["generations"] + 1):
                if self.gen_done(gen):
                    if self.stable(gen):
                        self.stop_reason = f"top two unchanged for 2 generations (gen {gen})"
                        break
                    continue
                self.log(f"\n== generation {gen} ==")
                if gen == 1:
                    self.seed()
                else:
                    self.next_generation(gen)
                self.gate_all(gen)
                if gen == 1:
                    self.cost_at_gates = self.spent()
                if self.st.get("stop_after") == "gates":
                    self.stop_reason = "stopped after seeds and gates (staged start); run --go again to continue"
                    self.paused = True
                    self._save_spend()
                    return
                self.judge_generation(gen)
                added = self.learn(gen)
                self.finish_gen(gen, "done", f"{len(added)} new lessons")
                r = self.ratings(gen)
                for c in self.rank(gen, include_anchor=True)[:6]:
                    self.log(f"  {r[c['id']]:7.1f}  {c['code']:<22} {field(c['text'], 'TITLE')[:50]}")
                self.log(f"  spent so far ${self.spent():.3f}")
                if self.st.get("early_stop", True) and self.stable(gen):
                    self.stop_reason = f"top two unchanged for 2 generations (gen {gen})"
                    break
            else:
                self.stop_reason = f"reached {self.st['generations']} generations"
        except BudgetExceeded:
            self.finish_gen(gen, "partial", "cut by budget")
            self.stop_reason = f"cut by budget during generation {gen}"
            self.log(f"  budget reached in generation {gen}; using what is finished")
        self.decide_prompt()

    # ---- finalists (R13)
    def finalists(self):
        done = self.con.execute("SELECT MAX(gen) FROM t_gens WHERE run_id=? AND status='done'", (self.rid,)).fetchone()[0]
        last = done or self.last_gen()
        if not last:
            return []
        top = self.top_families(last, 2)
        self.sess.max_usd = max(0.0, self.st["budget"] - self.spent_before)
        for c in top:
            if c["script_node"]:
                continue
            node = self.con.execute("SELECT * FROM nodes WHERE id=?", (c["node_id"],)).fetchone()
            # pick the best script of THIS pass only: older (e.g. off-story) scripts of the same plan don't count
            first_run = self.con.execute("SELECT COALESCE(MAX(id), 0) FROM runs").fetchone()[0]
            cut = False
            try:
                loop.improve(SCRIPT_TASK, iterations=self.st["finalist_iterations"], web=False, con=self.con, sess=self.sess,
                             plan_obj=node, writer_model=self.st["writer_model"], critic_model=self.st["judge_model"],
                             max_tokens=self.st["script_max_tokens"])
            except BudgetExceeded:
                cut = True
                self.stop_reason = (self.stop_reason or "") + "; finalist scripts cut by budget"
            best = self.con.execute("SELECT draft_node FROM runs WHERE plan_node=? AND id>? ORDER BY total DESC, id DESC LIMIT 1",
                                    (c["node_id"], first_run)).fetchone()
            if best and best["draft_node"]:
                self.con.execute("UPDATE t_candidates SET script_node=? WHERE id=?", (best["draft_node"], c["id"]))
                self.con.commit()
            if cut:
                break
        self._save_spend()
        return [self.cand(c["id"]) for c in top]

    def last_gen(self):
        row = self.con.execute("SELECT MAX(gen) FROM t_gens WHERE run_id=?", (self.rid,)).fetchone()
        return row[0]

    # ---- everything
    def run_all(self):
        try:
            self.run_generations()
            if self.paused:
                status = "paused"
            else:
                self.finalists()
                status = "cut_by_budget" if "budget" in (self.stop_reason or "") else "done"
        except LLMError as e:
            self.stop_reason = f"stopped by an API/network error: {e}"
            status = "interrupted"
        self.con.execute("UPDATE t_runs SET status=?, note=?, finished_at=? WHERE id=?",
                         (status, self.stop_reason, db.now(), self.rid))
        self._save_spend()
        path = self.report()
        self.log(f"\nreport: {path}")
        return path

    # ---- report (R14)
    def report(self) -> Path:
        con, st = self.con, self.st
        last = self.last_gen() or 1
        games = self.games()
        allr = self.ratings()
        cands = self.all_cands()
        anchor = next((c for c in cands if c["origin"] == "anchor"), None)
        gens = con.execute("SELECT * FROM t_gens WHERE run_id=? ORDER BY gen", (self.rid,)).fetchall()
        anchor_hist = [json.loads(g["ratings"]).get(str(anchor["id"])) for g in gens] if anchor else []
        anchor_hist = [x for x in anchor_hist if x is not None]
        drift = drift_flag(anchor_hist)
        run = con.execute("SELECT * FROM t_runs WHERE id=?", (self.rid,)).fetchone()
        ranked = sorted([c for c in cands if c["gate"] == "pass" or c["origin"] == "anchor"], key=lambda c: -allr.get(c["id"], 0))
        failed = [c for c in cands if c["gate"] == "fail"]
        L = [f"# Scenario tournament report: {self.name}", ""]
        L += [f"- Status: **{run['status']}**. {self.stop_reason or run['note'] or ''}",
              f"- Spent: ${self.spent():.2f} of the ${st['budget']:.2f} cap. Writer `{st['writer_model']}`, judges `{st['judge_model']}`.",
              f"- Generations finished: {sum(1 for g in gens if g['status'] == 'done')}; candidates: {len(cands)}; "
              f"judged games: {len(games)} (3 personas, each pair judged twice with the order swapped).",
              f"- Voiceover allowed: up to {st['max_vo_lines']} lines. Real faces allowed: {st['real_faces']}.",
              "- Award themes (from project.json; check them against the official rules, they are not verified here): " + ", ".join(KNOWN_THEMES)
              + ". The theme is not a gate.", ""]
        if drift:
            L += [f"> ⚠ {drift}. Treat small rating gaps with caution.", ""]
        if anchor and not games:
            L += ["No pairwise judging yet, so there is no ranking: the order below means nothing.", ""]
        elif anchor:
            beat = [c for c in ranked if c["origin"] != "anchor" and allr[c["id"]] > allr[anchor["id"]]]
            L += [("**Nothing beat the anchor.**" if not beat else
                   f"**{len(beat)} candidates beat the anchor** ({allr[anchor['id']]:.0f})."), ""]
        L += ["## Leaderboard", "", "| # | rating | W-T-L | gate | title | logline | lineage |", "|---|---|---|---|---|---|---|"]
        for i, c in enumerate(ranked, 1):
            W, T, Lo = records(games, c["id"])
            g = "benchmark" if c["origin"] == "anchor" else c["gate"]
            L.append(f"| {i} | {allr[c['id']]:.0f} | {W}-{T}-{Lo} | {g} | {field(c['text'], 'TITLE')[:40]} | "
                     f"{field(c['text'], 'LOGLINE')[:160].replace('|', '/')} | {c['lineage']} |")
        L += ["", "## Why they won or lost (top 6)", ""]
        for c in ranked[:6]:
            won, fixes = self.feedback(c["id"])
            L += [f"### {field(c['text'], 'TITLE') or c['code']} ({allr[c['id']]:.0f})",
                  f"- Theme: {field(c['text'], 'AWARD THEME')}. Viewer's question: {field(c['text'], 'VIEWER' + chr(39) + 'S QUESTION')}",
                  *[f"- Won because: {w}" for w in won[:3]],
                  *[f"- Best fix: {f}" for f in fixes[:1]],
                  f"- File: `drafts/tournament/{self.name}/{c['code']}.md`", ""]
        if failed:
            L += ["## Disqualified by hard gates", ""]
            for c in failed:
                L.append(f"- {c['code']} ({field(c['text'], 'TITLE')[:50]}): " + "; ".join(json.loads(c["gate_reasons"] or "[]")[:3]))
            L.append("")
        L += ["## Cost per generation", "", "| gen | status | cost | top two | note |", "|---|---|---|---|---|"]
        for g in gens:
            L.append(f"| {g['gen']} | {g['status']} | ${g['cost'] or 0:.3f} | {', '.join(json.loads(g['top2'] or '[]'))} | {g['note'] or ''} |")
        if anchor_hist:
            L += ["", "Anchor rating by generation: " + " → ".join(f"{x:.0f}" for x in anchor_hist)]
        lessons = con.execute("SELECT body FROM nodes WHERE kind='lesson' AND source_ref LIKE ?", (f"tournament {self.name}%",)).fetchall()
        prompt_note = con.execute("SELECT version, note FROM prompts WHERE name='treatment' AND note LIKE ?"
                                  " ORDER BY version DESC LIMIT 1", (f"%:{self.name}",)).fetchone()
        L += ["", "## What the agent learned", ""]
        L += [f"- New rule: {l['body']}" for l in lessons] or ["- No recurring judge reasons became rules."]
        if prompt_note:
            L.append(f"- Treatment prompt v{prompt_note['version']}: {prompt_note['note']}")
        L += ["", "## Finalist scripts", ""]
        fins = [c for c in cands if c["script_node"]]
        if not fins:
            L.append("Not written yet (the run stopped before the finalist stage).")
        for c in fins:
            d = con.execute("SELECT body FROM nodes WHERE id=?", (c["script_node"],)).fetchone()
            sc = con.execute("SELECT scores FROM runs WHERE draft_node=?", (c["script_node"],)).fetchone()
            tv = (json.loads(sc["scores"]).get("truth_violations") or []) if sc and sc["scores"] else []
            L += [f"### {field(c['text'], 'TITLE')}", f"File: `drafts/draft_{c['script_node']:05d}.md`",
                  "Truth check of the script: " + ("; ".join(map(str, tv)) if tv else "no violations reported by the critic"), "",
                  "<details><summary>Full script</summary>", "", d["body"] if d else "", "", "</details>", ""]
        L += ["", "Next step: pick one film. Then run the storyboard only for it:",
              "`python agent.py improve --stage storyboard --plan <script draft id> \"Storyboard with Seedance prompts\"`"]
        path = self.out_dir / f"tournament_report_{self.name}.md"
        path.write_text("\n".join(L), encoding="utf8")
        return path


# ---------------------------------------------------------------- dry-run estimate (R15)
FAKE_TITLES = ["The Last Ticket", "Snow on the Saplings", "Night Fare", "The Drawing", "Save File", "First Word",
               "Crossing", "Root System", "Low Battery", "Two Suitcases", "The Long Way Up", "Arrivals"]


class EstimatingSession(Session):
    """Runs the whole pipeline on a copy of the brain without calling any paid model. Each would-be call is
    priced from its real prompt and a typical answer length; cached answers cost nothing (that is the resume)."""

    OUT_TOKENS = {"treatment": 3800, "gate": 250, "judge": 200, "lessons": 250, "evolve": 2000,
                  "script-write": 11000, "script-critic": 1200}

    def __init__(self, prices, evidence_id: int, max_usd=1e9):
        super().__init__(max_usd=max_usd)
        self.prices, self.evidence_id, self.n = prices, evidence_id, 0

    def _call(self, body, tag):
        self.n += 1
        text_in = "".join(m["content"] for m in body["messages"])
        tin = count_tokens(text_in)
        tout = min(self.OUT_TOKENS.get(tag, 800), body["max_tokens"])
        pin, pout = self.prices.get(body["model"], (0.000003, 0.000015))
        return {"text": self.fake(tag, body), "citations": [], "cost": tin * pin + tout * pout,
                "tokens_in": tin, "tokens_out": tout}

    def fake(self, tag, body):
        h = int(hashlib.sha256(json.dumps(body["messages"], ensure_ascii=False).encode()).hexdigest()[:8], 16)
        if tag == "judge":
            return json.dumps({"winner": "XY"[h % 2], "confidence": 0.7, "decisive_reason": f"reason {h % 5}",
                               "fix_for_loser": "sharpen the climax choice"})
        if tag == "gate":
            return '{"invented_as_real": [], "consent": [], "excluded": []}'
        if tag == "lessons":
            return '{"lessons": []}'
        if tag == "script-critic":
            return json.dumps({"scores": {"hook": 7, "dramaturgy": 7}, "top_fixes": ["x"], "lessons": []})
        if tag == "evolve":
            return "(estimate: no new prompt)"
        if tag == "script-write":   # a script that stays on its source treatment's story
            m = re.search(r'Keep its title "([^"]*)"', body["messages"][-1]["content"])
            return f"# {m.group(1) if m else 'Script'}\n" + "Filler sentence for the typical length. " * 250
        return fake_treatment(h, self.evidence_id) + ("\n" + "Filler sentence for the typical length. " * 250)


def fake_treatment(h: int, evidence_id: int) -> str:
    t = FAKE_TITLES[h % len(FAKE_TITLES)]
    rows = "\n".join(f"| {i}:00-{i}:59 | beat {i} | on screen | a -> b | {'TRUE [N%d]' % evidence_id if i == 1 else 'INVENTED'} | 50 | 10 | - |"
                     for i in range(0, 6))
    return (f"TITLE: {t} {h % 997}\nLOGLINE: A man must choose ({h}).\nAWARD THEME: Human Relationships\n"
            f"VIEWER'S QUESTION: Will he?\nWHY WATCH: When I watch this...\nWANT / NEED / FLAW: ...\n"
            f"PROFILE: genre=g{h % 101}; protagonist=p{h % 103}; conflict=c{h % 107}; theme=t{h % 109}\nRULES APPLIED: R1\n\n"
            f"## Beat sheet\n| time | beat | on screen | value turn | source | generated s | real s | voiceover |\n|---|---|---|---|---|---|---|---|\n"
            f"{rows}\n\n## Truth table\n| element | label | evidence |\n|---|---|---|\n| the move | TRUE | N{evidence_id} |\n\n## Final image\n...")


def estimate(name: str, st: dict, log=print) -> dict:
    """Simulate the run on a temporary copy of the brain and price every call. No paid calls."""
    tmp = Path(tempfile.mkdtemp(prefix="film_tournament_est_"))
    try:
        copy = tmp / "brain.sqlite"
        src = db.connect()
        bk = db.sqlite3.connect(copy)
        src.backup(bk)
        bk.close()
        src.close()
        con = db.connect(copy)
        ev = con.execute("SELECT id FROM nodes WHERE kind='bio_fact' ORDER BY id LIMIT 1").fetchone()
        prices = model_prices([st["writer_model"], st["judge_model"]])
        sess = EstimatingSession(prices, ev["id"] if ev else 1)
        t = Tournament(con, sess, name, dict(st, budget=1e9, finalist_reserve=0, early_stop=False), out_dir=tmp, log=lambda *a: None)
        drafts, loop.DRAFTS = loop.DRAFTS, tmp / "drafts"      # never write simulated drafts into the film folder
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                t.run_generations()
                t.finalists()
        finally:
            loop.DRAFTS = drafts
        gens = con.execute("SELECT gen, cost FROM t_gens WHERE run_id=? ORDER BY gen", (t.rid,)).fetchall()
        con.close()
        out = {"gates_only_usd": round(t.cost_at_gates or 0, 3),"prices_per_million": {k: (round(v[0] * 1e6, 3), round(v[1] * 1e6, 3)) for k, v in prices.items()},
               "calls": sess.calls, "cached_calls": sess.cache_hits, "total_usd": round(sess.spent, 3),
               "per_generation": {g["gen"]: round(g["cost"], 3) for g in gens},
               "by_phase": {k: {"calls": v["calls"], "cached": v["cached"], "usd": round(v["usd"], 3),
                                "tokens_in": v["tokens_in"], "tokens_out": v["tokens_out"]} for k, v in sess.by_tag.items()}}
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def print_estimate(est: dict, st: dict, log=print):
    log("Scenario tournament: DRY RUN (no paid calls were made)\n")
    log(f"writer {st['writer_model']}, judges {st['judge_model']}  (USD per million tokens in/out: {est['prices_per_million']})")
    log(f"plan: up to {st['generations']} generations, keep {st['keep']}, {st['newcomers']} newcomers at the start, "
        f"3 personas x 2 orders per pair, {st['finalist_iterations']} improve iterations per finalist\n")
    log(f"{'phase':<15}{'calls':>7}{'cached':>8}{'tokens in':>12}{'tokens out':>12}{'USD':>9}")
    for k, v in sorted(est["by_phase"].items(), key=lambda kv: -kv[1]["usd"]):
        log(f"{k:<15}{v['calls']:>7}{v['cached']:>8}{v['tokens_in']:>12,}{v['tokens_out']:>12,}{v['usd']:>9.3f}")
    log("\nper generation: " + ", ".join(f"gen {g}: ${c:.3f}" for g, c in est["per_generation"].items()))
    total = est["total_usd"]
    log(f"\nESTIMATED TOTAL: ${total:.2f} for a full run of all generations (cap ${st['budget']:.2f}, "
        f"${st['finalist_reserve']:.2f} of it reserved for the finalist scripts)")
    if total > st["budget"]:
        log("  The cap is lower than a full run: the tournament will stop at the cap and report what finished.")
    log("Answers already in the cache cost nothing, so a resumed run only pays for unfinished work.")
    log("Caveat: the estimate assumes typical answer lengths and that gates pass; real cost shows after the first calls.")
    log(f"\nStaged start (seeds + gates only, about ${est['gates_only_usd']:.2f}):  python agent.py tournament --go --budget 3 --stop-after gates")
    log("Full paid run (or continue after the staged start):        python agent.py tournament --go --budget 3")


# put the project's values (project.json) into the prompts
for _n in ("TREATMENT_V1", "GATE_PROMPT", "NEWCOMER_PROMPT", "SCRIPT_TASK", "JUDGE_PROMPT"):
    globals()[_n] = config.fill(globals()[_n])
