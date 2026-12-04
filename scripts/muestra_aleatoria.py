#!/usr/bin/env python3
"""Muestra aleatoria simple ciega para el segundo anotador.

Lee exclusivamente los dos sets de auditoría (mgsm250.json y belebele175.json),
ordena los ids de cada set como cadenas, y extrae 30 ítems por set con
random.Random(20261204): primero MGSM y, con el mismo objeto Random
continuando, después Belebele. No lee ningún archivo de anotaciones ni etiquetas.
"""
import json
import random
import os

SEMENTE = 20261204
FECHA = "2026-12-04"
N = 30

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FUENTE_MGSM = "data/mgsm250.json"
FUENTE_BELEBELE = "data/belebele175.json"
SALIDA = os.path.join("data", "muestra_aleatoria_ids.json")


def ids_de_set(ruta):
    with open(os.path.join(REPO_ROOT, ruta), encoding="utf-8") as f:
        d = json.load(f)
    return sorted(str(it["row"]) for it in d["items"])


def main():
    ids_mgsm = ids_de_set(FUENTE_MGSM)
    ids_belebele = ids_de_set(FUENTE_BELEBELE)

    rng = random.Random(SEMENTE)
    muestra_mgsm = rng.sample(ids_mgsm, N)
    muestra_belebele = rng.sample(ids_belebele, N)

    resultado = {
        "semilla": SEMENTE,
        "fecha": FECHA,
        "mgsm": muestra_mgsm,
        "belebele": muestra_belebele,
        "fuente_mgsm": FUENTE_MGSM,
        "fuente_belebele": FUENTE_BELEBELE,
    }

    salida = os.path.join(REPO_ROOT, SALIDA)
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Escrito", SALIDA)


if __name__ == "__main__":
    main()
