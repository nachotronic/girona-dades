"""Ingreso Mínimo Vital para la web: gráficos y cifras de la sección Social y línea de la ficha.

La Seguridad Social solo publica el IMV por comunidad y provincia (dosier mensual desde enero de 2024),
así que no hay mapa municipal: se compara la provincia con Cataluña y España, y en la web de Cataluña
las cuatro provincias entre sí.

Tasas: personas beneficiarias por 1.000 habitantes y menores con complemento de ayuda para la infancia
(CAPI) por 100 menores de 18 años. Población: INE, Estadística Continua de Población (1 de enero y 1 de
julio, la fecha más cercana al mes), en data/processed/imv/poblacio.csv (lo escribe fuentes/imv.py).

construir() devuelve {"prov": {id: gráfico}, "x": cifras, "resum": texto}.
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO  # noqa: E402

P = RAIZ / "data" / "processed"
F = P / "imv" / "imv_provincia.csv"
FPOB = P / "imv" / "poblacio.csv"
PROV = {"Barcelona": "bcn", "Girona": "gi", "Lleida": "lle", "Tarragona": "tar"}
CODI = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}
CAT = list(PROV.values())


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _poblacio():
    """{zona: [(mes 'AAAA-MM', total, menores de 18)]} para bcn, gi, lle, tar, cat y esp."""
    if not FPOB.exists():
        return {}
    d = pd.read_csv(FPOB)
    c = d[d["zona"].isin(CAT)].groupby("data", as_index=False)[["tot", "men"]].sum().assign(zona="cat")
    d = pd.concat([d, c], ignore_index=True)
    return {z: sorted(zip(g["data"], g["tot"], g["men"])) for z, g in d.groupby("zona")}


def _pob(pob, zona, mes):
    s = pob.get(zona)
    if not s:
        return None, None
    a = int(mes[:4]) * 12 + int(mes[5:7])
    _, t, m = min(s, key=lambda x: abs(int(x[0][:4]) * 12 + int(x[0][5:7]) - a))
    return t, m


def _x(mes: str) -> float:
    return round(int(mes[:4]) + (int(mes[5:7]) - 1) / 12, 4)


def construir() -> dict:
    res = {"prov": {}, "x": None, "resum": "sin datos"}
    if not F.exists():
        return res
    t = pd.read_csv(F, dtype={"mes": str})
    t["zona"] = None
    t.loc[(t["ccaa"] == "CATALUÑA") & t["prov"].isin(PROV), "zona"] = t["prov"].map(PROV)
    t.loc[(t["ccaa"] == "CATALUÑA") & (t["prov"] == "Total"), "zona"] = "cat"
    t.loc[(t["ccaa"] == "Total"), "zona"] = "esp"
    t = t[t["zona"].notna()].sort_values("mes")
    pob = _poblacio()
    multi = len(AMBITO) > 1
    # en la web de Cataluña la serie del territorio («gi») es Cataluña
    zones = {"gi": "cat", "esp": "esp"} if multi else {"gi": "gi", "cat": "cat", "esp": "esp"}

    def taxa(z, mes, col, men=False):
        r = t[(t["zona"] == z) & (t["mes"] == mes)]
        pt, pm = _pob(pob, z, mes)
        d = pm if men else pt
        if r.empty or not d:
            return None
        return float(r[col].iloc[0]) / d * (100 if men else 1000)

    mesos = sorted(t["mes"].unique())
    ser = {k: [[_x(m), m, _r(taxa(z, m, "benef"), 1)] for m in mesos if taxa(z, m, "benef") is not None] for k, z in zones.items()}
    if ser.get("gi"):
        res["prov"]["soc_imv"] = {"tipus": "linia", "u": "", "dec": 1, "zero": True, "series": ser}
    ser = {k: [[_x(m), m, _r(taxa(z, m, "menors_capi", True), 1)] for m in mesos if taxa(z, m, "menors_capi", True) is not None] for k, z in zones.items()}
    if ser.get("gi"):
        res["prov"]["soc_imv_men"] = {"tipus": "linia", "u": "", "dec": 1, "zero": True, "series": ser}
    ult = mesos[-1]
    # Las cuatro provincias, Cataluña y España, último mes
    grups = []
    for nom, k in [*PROV.items(), ("cat", "cat"), ("esp", "esp")]:
        v = taxa(k, ult, "benef")
        if v is not None:
            grups.append({"g": nom, "c": f"z:{k}" if k in ("cat", "esp") else None, "gi": _r(v, 1)})
    if grups:
        cap = [g for g in grups if g["c"] not in ("z:cat", "z:esp")]
        cap.sort(key=lambda g: -g["gi"])
        res["prov"]["soc_imv_prov"] = {"tipus": "barres", "u": "", "dec": 1, "claus": ["gi"], "noms": "soc_imv_prov", "mes": ult,
                                        "grups": cap + [g for g in grups if g["c"] in ("z:cat", "z:esp")]}

    def xifra(z):
        r = t[(t["zona"] == z) & (t["mes"] == ult)]
        if r.empty:
            return None
        r = r.iloc[0]
        a = t[(t["zona"] == z) & (t["mes"] == f"{int(ult[:4]) - 1}{ult[4:]}")]
        return {"llars": int(r["llars"]), "benef": int(r["benef"]), "b1000": _r(taxa(z, ult, "benef"), 1),
                "men": int(r["menors_capi"]), "m100": _r(taxa(z, ult, "menors_capi", True), 1),
                "quantia": _r(r["quantia_llar"], 0), "dones": _r(100 * r["tit_dones"] / r["llars"], 0),
                "ext": _r(100 * r["tit_ext"] / r["llars"], 0),
                "var": _r(100 * (r["benef"] / a["benef"].iloc[0] - 1), 0) if len(a) else None}

    x = {"mes": ult, "terr": xifra(zones["gi"]), "cat": xifra("cat"), "esp": xifra("esp"),
         "prov": {c: {"b1000": _r(taxa(k, ult, "benef"), 1), "benef": int(t[(t["zona"] == k) & (t["mes"] == ult)]["benef"].iloc[0])}
                  for c, k in CODI.items() if not t[(t["zona"] == k) & (t["mes"] == ult)].empty and taxa(k, ult, "benef") is not None}}
    res["x"] = x
    tt = x["terr"] or {}
    res["resum"] = f"IMV {mesos[0]}–{ult}: {tt.get('benef')} personas, {tt.get('b1000')} por 1.000 hab., gráficos {sorted(res['prov'])}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    print(json.dumps(r["x"], ensure_ascii=False))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:600])
