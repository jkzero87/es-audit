#!/usr/bin/env python3
"""Genera las hojas de anotación del anotador principal (bloques de 50)."""
import json, os, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

BASE = os.path.expanduser("~/es-audit")
SETS = [("mgsm", "data/mgsm250.json"), ("belebele", "data/belebele175.json")]
BLOCK = 50
HEAD = ["set", "row", "en", "es", "juicio", "correccion", "nota"]
WIDTH = {"A": 10, "B": 6, "C": 70, "D": 70, "E": 12, "F": 50, "G": 30}

def main():
    out_dir = os.path.join(BASE, "anotacion")
    os.makedirs(out_dir, exist_ok=True)
    for name, path in SETS:
        out = os.path.join(out_dir, f"anotacion_{name}.xlsx")
        if os.path.exists(out):
            sys.exit(f"ya existe {out}: no se sobrescribe")
        items = sorted(json.load(open(os.path.join(BASE, path)))["items"], key=lambda x: x["row"])
        wb = Workbook()
        wb.remove(wb.active)
        for i in range(0, len(items), BLOCK):
            chunk = items[i:i + BLOCK]
            ws = wb.create_sheet(f"bloque_{i // BLOCK + 1:02d}")
            ws.append(HEAD)
            for c in ws[1]:
                c.font = Font(bold=True)
            for it in chunk:
                ws.append([name, it["row"], it["en"], it["es"], "", "", ""])
            dv = DataValidation(type="list", formula1='"misma,error"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"E2:E{len(chunk) + 1}")
            for col, w in WIDTH.items():
                ws.column_dimensions[col].width = w
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    c.alignment = Alignment(wrap_text=True, vertical="top")
            ws.freeze_panes = "C2"
        wb.save(out)
        print(out, len(items), "items", len(wb.sheetnames), "bloques")

if __name__ == "__main__":
    main()
