# AGENTS.md — es-audit

Facts about this repo and the shared task protocol for local agents.

## Environment
- No venv: no `.venv`/`venv`, no requirements.txt; `tools/*.py` run with system `python3` (stdlib only).
- Test suite: `tests/test_validation.py` (stdlib unittest, one test per validator rule). Run with `python3 -m unittest discover -s tests`. Fixtures in `tests/fixtures/` are synthetic (no real names).
- `index.html` — static single-page reviewer app (Spanish); loads `data/<set>.json` via `?set=<name>` (default `calibracion`).
- `data/` — one JSON per set (`calibracion.json`, `mgsm250.json`, `belebele175.json`); sets never carry answer keys.
- `tools/` — python3 utilities: `csv_to_set.py` (CSV → set JSON), `sheet_to_csv.py` (sheet export → per-annotator CSVs, validating tokens via `validate_rows.py`; report in `scratch/validation-report.txt`), `parse_results.py` (annotator reply text → CSV), `agreement.py` (CSVs → raw agreement + Fleiss kappa), `make_tokens.py` (per-annotator tokens → `anotacion/tokens.local.csv`, gitignored — never commit it).
- `tests/fixtures/` — sample CSVs used by the tools.
