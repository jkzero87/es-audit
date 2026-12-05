#!/usr/bin/env python3
"""Turn a Google Sheet export of annotator answers into one CSV per annotator, ready for tools/agreement.py.
Usage: python3 tools/sheet_to_csv.py SHEET.csv OUTDIR [--all-versions] [--tokens FILE] [--report FILE]
Input: CSV from the sheet, columns "Marca temporal" (D/M/YYYY H:MM:SS), "Nombre", "Respuestas"
(multi-line text whose first line is the es-audit[:vN]|set|name|[t=token|]start|finished-or-parcial:k/n header,
then one line per item).

Every row goes through tools/validate_rows.py: only ACCEPTED rows (valid token + all rules)
reach the per-annotator CSVs. Rejected, suspicious and legacy rows are listed in the
validation report (default scratch/validation-report.txt); source rows are never deleted.
If the tokens file is absent, every tokened row is "unverified" and no row is accepted
(except nothing — legacy rows are reported, never analyzed)."""
import argparse, csv, os, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_rows import load_tokens, parse_submission, validate_submissions, write_report

HEADER = ["set", "annotator", "status", "row", "code", "seconds", "comment", "rare", "rare_words"]


def parse_stamp(text):
    return datetime.strptime(text.strip(), "%d/%m/%Y %H:%M:%S")


def main():
    ap = argparse.ArgumentParser(description="One CSV per annotator from the sheet export, with token validation.")
    ap.add_argument("sheet")
    ap.add_argument("outdir")
    ap.add_argument("--all-versions", action="store_true",
                    help="do not reject rows whose header is not es-audit:v9| (token rules still apply)")
    ap.add_argument("--tokens", default="anotacion/tokens.local.csv",
                    help="tokens CSV from tools/make_tokens.py (default: anotacion/tokens.local.csv)")
    ap.add_argument("--report", default="scratch/validation-report.txt",
                    help="validation report path (default: scratch/validation-report.txt)")
    args = ap.parse_args()

    tokens = load_tokens(args.tokens)
    if not tokens:
        print(f"warning: no valid tokens in {args.tokens} — every tokened row will be reported as unverified")

    with open(args.sheet, newline="", encoding="utf-8") as f:
        sheet_rows = list(csv.DictReader(f))

    subs = []
    for sr in sheet_rows:
        marca = sr.get("Marca temporal", "").strip()
        try:
            stamp = parse_stamp(marca)
        except ValueError:
            stamp = None
        base = {"marca": marca, "stamp": stamp}
        sub = parse_submission(sr.get("Respuestas", ""))
        if sub is None:
            base["malformed"] = True
            base["name"] = sr.get("Nombre", "").strip()  # only fallback: no header to read a name from
            subs.append(base)
        else:
            sub.update(base)
            subs.append(sub)

    results = validate_submissions(subs, tokens, all_versions=args.all_versions)
    report = write_report(results, args.report, header=f"validation report — {args.sheet}")

    os.makedirs(args.outdir, exist_ok=True)
    latest = {}  # (name, set) -> (stamp, status, marca, rows)  — accepted rows only
    for s in results["accepted"]:
        key = (s.get("name", ""), s.get("set", ""))
        if key not in latest or (s["stamp"] or datetime.min) > (latest[key][0] or datetime.min):
            latest[key] = (s["stamp"], s.get("finished"), s["marca"], s["rows"])

    for (name, set_) in sorted(latest):
        _, status, marca, rows = latest[(name, set_)]
        coded = sum(1 for r in rows if (r["code"] or "").strip())
        out = os.path.join(args.outdir, f"{set_}__{name.replace(' ', '_')}.csv")
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(HEADER)
            for r in rows:
                w.writerow([set_, name, status or "", r["row"], r["code"], r["secs"],
                            r["comment"], 1 if (r["rare"] or "").startswith("R:") else 0,
                            (r["rare"] or "")[2:] if (r["rare"] or "").startswith("R:") else ""])
        print(f"{name} [{set_}]: {coded} coded rows, status {status}, from {marca}")

    counts = ", ".join(f"{c}={len(results[c])}" for c in ("accepted", "rejected", "suspicious", "legacy"))
    print(f"validated {len(subs)} rows: {counts}")
    print(f"report: {report} (source rows untouched)")


if __name__ == "__main__":
    main()