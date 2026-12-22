"""Gasto de los ayuntamientos en seguridad (Ministerio de Hacienda, liquidaciones CONPREL) para el mapa y el buscador.

Lee data/processed/liquidacions/seguretat.csv y seguretat_ref.csv (fuentes/liquidacions.py). construir() devuelve
  mun   {ine: {clave: {año: €/habitante}}}
  refs  {clave: {año: {gi, cat, esp}}}
  anys  {"sg": último año, "sg_avanc": 1 si el último año es avance}
Claves:
  pol  policía local: programas 130 (administración general de la seguridad) + 132 (seguridad y orden público)
  seg  política 13 entera: seguridad y movilidad ciudadana (policía, tráfico, transporte urbano, protección civil, bomberos)
  bom  programa 136, bomberos (solo donde el ayuntamiento lo paga)
"""
from __future__ import annotations

import math
import pathlib

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
P = RAIZ / "data" / "processed" / "liquidacions"
# Un ayuntamiento con más de esto por habitante en policía es casi seguro un error de la liquidación
MAX_POL = 2000
# En los pueblos muy pequeños una obra o un pago extraordinario dispara el gasto por habitante: se dejan fuera
MIN_POB = 1000


def _r(v, d=0):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def construir(municipios) -> dict:
    res = {"mun": {}, "refs": {}, "anys": {}, "resum": "sin datos"}
    f, fr = P / "seguretat.csv", P / "seguretat_ref.csv"
    if not f.exists():
        return res
    noms = {m["ine"] for m in municipios}
    s = pd.read_csv(f, dtype={"ine": str})
    s = s[s["ine"].isin(noms) & (s["pob"] >= MIN_POB)]
    s["pol"] = (s["s130"].fillna(0) + s["s132"]).where(s["s132"].notna()) / s["pob"]
    s["seg"] = s["s13"] / s["pob"]
    s["bom"] = s["s136"].where(s["s136"] > 0) / s["pob"]
    # 0 € en policía casi siempre es que la apuntan en otro programa (tráfico, administración general): sin dato
    s.loc[(s["pol"] > MAX_POL) | (s["pol"] <= 0), "pol"] = None
    for r in s.itertuples():
        for k in ("pol", "seg", "bom"):
            v = _r(getattr(r, k))
            if v is not None:
                res["mun"].setdefault(r.ine, {}).setdefault(k, {})[str(int(r.any))] = v
    if fr.exists():
        for r in pd.read_csv(fr).itertuples():
            a = str(int(r.any))
            if r.pob_p:
                res["refs"].setdefault("pol", {}).setdefault(a, {})[r.ambit] = _r((r.s130 + r.s132) / r.pob_p)
            if r.pob:
                res["refs"].setdefault("seg", {}).setdefault(a, {})[r.ambit] = _r(r.s13 / r.pob)
    if len(s):
        ult = int(s["any"].max())
        res["anys"]["sg"] = ult
        if "avanc" in s.columns and s.loc[s["any"] == ult, "avanc"].max() == 1:
            res["anys"]["sg_avanc"] = 1
        u = s[s["any"] == ult]
        res["resum"] = f"{ult}: {len(u)} municipios, {int(u['pol'].notna().sum())} con gasto en policía local"
    return res
