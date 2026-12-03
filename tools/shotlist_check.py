#!/usr/bin/env python3
"""Validate and time a shot list CSV: runtime, shot count, AI/real shares, budget, required fields, script cards.

CSV columns (one row per shot, in film order):
  shot_id   e.g. SH01
  act       act or sequence label (used for the per-act summary)
  title     short description
  kind      AI (image-to-video), REAL (live footage), HYB (live footage restyled by AI),
            STILL (AI still image with a camera move), CARD (text card); any other value is an error
  dur_s     seconds in the edit
  gen_s     seconds to generate (>= dur_s for AI/HYB; generate a little longer than you cut)
  res       output resolution key used in the price table, e.g. 720p
  tag       truth status of the shot (fact, staged-fact, own-words, invented, real); required by default
  fallback  what you cut to if the shot fails; required by default
  insert_s  optional: seconds of real footage inserted inside an AI shot
  start, end  optional: seconds from the start of the content; if present, end - start must equal dur_s

Shares: REAL (+ insert_s) and HYB are reported separately; "AI video" is AI + HYB minus inserts.
STILL is reported on its own line and does not count toward the AI-video share (it is an AI image,
declared separately); CARD counts toward the runtime only.

Limits and prices come from a JSON config (see tools/examples/shotlist_config.json).
Optionally checks a script file whose shot headings carry durations, e.g. the shot-card heading
"### SH07 \u00b7 Mara sees it \u00b7 60.0-68.0 \u00b7 edit 8 s \u00b7 gen 10 s \u00b7 AI \u00b7 invented" (the first "<N> s" after
the ID is read, so put the edit length first) or the short form "### SH03 | HARBOUR | 6 s".
Not checked here (do it in the static prompt check): that each scripted line appears word for word
in the shot's video prompt.
Exit code 1 if any check fails. Standard library only.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

DEFAULT_CONFIG = {
    "content_s": [270, 330],
    "shot_count": [20, 60],
    "max_real_share": 0.15,
    "max_real_plus_hybrid_share": None,
    "min_ai_share": None,  # off by default; set it from your rules, e.g. 0.60
    "takes": 1,
    "budget_cap": None,
    "currency": "credits",
    "price_per_second": {},
    "flat_fee_per_run": {},
    "required_fields": ["tag", "fallback"],
}
CARD_REGEX = r"^#{2,4} +(?P<id>[A-Za-z]+\d+)\b.*?(?P<dur>\d+(?:\.\d+)?) ?s\b"
KINDS = {"AI", "REAL", "HYB", "STILL", "CARD"}


def mmss(s: float) -> str:
    return f"{int(s // 60)}:{s % 60:04.1f}"


def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def main():
    ap = argparse.ArgumentParser(
        description="Check and time a shot list CSV against runtime, share, budget and script-card rules.",
        epilog="Example: python tools/shotlist_check.py tools/examples/shotlist.csv "
               "--config tools/examples/shotlist_config.json --cards tools/examples/script_cards.md")
    ap.add_argument("csv", help="shot list CSV")
    ap.add_argument("--config", help="JSON with limits and prices (missing keys use built-in defaults)")
    ap.add_argument("--cards", help="optional script/markdown file with one heading per shot that includes its duration")
    ap.add_argument("--card-regex", default=CARD_REGEX,
                    help="regex with named groups 'id' and 'dur' for shot headings in --cards")
    ap.add_argument("--write", nargs="?", const="", metavar="OUT",
                    help="write the CSV with computed start/end columns in seconds (to OUT, or in place if no OUT)")
    ap.add_argument("--quiet", action="store_true", help="do not print the per-shot table")
    a = ap.parse_args()

    cfg = dict(DEFAULT_CONFIG)
    if a.config:
        cfg.update(json.loads(Path(a.config).read_text(encoding="utf-8")))

    with open(a.csv, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit("the CSV has no rows")
    errs = []
    for col in ("shot_id", "kind", "dur_s"):
        if col not in rows[0]:
            sys.exit(f"missing column: {col}")

    for r in rows:
        if r["kind"].strip().upper() not in KINDS:
            errs.append(f"{r['shot_id']}: unknown kind '{r['kind']}' (use {', '.join(sorted(KINDS))})")
        s, e = (r.get("start") or "").strip(), (r.get("end") or "").strip()
        if s and e:
            try:
                if abs(float(e) - float(s) - num(r["dur_s"])) > 0.05:
                    errs.append(f"{r['shot_id']}: end - start = {float(e) - float(s):g} s, dur_s = {r['dur_s']}")
            except ValueError:
                errs.append(f"{r['shot_id']}: start/end must be plain seconds, got '{s}'/'{e}'")

    t = 0.0
    for r in rows:
        d = num(r["dur_s"])
        r["_t0"], r["_t1"] = t, t + d
        t += d
    total = t or 1e-9

    def secs(kinds):
        return sum(num(r["dur_s"]) for r in rows if r["kind"].strip().upper() in kinds)

    inserts = sum(num(r.get("insert_s")) for r in rows if r["kind"].upper() != "REAL")
    real = secs({"REAL"}) + inserts                 # real inserts inside AI shots count as real
    hyb = secs({"HYB"})
    still = secs({"STILL"})
    ai = secs({"AI", "HYB"}) - inserts              # ...and not as AI

    # budget: price per generated second x takes, plus flat fees per run
    prices, fees, takes = cfg["price_per_second"], cfg["flat_fee_per_run"], cfg["takes"]
    cost = 0.0
    for r in rows:
        k = r["kind"].strip().upper()
        if k not in prices:
            continue
        table = prices[k]
        rate = table.get(r.get("res", ""), None) if isinstance(table, dict) else table
        if rate is None:
            errs.append(f"{r['shot_id']}: no price for kind {k} at res '{r.get('res', '')}'")
            continue
        cost += (num(r.get("gen_s")) * rate + fees.get(k, 0)) * takes

    print(f"shots: {len(rows)}   content: {mmss(total)} ({total:.0f} s)")
    print(f"REAL: {real:.0f} s = {real / total:.1%}   HYB: {hyb:.0f} s = {hyb / total:.1%}   "
          f"REAL+HYB: {(real + hyb) / total:.1%}   AI video: {ai / total:.1%}   STILL: {still:.0f} s = {still / total:.1%}")
    if "act" in rows[0]:
        for act in dict.fromkeys(r["act"] for r in rows):
            s = [r for r in rows if r["act"] == act]
            print(f"  act {act}: {mmss(s[0]['_t0'])}-{mmss(s[-1]['_t1'])}  {len(s)} shots  {sum(num(x['dur_s']) for x in s):.0f} s")
    if prices:
        print(f"budget estimate: {cost:.0f} {cfg['currency']} for {takes} take(s) per shot "
              f"(+25% reserve = {cost * 1.25:.0f})")

    lo, hi = cfg["shot_count"]
    if not lo <= len(rows) <= hi:
        errs.append(f"shot count {len(rows)} not in {lo}-{hi}")
    lo, hi = cfg["content_s"]
    if not lo <= total <= hi:
        errs.append(f"content {total:.0f} s not in {lo}-{hi} s")
    if cfg["max_real_share"] is not None and real / total > cfg["max_real_share"]:
        errs.append(f"REAL share {real / total:.1%} > {cfg['max_real_share']:.0%}")
    if cfg["max_real_plus_hybrid_share"] is not None and (real + hyb) / total > cfg["max_real_plus_hybrid_share"]:
        errs.append(f"REAL+HYB share {(real + hyb) / total:.1%} > {cfg['max_real_plus_hybrid_share']:.0%}")
    if cfg["min_ai_share"] is not None and ai / total < cfg["min_ai_share"]:
        errs.append(f"AI video share {ai / total:.1%} < {cfg['min_ai_share']:.0%}")
    if cfg["budget_cap"] is not None and prices and cost > cfg["budget_cap"]:
        errs.append(f"budget {cost:.0f} > cap {cfg['budget_cap']} {cfg['currency']}")
    seen = set()
    for r in rows:
        sid = r["shot_id"]
        if sid in seen:
            errs.append(f"{sid}: duplicate shot_id")
        seen.add(sid)
        for field in cfg["required_fields"]:
            if not (r.get(field) or "").strip():
                errs.append(f"{sid}: missing {field}")
        if r["kind"].strip().upper() in ("AI", "HYB") and num(r.get("gen_s")) < num(r["dur_s"]) - num(r.get("insert_s")):
            errs.append(f"{sid}: gen_s shorter than dur_s - insert_s")

    if a.cards:
        text = Path(a.cards).read_text(encoding="utf-8")
        cards = {m["id"]: num(m["dur"]) for m in re.finditer(a.card_regex, text, re.M)}
        ids = [r["shot_id"] for r in rows]
        for r in rows:
            sid = r["shot_id"]
            if sid not in cards:
                errs.append(f"{sid}: no card in {Path(a.cards).name}")
            elif abs(cards[sid] - num(r["dur_s"])) > 0.05:
                errs.append(f"{sid}: card says {cards[sid]:g} s, CSV says {r['dur_s']} s")
        for sid in cards:
            if sid not in ids:
                errs.append(f"{sid}: card has no row in the CSV")
        print(f"script cards checked: {len(cards)}")

    if a.write is not None:
        out = a.write or a.csv
        fields = [k for k in rows[0].keys() if not k.startswith("_")]
        for k in ("start", "end"):
            if k not in fields:
                fields.append(k)
        for r in rows:
            r["start"], r["end"] = f"{r['_t0']:.1f}", f"{r['_t1']:.1f}"
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print("wrote start/end (seconds) to", out)

    if not a.quiet:
        for r in rows:
            print(f"{r['shot_id']:<6} {mmss(r['_t0']):>7}-{mmss(r['_t1']):>7} {num(r['dur_s']):>5g}s {r['kind']:<5} {r.get('title', '')}")
    if errs:
        print("FAILED checks:")
        for e in errs:
            print("  -", e)
        sys.exit(1)
    print("OK: all checks passed")


if __name__ == "__main__":
    main()
