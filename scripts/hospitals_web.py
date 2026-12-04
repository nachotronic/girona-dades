"""Hospitales (Catálogo Nacional de Hospitales, Ministerio de Sanidad) para la web: sección Salud.

Lee data/processed/hospitals/ (fuentes/hospitals.py) y la población de data/processed/imv/poblacio.csv.
construir() devuelve {"salut": {id: gráfico}, "resum": texto}; ids:
  hosp_llits  camas por 1.000 habitantes por clase de hospital (Girona, Cataluña, España)
  hosp_dep    % de camas según quién gestiona el hospital y si está en la red pública
  hosp_equip  equipos de alta tecnología por 100.000 habitantes
  hosp_llista camas hospital por hospital
  hosp_evol   camas por 1.000 habitantes, año a año (si hay más de un catálogo)
En la web de Cataluña (AMBITO con varias provincias) «gi» es el total del ámbito y no hay columna «cat».
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO  # noqa: E402

D = RAIZ / "data" / "processed" / "hospitals"
POB = RAIZ / "data" / "processed" / "imv" / "poblacio.csv"
CAT = ["08", "17", "25", "43"]
ZPOB = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}
CLASSES = [("Hospitales Generales", "gen"), ("Hospitales de media y larga estancia", "mle"),
           ("Hospitales de salud mental y tratamiento de toxicomanías", "sm")]
EQUIPS = ["TAC", "RMN", "MAMO", "ALI", "HEM", "PET"]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _classe(c: str) -> str:
    return next((k for n, k in CLASSES if str(c).strip().lower() == n.lower()), "alt")


def _gestio(dep: str, conc: str) -> str:
    dep, conc = str(dep).lower(), str(conc).lower()
    if not any(x in dep for x in ("privad", "mútua", "mutua", "no gubernamental", "benéfic", "benefic", "cruz roja", "iglesia")):
        return "pub"
    if "red de utiliz" in conc or "sustitut" in conc:
        return "xhup"
    if "parcial" in conc:
        return "conc"
    return "priv"


def _poblacio(any_: int) -> dict[str, float]:
    p = pd.read_csv(POB, dtype={"data": str})
    p = p[p["data"] <= f"{any_}-01"]
    p = p[p["data"] == p["data"].max()]
    z = dict(zip(p["zona"], p["tot"]))
    z["cat"] = sum(z.get(x, 0) for x in ZPOB.values())
    return z


def construir() -> dict:
    res = {"salut": {}, "resum": "sin datos"}
    if not (D / "hospitals.csv").exists() or not POB.exists():
        return res
    h = pd.read_csv(D / "hospitals.csv", dtype={"prov": str, "muni": str, "codcnh": str})
    h["llits"] = pd.to_numeric(h["llits"], errors="coerce").fillna(0)
    any_ = int(h["any"].max())
    multi = len(AMBITO) > 1
    claus = ["gi", "esp"] if multi else ["gi", "cat", "esp"]
    zona = {"gi": AMBITO, "cat": CAT, "esp": None}
    pz = {"gi": "cat" if multi else "gi", "cat": "cat", "esp": "esp"}

    def sel(df, k):
        return df if zona[k] is None else df[df["prov"].isin(zona[k])]

    def per(any_):
        pob = _poblacio(any_)
        return {k: pob.get(pz[k]) for k in claus}

    u = h[h["any"] == any_].copy()
    u["cl"] = u["classe"].map(_classe)
    u["ge"] = [_gestio(a, b) for a, b in zip(u["dependencia"], u["concert"])]
    pob = per(any_)
    S = res["salut"]
    grups = []
    for k in [c for _, c in CLASSES] + ["alt"]:
        g = {"g": k, "c": f"hs:{k}"}
        for z in claus:
            s = sel(u, z)
            g[z] = _r(1000 * s[s["cl"] == k]["llits"].sum() / pob[z], 2) if pob[z] else None
        grups.append(g)
    gi = sel(u, "gi")
    abs_ = {z: _r(1000 * sel(u, z)["llits"].sum() / pob[z], 2) for z in claus if pob[z]}
    abs_ |= {"llits": int(gi["llits"].sum()), "n": int(len(gi)), "gen": int(gi[gi["cl"] == "gen"]["llits"].sum())}
    S["hosp_llits"] = {"tipus": "barres", "u": "", "dec": 2, "claus": claus, "any": any_, "grups": grups, "abs": abs_}

    grups = []
    for k in ("pub", "xhup", "conc", "priv"):
        g = {"g": k, "c": f"hs:{k}"}
        for z in claus:
            s = sel(u, z)
            g[z] = _r(100 * s[s["ge"] == k]["llits"].sum() / s["llits"].sum(), 1) if s["llits"].sum() else None
        grups.append(g)
    S["hosp_dep"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": claus, "any": any_, "grups": grups}

    if (D / "equips.csv").exists():
        e = pd.read_csv(D / "equips.csv", dtype={"prov": str})
        e = e[e["any"] == any_]
        grups = []
        for q in EQUIPS:
            g = {"g": q.lower(), "c": f"hs:{q.lower()}"}
            for z in claus:
                s = sel(e, z)
                g[z] = _r(100000 * s[s["equip"] == q]["n"].sum() / pob[z], 2) if pob[z] else None
            g["n"] = int(sel(e, "gi")[lambda x: x["equip"] == q]["n"].sum())
            grups.append(g)
        dial = {z: _r(100000 * sel(e, z)[lambda x: x["equip"] == "DIAL"]["n"].sum() / pob[z], 1) for z in claus if pob[z]}
        S["hosp_equip"] = {"tipus": "barres", "u": "", "dec": 2, "claus": claus, "any": any_, "grups": grups, "nu": "equips",
                           "abs": {"dial": dial, "n_dial": int(sel(e, "gi")[lambda x: x["equip"] == "DIAL"]["n"].sum())}}

    ll = gi.sort_values("llits", ascending=False).head(25)
    S["hosp_llista"] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi"], "any": any_,
                        "grups": [{"g": r.nom, "gi": int(r.llits)} for r in ll.itertuples()],
                        "abs": {"priv": int(gi[gi["ge"] == "priv"]["llits"].sum())}}

    anys = sorted(h["any"].unique())
    if len(anys) > 1:
        series = {z: [] for z in claus}
        for a in anys:
            s0 = h[h["any"] == a]
            p = per(int(a))
            for z in claus:
                if p[z]:
                    series[z].append([str(a), str(a), _r(1000 * sel(s0, z)["llits"].sum() / p[z], 2)])
        S["hosp_evol"] = {"tipus": "linia", "u": "", "dec": 2, "zero": True, "series": series}
    res["resum"] = f"hospitales {any_}: {abs_['n']} centros, {abs_['llits']} camas, {abs_.get('gi')} por 1.000 hab."
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, x in r["salut"].items():
        print(k, json.dumps(x, ensure_ascii=False)[:700])
