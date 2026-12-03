#!/usr/bin/env python3
"""Agree across annotator CSV files produced by tools/parse_results.py.
Usage: python3 tools/agreement.py A.csv B.csv [C.csv ...]"""
import csv
import sys

VALID = {"O", "E", "U"}


def load(path):
    data = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            row = (r.get("row") or "").strip()
            code = (r.get("code") or "").strip().upper()
            if not row:
                continue
            if code in VALID:
                data[int(row)] = code
    return data


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 tools/agreement.py A.csv B.csv [C.csv ...]", file=sys.stderr)
        sys.exit(1)
    per_file = [load(p) for p in sys.argv[1:]]
    n_annotators = len(per_file)

    all_rows = set()
    for d in per_file:
        all_rows.update(d)

    rows = []
    for row in sorted(all_rows):
        codes = []
        ok = True
        for d in per_file:
            c = d.get(row)
            if c is None:
                ok = False
                break
            codes.append(c)
        if ok:
            rows.append((row, codes))

    for row, codes in rows:
        line = f"row {row}: {' '.join(codes)}"
        if len(set(codes)) > 1:
            line += " *"
        print(line)

    N = len(rows)
    k = sum(1 for _, codes in rows if len(set(codes)) == 1)
    pct = 100.0 * k / N if N else 0.0
    print(f"agreement: {k}/{N} ({pct:.1f}%)")

    # Fleiss kappa over categories O, E, U
    cats = ["O", "E", "U"]
    if N == 0:
        kappa = 0.0
    else:
        # per-row count table
        P_bar = 0.0
        col_totals = {c: 0 for c in cats}
        for _, codes in rows:
            counts = {c: codes.count(c) for c in cats}
            denom = n_annotators * (n_annotators - 1)
            P_bar += sum(v * (v - 1) for v in counts.values()) / denom if denom else 0.0
            for c in cats:
                col_totals[c] += counts[c]
        P_bar /= N
        total = N * n_annotators
        p = {c: col_totals[c] / total for c in cats}
        P_e = sum(v * v for v in p.values())
        kappa = (P_bar - P_e) / (1 - P_e) if (1 - P_e) else 0.0
    print(f"fleiss_kappa: {kappa:.4f}")


if __name__ == "__main__":
    main()
