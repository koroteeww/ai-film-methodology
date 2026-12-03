#!/usr/bin/env python3
"""Make a blind logline test kit: two versions of the message with the ideas in different orders, plus a
separate answer key that is never sent (see templates/logline-test-kit.md).

Input (JSON):
  {
    "film": "about 5 minutes, a few short spoken lines, images made with AI",
    "ideas": {"A": "<one-sentence logline>", "B": "...", "C": "..."},
    "questions": ["..."],            (optional; default: the three questions of the template)
    "greeting": "...", "thanks": "..." (optional)
  }
Version 1 lists the ideas in key order (A, B, C); version 2 moves the last idea to the top (C, A, B), so no idea
is always first. Send version 1 to respondents 1, 3, 5 ... and version 2 to respondents 2, 4 ...
The concept letters appear only in ANSWER_KEY.md, never in the files you send.

Writes to --out: version_1.md, version_2.md (the messages, ready to paste), ANSWER_KEY.md (position -> concept,
who gets which version, and a blank answers table). With --docx it also writes version_1.docx and
version_2.docx if python-docx is installed (skipped with a note if it is not).
Standard library only (python-docx optional).
"""
import argparse
import json
import sys
from pathlib import Path

QUESTIONS = ["Which one would you watch first, and why? (one sentence)",
             "Which one would you watch last, and why? (one sentence)",
             "What is the one you picked first really about? (one sentence)"]


def message(data: dict, order: list) -> list:
    lines = [data.get("greeting", "Hi! Quick favour, 2 minutes. I am choosing between ideas for a short film:"),
             data.get("film", "about 5 minutes, images made with AI") + ".", "",
             f"Here are {len(order)} ideas, one sentence each:", ""]
    lines += [f"{i}. {data['ideas'][k]}" for i, k in enumerate(order, 1)]
    lines.append("")
    lines += [f"Q{i}. {q}" for i, q in enumerate(data.get("questions") or QUESTIONS, 1)]
    lines += ["", data.get("thanks", "No right answers. Thanks!")]
    return lines


def write_docx(path: Path, lines: list):
    from docx import Document
    from docx.shared import Pt
    d = Document()
    d.styles["Normal"].font.size = Pt(12)
    for ln in lines:
        p = d.add_paragraph(ln)
        p.paragraph_format.space_after = Pt(6)
    tmp = path.with_name(path.stem + ".part.docx")
    d.save(str(tmp))
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser(
        description="Two counterbalanced versions of a logline test message and a separate answer key.",
        epilog="Example: python tools/make_logline_test.py story/loglines.json --out story/logline_test --docx")
    ap.add_argument("ideas", help="JSON file with 'ideas' (2-6 loglines keyed A, B, C ...) and optional texts")
    ap.add_argument("--out", default="logline_test", help="output folder (default: logline_test)")
    ap.add_argument("--respondents", type=int, default=5, help="rows in the blank answers table (default: 5)")
    ap.add_argument("--docx", action="store_true", help="also write .docx versions (needs python-docx)")
    a = ap.parse_args()

    data = json.loads(Path(a.ideas).read_text(encoding="utf-8"))
    keys = list(data.get("ideas", {}))
    if not 2 <= len(keys) <= 6:
        sys.exit("give between 2 and 6 ideas under 'ideas'")
    v1 = keys
    v2 = keys[-1:] + keys[:-1]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    msgs = {1: message(data, v1), 2: message(data, v2)}
    for n, lines in msgs.items():
        (out / f"version_{n}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    key = ["# Answer key (do not send)", "",
           "Version 1 goes to respondents 1, 3, 5 ...; version 2 to respondents 2, 4 ...", "",
           "| Position | Version 1 | Version 2 |", "|---|---|---|"]
    key += [f"| {i} | {x} | {y} |" for i, (x, y) in enumerate(zip(v1, v2), 1)]
    key += ["", "Concepts:", ""] + [f"- **{k}**: {data['ideas'][k]}" for k in keys]
    key += ["", "## Answers", "",
            "| Respondent | Gender / age / field (no name) | Version | First (decoded) | Last (decoded) | "
            "\"Really about\" (their words) |", "|---|---|---|---|---|---|"]
    key += [f"| R{r} | | {1 if r % 2 else 2} | | | |" for r in range(1, a.respondents + 1)]
    key += ["", "## Reading", "", "- Firsts per concept; lasts per concept.",
            "- Winner: most firsts; a tie is broken by fewest lasts.",
            "- Meaning check: do the \"really about\" answers match what you intend?"]
    (out / "ANSWER_KEY.md").write_text("\n".join(key) + "\n", encoding="utf-8")
    written = ["version_1.md", "version_2.md", "ANSWER_KEY.md"]

    if a.docx:
        try:
            import docx  # noqa: F401
        except ImportError:
            print("note: python-docx is not installed; .docx files skipped (the .md versions are complete)",
                  file=sys.stderr)
        else:
            for n, lines in msgs.items():
                write_docx(out / f"version_{n}.docx", lines)
                written.append(f"version_{n}.docx")
    print(f"order version 1: {' '.join(v1)} | version 2: {' '.join(v2)}")
    print("wrote", ", ".join(written), "in", out.as_posix(), "(send only the version files)")


if __name__ == "__main__":
    main()
