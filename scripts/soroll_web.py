"""Mapas de ruido para la web (fuente soroll).

construir(municipios, pob_sec, sortida) devuelve un dict con:
  mun    {ine: {...}}       m.sor: carreteras (personas y % de vecinos expuestos), Girona y Salt (mapa de la
                            aglomeración) y mapa de capacidad acústica (año de aprobación)
  sec    {cusec: {...}}     sor_* por sección: aglomeración del Gironès y reparto de las carreteras
  car    {id: {...}}        tramos de carretera, nivel «car» del mapa (escribe web/datos/car.geojson)
  prov   gráficos de la sección Medi ambient
  xifres cifras de cabecera y del texto
  refs   valor de la provincia de cada indicador
"""
from __future__ import annotations

import json
import math
import pathlib
import re

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "data" / "processed" / "soroll"
AGLO = {"17079": "Girona", "17155": "Salt"}
FONTS = ["t", "v", "f", "i", "o"]  # total, trànsit, tren, indústria, oci
ANY = "2022"  # 4.ª fase de los mapas estratégicos (datos de 2021-2022, aprobados en 2023)
AMPLE = 90  # m a cada lado de la carretera para dibujar el tramo en el mapa


def _r(v, d=1):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return None
    return round(float(v), d) if d else int(round(float(v)))


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _suma(t, pre, us):
    return sum(float(t[f"{pre}_{u}"]) for u in us if f"{pre}_{u}" in t and pd.notna(t[f"{pre}_{u}"]))


def _pk(txt: str) -> str:
    """«40+-250 - 50+905» -> «39+750 - 50+905»: la Generalitat da metros negativos respecto al PK."""
    def un(m):
        v = int(m.group(1)) * 1000 + int(m.group(2))
        return f"{v // 1000}+{v % 1000:03d}"
    return re.sub(r"(\d+)\+(-?\d+)", un, str(txt))


def construir(municipios, pob_sec: dict, sortida: pathlib.Path | None = None) -> dict:
    res = {"mun": {}, "sec": {}, "car": {}, "prov": {}, "xifres": {}, "refs": {}, "any": ANY, "resum": "sin datos"}
    if not D.exists():
        return res
    noms = {m["ine"]: _nom(m["nom"]) for m in municipios}
    pob = {m["ine"]: m.get("poblacion") for m in municipios}
    resum = []

    # --- Aglomeración del Gironès (Girona y Salt): % de viviendas en cada umbral, por sección y municipio
    fa = D / "aglo_seccions.csv"
    if fa.exists():
        a = pd.read_csv(fa, dtype={"cusec": str, "ine": str})
        a["cusec"] = a["cusec"].str.zfill(10)
        a["pob"] = a["cusec"].map(pob_sec).fillna(0)
        cols = {f"{k}{u}": f"{k}_lden_{u}" for k in FONTS for u in (55, 65, 75) if f"{k}_lden_{u}" in a}
        cols.update({f"{k}n{u}": f"{k}_ln_{u}" for k in FONTS for u in (50, 55, 60) if f"{k}_ln_{u}" in a})
        for _, r in a.iterrows():
            res["sec"][r["cusec"]] = {f"sor_{k}": _r(r[c], 1) for k, c in cols.items() if pd.notna(r[c])}
        for ine, g in a.groupby("ine"):
            w = g["pob"].where(g["pob"] > 0, g["viv"])
            o = {k: _r((g[c] * w).sum() / w.sum(), 1) for k, c in cols.items()}
            o["p55"] = _r(o.get("t55", 0) / 100 * (pob.get(ine) or 0), 0)
            o["pn50"] = _r(o.get("tn50", 0) / 100 * (pob.get(ine) or 0), 0)
            res["mun"].setdefault(ine, {}).update({"ag_" + k: v for k, v in o.items()})
        w = a["pob"].where(a["pob"] > 0, a["viv"])
        tot = {k: (a[c] * w).sum() / w.sum() for k, c in cols.items()}
        res["xifres"]["aglo"] = {k: _r(v, 1) for k, v in tot.items()}
        res["xifres"]["aglo"]["pob"] = _r(sum(pob.get(i) or 0 for i in AGLO), 0)
        # Gráfico: % de vecinos de Girona y Salt expuestos a cada fuente (día y noche)
        gs = []
        for k in FONTS:
            if f"{k}55" in tot:
                gs.append({"g": k, "c": f"sorf:{k}", "gi": _r(tot.get(f"{k}55"), 1), "cat": _r(tot.get(f"{k}65"), 1), "esp": _r(tot.get(f"{k}n50"), 1)})
        if gs:
            res["prov"]["sor_fonts"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": "sor_f", "claus": ["gi", "cat", "esp"], "grups": gs}
        # Gráfico: las secciones más expuestas (total, Lden ≥ 65)
        s = a.dropna(subset=["t_lden_65"]).sort_values("t_lden_65", ascending=False).head(12)
        if len(s):
            res["prov"]["sor_seccions"] = {"tipus": "barres", "u": "%", "dec": 0, "noms": "sor_s", "claus": ["gi", "cat"], "grups": [
                {"g": f"{AGLO.get(r['ine'], r['ine'])} {r['cusec'][5:7]}-{r['cusec'][7:]}", "c": f"sec:{r['cusec']}", "gi": _r(r["t_lden_65"], 0), "cat": _r(r.get("t_ln_55"), 0)} for _, r in s.iterrows()]}
        resum.append(f"aglomeración {len(a)} secciones")

    # --- Carreteras: tramos (nivel «car») y reparto entre municipios y secciones
    ft = D / "trams.csv"
    trams = pd.read_csv(ft) if ft.exists() else pd.DataFrame()
    if len(trams):
        trams["p55"] = trams.apply(lambda t: _suma(t, "lden", (55, 60, 65, 70, 75)), axis=1)
        trams["p65"] = trams.apply(lambda t: _suma(t, "lden", (65, 70, 75)), axis=1)
        trams["pn50"] = trams.apply(lambda t: _suma(t, "ln", (50, 55, 60, 65, 70)), axis=1)
        trams["p55_ag"] = trams.apply(lambda t: _suma(t, "lden", ("55_aglo", "60_aglo", "65_aglo", "70_aglo", "75_aglo")), axis=1)
    fr = D / "trams_seccions.csv.gz"
    rep = pd.read_csv(fr, dtype={"ine": str, "cusec": str}) if fr.exists() else pd.DataFrame()
    if len(rep):
        rep["cusec"] = rep["cusec"].str.zfill(10)
        pm = rep.groupby("ine")[["lden_55", "lden_65", "ln_50"]].sum()
        for ine, r in pm.iterrows():
            p = pob.get(ine)
            if ine in AGLO or not p:
                continue
            res["mun"].setdefault(ine, {}).update({
                "car55": _r(r["lden_55"], 0), "car55_p": _r(min(100, 100 * r["lden_55"] / p), 1),
                "car65_p": _r(min(100, 100 * r["lden_65"] / p), 1), "carn_p": _r(min(100, 100 * r["ln_50"] / p), 1)})
        # Carreteras que más vecinos exponen en cada municipio
        if len(trams) and "carretera" in trams:
            nomc = dict(zip(trams["id"], trams["carretera"].astype(str)))
            rc = rep.assign(c=rep["id"].map(nomc)).dropna(subset=["c"]).groupby(["ine", "c"])["lden_55"].sum().reset_index()
            for ine, g in rc[rc["lden_55"] >= 1].sort_values("lden_55", ascending=False).groupby("ine"):
                if ine in res["mun"] and ine not in AGLO:
                    res["mun"][ine]["crr"] = [[c, _r(v, 0)] for c, v in zip(g["c"].head(4), g["lden_55"].head(4))]
        ps = rep.groupby("cusec")[["lden_55", "lden_65", "ln_50"]].sum()
        for cusec, r in ps.iterrows():
            p = pob_sec.get(cusec)
            if p:
                res["sec"].setdefault(cusec, {}).update({"sor_car55": _r(min(100, 100 * r["lden_55"] / p), 1),
                                                         "sor_car65": _r(min(100, 100 * r["lden_65"] / p), 1),
                                                         "sor_carn": _r(min(100, 100 * r["ln_50"] / p), 1)})
        # Municipios sin vecinos expuestos según los mapas (fuera de Girona y Salt): 0
        for ine in noms:
            if ine not in AGLO and pob.get(ine):
                res["mun"].setdefault(ine, {}).setdefault("car55", 0)
                for k in ("car55_p", "car65_p", "carn_p"):
                    res["mun"][ine].setdefault(k, 0.0)
        tp = sum(pob.get(i) or 0 for i in noms if i not in AGLO)
        res["refs"] = {"sor_" + k: {"gi": _r(100 * pm[c].sum() / tp, 1)} for k, c in (("car55_p", "lden_55"), ("car65_p", "lden_65"), ("carn_p", "ln_50"))}
        resum.append(f"carreteras {len(trams)} tramos en {len(pm)} municipios")
    if len(trams):
        x = {"n": len(trams), "p55": _r(trams["p55"].sum(), 0), "p65": _r(trams["p65"].sum(), 0), "pn50": _r(trams["pn50"].sum(), 0),
             "estat": _r(trams.loc[trams["titular"] == "Estat", "p55"].sum(), 0), "gen": _r(trams.loc[trams["titular"] == "Generalitat", "p55"].sum(), 0),
             "ap7": _r(trams.loc[trams["carretera"].astype(str).str.startswith("AP-7"), "p55"].sum(), 0),
             "ap7_ag": _r(trams.loc[trams["carretera"].astype(str).str.startswith("AP-7"), "p55_ag"].sum(), 0)}
        res["xifres"]["car"] = x
        # Gráfico: tramos con más vecinos expuestos
        top = trams.sort_values("p55", ascending=False).head(15)
        res["prov"]["sor_trams"] = {"tipus": "barres", "u": "persones", "dec": 0, "noms": "sor_t", "claus": ["gi", "cat"], "grups": [
            {"g": f"{t['carretera']}" + (f" ({_pk(t['pk'])})" if isinstance(t.get("pk"), str) else ""), "c": f"car:{t['id']}", "gi": _r(t["p55"], 0), "cat": _r(t["pn50"], 0)} for _, t in top.iterrows()]}
        # Nivel del mapa: una línea por tramo (mapa.js la dibuja gruesa)
        fg = D / "trams.geojson"
        if fg.exists() and sortida is not None:
            import geopandas as gpd
            g = gpd.read_file(fg).to_crs(25831)
            g = g.merge(trams, on="id", how="inner")
            if len(g):
                g["geometry"] = g.geometry.simplify(10)
                feats = []
                for _, t in g.to_crs(4326).iterrows():
                    nom = f"{t['carretera']}" + (f" · PK {_pk(t['pk'])}" if isinstance(t.get("pk"), str) else "")
                    tit = "Generalitat" if t["titular"] == "Generalitat" else "Estat"
                    feats.append({"type": "Feature", "properties": {"id": t["id"], "nom": nom, "munis": tit},
                                  "geometry": json.loads(gpd.GeoSeries([t.geometry]).to_json())["features"][0]["geometry"]})
                    res["car"][t["id"]] = {k: v for k, v in {
                        "p55": _r(t["p55"], 0), "p65": _r(t["p65"], 0), "pn50": _r(t["pn50"], 0),
                        "imd": _r(t["transit"] / 365, 0) if pd.notna(t.get("transit")) else None,
                        "km": _r(t["km"], 1) if pd.notna(t.get("km")) else None,
                        "p55_km": _r(t["p55"] / t["km"], 0) if pd.notna(t.get("km")) and t["km"] else None}.items() if v is not None}
                (sortida / "car.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Gráfico: municipios con más vecinos expuestos al ruido de las carreteras
    mm = sorted(((i, o["car55_p"], o.get("car55")) for i, o in res["mun"].items() if o.get("car55_p")), key=lambda x: -x[1])[:15]
    if mm:
        res["prov"]["sor_munis"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": "sor_m", "claus": ["gi"],
                                    "grups": [{"g": noms[i], "c": f"ine:{i}", "gi": v} for i, v, n in mm]}

    # --- Mapa de capacidad acústica
    fm = D / "mca.csv"
    if fm.exists():
        mca = pd.read_csv(fm, dtype={"ine": str})
        mca["any"] = pd.to_numeric(mca["aprovacio"].astype(str).str[:4], errors="coerce")
        for _, r in mca.iterrows():
            if r["ine"] in noms:
                o = res["mun"].setdefault(r["ine"], {})
                o["mca_e"] = r["estat_mca"] if isinstance(r["estat_mca"], str) else None
                if r["estat_mca"] == "Aprovat" and pd.notna(r["any"]):
                    o["mca"] = int(r["any"])
        ap = mca[(mca["estat_mca"] == "Aprovat") & mca["ine"].isin(noms)]
        res["xifres"]["mca"] = {"n": len(ap), "tot": len(noms), "pob": _r(sum(pob.get(i) or 0 for i in ap["ine"]) / max(1, sum(v or 0 for v in pob.values())) * 100, 0),
                                "ult": int(ap["any"].max()) if len(ap) else None}
        # Gráfico: municipios que aprueban el mapa cada año
        c = ap["any"].dropna().astype(int).value_counts().sort_index()
        if len(c):
            res["prov"]["sor_mca"] = {"tipus": "barres", "u": "municipis", "dec": 0, "noms": "sor_c", "claus": ["gi"], "grups": [{"g": str(k), "c": f"any:{k}", "gi": int(v)} for k, v in c.items()]}
        resum.append(f"MCA {len(ap)} aprobados")
    res["mun"] = {k: {kk: vv for kk, vv in v.items() if vv is not None} for k, v in res["mun"].items() if k in noms}
    res["resum"] = "; ".join(resum) or "sin datos"
    return res
