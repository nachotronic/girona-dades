"""Accidentes de trabajo (Departament d'Empresa i Treball, vía Anuari de l'Idescat) para la web: sección Feina.

Lee data/processed/sinistralitat/ (fuentes/sinistralitat.py) y los puestos de trabajo (asalariados y autónomos) por municipio de
Xifra (data/processed/xifra_treball/llocs.csv) para calcular la incidencia por comarca.
construir() devuelve {"prov": {id: gráfico}, "resum": texto}; ids:
  sin_sect  accidentes con baja en jornada por sector (% del total), provincia y Cataluña
  sin_com   accidentes con baja por 1.000 afiliados (asalariados y autónomos), comarca a comarca (Cataluña: índice de incidencia oficial)
  sin_evol  accidentes con baja, año a año (cuando haya más de un año)
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO, PROVINCIAS  # noqa: E402

D = RAIZ / "data" / "processed" / "sinistralitat"
LLOCS = RAIZ / "data" / "processed" / "xifra_treball" / "llocs.csv"
MUNIS = RAIZ / "data" / "processed" / "territorio" / "municipios.csv"
SECTORS = ["agri", "ind", "cons", "serv"]
# Comarcas repartidas entre provincias: el Idescat da la comarca entera y aquí solo tenemos los puestos de una parte
PARTIDES = {"17": {"Cerdanya", "Osona"}, "08": {"Osona", "Selva", "Moianès"}, "25": {"Cerdanya"}}


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def construir() -> dict:
    res = {"prov": {}, "resum": "sin datos"}
    if not (D / "provincies.csv").exists():
        return res
    p = pd.read_csv(D / "provincies.csv")
    any_ = int(p["any"].max())
    multi = len(AMBITO) > 1
    noms = ["Catalunya"] if multi else [PROVINCIAS[AMBITO[0]]["nom"]]
    claus = ["gi"] if multi else ["gi", "cat"]
    zona = {"gi": noms[0], "cat": "Catalunya"}
    u = p[p["any"] == any_]
    v = lambda z, s, t: u[(u["zona"] == zona[z]) & (u["sector"] == s) & (u["tipus"] == t)]["n"].sum()  # noqa: E731
    grups = []
    for s in SECTORS:
        g = {"g": s, "c": f"sin:{s}"}
        for z in claus:
            tot = v(z, "total", "amb")
            g[z] = _r(100 * v(z, s, "amb") / tot) if tot else None
        g["n"] = int(v("gi", s, "amb"))
        grups.append(g)
    abs_ = {k: int(v("gi", "total", k)) for k in ("amb", "greus", "mortals", "sense")}
    abs_ |= {"itinere": int(v("gi", "itinere", "amb")), "it_mortals": int(v("gi", "itinere", "mortals")),
             "cat_amb": int(v("cat", "total", "amb")), "cat_mortals": int(v("cat", "total", "mortals"))}
    res["prov"]["sin_sect"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": claus, "any": any_, "grups": grups, "nu": "acc", "abs": abs_}

    if (D / "comarques.csv").exists() and LLOCS.exists() and MUNIS.exists():
        c = pd.read_csv(D / "comarques.csv")
        c = c[(c["any"] == any_) & (c["tipus"] == "total") & (c["sector"] == "total")]
        m = pd.read_csv(MUNIS, dtype={"codi_ine": str})
        m = m[m["codi_ine"].str[:2].isin(AMBITO)]
        ll = pd.read_csv(LLOCS, dtype={"ine": str})
        ll = ll[ll["serie"].isin(["assal_total", "auton_total"]) & ll["ine"].isin(m["codi_ine"])]
        pers = sorted(x for x in ll["per"].unique() if x.startswith(str(any_)))
        if len(pers) < 4:
            pers = sorted(ll["per"].unique())[-4:]
        ll = ll[ll["per"].isin(pers)].groupby(["ine", "per"])["v"].sum().groupby("ine").mean()
        llc = ll.groupby(m.set_index("codi_ine")["nom_comarca"]).sum()
        fora = set().union(*(PARTIDES.get(x, set()) for x in AMBITO))
        grups = []
        for com, n in zip(c["comarca"], c["n"]):
            if com in llc.index and com not in fora and llc[com] > 0:
                grups.append({"g": com, "gi": _r(1000 * n / llc[com]), "n": int(n)})
        grups.sort(key=lambda g: -g["gi"])
        inc = pd.read_csv(D / "incidencia.csv") if (D / "incidencia.csv").exists() else pd.DataFrame(columns=["any", "fila", "sector", "v"])
        ic = inc[(inc["any"] == any_) & (inc["fila"] == "total") & (inc["sector"] == "total")]["v"]
        if len(ic):
            grups.append({"g": "Catalunya", "c": "sin:cat", "gi": _r(ic.iloc[0] / 100), "n": abs_["cat_amb"]})
        if grups:
            res["prov"]["sin_com"] = {"tipus": "barres", "u": "", "dec": 1, "claus": ["gi"], "any": any_, "grups": grups, "nu": "acc",
                                      "abs": {"pers": [pers[0], pers[-1]], "fora": sorted(fora & set(c["comarca"]))}}

    anys = sorted(p["any"].unique())
    if len(anys) > 1:
        series = {z: [[str(a), str(a), int(p[(p["any"] == a) & (p["zona"] == zona[z]) & (p["sector"] == "total") & (p["tipus"] == "amb")]["n"].sum())]
                      for a in anys] for z in claus}
        res["prov"]["sin_evol"] = {"tipus": "linia", "u": "", "dec": 0, "zero": True, "series": series}
    res["resum"] = f"accidentes {any_}: {abs_['amb']} con baja, {abs_['greus']} graves, {abs_['mortals']} mortales; {sorted(res['prov'])}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, x in r["prov"].items():
        print(k, json.dumps(x, ensure_ascii=False)[:900])
