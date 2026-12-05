#!/usr/bin/env python3
"""Generate per-annotator review links with random tokens.

Usage: python3 tools/make_tokens.py "Juan Bejarano" "Andres Rojas" "Placeholder 1" "Placeholder 2"

Each annotator gets one random 12-char URL-safe token. Writes (label,token,link) to
anotacion/tokens.local.csv — that file is gitignored and must NEVER be committed:
it maps tokens to real people. Prints the links to open in a browser / send by WhatsApp.
"""
import argparse, csv, secrets, sys
from pathlib import Path

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
DEFAULT_BASE = "https://jkzero87.github.io/es-audit/"


def make_token(n=12):
    return "".join(secrets.choice(ALPHABET) for _ in range(n))


def main():
    ap = argparse.ArgumentParser(description="Per-annotator tokens + review links.")
    ap.add_argument("labels", nargs="+", help="one label per annotator (e.g. a name)")
    ap.add_argument("--set", default="calibracion", help="annotation set for the links (default: calibracion)")
    ap.add_argument("--base", default=DEFAULT_BASE, help="page base URL (default: GitHub Pages)")
    ap.add_argument("--out", default="anotacion/tokens.local.csv", help="output CSV (default: anotacion/tokens.local.csv)")
    args = ap.parse_args()

    out = Path(args.out)
    if out.exists():
        sys.exit(f"{out} already exists — refusing to overwrite. Delete it or pass --out.")
    out.parent.mkdir(parents=True, exist_ok=True)

    seen, rows = set(), []
    for label in args.labels:
        tok = make_token()
        while tok in seen:
            tok = make_token()
        seen.add(tok)
        link = args.base + "?set=" + args.set + "&t=" + tok
        rows.append((label, tok, link))

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "token", "link"])
        w.writerows(rows)

    for label, _tok, link in rows:
        print(f"{label}: {link}")
    print(f"\nwrote {out} — do NOT commit it (gitignored).")


if __name__ == "__main__":
    main()