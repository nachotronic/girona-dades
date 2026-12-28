"""Riesgo de incendio forestal para la web (fuente risc_incendi).

construir(municipios) devuelve un dict con:
  mun    {ine: {crem, crem_ha, crem00, bosc, perill, perill_alt, wui, wui_n, wui_alt, unif, v500, ppp, ppp_nom,
                alt_risc, nivell, ordre, gran: [any, ha, municipi], anys: {any: ha}}}
  sec    {cusec: {"inc_crem": .., "inc_wui": .., ...}}
  refs   {"inc_crem": {"gi": ..}, ...}           valor de la provincia
  prov   gráficos de la sección (D.inc.prov)
  xifres cifras de cabecera (D.inc.x)
  per    periodo de los perímetros («1986-2024»)
  geo    perímetros para web/datos/incendis.geojson (o None)
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import re

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = pathlib.Path(os.environ.get("INCENDIS_DIR", RAIZ / "data" / "processed" / "incendis"))
# Clases del mapa de peligro básico 2024 (1-10) que cuentan como peligro alto o más
ALT = 7
ESPANA = os.environ.get("AMBITO", "").strip().lower() in ("todas", "es", "esp", "espana")
CL = [f"c{c}" for c in range(1, 11)]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _pct(a, b, d=1):
    return _r(100 * a / b, d) if b else None


def construir(municipios) -> dict:
    res = {"mun": {}, "sec": {}, "refs": {}, "prov": {}, "xifres": {}, "per": None, "geo": None, "resum": "sin datos"}
    if not (D / "cremat_unio.csv").exists() and not (D / "interficie.csv").exists():
        return res
    noms = {m["ine"]: m["nom"] for m in municipios}
    mun = {i: {} for i in noms}
    sec = {}

    def put(ambit, codi, k, v):
        if v is None:
            return
        if ambit == "mun" and codi in mun:
            mun[codi][k] = v
        elif ambit == "sec":
            sec.setdefault(codi, {})["inc_" + k] = v
        elif ambit == "prov":
            res["refs"]["inc_" + k] = {"gi": v}

    # Superficie quemada (perímetros desde 1986)
    a0 = a1 = None
    fc = D / "cremat.csv"
    if fc.exists():
        c = pd.read_csv(fc, dtype={"codi": str})
        a0, a1 = int(c["any"].min()), int(c["any"].max())
        res["per"] = f"{a0}-{a1}"
        for ine, g in c[c.ambit == "mun"].groupby("codi"):
            if ine in mun:
                mun[ine]["anys"] = {str(int(a)): _r(h, 1) for a, h in zip(g["any"], g["ha"]) if h >= 0.05}
    fu = D / "cremat_unio.csv"
    if fu.exists():
        u = pd.read_csv(fu, dtype={"codi": str})
        for r in u.itertuples():
            put(r.ambit, r.codi, "crem", _pct(r.ha_unio, r.ha_ambit, 2))
            put(r.ambit, r.codi, "crem_ha", _r(r.ha_unio, 0))
            if not ESPANA:  # España (EFFIS) empieza en 2016
                put(r.ambit, r.codi, "crem00", _pct(r.ha_unio_2000, r.ha_ambit, 2))
        # Los que no han tenido ningún incendio: 0
        for i in mun:
            mun[i].setdefault("crem", 0.0); mun[i].setdefault("crem_ha", 0)
            if not ESPANA:
                mun[i].setdefault("crem00", 0.0)

    # Terreno forestal y peligro (ráster de 100 m)
    fp = D / "perill.csv"
    if fp.exists():
        p = pd.read_csv(fp, dtype={"codi": str})
        for r in p.itertuples():
            h = [getattr(r, k) for k in CL]
            tot = sum(h)
            put(r.ambit, r.codi, "bosc", _pct(tot, r.ha_ambit, 1))
            if tot >= 1:
                put(r.ambit, r.codi, "perill", _r(sum((i + 1) * x for i, x in enumerate(h)) / tot, 1))
                put(r.ambit, r.codi, "perill_alt", _pct(sum(h[ALT - 1:]), tot, 1))
        prov = p[p.ambit == "prov"]
        if len(prov):
            r = prov.iloc[0]
            tot = sum(r[k] for k in CL)
            res["prov"]["inc_perill_cl"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "noms": "inc_cl", "nu": "ha",
                                            "grups": [{"g": str(c), "c": f"inc_cl:{c}", "gi": _r(100 * r[f"c{c}"] / tot, 1), "n": int(round(r[f"c{c}"]))} for c in range(10, 0, -1)]}
            res["xifres"]["bosc_ha"] = int(round(tot))
            res["xifres"]["alt_ha"] = int(round(sum(r[k] for k in CL[ALT - 1:])))

    # Interfaz urbano-forestal
    fi = D / "interficie.csv"
    if fi.exists():
        t = pd.read_csv(fi, dtype={"codi": str})
        alt = [f"v100_c{c}" for c in range(ALT, 11)]
        for r in t.itertuples():
            hv = r.habitatges
            va = sum(getattr(r, k) for k in alt)
            put(r.ambit, r.codi, "wui", _pct(r.v100, hv, 1))
            put(r.ambit, r.codi, "wui_n", int(r.v100))
            put(r.ambit, r.codi, "wui_alt", int(va))
            put(r.ambit, r.codi, "unif", int(r.u100))
            put(r.ambit, r.codi, "v500", _pct(r.v500, hv, 1))
            put(r.ambit, r.codi, "dins", int(r.v_dins))
        m = t[t.ambit == "mun"].copy()
        m["va"] = m[alt].sum(axis=1)
        m = m[m["codi"].isin(noms)]
        top = m.sort_values("v100", ascending=False).head(15)
        res["prov"]["inc_wui_mun"] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi", "cat"], "noms": "inc_wm",
                                      "grups": [{"g": _nom(noms[r.codi]), "c": f"ine:{r.codi}", "gi": int(r.v100), "cat": int(r.va),
                                                 "p": _pct(r.v100, r.habitatges, 0)} for r in top.itertuples()]}
        pr = t[t.ambit == "prov"]
        if len(pr):
            r = pr.iloc[0]
            res["xifres"].update({"wui_n": int(r["v100"]), "wui": _pct(r["v100"], r["habitatges"], 1), "unif": int(r["u100"]),
                                  "wui_alt": int(sum(r[k] for k in alt)), "dins": int(r["v_dins"]), "v500": _pct(r["v500"], r["habitatges"], 0),
                                  "hab": int(r["habitatges"])})
            mx = m.assign(p=m["v100"] / m["habitatges"].where(m["habitatges"] >= 200)).dropna(subset=["p"]).sort_values("p").iloc[-1]
            res["xifres"]["wui_max"] = [_nom(noms[mx["codi"]]), _r(100 * mx["p"], 0)]

    # Decret 64/1995, perímetros de protección prioritaria y nivel municipal del mapa 2024
    if (D / "alt_risc.csv").exists():
        a = pd.read_csv(D / "alt_risc.csv", dtype={"ine": str})
        for r in a.itertuples():
            put("mun", r.ine, "alt_risc", int(r.alt_risc))
        res["xifres"]["alt_risc"] = int(a[a["ine"].isin(noms)]["alt_risc"].sum())
    if (D / "ppp.csv").exists():
        pp = pd.read_csv(D / "ppp.csv", dtype={"ine": str})
        for ine, g in pp.groupby("ine"):
            put("mun", ine, "ppp", _r(min(100, g["pct"].sum()), 1))
            if ine in mun:
                mun[ine]["ppp_nom"] = [f"{a} {b}" for a, b in zip(g["identif"], g["nom"])]
        for i in mun:
            mun[i].setdefault("ppp", 0.0)
        res["xifres"]["ppp_n"] = int(pp["identif"].nunique())
    if (D / "perill_municipis.csv").exists():
        pm = pd.read_csv(D / "perill_municipis.csv", dtype={"ine": str})
        for r in pm.itertuples():
            put("mun", r.ine, "nivell", int(r.nivell))
            put("mun", r.ine, "ordre", int(r.ordre))

    # Perímetros: incendio más grande de cada municipio, evolución anual y los mayores de la provincia
    fg = D / "perimetres.geojson"
    if fg.exists():
        g = json.loads(fg.read_text(encoding="utf-8"))
        for f in g["features"]:
            p_ = f["properties"]
            p_["ha"] = _r(p_.get("ha"), 0)
            p_["ha_gi"] = _r(p_.get("ha_gi"), 0)
            p_["municipi"] = (p_.get("municipi") or "").strip().title() if (p_.get("municipi") or "").isupper() else (p_.get("municipi") or "").strip()
            for k in list(p_):
                if k not in ("codi", "any", "data", "municipi", "ha", "ha_gi"):
                    p_.pop(k)
        res["geo"] = g
        fs = sorted((f["properties"] for f in g["features"]), key=lambda x: -(x["ha_gi"] or 0))
        res["prov"]["inc_grans"] = {"tipus": "barres", "u": "ha", "dec": 0, "claus": ["gi"], "noms": "inc_g",
                                    "grups": [{"g": f"{x['municipi']} ({x['any']})", "c": "", "gi": x["ha_gi"]} for x in fs[:12]]}
        res["xifres"]["n_inc"] = len(fs)
        if fs:
            res["xifres"]["gran"] = [fs[0]["municipi"], fs[0]["any"], fs[0]["ha_gi"], fs[0]["data"]]
    if fc.exists():
        c = pd.read_csv(fc, dtype={"codi": str})
        pv = c[c.ambit == "prov"].set_index("any")["ha"]
        ser = [[a, str(a), _r(pv.get(a, 0.0), 0)] for a in range(a0, a1 + 1)]
        res["prov"]["inc_anys"] = {"tipus": "linia", "u": "ha", "dec": 0, "noms": "inc_anys", "series": {"gi": ser}}
        tot = sum(x[2] for x in ser)
        mx = max(ser, key=lambda x: x[2])
        d10 = [x[2] for x in ser if x[0] > a1 - 10]
        res["xifres"].update({"ha_tot": _r(tot, 0), "any_max": mx[0], "ha_max": mx[2], "mitja10": _r(sum(d10) / len(d10), 0), "a0": a0, "a1": a1})
        if "inc_crem" in res["refs"]:
            res["xifres"]["crem"] = res["refs"]["inc_crem"]["gi"]
            res["xifres"]["crem_ha"] = res["refs"]["inc_crem_ha"]["gi"]
        # Incendio más grande que ha tocado cada municipio
        if res["geo"]:
            cm = c[c.ambit == "mun"]
            for ine, gg in cm.groupby("codi"):
                if ine in mun:
                    b = gg.loc[gg["ha"].idxmax()]
                    mun[ine]["gran"] = [int(b["any"]), _r(b["ha"], 0)]

    res["mun"] = {i: v for i, v in mun.items() if v}
    res["sec"] = sec
    x = res["xifres"]
    res["resum"] = (f"{len(res['mun'])} municipios, {len(sec)} secciones; quemado {res['per']}: {x.get('crem_ha')} ha ({x.get('crem')} %); "
                    f"viviendas a ≤100 m del bosque {x.get('wui_n')} ({x.get('wui')} %); alto riesgo D64/95: {x.get('alt_risc')}")
    return res


if __name__ == "__main__":
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False))
    print(json.dumps(r["refs"], ensure_ascii=False))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:500])
