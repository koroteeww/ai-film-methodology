"""Load proven craft skills (installed in .claude/skills) into the agent's prompts.

Sources (MIT, see .claude/skills/_licenses):
  - jtydhr88/screenwriting-skills: dramaturgy, structure, scene craft, dialogue (47 craft books)
  - zenstory-ai/drama-skills: AI short-drama pipeline, storyboard, Seedance video prompts, review

Skill bodies are mostly written in Chinese; they instruct the model to answer in the language of the
request, so the agent still writes in English.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import db
from .llm import cfg

SKILLS_DIR = db.ROOT / ".claude" / "skills"

# Which skills each stage loads, for the writer and for the critic. Order = priority.
STAGES: dict[str, dict[str, list[str]]] = {
    "script": {
        "writer": ["sw-premise-theme", "sw-story-structure", "sw-scene-craft", "sw-character-conflict",
                   "sw-dialogue", "chekhov-dramaturgy", "short-drama-write"],
        "critic": ["short-drama-review", "sw-story-structure", "sw-scene-craft", "sw-genre-anatomy"],
    },
    "storyboard": {
        "writer": ["short-drama-storyboard", "short-drama-video-prompts", "short-drama-assets", "sw-scene-craft"],
        "critic": ["short-drama-review", "short-drama-storyboard"],
    },
}


def parse(path: Path) -> dict:
    text = path.read_text(encoding="utf8", errors="replace")
    meta, body = {}, text
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if m:
        body = m.group(2)
        for ln in m.group(1).splitlines():
            if ":" in ln:
                k, v = ln.split(":", 1)
                meta[k.strip()] = v.strip()
    return {"name": meta.get("name", path.parent.name), "description": meta.get("description", ""),
            "body": body.strip(), "path": path}


def available() -> dict[str, dict]:
    if not SKILLS_DIR.exists():
        return {}
    return {p.parent.name: parse(p) for p in sorted(SKILLS_DIR.glob("*/SKILL.md"))}


def load(names: list[str], with_reference=False) -> list[dict]:
    have = available()
    out = []
    for n in names:
        if n not in have:
            print(f"    (skill '{n}' not installed, skipped)")
            continue
        s = dict(have[n])
        if with_reference:
            ref = s["path"].parent / "reference.md"
            if ref.exists():
                s["body"] += "\n\n## reference.md\n" + ref.read_text(encoding="utf8", errors="replace")
        out.append(s)
    return out


def block(stage: str, role: str) -> tuple[str, list[str]]:
    """Text block to append to a system prompt, plus the skill names used."""
    names = STAGES.get(stage, STAGES["script"]).get(role, [])
    per_skill = int(cfg("SKILL_MAX_CHARS", "9000"))
    total_cap = int(cfg("SKILLS_MAX_CHARS_TOTAL", "60000"))
    with_ref = cfg("SKILLS_WITH_REFERENCE", "0") == "1"
    parts, used, total = [], [], 0
    for s in load(names, with_ref):
        body = s["body"][:per_skill]
        if total + len(body) > total_cap:
            break
        total += len(body)
        used.append(s["name"])
        parts.append(f"### SKILL: {s['name']}\n{body}")
    if not parts:
        return "", []
    header = ("\n\n## CRAFT SKILLS\nProven professional craft guides. Apply them. They may be written in Chinese; "
              "always answer in the language of the TASK (English unless told otherwise). Links inside them to "
              "other files are not available; ignore them. Where a skill conflicts with the non-negotiable rules "
              "above (no voiceover, truth labels, contest limits), the rules win.\n\n")
    return header + "\n\n".join(parts), used
