"""Registros de plantas de GBIF para la web (fuente gbif).

construir(municipios) devuelve un dict con:
  mun    {ine: {reg, dens, esp, intro, intro_p, inv, top: [[clau, n]], ti: [[clau, n]]}}
  sec    {cusec: {"gb_reg": .., "gb_dens": .., "gb_esp": ..}}
  refs   {"gb_esp": {"gi": .., "cat": ..}, ...}   valor del ámbito (y de Cataluña en la web de Girona)
  prov   gráficos de la sección Medi ambient
  noms   {clau: [nombre catalán, nombre castellano, nombre científico]}
  xifres cifras de cabecera
  data   fecha de la descarga
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

D = RAIZ / "data" / "processed" / "gbif"
ANY0 = 1950  # primer año del gráfico de registros por año
CIUTADANS = {"50c9509d-22c7-4a22-a47d-8c48425ef4a7", "14d5676a-2c54-4f94-9023-1e8dcd822aa0", "7a3679ef-5582-4aaa-81f0-8c2545cafc81"}
# Nombres cortos de las fuentes más grandes
FONTS_CURT = {
    "a4b7c71e-fc73-434e-a008-d63c222179d0": "FloraCAT (bibliografia botànica)",
    "d4aa2255-f927-4220-af22-2958298733b7": "SIVIM (inventaris de vegetació)",
    "50c9509d-22c7-4a22-a47d-8c48425ef4a7": "iNaturalist",
    "4cf3eec1-b902-40c9-b15b-05c5fe5928b6": "Anthos (Real Jardín Botánico)",
    "14d5676a-2c54-4f94-9023-1e8dcd822aa0": "Pl@ntNet (identificació automàtica)",
    "7a3679ef-5582-4aaa-81f0-8c2545cafc81": "Pl@ntNet (revisades)",
}
MIN_REG_DENS = 1  # sin registros no hay densidad que mostrar (sale 0)


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _parells(txt) -> list[list[int]]:
    if not isinstance(txt, str) or not txt:
        return []
    return [[int(k), int(n)] for k, n in (x.split(":") for x in txt.split("|") if ":" in x)]


def construir(municipios) -> dict:
    res = {"mun": {}, "sec": {}, "refs": {}, "prov": {}, "noms": {}, "xifres": {}, "data": None, "resum": "sin datos"}
    fm = D / "municipis.csv"
    if not fm.exists():
        return res
    estat = json.loads((D / "estat.json").read_text()) if (D / "estat.json").exists() else {}
    res["data"] = estat.get("data")
    noms_m = {m["ine"]: _nom(m["nom"]) for m in municipios}
    dm = pd.read_csv(fm, dtype={"ine": str})
    dm = dm[dm["ine"].isin(noms_m)]
    usats: set[int] = set()
    for _, r in dm.iterrows():
        top, ti = _parells(r.get("top")), _parells(r.get("top_intro"))
        usats |= {k for k, _ in top + ti}
        res["mun"][r["ine"]] = {
            "reg": int(r["reg"]), "dens": _r(r["reg"] / r["km2"], 1) if r["km2"] else None, "esp": int(r["esp"]),
            "intro": int(r["intro_esp"]), "inv": int(r["inv_esp"]),
            "intro_p": _r(100 * r["intro_reg"] / r["reg_esp"], 1) if r["reg_esp"] else None,
            "top": top, "ti": ti,
        }
    fs = D / "seccions.csv"
    if fs.exists():
        ds = pd.read_csv(fs, dtype={"cusec": str, "ine": str})
        for _, r in ds.iterrows():
            res["sec"][r["cusec"]] = {"gb_reg": int(r["reg"]), "gb_esp": int(r["esp"]), "gb_dens": _r(r["reg"] / r["km2"], 0) if r["km2"] else None}

    amb = json.loads((D / "ambit.json").read_text(encoding="utf-8")) if (D / "ambit.json").exists() else {}
    km2 = float(dm["km2"].sum())
    gi = amb.get("gi", {})
    # Referencias: el ámbito, con los registros precisos como en los municipios
    res["refs"] = {"gb_reg": {"gi": int(dm["reg"].sum())}, "gb_dens": {"gi": _r(dm["reg"].sum() / km2, 1)}}
    if gi.get("esp_prec") is not None:
        res["refs"]["gb_esp"] = {"gi": gi["esp_prec"]}
    for k_ref, k in (("gb_intro", "intro_esp_p"), ("gb_inv", "inv_esp_p")):
        if gi.get(k) is not None:
            res["refs"][k_ref] = {"gi": gi[k]}
    if gi.get("reg_esp_p"):
        res["refs"]["gb_intro_p"] = {"gi": _r(100 * gi["intro_reg_p"] / gi["reg_esp_p"], 1)}
    cat = amb.get("cat")
    if cat and cat is not gi and cat != gi:
        if cat.get("esp_prec") is not None:
            res["refs"]["gb_esp"]["cat"] = cat["esp_prec"]
        if cat.get("reg_esp_p"):
            res["refs"].setdefault("gb_intro_p", {})["cat"] = _r(100 * cat["intro_reg_p"] / cat["reg_esp_p"], 1)
        for k_ref, k in (("gb_intro", "intro_esp_p"), ("gb_inv", "inv_esp_p")):
            if cat.get(k) is not None:
                res["refs"].setdefault(k_ref, {})["cat"] = cat[k]

    if gi:
        # Registros por año: todos y los de las aplicaciones ciudadanas (iNaturalist y Pl@ntNet)
        anys = {int(a): n for a, n in gi.get("anys", {}).items()}
        cit = {int(a): n for a, n in gi.get("anys_cit", {}).items()}
        ult = max(anys) if anys else None
        any_actual = int(str(res["data"] or "0000")[:4])
        fi = ult - 1 if ult and ult >= any_actual else ult  # el año en curso aún no está completo
        if anys:
            res["prov"]["gb_anys"] = {"tipus": "linia", "u": "", "dec": 0, "noms": "gb_anys", "zero": True, "series": {
                "gi": [[a, str(a), anys.get(a, 0)] for a in range(ANY0, fi + 1)],
                "cat": [[a, str(a), cit.get(a, 0)] for a in range(2008, fi + 1)]}}
        # Fuentes de los registros
        tit = amb.get("titols", {})
        fonts = gi.get("fonts", [])[:10]
        if fonts:
            res["prov"]["gb_fonts"] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi"],
                                       "grups": [{"g": FONTS_CURT.get(k) or (tit.get(k) or {}).get("titol") or k, "c": f"gbf:{k}", "gi": n} for k, n in fonts]}
        # Especies con más registros, introducidas y amenazadas
        for id_, camp, top in (("gb_top", "top", 15), ("gb_intro_top", "intro", 12), ("gb_amen", "amen", 12)):
            xs = [(int(k), n) for k, n in gi.get(camp, [])[:top]]
            if xs:
                usats |= {k for k, _ in xs}
                res["prov"][id_] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi"], "grups": [{"g": str(k), "c": f"gb:{k}", "gi": n} for k, n in xs]}
    # Municipios con más especies registradas
    if len(dm):
        top = dm.sort_values("esp", ascending=False).head(12)
        res["prov"]["gb_munis"] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi"],
                                   "grups": [{"g": noms_m[r["ine"]], "c": f"ine:{r['ine']}", "gi": int(r["esp"])} for _, r in top.iterrows()]}
    # Nombres de las especies que salen en la web
    fn = D / "noms.csv"
    if fn.exists():
        nm = pd.read_csv(fn)
        nm = nm[nm["clau"].astype(int).isin(usats)]
        for _, r in nm.iterrows():
            sci = r["nom"] if isinstance(r["nom"], str) else str(r["clau"])
            res["noms"][str(int(r["clau"]))] = [r["ca"] if isinstance(r["ca"], str) else None, r["es"] if isinstance(r["es"], str) else None, sci]

    if gi:
        mx = dm.loc[dm["esp"].idxmax()] if len(dm) else None
        res["xifres"] = {
            "reg": gi.get("reg"), "esp": gi.get("esp"), "reg_prec": gi.get("reg_prec"), "esp_prec": gi.get("esp_prec"),
            "p_prec": _r(100 * gi["reg_prec"] / gi["reg"], 0) if gi.get("reg") else None,
            "cit": sum(n for a, n in gi.get("anys_cit", {}).items()), "intro": gi.get("intro_esp"), "inv": gi.get("inv_esp"),
            "intro_p": _r(100 * gi["intro_reg"] / gi["reg_esp"], 1) if gi.get("reg_esp") else None,
            "amen": len(gi.get("amen", [])),
            "max": [noms_m[mx["ine"]], int(mx["esp"])] if mx is not None else None,
            "data": res["data"], "prec_mun": estat.get("prec_mun", 1000), "prec_sec": estat.get("prec_sec", 100),
            "des10": sum(n for a, n in gi.get("anys", {}).items() if int(a) >= (int(str(res["data"])[:4]) - 10 if res["data"] else 2016)),
        }
        floracat = next((n for k, n in gi.get("fonts", []) if k == "a4b7c71e-fc73-434e-a008-d63c222179d0"), None)
        if floracat:
            res["xifres"]["floracat"] = _r(100 * floracat / gi["reg"], 0)
    res["resum"] = f"{len(res['mun'])} municipios, {len(res['sec'])} secciones, {len(res['noms'])} nombres; ámbito {gi.get('reg')} registros y {gi.get('esp')} especies"
    return res


if __name__ == "__main__":
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["refs"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:400])
