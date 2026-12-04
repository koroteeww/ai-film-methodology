"""Read every material in the film folder, cut it into memory nodes, tag entities,
and wire synapses (edges) between related parts. Re-runnable: unchanged files are skipped."""
from __future__ import annotations

import hashlib
import html
import re
import zipfile
from collections import defaultdict
from pathlib import Path

from . import config, db

FOLDER = db.ROOT

# ---------- entity dictionary (Russian + English stems), from project.json. Leave the filmmaker out:
# they are in every node, so linking on them would connect everything to everything.
ENTITIES: dict[str, str] = config.ENTITIES
ENTITY_RX = {k: re.compile(v, re.I) for k, v in ENTITIES.items()}
YEAR_RX = re.compile(r"\b(18[4-9]\d|19\d\d|20[0-2]\d)\b")


def tag_text(text: str) -> str:
    tags = [k for k, rx in ENTITY_RX.items() if rx.search(text)]
    decades = sorted({f"period:{y[:3]}0s" for y in YEAR_RX.findall(text)})
    return " ".join(tags + decades)


# ---------- readers
def read_docx(path: Path) -> list[str]:
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf8")
    xml = xml.replace("</w:p>", "\n")
    text = html.unescape(re.sub(r"<[^>]+>", "", xml))
    return [ln.strip() for ln in text.split("\n") if ln.strip()]


def read_lines(path: Path) -> list[str]:
    return [ln.rstrip() for ln in path.read_text(encoding="utf8", errors="replace").splitlines()]


def pack(paragraphs: list[str], max_chars=900) -> list[str]:
    """Group short paragraphs into chunks of about max_chars."""
    chunks, cur = [], ""
    for p in paragraphs:
        if cur and len(cur) + len(p) > max_chars:
            chunks.append(cur)
            cur = ""
        cur = f"{cur}\n{p}" if cur else p
    if cur:
        chunks.append(cur)
    return chunks


def title_of(text: str, n=70) -> str:
    first = text.strip().split("\n")[0]
    return first[:n] + ("…" if len(first) > n else "")


# ---------- chunkers per document kind -> list of (kind, title, body, date, truth, source_ref)
def chunk_bio(path):
    return [("bio_fact", title_of(c), c, None, "fact", path.name) for c in pack(read_docx(path), 700)]


def chunk_memory(path):
    out, section = [], ""
    for ln in read_lines(path):
        if ln.startswith("# "):
            section = ln.lstrip("# ").strip()
            continue
        m = re.match(r"\[([^\]]+)\]\s*-\s*(.+)", ln)
        if m:
            out.append(["memory", f"{section}: {title_of(m.group(2), 60)}", m.group(2), m.group(1), "fact", path.name])
        elif ln.strip() and out:
            out[-1][2] += "\n" + ln.strip()  # continuation line
    return [tuple(x) for x in out]


def chunk_book(path):
    paras = read_docx(path)
    # skip the table of contents: start at the 2nd "Chapter 1" line
    starts = [i for i, p in enumerate(paras) if re.match(r"Chapter 1\b", p)]
    paras = paras[starts[1]:] if len(starts) > 1 else paras
    out, chapter, buf = [], "Intro", []

    def flush():
        for k, c in enumerate(pack(buf, 1400)):
            out.append(("chapter", f"Book · {chapter} · part {k + 1}", c, None, "fact", path.name))

    for p in paras:
        if re.match(r"(Chapter \d+|Appendix \d+)\b", p):
            flush()
            chapter, buf = p.strip(), []
        else:
            buf.append(p)
    flush()
    return out


def chunk_concepts(path):
    text = path.read_text(encoding="utf8", errors="replace")
    out = []
    for block in re.split(r"(?=CONCEPT \d+:)", text):
        block = block.strip("-\n ")
        if not block:
            continue
        name = block.split("\n")[0]
        for k, c in enumerate(pack([p for p in block.split("\n") if p.strip()], 900)):
            out.append(("concept", f"{name} · part {k + 1}", c, None, "staged", path.name))
    return out


def chunk_scenario(path):
    paras = read_docx(path)
    out, cur_title, buf = [], "Scenario header", []

    def flush():
        if buf:
            for k, c in enumerate(pack(buf, 1200)):
                out.append(("shot", cur_title if k == 0 else f"{cur_title} (cont.)", c, None, "staged", path.name))

    for p in paras:
        if re.match(r"S\d\d\s*·", p) or re.match(r"^\d+\.\s+[A-Z]", p) or p.startswith("Act "):
            flush()
            cur_title, buf = p[:90], [p]
        else:
            buf.append(p)
    flush()
    return out


def chunk_markdown(path, kind="research", truth="web"):
    text = path.read_text(encoding="utf8", errors="replace")
    out = []
    for sec in re.split(r"\n(?=#{1,3} )", text):
        sec = sec.strip()
        if not sec:
            continue
        head = sec.split("\n")[0].lstrip("# ").strip()
        for k, c in enumerate(pack(sec.split("\n"), 1500)):
            out.append((kind, f"{path.stem} · {head}" + (f" ({k + 1})" if k else ""), c, None, truth, path.name))
    return out


def chunk_plans(path):
    """Scenario plans file: one 'plan' node per plan + one 'beat' node per beat-table row."""
    text = path.read_text(encoding="utf8", errors="replace")
    out = []
    parts = re.split(r"\n(?=### Plan [A-Z])", text)
    out += chunk_markdown_text(parts[0], path, "critique", "opinion")  # inventory + diagnosis + field
    for part in parts[1:]:
        head = part.split("\n")[0].lstrip("# ").strip()
        tail = part.split("\n## ")[0]  # stop before Step 5 if it follows
        out.append(("plan", head, tail, None, "plan", path.name))
        for row in re.findall(r"^\|\s*(~?\d[^|]*|final[^|]*)\|([^|]+)\|([^|]+)\|([^|]*)\|", tail, re.M):
            t, beat, screen, turn = (x.strip() for x in row)
            out.append(("beat", f"{head.split(':')[0]} · {t} · {beat}", f"{beat}: {screen} ({turn})", t, "plan", path.name))
    if "## Step 5" in text:
        out += chunk_markdown_text(text[text.index("## Step 5"):], path, "critique", "opinion")
    return out


def chunk_markdown_text(text, path, kind, truth):
    out = []
    for sec in re.split(r"\n(?=#{1,3} )", text):
        sec = sec.strip()
        if sec:
            head = sec.split("\n")[0].lstrip("# ").strip()
            for k, c in enumerate(pack(sec.split("\n"), 1500)):
                out.append((kind, f"{head}" + (f" ({k + 1})" if k else ""), c, None, truth, path.name))
    return out


CHUNKERS = {
    "bio_docx": ("bio", chunk_bio),
    "memory_lines": ("memory", chunk_memory),          # chat export: "[date] - text" lines under "# section"
    "book_docx": ("book", chunk_book),
    "concepts_txt": ("concept", chunk_concepts),       # "CONCEPT n:" blocks
    "scenario_docx": ("scenario", chunk_scenario),
    "plans_md": ("plan", chunk_plans),                 # "### Plan A: ..." sections with beat tables
    "prompt_md": ("prompt", lambda p: chunk_markdown(p, "research", "opinion")),
    "research_md": ("research", chunk_markdown),
    "facts_txt": ("bio", lambda p: [("bio_fact", title_of(c), c, None, "fact", p.name) for c in pack(read_lines(p), 700)]),
}


def route(path: Path):
    """Which chunker reads this file: the first matching pattern in project.json "routes" wins."""
    n = path.name.lower()
    if n.startswith("~$") or n.startswith(".") or n.startswith("tournament_report_") or n in (
            "claude.md", "readme.md", "agents.md", "project.json"):
        return None    # reports are skipped: ingesting them feeds the judges' own words back as "memories"
    for pattern, name in config.ROUTES:
        if re.search(pattern, n):
            if name == "research_md" and path.parent != FOLDER:
                continue
            return CHUNKERS[name]
    return None


# ---------- synapse wiring
def wire(con, doc_ids: list[int] | None = None, max_group=60):
    """Rule-based synapses: shared entities, document sequence, plan structure."""
    nodes = con.execute("SELECT id, doc_id, kind, tags, title FROM nodes").fetchall()
    by_tag = defaultdict(list)
    for n in nodes:
        for t in (n["tags"] or "").split():
            by_tag[t].append(n["id"])

    pair_tags: dict[tuple[int, int], list[str]] = defaultdict(list)
    for tag, ids in by_tag.items():
        if len(ids) < 2 or len(ids) > max_group:
            continue  # too rare to link, or too common to mean anything
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                pair_tags[(a, b)].append(tag)

    rel_of = {"person": "shares_person", "place": "shares_place", "motif": "shares_motif", "period": "shares_period"}
    for (a, b), tags in pair_tags.items():
        # rarer tags and more shared tags = stronger synapse
        score = sum(1.0 / max(2, len(by_tag[t])) ** 0.5 for t in tags)
        weight = round(min(0.95, 0.15 + score), 3)
        kinds = sorted({t.split(":")[0] for t in tags}, key=lambda k: ["person", "place", "motif", "period"].index(k))
        db.add_edge(con, a, b, rel_of[kinds[0]], weight, evidence=" ".join(tags))

    # sequence inside each document and plan -> beat structure
    last_by_doc: dict[int, int] = {}
    last_plan = None
    for n in nodes:
        if n["kind"] == "plan":
            last_plan = n["id"]
        if n["kind"] == "beat" and last_plan:
            db.add_edge(con, n["id"], last_plan, "part_of", 0.8, "beat of plan")
        prev = last_by_doc.get(n["doc_id"])
        if prev:
            db.add_edge(con, prev, n["id"], "sequence", 0.35, "next chunk in the same document")
        last_by_doc[n["doc_id"]] = n["id"]


def ingest(folder: Path = FOLDER, verbose=True) -> dict:
    con = db.connect()
    changed = 0
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        r = route(path)
        if not r:
            continue
        kind, chunker = r
        sha = hashlib.sha1(path.read_bytes()).hexdigest()
        row = con.execute("SELECT id, sha FROM docs WHERE path=?", (path.name,)).fetchone()
        if row and row["sha"] == sha:
            continue
        if row:  # file changed: drop its old nodes (edges cascade)
            con.execute("DELETE FROM nodes WHERE doc_id=?", (row["id"],))
            con.execute("UPDATE docs SET sha=?, ingested_at=? WHERE id=?", (sha, db.now(), row["id"]))
            doc_id = row["id"]
        else:
            doc_id = con.execute(
                "INSERT INTO docs(path, title, kind, sha, ingested_at) VALUES (?,?,?,?,?)",
                (path.name, path.stem, kind, sha, db.now()),
            ).lastrowid
        chunks = chunker(path)
        for k, title, body, date, truth, ref in chunks:
            db.add_node(con, doc_id, k, title, body, date, tag_text(f"{title}\n{body}"), truth, ref)
        changed += 1
        if verbose:
            print(f"  ingested {path.name}: {len(chunks)} nodes ({kind})")
    if changed:
        wire(con)
    seed_rules(con)
    con.commit()
    return db.stats(con)


# ---------- seed rulebook (the agent rewrites/extends it as it learns)
SEED_RULES = [
    ("Every film must answer one question the viewer carries from 0:30 to the end.", "dramaturgy"),
    ("Each scene must turn a value (+ to -). A scene with no turn is cut.", "dramaturgy"),
    ("Connect scenes with 'therefore' or 'but', never 'and then'. A life chronicle is not a story.", "dramaturgy"),
    ("The protagonist needs an external want and an inner need/flaw; the climax forces a choice between them.", "dramaturgy"),
    ("Stakes must be present-tense and escalate; never open after the happy ending.", "dramaturgy"),
    ("At most one reversal per minute.", "dramaturgy"),
    ("Every key object planted early pays off late (setup -> payoff).", "dramaturgy"),
    ("Suspense over surprise: let the audience know more than the character.", "dramaturgy"),
    ("No on-the-nose dialogue: feelings and theme live in action, objects and subtext.", "dramaturgy"),
    ("Unity for shorts: 1-2 locations, 2-3 characters, compressed time.", "dramaturgy"),
    ("Opening and final image mirror each other to show the change.", "dramaturgy"),
    ("Achievements (views, talks, songs) are trophies, not drama. Show cost and choice instead.", "lesson"),
    ("Action: one clear action per shot; write action as action -> reaction -> consequence.", "dramaturgy"),
] + [(r, "contest") for r in config.CONTEST_RULES] + [(r, "house") for r in config.HOUSE_RULES]


def seed_rules(con):
    for text, src in SEED_RULES:
        con.execute("INSERT OR IGNORE INTO rules(text, source, created_at) VALUES (?,?,?)", (text, src, db.now()))
