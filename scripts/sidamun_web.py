"""SIDAMUN (MITECO) para la web: mapa por municipio, bloque de la ficha y referencias.

Lee data/processed/sidamun/ (fuentes/sidamun.py):
  valors.csv      ine, clau, valor       (indicadores de los mapas de SIDAMUN, municipios del ámbito)
  provincies.csv  prov, clau, suma, mediana, mitjana_pob, pob, n   (cada provincia y España, «00»)
  detall.csv      ine, nom, hosp, t_hosp, autov, t_autov, m5, t5, m20, t20, m50, t50, degurba, fua (si existe)

construir(ines) devuelve:
  mun   {ine: {"t_hosp", "t_autov", "t5", "t20", "t50" (minutos en coche), "optica", "dental", "correus", "farmacia",
               "csalut", "consultori", "hospitals" (número), "optica_h", "dental_h", "correus_h" (por 10.000 hab.),
               "inc_cc", "sequera", "nucli" (%), "entitats",
               "hosp", "autov", "m5", "m20", "m50", "degurba", "fua" (nombres; solo con detalle)}}
  ref   {id del mapa: {"gi": ámbito, "cat": Cataluña, "esp": España}}
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO  # noqa: E402

P = RAIZ / "data" / "processed" / "sidamun"
CAT = ["08", "17", "25", "43"]
PER_HAB = ["optica", "dental", "correus", "farmacia", "ap"]
# Claves sumadas: atención primaria = centros de salud + consultorios locales
SUMES = {"ap": ["csalut", "consultori"]}
TEMPS = ["t_hosp", "t_autov", "t5", "t20", "t50"]
PCT = ["inc_cc", "sequera"]
# Indicador del mapa -> clave
MAPA = {"sdm_hosp": "t_hosp", "sdm_autov": "t_autov", "sdm_t5": "t5", "sdm_t20": "t20", "sdm_t50": "t50",
        "sdm_optica": "optica_h", "sdm_dental": "dental_h", "sdm_correus": "correus_h", "sdm_inc_cc": "inc_cc",
        "sdm_farmacia": "farmacia_h", "sdm_ap": "ap_h"}


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _ref(pv: pd.DataFrame, provs: list[str], clau: str) -> float | None:
    """Referencia de un grupo de provincias: tiempos y % = media ponderada por población; por habitante = suma/población."""
    base = clau[:-2] if clau.endswith("_h") else clau
    x = pv[(pv["clau"].isin(SUMES.get(base, [base]))) & (pv["prov"].isin(provs))]
    if x.empty:
        return None
    if clau.endswith("_h"):
        pob = pv[(pv["clau"] == "pob") & (pv["prov"].isin(provs))]["suma"].sum()
        return _r(x["suma"].sum() / pob * 10000, 2) if pob else None
    w = x["pob"].sum()
    return _r((x["mitjana_pob"] * x["pob"]).sum() / w, 1) if w else None


def construir(ines: list[str]) -> dict:
    v = pd.read_csv(P / "valors.csv", dtype={"ine": str})
    pv = pd.read_csv(P / "provincies.csv", dtype={"prov": str})
    pv["prov"] = pv["prov"].str.zfill(2)
    w = v.pivot_table(index="ine", columns="clau", values="valor", aggfunc="last")
    det = pd.read_csv(P / "detall.csv", dtype=str).set_index("ine") if (P / "detall.csv").exists() else pd.DataFrame()
    mun = {}
    for ine in ines:
        if ine not in w.index:
            continue
        r = w.loc[ine].copy()
        for k, parts in SUMES.items():
            if all(c in r.index and pd.notna(r[c]) for c in parts):
                r[k] = sum(r[c] for c in parts)
        o = {}
        for k, x in r.items():
            if pd.notna(x):
                o[k] = _r(x, 1 if k in TEMPS or k in PCT or k == "nucli" else 0)
        pob = r.get("pob")
        if pob and pd.notna(pob) and pob > 0:
            for k in PER_HAB:
                if pd.notna(r.get(k)):
                    o[k + "_h"] = _r(r[k] / pob * 10000, 2)
        if ine in det.index:
            d = det.loc[ine]
            for k in ["hosp", "autov", "m5", "m20", "m50", "degurba", "fua"]:
                s = d.get(k)
                if isinstance(s, str) and s.strip() and s.strip() != "%null%":
                    o[k] = s.strip()
            # Los tiempos del detalle llevan un decimal más fiable que los del mapa (formateados)
            for k in TEMPS:
                try:
                    t = float(d.get(k))
                    if math.isfinite(t):
                        o[k] = _r(t, 1)
                except (TypeError, ValueError):
                    pass
        o.pop("pob", None)
        mun[ine] = o
    ref = {}
    for id_, clau in MAPA.items():
        ref[id_] = {k: x for k, x in {"gi": _ref(pv, AMBITO, clau), "cat": _ref(pv, CAT, clau), "esp": _ref(pv, ["00"], clau)}.items() if x is not None}
    n_det = sum(1 for o in mun.values() if "hosp" in o)
    return {"mun": mun, "ref": ref, "resum": f"{len(mun)} municipios, {n_det} con detalle (hospital, autovía y ciudades más cercanas)"}


if __name__ == "__main__":
    import json
    terr = pd.read_csv(RAIZ / "data" / "processed" / "territorio" / "municipios.csv", dtype=str)
    o = construir(list(terr["codi_ine"]))
    print(o["resum"])
    print(json.dumps(o["ref"], ensure_ascii=False))
    print(json.dumps(o["mun"].get("17079"), ensure_ascii=False))
