# AGENTS.md — es-audit

Facts about this repo and the shared task protocol for local agents.

## Environment
- No venv: no `.venv`/`venv`, no requirements.txt; `tools/*.py` run with system `python3` (stdlib only).
- No test suite: `tests/` contains fixtures only (`a.csv`, `b.csv`, `sheet.csv`), no test files or test runner.
- `index.html` — static single-page reviewer app (Spanish); loads `data/<set>.json` via `?set=<name>` (default `calibracion`).
- `data/` — one JSON per set (`calibracion.json`, `mgsm250.json`, `belebele175.json`); sets never carry answer keys.
- `tools/` — python3 utilities: `csv_to_set.py` (CSV → set JSON), `sheet_to_csv.py` (sheet export → per-annotator CSVs), `parse_results.py` (annotator reply text → CSV), `agreement.py` (CSVs → raw agreement + Fleiss kappa).
- `tests/fixtures/` — sample CSVs used by the tools.

## How a task is done here
1. Before each step of a numbered task, print `STEP k/N`.
2. Change only the files the task names. Never move, rename or delete files, not even temporarily.
   If something blocks you, stop and report what blocked you.
3. Commit with `git add <exact paths>` (never `-a`); never push.
4. If a test from the task fails, fix the code, never the test, unless the task says the test is yours to write.
5. End with a VERIFY block: the verification commands you ran and their real output.
