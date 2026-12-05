#!/usr/bin/env python3
"""Validate sheet submissions against per-annotator tokens (used by tools/sheet_to_csv.py).

Classification of every submission row:
  accepted   — valid token and every rule below passes.
  rejected   — wrong prefix or version; not exactly 20 items; codes outside O/E/U;
               item time < 3 s or > 3600 s; end before start; more than 3 submissions
               per token within 10 min; same name under different tokens; malformed.
  suspicious — token missing (t=none / t=) or unknown. When the tokens file is absent
               or empty, every tokened row is "unverified" (suspicious).
  legacy     — header has no t= field at all: submitted before the token system
               (Juan's and Andres's current rows). Listed separately, never mixed
               into accepted.

Source rows are never deleted; only accepted rows reach the analysis output.

Module API:
    tokens = load_tokens("anotacion/tokens.local.csv")   # {} when the file is absent
    sub = parse_submission(cell)                          # dict, or None if no es-audit line
    res = validate_submissions(subs, tokens)              # {"accepted": [...], ...}
    write_report(res, "scratch/validation-report.txt")
Each sub passed to validate_submissions should carry "marca" (str) and "stamp"
(datetime) from the sheet's "Marca temporal" column; rate limiting needs "stamp".
"""
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSION = "es-audit:v9"
ITEMS_EXPECTED = 20
CODES_OK = ("O", "E", "U")
MIN_SECS, MAX_SECS = 3, 3600
MAX_PER_TOKEN = 3                      # submissions allowed per token ...
WINDOW = timedelta(minutes=10)         # ... within this window
CLASSIFICATIONS = ("accepted", "rejected", "suspicious", "legacy")


def load_tokens(path):
    """token -> label. Absent or empty file -> {} (every tokened row becomes unverified)."""
    tokens = {}
    p = Path(path)
    if not p.is_file():
        return tokens
    with open(p, newline="", encoding="utf-8") as f:
        for rec in csv.DictReader(f):
            tok = (rec.get("token") or "").strip()
            if tok:
                tokens[tok] = (rec.get("label") or "").strip()
    return tokens


def parse_submission(text):
    """Parse one 'Respuestas' cell.

    Header forms (fields split by '|'):
      es-audit[:vN] | set | name | [t=token |] started | finished
    Returns a dict with keys prefix, set, name, token (None = no t= field -> legacy),
    started, finished, rows; or None when there is no es-audit line.
    """
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    head = next((l for l in lines if l.startswith("es-audit")), None)
    if head is None:
        return None
    parts = head.split("|")
    if len(parts) < 5:
        return None
    sub = {"prefix": parts[0], "set": parts[1], "name": parts[2], "token": None,
           "started": None, "finished": None, "rows": []}
    i = 3
    if parts[i].startswith("t="):
        sub["token"] = parts[i][2:]
        i += 1
    if i < len(parts):
        sub["started"] = parts[i]
    if i + 1 < len(parts):
        sub["finished"] = parts[i + 1]
    for l in lines[lines.index(head) + 1:]:
        p = l.split("|", 4)
        if len(p) >= 4 and p[0].isdigit():
            sub["rows"].append({"row": p[0], "code": p[1], "secs": p[2],
                                "comment": p[3], "rare": p[4] if len(p) == 5 else ""})
    return sub


def _parse_iso(text):
    """ISO 8601 -> naive UTC datetime; None when unparseable."""
    if not text:
        return None
    try:
        d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is not None:
        d = d.astimezone(timezone.utc).replace(tzinfo=None)
    return d


def _content_reasons(sub):
    reasons = []
    rows = sub.get("rows", [])
    if len(rows) != ITEMS_EXPECTED:
        reasons.append(f"not exactly {ITEMS_EXPECTED} items ({len(rows)})")
    bad_codes = sorted({r["code"] for r in rows if r["code"] not in CODES_OK})
    if bad_codes:
        reasons.append("codes outside O/E/U: " + ", ".join(repr(c) for c in bad_codes))
    fast = slow = bad_time = 0
    for r in rows:
        try:
            secs = float(r["secs"])
        except (TypeError, ValueError):
            bad_time += 1
            continue
        if secs < MIN_SECS:
            fast += 1
        elif secs > MAX_SECS:
            slow += 1
    if fast:
        reasons.append(f"{fast} item(s) with time < {MIN_SECS} s")
    if slow:
        reasons.append(f"{slow} item(s) with time > {MAX_SECS} s")
    if bad_time:
        reasons.append(f"{bad_time} item(s) with non-numeric time")
    started, finished = _parse_iso(sub.get("started")), _parse_iso(sub.get("finished"))
    fin = (sub.get("finished") or "")
    if started and finished and not fin.startswith("parcial:") and finished < started:
        reasons.append("end before start")
    return reasons


def validate_submissions(subs, tokens, all_versions=False):
    """Classify every submission. Returns {classification: [sub, ...]} with 'reasons'
    filled on every non-accepted sub. Never mutates the input list."""
    results = {c: [] for c in CLASSIFICATIONS}

    name_tokens = {}
    for s in subs:
        if not s or s.get("malformed"):
            continue
        if s.get("token"):
            name_tokens.setdefault(s.get("name", ""), set()).add(s["token"])
    multi_token_names = {n for n, ts in name_tokens.items() if len(ts) > 1}

    # rate limit: submissions of one token within any rolling WINDOW
    over_rate = set()
    by_token = {}
    for s in subs:
        if s and not s.get("malformed") and s.get("token") and s.get("stamp"):
            by_token.setdefault(s["token"], []).append(s)
    for _tok, group in by_token.items():
        stamps = sorted(x["stamp"] for x in group)
        for s in group:
            n = sum(1 for t2 in stamps if s["stamp"] - WINDOW < t2 <= s["stamp"])
            if n > MAX_PER_TOKEN:
                over_rate.add(id(s))

    for s in subs:
        if s is None or s.get("malformed"):
            s = dict(s or {})
            s["malformed"] = True
            s.setdefault("reasons", ["malformed submission (no es-audit line)"])
            results["rejected"].append(s)
            continue
        reasons = []
        tokened = s.get("token") is not None
        if not all_versions and s.get("prefix") != VERSION:
            reasons.append(f"wrong prefix or version ({s.get('prefix')})")
        if not reasons and tokened:
            tok = s["token"]
            if not tokens:
                reasons.append("unverified: no valid tokens loaded (tokens file absent or empty)")
            elif not tok or tok == "none":
                reasons.append("missing token (t=none)")
            elif tok not in tokens:
                reasons.append("unknown token")
        if not reasons and tokened:
            reasons.extend(_content_reasons(s))
            if id(s) in over_rate:
                reasons.append(f"more than {MAX_PER_TOKEN} submissions with this token within {WINDOW}")
            if s.get("name", "") in multi_token_names:
                reasons.append("same name under different tokens")

        s = dict(s)
        if reasons:
            s["reasons"] = reasons
            if tokened and any(r.startswith(("unknown token", "missing token", "unverified")) for r in reasons):
                results["suspicious"].append(s)
            else:
                results["rejected"].append(s)
        elif not tokened:
            s["reasons"] = ["legacy: submitted before the token system (no t= field)"]
            results["legacy"].append(s)
        else:
            results["accepted"].append(s)
    return results


def write_report(results, path, header="validation report"):
    """Write counts + one line per non-accepted row. Creates parent dirs."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{header} — {datetime.now().isoformat(timespec='seconds')}",
             "counts: " + ", ".join(f"{c}={len(results.get(c, []))}" for c in CLASSIFICATIONS)]
    for cls in ("rejected", "suspicious", "legacy"):
        for s in results.get(cls, []):
            tok = s.get("token")
            tok_s = "-" if not tok else tok
            lines.append(f"[{cls}] {s.get('name', '?')} | set={s.get('set', '?')} | "
                         f"{s.get('marca', '?')} | token={tok_s} | {'; '.join(s.get('reasons', []))}")
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p