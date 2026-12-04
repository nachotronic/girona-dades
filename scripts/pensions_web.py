"""Pensiones contributivas (Seguridad Social) para la web: sección «La provincia».

Lee data/processed/pensions/ (fuentes/pensions.py): último mes publicado. Cataluña = suma de las cuatro
provincias (pensión media ponderada por el número de pensiones); España = «Total Nacional».
construir() devuelve {"prov": {id: gráfico}, "resum": texto}; ids ss_classe, ss_sexe, ss_trams.
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO  # noqa: E402

D = RAIZ / "data" / "processed" / "pensions"
CATP = {"barcelona": "bcn", "girona": "gi", "lleida": "lle", "tarragona": "tar"}
TRAMS = [(0, "t600"), (600, "t900"), (900, "t1200"), (1200, "t2000"), (2000, "t3000"), (3000, "t3000m")]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _zona(p: str):
    p = p.strip().lower()
    return CATP.get(p) or ("esp" if p.startswith("total nacional") else None)


def construir() -> dict:
    res = {"prov": {}, "resum": "sin datos"}
    if not (D / "classes.csv").exists():
        return res
    c = pd.read_csv(D / "classes.csv", dtype={"mes": str})
    mes = c["mes"].max()
    c = c[c["mes"] == mes].copy()
    c["zona"] = c["prov"].map(_zona)
    c = c[c["zona"].notna()]
    c["imp"] = c["n"] * c["mitjana"]
    cat = c[c["zona"].isin(CATP.values())].groupby(["classe", "sexe"], as_index=False)[["n", "imp"]].sum().assign(zona="cat")
    c = pd.concat([c, cat], ignore_index=True)
    c["mitjana"] = c["imp"] / c["n"]
    multi = len(AMBITO) > 1
    claus = ["gi", "esp"] if multi else ["gi", "cat", "esp"]
    z = {"gi": "cat", "esp": "esp"} if multi else {"gi": "gi", "cat": "cat", "esp": "esp"}
    v = lambda zona, cl, sx, col="mitjana": c[(c["zona"] == zona) & (c["classe"] == cl) & (c["sexe"] == sx)][col]  # noqa: E731
    grups = []
    for cl in ("jub", "viud", "incap", "orf"):
        g = {"g": cl, "c": f"ss:{cl}"}
        for k in claus:
            s = v(z[k], cl, "t")
            g[k] = _r(s.iloc[0], 0) if len(s) else None
        n = v(z["gi"], cl, "t", "n")
        g["n"] = int(n.iloc[0]) if len(n) else None
        grups.append(g)
    tot = {k: v(z[k], "total", "t") for k in claus}
    res["prov"]["ss_classe"] = {"tipus": "barres", "u": "€", "dec": 0, "claus": claus, "mes": mes, "nu": "pens", "grups": grups,
                                "abs": {k: _r(s.iloc[0], 0) for k, s in tot.items() if len(s)} | {"n": int(v(z["gi"], "total", "t", "n").iloc[0])}}
    grups = []
    for sx in ("h", "d"):
        g = {"g": sx, "c": f"ss:{sx}"}
        for k in claus:
            s = v(z[k], "jub", sx)
            g[k] = _r(s.iloc[0], 0) if len(s) else None
        grups.append(g)
    res["prov"]["ss_sexe"] = {"tipus": "barres", "u": "€", "dec": 0, "claus": claus, "mes": mes, "grups": grups}
    if (D / "trams.csv").exists():
        t = pd.read_csv(D / "trams.csv", dtype={"mes": str})
        t = t[t["mes"] == t["mes"].max()].copy()
        t["zona"] = t["prov"].map(_zona)
        t = t[t["zona"].notna()]
        t = pd.concat([t, t[t["zona"].isin(CATP.values())].groupby("tram", as_index=False)["n"].sum().assign(zona="cat")], ignore_index=True)

        def baix(tr):
            m = re.search(r"([\d.]+,\d\d)", tr)
            if not m:
                return None
            x = float(m.group(1).replace(".", "").replace(",", "."))
            return 0 if tr.lower().startswith("hasta") else x
        t["min"] = t["tram"].map(baix)
        t = t[t["min"].notna()]
        t["grup"] = t["min"].map(lambda x: [k for lo, k in TRAMS if x >= lo][-1])
        grups = []
        for _, k in TRAMS:
            g = {"g": k, "c": f"ss:{k}"}
            for cl in claus:
                s = t[t["zona"] == z[cl]]
                g[cl] = _r(100 * s[s["grup"] == k]["n"].sum() / s["n"].sum(), 1) if s["n"].sum() else None
            grups.append(g)
        res["prov"]["ss_trams"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": claus, "mes": mes, "grups": grups}
    res["resum"] = f"pensiones {mes}: {sorted(res['prov'])}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, x in r["prov"].items():
        print(k, json.dumps(x, ensure_ascii=False)[:600])
