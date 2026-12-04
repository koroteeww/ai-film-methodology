"""SQLite 'film brain': nodes (memories), edges (synapses), rules, prompts, runs.

Synapses are weighted edges. Retrieval uses spreading activation over them,
and every scored run updates weights (Hebbian: nodes used together in a
well-scored draft wire together; unused edges slowly decay).
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from .config import ROOT  # the project folder (FILM_PROJECT_DIR or the current folder)  # noqa: E402
DB_PATH = ROOT / "film_brain.sqlite"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS docs (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    title TEXT,
    kind TEXT NOT NULL,            -- bio | memory | book | concept | scenario | plan | research | prompt
    sha TEXT,
    ingested_at TEXT
);

CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY,
    doc_id INTEGER REFERENCES docs(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,            -- bio_fact | memory | chapter | concept | shot | plan | beat | research | rule_src
                                   -- | draft | critique | web | lesson
    title TEXT,
    body TEXT NOT NULL,
    date_text TEXT,
    tags TEXT DEFAULT '',          -- space separated entity tags, e.g. person:tomas place:island motif:lighthouse
    truth TEXT DEFAULT 'fact',     -- fact | staged | invented | opinion | web
    source_ref TEXT,
    created_at TEXT
);

CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
    title, body, tags, content='nodes', content_rowid='id', tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER IF NOT EXISTS nodes_ai AFTER INSERT ON nodes BEGIN
  INSERT INTO nodes_fts(rowid, title, body, tags) VALUES (new.id, new.title, new.body, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS nodes_ad AFTER DELETE ON nodes BEGIN
  INSERT INTO nodes_fts(nodes_fts, rowid, title, body, tags) VALUES ('delete', old.id, old.title, old.body, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS nodes_au AFTER UPDATE ON nodes BEGIN
  INSERT INTO nodes_fts(nodes_fts, rowid, title, body, tags) VALUES ('delete', old.id, old.title, old.body, old.tags);
  INSERT INTO nodes_fts(rowid, title, body, tags) VALUES (new.id, new.title, new.body, new.tags);
END;

CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY,
    src INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    dst INTEGER NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    rel TEXT NOT NULL,             -- shares_person | shares_place | shares_motif | shares_period | sequence
                                   -- | part_of | supports | contradicts | setup_payoff | rhymes | used_in | derived_from | improves | cites
    weight REAL NOT NULL DEFAULT 0.5,
    evidence TEXT,
    created_by TEXT DEFAULT 'rule',  -- rule | llm | human | hebbian
    fires INTEGER DEFAULT 0,
    created_at TEXT,
    UNIQUE(src, dst, rel)
);
CREATE INDEX IF NOT EXISTS edges_src ON edges(src);
CREATE INDEX IF NOT EXISTS edges_dst ON edges(dst);

CREATE TABLE IF NOT EXISTS rules (
    id INTEGER PRIMARY KEY,
    text TEXT UNIQUE NOT NULL,
    source TEXT,                   -- dramaturgy | contest | house | lesson
    weight REAL DEFAULT 1.0,       -- grows when drafts that cite it win, shrinks otherwise
    uses INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS prompts (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,            -- writer | critic
    version INTEGER NOT NULL,
    text TEXT NOT NULL,
    parent INTEGER,
    runs INTEGER DEFAULT 0,
    avg_score REAL,
    active INTEGER DEFAULT 0,
    note TEXT,
    created_at TEXT,
    UNIQUE(name, version)
);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    task TEXT,
    plan_node INTEGER,
    writer_prompt INTEGER,
    draft_node INTEGER,
    context_nodes TEXT,            -- json list of node ids used
    scores TEXT,                   -- json
    total REAL,
    cost_usd REAL DEFAULT 0,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS llm_cache (
    key TEXT PRIMARY KEY,
    model TEXT,
    response TEXT,
    cost_usd REAL,
    created_at TEXT
);
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def add_node(con, doc_id, kind, title, body, date_text=None, tags="", truth="fact", source_ref=None) -> int:
    cur = con.execute(
        "INSERT INTO nodes(doc_id, kind, title, body, date_text, tags, truth, source_ref, created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?)",
        (doc_id, kind, title, body.strip(), date_text, tags, truth, source_ref, now()),
    )
    return cur.lastrowid


def add_edge(con, src, dst, rel, weight=0.5, evidence=None, created_by="rule"):
    if src == dst:
        return
    con.execute(
        "INSERT INTO edges(src, dst, rel, weight, evidence, created_by, created_at) VALUES (?,?,?,?,?,?,?)"
        " ON CONFLICT(src, dst, rel) DO UPDATE SET weight = MAX(weight, excluded.weight)",
        (src, dst, rel, weight, evidence, created_by, now()),
    )


def fts_query(text: str) -> str:
    """Turn free text into a safe FTS5 OR query of word prefixes."""
    import re

    words = [w for w in re.findall(r"\w{3,}", text.lower())][:24]
    return " OR ".join(f'"{w}"*' for w in words) or '""'


def search(con, text: str, limit=20, kinds: list[str] | None = None):
    q = fts_query(text)
    sql = (
        "SELECT n.*, bm25(nodes_fts) AS rank FROM nodes_fts JOIN nodes n ON n.id = nodes_fts.rowid"
        " WHERE nodes_fts MATCH ?"
    )
    params: list = [q]
    if kinds:
        sql += f" AND n.kind IN ({','.join('?' * len(kinds))})"
        params += kinds
    sql += " ORDER BY rank LIMIT ?"
    params.append(limit)
    return con.execute(sql, params).fetchall()


def spread_activation(con, seeds: dict[int, float], steps=2, decay=0.6, top=40) -> dict[int, float]:
    """Spreading activation over synapses. seeds: node_id -> initial activation."""
    act = dict(seeds)
    frontier = dict(seeds)
    for _ in range(steps):
        nxt: dict[int, float] = {}
        for nid, a in frontier.items():
            for e in con.execute(
                "SELECT src, dst, weight FROM edges WHERE src = ? OR dst = ?", (nid, nid)
            ):
                other = e["dst"] if e["src"] == nid else e["src"]
                nxt[other] = nxt.get(other, 0) + a * e["weight"] * decay
        for k, v in nxt.items():
            act[k] = act.get(k, 0) + v
        frontier = nxt
    return dict(sorted(act.items(), key=lambda kv: -kv[1])[:top])


def hebbian_update(con, node_ids: list[int], reward: float, lr=0.08, decay=0.01):
    """Strengthen synapses among co-used nodes in proportion to reward (-1..1).
    Creates a new 'co_fired' synapse if two used nodes were not yet connected."""
    ids = list(dict.fromkeys(node_ids))
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            row = con.execute(
                "SELECT id, weight FROM edges WHERE (src=? AND dst=?) OR (src=? AND dst=?) ORDER BY weight DESC LIMIT 1",
                (a, b, b, a),
            ).fetchone()
            if row:
                w = min(1.0, max(0.02, row["weight"] + lr * reward))
                con.execute("UPDATE edges SET weight=?, fires=fires+1 WHERE id=?", (w, row["id"]))
            elif reward > 0:
                add_edge(con, a, b, "co_fired", weight=0.2 + lr * reward, evidence="used together in a good draft", created_by="hebbian")
    # slow forgetting of synapses that were never used in winning drafts
    con.execute("UPDATE edges SET weight = MAX(0.02, weight - ?) WHERE created_by='hebbian' AND fires = 0", (decay,))


def stats(con) -> dict:
    out = {}
    for t in ("docs", "nodes", "edges", "rules", "prompts", "runs"):
        out[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    out["nodes_by_kind"] = {r[0]: r[1] for r in con.execute("SELECT kind, COUNT(*) FROM nodes GROUP BY kind")}
    out["edges_by_rel"] = {r[0]: r[1] for r in con.execute("SELECT rel, COUNT(*) FROM edges GROUP BY rel")}
    best = con.execute("SELECT id, task, total FROM runs WHERE total IS NOT NULL ORDER BY total DESC LIMIT 3").fetchall()
    out["best_runs"] = [dict(r) for r in best]
    return out


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)
