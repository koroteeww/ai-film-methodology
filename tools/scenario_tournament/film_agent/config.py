"""Project settings: who the film is by, which contest, whose faces are cleared, what stays out,
which words tag which people/places/motifs, and how files in the project folder are read.

The agent reads `project.json` from the project folder. Without one it uses `project.example.json`
next to this package (the invented example film "The Keeper's Daughter"). Copy that file, rename it
`project.json` and fill it in for your own film. Keep your own project.json private: it usually holds
names and facts about real people.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get("FILM_PROJECT_DIR") or Path.cwd()).resolve()


def _load() -> dict:
    for p in (ROOT / "project.json", PACKAGE_DIR / "project.example.json"):
        if p.exists():
            return json.loads(p.read_text(encoding="utf8"))
    raise SystemExit("project.json not found: copy project.example.json to your project folder and fill it in.")


P = _load()
FILMMAKER: str = P["filmmaker"]
CONTEST: str = P["contest"]
CONTEST_SHORT: str = P.get("contest_short", "the contest")
JUROR: str = P.get("juror_persona", f"a festival juror for {CONTEST_SHORT}")
REAL_FACES: str = P["real_faces"]
ANCHOR_DOC: str = P.get("anchor_doc_like", "scenario%")
CLEARED_TODAY: str = P.get("cleared_today", FILMMAKER)
EXCLUDED: str = P.get("excluded", "nothing")
THEMES: list[str] = P.get("themes", [])
ENTITIES: dict[str, str] = P.get("entities", {})
ROUTES: list[list[str]] = P.get("routes", [])
HOUSE_RULES: list[str] = P.get("house_rules", [])
CONTEST_RULES: list[str] = P.get("contest_rules", [])


def fill(text: str) -> str:
    """Put the project's values into a prompt. Tokens are %NAME% so they never clash with {format} fields."""
    return (text.replace("%FILMMAKER%", FILMMAKER).replace("%CONTEST%", CONTEST)
            .replace("%CONTEST_SHORT%", CONTEST_SHORT).replace("%EXCLUDED%", EXCLUDED)
            .replace("%CLEARED_TODAY%", CLEARED_TODAY).replace("%REAL_FACES%", REAL_FACES))
