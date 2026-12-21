"""Profesionales sanitarios colegiados (INE) para el mapa de la web de España, por provincia (nivel «com»).

Lee data/processed/colegiats/colegiats.csv (fuentes/colegiats.py). provincies() devuelve
{código de provincia: {clave: {año: valor}}}:
  cs_med    médicos colegiados no jubilados por 1.000 habitantes
  cs_med_n  médicos colegiados no jubilados (número)
  cs_inf    enfermeros colegiados no jubilados por 1.000 habitantes
  cs_far    farmacéuticos colegiados no jubilados por 1.000 habitantes
  cs_den    dentistas colegiados no jubilados por 1.000 habitantes
Solo en la web de España (en Girona y Cataluña el nivel «com» son las comarcas).
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.ambito import ESPANA  # noqa: E402

F = RAIZ / "data" / "processed" / "colegiats" / "colegiats.csv"
PROFS = ["med", "inf", "far", "den"]


def _r(v, d=2):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def taula() -> pd.DataFrame:
    if not F.exists():
        return pd.DataFrame(columns=["any", "prov", "prof", "tot", "act", "pob"])
    return pd.read_csv(F, dtype={"prov": str})


def provincies() -> dict:
    if not ESPANA:
        return {}
    t = taula()
    out: dict = {}
    for f in t.itertuples():
        if f.prov == "esp" or f.prof not in PROFS:
            continue
        o = out.setdefault(f.prov, {})
        a = str(int(f.any))
        # Algunos colegios no dicen si sus colegiados están jubilados (todo «No consta»): sin dato
        if not (f.act == f.act and f.act > 0):
            continue
        if f.pob:
            o.setdefault(f"cs_{f.prof}", {})[a] = _r(f.act / f.pob * 1000)
        if f.prof == "med":
            o.setdefault("cs_med_n", {})[a] = int(f.act)
    return out


if __name__ == "__main__":
    p = provincies()
    print(len(p), p.get("23"))
