#!/usr/bin/env python3
"""Turn a Google Sheet export of annotator answers into one CSV per annotator, ready for tools/agreement.py.
Usage: python3 tools/sheet_to_csv.py SHEET.csv OUTDIR [--all-versions]
Input: CSV from the sheet, columns "Marca temporal" (D/M/YYYY H:MM:SS), "Nombre", "Respuestas"
(multi-line text whose first line is the es-audit[:vN]|set|name|start|finished-or-parcial:k/n header,
then one line per item).
Keeps, per (annotator name, set), the row with the latest Marca temporal.
By default only rows whose header starts with "es-audit:v9|" are kept (others skipped and counted)."""
import argparse, csv, os, sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parse_results import parse_text

HEADER = ["set", "annotator", "status", "row", "code", "seconds", "comment", "rare", "rare_words"]


def parse_stamp(text):
    return datetime.strptime(text.strip(), "%d/%m/%Y %H:%M:%S")


def main():
    ap = argparse.ArgumentParser(description="One CSV per annotator from the sheet export.")
    ap.add_argument("sheet")
    ap.add_argument("outdir")
    ap.add_argument("--all-versions", action="store_true",
                    help="keep rows whose header has any version, not only es-audit:v9|")
    args = ap.parse_args()

    with open(args.sheet, newline="", encoding="utf-8") as f:
        sheet_rows = list(csv.DictReader(f))

    skipped = 0
    latest = {}  # (name, set) -> (stamp, status, marca, rows)

    for sr in sheet_rows:
        marca = sr.get("Marca temporal", "").strip()
        stamp = parse_stamp(marca)
        lines = [l.strip() for l in sr.get("Respuestas", "").splitlines() if l.strip()]
        head = next((l for l in lines if l.startswith("es-audit")), None)
        if head is None or (not args.all_versions and not head.startswith("es-audit:v9|")):
            skipped += 1
            continue
        _, set_, name, _, status = head.split("|", 4)
        rows = parse_text(sr.get("Respuestas", ""))
        key = (name, set_)
        if key not in latest or stamp > latest[key][0]:
            latest[key] = (stamp, status, marca, rows)

    os.makedirs(args.outdir, exist_ok=True)
    for (name, set_) in sorted(latest):
        _, status, marca, rows = latest[(name, set_)]
        coded = sum(1 for r in rows if (r[4] or "").strip())
        out = os.path.join(args.outdir, f"{set_}__{name.replace(' ', '_')}.csv")
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(HEADER)
            for r in rows:
                w.writerow(r)
        print(f"{name} [{set_}]: {coded} coded rows, status {status}, from {marca}")

    print(f"skipped: {skipped} rows (not v9)")


if __name__ == "__main__":
    main()
