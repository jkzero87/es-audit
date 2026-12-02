#!/usr/bin/env python3
"""Build a data/<set>.json for the page from a CSV with columns row,english,spanish (extra columns ignored).
Usage: python3 tools/csv_to_set.py audit/calibration_20.csv calibracion "Calibración"
Never put expected labels in the JSON: the page is public."""
import csv, json, sys
src, name, title = sys.argv[1], sys.argv[2], sys.argv[3]
rows = list(csv.reader(open(src, encoding="utf-8")))[1:]
items = [{"row": int(r[0]), "en": r[1].strip(), "es": r[2].strip()} for r in rows if r]
json.dump({"set": name, "title": title, "items": items}, open("data/%s.json" % name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("data/%s.json" % name, len(items), "items")
