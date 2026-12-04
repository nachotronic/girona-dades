"""Banca para la web (sección «La provincia»): créditos y depósitos por habitante (Banco de España) y Euríbor (BCE).

Lee data/processed/banca/ (fuentes/banca.py) y la población semestral del INE de data/processed/imv/poblacio.csv.
Créditos y depósitos «de otros sectores residentes» = hogares y empresas (sin administraciones públicas).
Cataluña y España = suma de provincias (sin la parte «sin clasificar por provincia» ni la banca electrónica, que el BdE no reparte).

construir() devuelve {"prov": {id: gráfico}, "resum": texto}; ids bde_cred, bde_dep, bde_ratio, euribor.
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO, PROVINCIAS  # noqa: E402

P = RAIZ / "data" / "processed"
CAT = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _x(t: str) -> float:
    return round(int(t[:4]) + (int(t[5:7]) - 1) / 12, 4)


def construir() -> dict:
    res = {"prov": {}, "resum": "sin datos"}
    f = P / "banca" / "credit_diposit.csv"
    if not f.exists():
        return res
    b = pd.read_csv(f)
    noms = {}
    for c, k in CAT.items():
        for n in [PROVINCIAS[c]["nom"], *PROVINCIAS[c].get("alt", [])]:
            noms[n] = k
    # Fuera: totales, banca electrónica y desgloses «A la vista. …» / «A plazo. …»
    fora = {"Total nacional", "Sin clasificar por provincia", "Banca electrónica"}
    b = b[~b["prov"].str.contains(r"\. ", regex=True)]
    b["zona"] = b["prov"].map(noms)
    esp = b[~b["prov"].isin(fora)].groupby(["trimestre", "serie"], as_index=False)["valor"].sum().assign(zona="esp")
    cat = b[b["zona"].notna()].groupby(["trimestre", "serie"], as_index=False)["valor"].sum().assign(zona="cat")
    t = pd.concat([b[b["zona"].notna()][["trimestre", "serie", "valor", "zona"]], cat, esp], ignore_index=True)
    t = t[t["trimestre"] >= "2002-01"]
    pob = pd.read_csv(P / "imv" / "poblacio.csv") if (P / "imv" / "poblacio.csv").exists() else None
    if pob is None:
        return res
    pc = pob[pob["zona"].isin(CAT.values())].groupby("data", as_index=False)["tot"].sum().assign(zona="cat")
    pob = pd.concat([pob, pc], ignore_index=True)

    def hab(z, tri):
        s = pob[pob["zona"] == z]
        if s.empty:
            return None
        a = int(tri[:4]) * 12 + int(tri[5:7])
        k = (s["data"].str[:4].astype(int) * 12 + s["data"].str[5:7].astype(int) - a).abs().idxmin()
        return float(s.loc[k, "tot"])

    multi = len(AMBITO) > 1
    zones = {"gi": "cat", "bcn": "bcn", "lle": "lle", "tar": "tar", "esp": "esp"} if multi else {"gi": "gi", "cat": "cat", "esp": "esp"}
    w = t.pivot_table(index=["zona", "trimestre"], columns="serie", values="valor").reset_index()

    def serie(fn, dec=0):
        out = {}
        for k, z in zones.items():
            s = w[w["zona"] == z].sort_values("trimestre")
            pts = []
            for _, r in s.iterrows():
                v = fn(r, z)
                if v is not None and math.isfinite(v):
                    pts.append([_x(r["trimestre"]), f"{r['trimestre'][:4]}T{(int(r['trimestre'][5:7]) + 2) // 3}", _r(v, dec)])
            if pts:
                out[k] = pts
        return out

    per = lambda col: (lambda r, z: r[col] * 1000 / hab(z, r["trimestre"]) if pd.notna(r.get(col)) and hab(z, r["trimestre"]) else None)  # noqa: E731
    P_ = res["prov"]
    P_["bde_cred"] = {"tipus": "linia", "u": "€", "dec": 0, "series": serie(per("cred_osr"))}
    P_["bde_dep"] = {"tipus": "linia", "u": "€", "dec": 0, "series": serie(per("dep_osr"))}
    P_["bde_ratio"] = {"tipus": "linia", "u": "%", "dec": 0, "zero": False,
                       "series": serie(lambda r, z: 100 * r["cred_osr"] / r["dep_osr"] if pd.notna(r.get("cred_osr")) and r.get("dep_osr") else None)}
    gi = w[w["zona"] == zones["gi"]].sort_values("trimestre")
    if len(gi):
        u = gi.iloc[-1]
        pk = gi[gi["cred_osr"] == gi["cred_osr"].max()].iloc[0]
        P_["bde_cred"]["abs"] = {"cred": _r(u["cred_osr"] / 1e6, 2), "dep": _r(u["dep_osr"] / 1e6, 2),
                                 "max": _r(pk["cred_osr"] / 1e6, 2), "tmax": f"{pk['trimestre'][:4]}T{(int(pk['trimestre'][5:7]) + 2) // 3}"}
    fe = P / "banca" / "euribor.csv"
    if fe.exists():
        e = pd.read_csv(fe)
        e = e[e["mes"] >= "1999-01"]
        P_["euribor"] = {"tipus": "linia", "u": "%", "dec": 2, "zero": False, "noms": "euribor",
                         "series": {"gi": [[_x(m), m, _r(v, 2)] for m, v in zip(e["mes"], e["valor"])]}}
    res["resum"] = f"banca: {sorted(P_)}, último trimestre {w['trimestre'].max()}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:400])
