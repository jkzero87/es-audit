#!/usr/bin/env python3
"""Turn the text an annotator sends (WhatsApp, email or the downloaded .txt) into a CSV.
Usage: python3 tools/parse_results.py revision.txt > results.csv
Codes: O same answer, E answer changed, U not sure (T and A only in old answers).
rare = 1 when the annotator flagged words they would not use or understand (regional/unnatural), with the words."""
import csv, sys


def parse_text(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    head = next(l for l in lines if l.startswith("es-audit"))
    parts = head.split("|")
    # header: es-audit[:vN] | set | name | [t=token |] started | finished
    if len(parts) >= 6 and parts[3].startswith("t="):
        set_, name, started, finished = parts[1], parts[2], parts[4], parts[5]
    else:
        _, set_, name, started, finished = parts[:5]
    rows = []
    for l in lines[lines.index(head) + 1:]:
        parts = l.split("|", 4)
        if len(parts) >= 4 and parts[0].isdigit():
            rare = parts[4] if len(parts) == 5 else ""
            rows.append([set_, name, finished, parts[0], parts[1], parts[2], parts[3], 1 if rare.startswith("R:") else 0, rare[2:] if rare.startswith("R:") else ""])
    return rows


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        text = f.read()
    w = csv.writer(sys.stdout)
    w.writerow(["set", "annotator", "status", "row", "code", "seconds", "comment", "rare", "rare_words"])
    for row in parse_text(text):
        w.writerow(row)


if __name__ == "__main__":
    main()
