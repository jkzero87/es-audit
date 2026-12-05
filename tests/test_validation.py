#!/usr/bin/env python3
"""Tests for tools/validate_rows.py (token validation in the sheet_to_csv analysis path).

Each rule gets one test, exercised against the synthetic fixture tests/fixtures/sheet.csv.
Run: python3 -m unittest discover -s tests -v   (or: python3 tests/test_validation.py)
"""
import csv, os, subprocess, sys, tempfile, unittest
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "tools"))
from validate_rows import (CLASSIFICATIONS, load_tokens, parse_submission,
                           validate_submissions, write_report)

FIXTURE = BASE / "tests" / "fixtures" / "sheet.csv"

# Tokens matching the synthetic fixture (the fixture itself carries no secrets).
TOKENS = {
    "FIXTOKA00000001": "Anotador A",
    "FIXTOKB00000002": "Anotador B",
    "FIXTOKC00000003": "Anotador C",
    "FIXTOKD00000004": "Anotador Doble",
    "FIXTOKD00000005": "Anotador Doble 2",
    "FIXTOKE00000013": "Anotador Diecinueve",
    "FIXTOKE00000014": "Anotador Codigo",
    "FIXTOKE00000015": "Anotador Rapido",
    "FIXTOKE00000016": "Anotador Lento",
    "FIXTOKE00000017": "Anotador Tiempo",
}


def parse_stamp(text):
    return datetime.strptime(text.strip(), "%d/%m/%Y %H:%M:%S")


def load_fixture_subs():
    with open(FIXTURE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    subs = []
    for sr in rows:
        marca = sr["Marca temporal"].strip()
        base = {"marca": marca, "stamp": parse_stamp(marca)}
        sub = parse_submission(sr["Respuestas"])
        if sub is None:
            base["malformed"] = True
            base["name"] = sr["Nombre"].strip()
            subs.append(base)
        else:
            sub.update(base)
            subs.append(sub)
    return subs


def classify(tokens=TOKENS, all_versions=False):
    return validate_submissions(load_fixture_subs(), tokens, all_versions=all_versions)


def by_name(res, name):
    return [s for cls in res.values() for s in cls if s.get("name") == name]


class TestValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = classify()

    # --- happy path ---------------------------------------------------------
    def test_accepted_row(self):
        subs = by_name(self.res, "Anotador A")
        self.assertEqual(len(subs), 1)
        self.assertIn(subs[0], self.res["accepted"])
        self.assertNotIn("reasons", subs[0])

    # --- rule: legacy (no t= field) -----------------------------------------
    def test_legacy_rows_listed_separately(self):
        self.assertEqual(len(self.res["legacy"]), 2)
        names = {s["name"] for s in self.res["legacy"]}
        self.assertEqual(names, {"Anotador Legado 1", "Anotador Legado 2"})
        for s in self.res["legacy"]:
            self.assertNotIn(s, self.res["accepted"])
            self.assertIn("legacy", s["reasons"][0])

    # --- rule: missing token --------------------------------------------------
    def test_missing_token_is_suspicious(self):
        subs = by_name(self.res, "Anotador Sin Token")
        self.assertIn(subs[0], self.res["suspicious"])
        self.assertTrue(any("missing token" in r for r in subs[0]["reasons"]))

    # --- rule: unknown token --------------------------------------------------
    def test_unknown_token_is_suspicious(self):
        subs = by_name(self.res, "Anotador Fake")
        self.assertIn(subs[0], self.res["suspicious"])
        self.assertTrue(any("unknown token" in r for r in subs[0]["reasons"]))

    # --- rule: absent tokens file -> every tokened row unverified -------------
    def test_absent_tokens_file_marks_everything_unverified(self):
        self.assertEqual(load_tokens("/nonexistent/tokens.local.csv"), {})
        res = classify(tokens={})
        self.assertEqual(len(res["accepted"]), 0)
        self.assertEqual(len(res["suspicious"]), 15)  # every tokened, right-version row
        for s in res["suspicious"]:
            self.assertTrue(any("unverified" in r for r in s["reasons"]), s["reasons"])
        self.assertEqual(len(res["legacy"]), 2)  # legacy is structural, unaffected

    # --- rule: wrong prefix or version ----------------------------------------
    def test_wrong_prefix_or_version_rejected(self):
        vieja = by_name(self.res, "Anotador Viejo")[0]
        self.assertIn(vieja, self.res["rejected"])
        v8 = by_name(self.res, "Anotador V8")[0]
        self.assertIn(v8, self.res["rejected"])
        self.assertTrue(all("wrong prefix or version" in r for r in vieja["reasons"] + v8["reasons"]))

    # --- rule: not exactly 20 items -------------------------------------------
    def test_not_exactly_20_items_rejected(self):
        s = by_name(self.res, "Anotador Diecinueve")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("not exactly 20 items" in r for r in s["reasons"]))

    # --- rule: codes outside O/E/U ---------------------------------------------
    def test_codes_outside_OEU_rejected(self):
        s = by_name(self.res, "Anotador Codigo")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("codes outside O/E/U" in r for r in s["reasons"]))

    # --- rule: item time < 3 s --------------------------------------------------
    def test_item_time_below_minimum_rejected(self):
        s = by_name(self.res, "Anotador Rapido")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("time < 3 s" in r for r in s["reasons"]))

    # --- rule: item time > 3600 s ------------------------------------------------
    def test_item_time_above_maximum_rejected(self):
        s = by_name(self.res, "Anotador Lento")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("time > 3600 s" in r for r in s["reasons"]))

    # --- rule: end before start ---------------------------------------------------
    def test_end_before_start_rejected(self):
        s = by_name(self.res, "Anotador Tiempo")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("end before start" in r for r in s["reasons"]))

    # --- rule: more than 3 submissions per token within 10 min --------------------
    def test_rate_limit_per_token(self):
        burst = by_name(self.res, "Anotador C")
        self.assertEqual(len(burst), 4)
        rejected = [s for s in burst if s in self.res["rejected"]]
        self.assertEqual(len(rejected), 1)  # the 4th within the 10-min window
        self.assertTrue(any("more than 3 submissions" in r for r in rejected[0]["reasons"]))
        self.assertEqual(sum(1 for s in burst if s in self.res["accepted"]), 3)

    # --- rule: same name under different tokens -----------------------------------
    def test_same_name_different_tokens_rejected(self):
        doble = by_name(self.res, "Anotador Doble")
        self.assertEqual(len(doble), 2)
        for s in doble:
            self.assertIn(s, self.res["rejected"])
            self.assertTrue(any("same name under different tokens" in r for r in s["reasons"]))

    # --- malformed rows are rejected, never crash ----------------------------------
    def test_malformed_row_rejected(self):
        s = by_name(self.res, "Anotador Roto · calibracion")[0]
        self.assertIn(s, self.res["rejected"])
        self.assertTrue(any("malformed" in r for r in s["reasons"]))

    # --- token file loading -----------------------------------------------------------
    def test_load_tokens_reads_labels(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tokens.local.csv"
            p.write_text("label,token,link\nX,ABC123,http://x?t=ABC123\n", encoding="utf-8")
            self.assertEqual(load_tokens(p), {"ABC123": "X"})

    # --- report -------------------------------------------------------------------------
    def test_report_lists_every_non_accepted_row(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_report(self.res, Path(d) / "sub" / "validation-report.txt")
            text = p.read_text(encoding="utf-8")
            counts = {c: len(self.res[c]) for c in CLASSIFICATIONS}
            self.assertEqual(counts, {"accepted": 5, "rejected": 11, "suspicious": 2, "legacy": 2})
            self.assertIn("accepted=5", text)
            non_accepted = sum(counts[c] for c in ("rejected", "suspicious", "legacy"))
            self.assertEqual(sum(1 for l in text.splitlines() if l.startswith("[")), non_accepted)

    # --- end to end through sheet_to_csv.py -----------------------------------------------
    def test_sheet_to_csv_writes_only_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            tokfile = d / "tokens.local.csv"
            with open(tokfile, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["label", "token", "link"])
                for tok, label in TOKENS.items():
                    w.writerow([label, tok, f"http://x?t={tok}"])
            outdir, report = d / "out", d / "scratch" / "validation-report.txt"
            r = subprocess.run(
                [sys.executable, str(BASE / "tools" / "sheet_to_csv.py"), str(FIXTURE), str(outdir),
                 "--tokens", str(tokfile), "--report", str(report)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("accepted=5", r.stdout)
            files = sorted(p.name for p in outdir.glob("*.csv"))
            self.assertEqual(files, ["calibracion__Anotador_A.csv", "calibracion__Anotador_B.csv",
                                     "calibracion__Anotador_C.csv"])
            with open(outdir / "calibracion__Anotador_A.csv", newline="", encoding="utf-8") as f:
                rows = list(csv.reader(f))
            self.assertEqual(len(rows), 21)  # header + 20 items
            self.assertIn("rejected=11", report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)