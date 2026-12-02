#!/usr/bin/env python3
"""Turn the text an annotator sends (WhatsApp, email or the downloaded .txt) into a CSV.
Usage: python3 tools/parse_results.py revision.txt > results.csv
Codes: O same meaning, E meaning changed, A ambiguous, T wrong term, U not sure."""
import csv, sys
lines = [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
head = next(l for l in lines if l.startswith("es-audit|"))
_, set_, name, started, finished = head.split("|", 4)
w = csv.writer(sys.stdout)
w.writerow(["set", "annotator", "row", "code", "seconds", "comment"])
for l in lines[lines.index(head) + 1:]:
    parts = l.split("|", 3)
    if len(parts) == 4 and parts[0].isdigit():
        w.writerow([set_, name, parts[0], parts[1], parts[2], parts[3]])
