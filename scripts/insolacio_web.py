"""Sol y potencial fotovoltaico para la web (fuente insolacio, PVGIS por sección censal).

construir(municipios) devuelve un dict con:
  mun    {ine: {h, kwh, hsp, ghi, ombra, dic, incl}}   medias ponderadas por viviendas de las secciones
  mes    {ine: {"sol": [12], "kwh": [12]}}             horas de sol y producción de 1 kWp de cada mes
  sec    {cusec: {"ins_h": .., "ins_kwh": .., ...}}
  refs   {"ins_h": {"gi": ..}, ...}                     valor de la provincia (ponderado por viviendas)
  prov   gráficos de la sección Energia
  xifres cifras de cabecera
  per    periodo de los datos («2005-2023»)
"""
from __future__ import annotations

import math
import re
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

D = RAIZ / "data" / "processed" / "insolacio"
MESOS = [f"{m:02d}" for m in range(1, 13)]
# Indicador: (columna, decimales)
CAMPS = {"h": ("hores_sol", 0), "kwh": ("kwh", 0), "hsp": ("hsp", 2), "ghi": ("ghi", 0), "ombra": ("ombra", 1), "dic": ("sol_12", 0), "incl": ("incl", 0)}
REF_ORDRE = ["almeria", "sevilla", "madrid", "lleida", "barcelona", "perpinya", "bilbao", "coruna", "paris", "berlin"]
PERIODE = "2005-2023"


def _nom(n: str) -> str:
    """«Tallada d'Empordà, la» -> «la Tallada d'Empordà»."""
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _prepara(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hsp"] = df["hi"] / 365
    df["ombra"] = 100 * (1 - df["kwh"] / df["kwh_sense_relleu"])
    return df


def _wavg(g: pd.DataFrame, col: str, w: str = "w"):
    x = g[[col, w]].dropna()
    return (x[col] * x[w]).sum() / x[w].sum() if len(x) and x[w].sum() > 0 else None


MIN_DIES = 350  # días con dato para dar por bueno un año de una estación del Meteocat
EST_GIRONA = "XJ"  # estación Girona del Meteocat (desde 2011)


def _meteocat():
    """Irradiación global medida en las estaciones del Meteocat (kWh/m² al año): {codi: {año: valor}}."""
    f = D / "meteocat_mensual.csv"
    if not f.exists():
        return {}
    m = pd.read_csv(f, dtype={"codi_estacio": str})
    m = m[m["codi_variable"] == 1400]  # irradiació solar global diària, MJ/m²
    t = m.groupby(["codi_estacio", "any"]).agg(s=("suma", "sum"), n=("n", "sum")).reset_index()
    t = t[t["n"] >= MIN_DIES]
    out = {}
    for c, g in t.groupby("codi_estacio"):
        out[c] = {int(a): _r(v / 3.6 * 365 / n, 0) for a, v, n in zip(g["any"], g["s"], g["n"])}
    return out


def construir(municipios) -> dict:
    res = {"mun": {}, "mes": {}, "sec": {}, "refs": {}, "prov": {}, "xifres": {}, "per": PERIODE, "met": {}, "any_met": None, "resum": "sin datos"}
    med = _meteocat()
    if med:
        ult = max(a for o in med.values() for a in o)
        # Último año con al menos 10 estaciones completas
        while ult and sum(1 for o in med.values() if ult in o) < 10:
            ult -= 1
        res["any_met"] = ult
        for c, o in med.items():
            if ult in o:
                x = {"ins_rad": o[ult]}
                if len(o) >= 5:
                    x["ins_rad_m"] = _r(sum(o.values()) / len(o), 0)
                res["met"][c] = x
    f = D / "seccions.csv"
    if not f.exists():
        return res
    s = pd.read_csv(f, dtype={"cusec": str, "ine": str})
    s = s[s["hores_sol"].notna() & s["kwh"].notna()]
    if not len(s):
        return res
    s = _prepara(s)
    s["w"] = s["viv"].clip(lower=1)
    noms = {m["ine"]: _nom(m["nom"]) for m in municipios}
    for _, r in s.iterrows():
        res["sec"][r["cusec"]] = {f"ins_{k}": _r(r[c], d) for k, (c, d) in CAMPS.items() if k != "incl"}
    for ine, g in s.groupby("ine"):
        if ine not in noms:
            continue
        res["mun"][ine] = {k: _r(_wavg(g, c), d) for k, (c, d) in CAMPS.items()}
        res["mes"][ine] = {"sol": [_r(_wavg(g, f"sol_{m}"), 0) for m in MESOS], "kwh": [_r(_wavg(g, f"kwh_{m}"), 0) for m in MESOS]}
    prov = {k: _r(_wavg(s, c), d) for k, (c, d) in CAMPS.items()}
    res["refs"] = {f"ins_{k}": {"gi": v} for k, v in prov.items() if v is not None}
    mes_gi = {"sol": [_wavg(s, f"sol_{m}") for m in MESOS], "kwh": [_wavg(s, f"kwh_{m}") for m in MESOS]}

    # Referencias (otras ciudades)
    refs = pd.DataFrame()
    fr = D / "referencies.csv"
    if fr.exists():
        refs = pd.read_csv(fr)
        refs = refs[refs["kwh"].notna()].set_index("zona")
        if len(refs):
            refs = _prepara(refs)

    # Gráfico: horas de sol de cada mes, provincia frente a Sevilla y Berlín
    def mes_rf(z, k):
        return [refs.at[z, f"{k}_{m}"] if z in refs.index else None for m in MESOS]
    for k, u, dec in (("sol", "h", 0), ("kwh", "kWh", 0)):
        gs = []
        for i, m in enumerate(MESOS):
            g = {"g": m, "c": f"mes:{int(m)}", "gi": _r(mes_gi[k][i], dec)}
            for z, cl in (("sevilla", "cat"), ("berlin", "esp")):
                v = mes_rf(z, k)[i]
                g[cl] = _r(v, dec) if v is not None and not pd.isna(v) else None
            gs.append(g)
        res["prov"][f"ins_mes_{k}"] = {"tipus": "barres", "u": u, "dec": dec, "noms": "ins_z", "claus": ["gi", "cat", "esp"], "grups": gs}
    # Gráfico: producción anual de 1 kWp en la provincia y en otras ciudades
    gs = [{"g": "gi", "c": "ins:gi", "gi": prov["kwh"]}]
    for z in REF_ORDRE:
        if z in refs.index:
            gs.append({"g": z, "c": f"ins:{z}", "gi": _r(refs.at[z, "kwh"], 0)})
    gs.sort(key=lambda g: -(g["gi"] or 0))
    res["prov"]["ins_ciutats"] = {"tipus": "barres", "u": "kWh", "dec": 0, "claus": ["gi"], "grups": gs}
    # Gráfico: municipios con más y menos horas de sol
    mun = pd.DataFrame([{"ine": i, **v} for i, v in res["mun"].items()])
    if len(mun):
        top = mun.sort_values("h", ascending=False)
        sel = pd.concat([top.head(8), top.tail(8)])
        res["prov"]["ins_munis"] = {"tipus": "barres", "u": "h", "dec": 0, "claus": ["gi"],
                                    "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": _r(r["h"], 0), "o": _r(r["ombra"], 1)} for _, r in sel.iterrows()]}
    # Gráfico: irradiación horizontal de cada año (PVGIS) en Girona, Puigcerdà y Figueres
    fa = D / "anys.csv"
    if fa.exists():
        a = pd.read_csv(fa)
        t = a.groupby(["zona", "any"])["ghi"].agg(["sum", "count"]).reset_index()
        t = t[t["count"] == 12]
        ser = {}
        for z, cl in (("girona", "gi"), ("puigcerda", "esp")):
            x = t[t["zona"] == z].sort_values("any")
            if len(x):
                ser[cl] = [[int(y), str(int(y)), _r(v, 0)] for y, v in zip(x["any"], x["sum"])]
        if med.get(EST_GIRONA):
            ser["cat"] = [[a, str(a), v] for a, v in sorted(med[EST_GIRONA].items())]
        if ser.get("gi"):
            res["prov"]["ins_anys"] = {"tipus": "linia", "u": "kWh", "dec": 0, "noms": "ins_anys", "zero": False, "series": ser}

    if len(mun):
        mxh, mnh = mun.loc[mun["h"].idxmax()], mun.loc[mun["h"].idxmin()]
        mo = mun.loc[mun["ombra"].idxmax()]
        res["xifres"] = {
            "h": prov["h"], "kwh": prov["kwh"], "hsp": prov["hsp"], "ombra": prov["ombra"],
            "max": [noms[mxh["ine"]], _r(mxh["h"], 0)], "min": [noms[mnh["ine"]], _r(mnh["h"], 0)],
            "mo": [noms[mo["ine"]], _r(mo["ombra"], 1)],
            **({"sev": _r(refs.at["sevilla", "kwh"], 0), "ber": _r(refs.at["berlin", "kwh"], 0)} if {"sevilla", "berlin"} <= set(refs.index) else {}),
            "per": PERIODE,
            **({"gir_med": med[EST_GIRONA][max(med[EST_GIRONA])], "gir_any": max(med[EST_GIRONA])} if med.get(EST_GIRONA) else {}),
        }
    res["resum"] = f"{len(res['mun'])} municipios, {len(res['sec'])} secciones; provincia {prov['h']} h de sol y {prov['kwh']} kWh/kWp"
    return res


if __name__ == "__main__":
    import json
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False), json.dumps(r["mes"].get("17079"), ensure_ascii=False))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:600])
