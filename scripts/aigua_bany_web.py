"""Qualitat de les aigües de bany per a la web (font aigua_bany: PlatgesCat, Agència Catalana de l'Aigua).

construir(municipios, sortida) torna un dict amb:
  pb     {id: {n, m, ine, t, q: {any: classe}, u, ua, mo: {any: [mostres, bona, alteració, ec_max, ef_max]}, pexc, alt}}
         zones de bany de la província: nivell «pb» del mapa (punts); escriu web/datos/pb.geojson
  mun    {ine: {n, n_int, exc: {any: % excel·lents}, pexc, alt, mostres, pitjor, zones: [id, ...]}}
  anys   {"amb_bany": últim any classificat}
  refs   {"amb_bany_exc": {"gi": .., "cat": ..}, "amb_bany_pexc": {"gi": ..}}
  prov   gràfics de la secció Medi ambient
  xifres xifres de capçalera
Classes: E excel·lent, B bona, S suficient, I insuficient. Mostres: E excel·lent, B bona, A alteració.
"""
from __future__ import annotations

import json
import math
import re
import pathlib

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "data" / "processed" / "aigua_bany"
ORDRE = {"E": 0, "B": 1, "S": 2, "I": 3}


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _num(s):
    return pd.to_numeric(s, errors="coerce")


def construir(municipios, sortida: pathlib.Path | None = None) -> dict:
    res = {"pb": {}, "mun": {}, "anys": {}, "refs": {}, "prov": {}, "xifres": {}, "resum": "sense dades"}
    fz, fc, fm = D / "zones.csv", D / "classificacio.csv", D / "mostres.csv"
    if not fz.exists() or not fc.exists():
        return res
    z = pd.read_csv(fz, dtype={"id": str, "ine": str, "codi": str})
    c = pd.read_csv(fc, dtype={"id": str, "classe": str})
    m = pd.read_csv(fm, dtype={"id": str, "punt": str, "qualitat": str}) if fm.exists() else pd.DataFrame(columns=["id", "punt", "data", "ec", "ef", "qualitat"])
    if not len(z) or not len(c):
        return res
    noms = {x["ine"]: _nom(x["nom"]) for x in municipios}
    z["ine"] = z["ine"].fillna("").str.zfill(5)
    gi = z[z["ine"].isin(noms)].copy()
    cgi = c[c["id"].isin(gi["id"])]
    any_ = int(c["any"].max())
    m["any"] = _num(m["data"].astype(str).str[:4])
    m["ec"], m["ef"] = _num(m["ec"]), _num(m["ef"])

    # Zones (punts del mapa)
    feats = []
    for _, r in gi.iterrows():
        q = {int(a): k for a, k in zip(cgi.loc[cgi["id"] == r["id"], "any"], cgi.loc[cgi["id"] == r["id"], "classe"])}
        mm = m[m["id"] == r["id"]]
        mo = {}
        for a, g in mm.groupby("any"):
            if pd.isna(a):
                continue
            mo[int(a)] = [int(len(g)), int((g["qualitat"] == "B").sum()), int((g["qualitat"] == "A").sum()),
                          _r(g["ec"].max(), 0), _r(g["ef"].max(), 0)]
        ua = max(q) if q else None
        o = {"n": r["nom"], "m": noms[r["ine"]], "ine": r["ine"], "t": "int" if r["tipus"] == "interior" else "mar",
             "q": q, "u": q.get(ua) if ua else None, "ua": ua,
             "pexc": _r(100 * sum(1 for v in q.values() if v == "E") / len(q), 0) if q else None,
             "alt": int((mm["qualitat"] == "A").sum()) if len(mm) else 0, "mo": mo}
        res["pb"][r["id"]] = o
        if pd.notna(r["lat"]) and pd.notna(r["lon"]):
            feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(float(r["lon"]), 5), round(float(r["lat"]), 5)]},
                          "properties": {"id": r["id"], "nom": f"{r['nom']} · {noms[r['ine']]}", "ine": r["ine"]}})
    if sortida is not None and feats:
        (pathlib.Path(sortida) / "pb.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Municipis
    for ine, g in gi.groupby("ine"):
        ids = list(g["id"])
        zs = [res["pb"][i] for i in ids]
        exc = {}
        for a in sorted({a for x in zs for a in x["q"]}):
            vs = [x["q"][a] for x in zs if a in x["q"]]
            if vs:
                exc[a] = _r(100 * sum(1 for v in vs if v == "E") / len(vs), 0)
        tots = [v for x in zs for v in x["q"].values()]
        ult = [x["u"] for x in zs if x["u"] and x["ua"] == any_]
        mm = m[m["id"].isin(ids)]
        res["mun"][ine] = {"n": len(ids), "n_int": sum(1 for x in zs if x["t"] == "int"), "exc": exc,
                           "pexc": _r(100 * sum(1 for v in tots if v == "E") / len(tots), 0) if tots else None,
                           "alt": int((mm["qualitat"] == "A").sum()), "mostres": int(len(mm)),
                           "pitjor": max(ult, key=lambda k: ORDRE[k]) if ult else None,
                           "zones": sorted(ids, key=lambda i: res["pb"][i]["n"])}
    res["anys"]["amb_bany"] = any_

    # Referències: % de zones excel·lents (Girona i Catalunya) cada temporada
    def pct_exc(df):
        return {int(a): 100 * (g["classe"] == "E").mean() for a, g in df.groupby("any")}
    pg = pct_exc(cgi)
    pc = pct_exc(c[c["any"] >= min(pg)]) if pg else pct_exc(c)  # el 2007 només hi ha unes poques zones
    res["refs"]["amb_bany_exc"] = {"gi": _r(pg.get(any_), 1), "cat": _r(pc.get(any_), 1)}
    res["refs"]["amb_bany_pexc"] = {"gi": _r(100 * (cgi["classe"] == "E").mean(), 1)}
    res["prov"]["bany_evol"] = {"tipus": "linia", "u": "%", "dec": 1, "noms": "bany_evol", "zero": False,
                                "series": {"gi": [[a, str(a), _r(v, 1)] for a, v in sorted(pg.items())],
                                           "cat": [[a, str(a), _r(v, 1)] for a, v in sorted(pc.items())]}}
    # Classes de cada temporada a la província (zones)
    cls = cgi.groupby(["any", "classe"]).size().unstack(fill_value=0)
    res["prov"]["bany_cls"] = {"tipus": "barres", "u": "", "dec": 0, "noms": "bany_cls", "claus": ["gi", "cat", "esp"],
                               "grups": [{"g": str(a), "gi": int(r.get("E", 0)), "cat": int(r.get("B", 0)), "esp": int(r.get("S", 0) + r.get("I", 0))}
                                         for a, r in cls.sort_index(ascending=False).head(6).iterrows()]}
    # Zones amb més mostres alterades (totes les temporades amb resultats publicats)
    alt = sorted(((i, x) for i, x in res["pb"].items() if x["alt"]), key=lambda t: (-t[1]["alt"], t[1]["n"]))[:15]
    if alt:
        a0 = int(m["any"].min()) if m["any"].notna().any() else None
        res["prov"]["bany_alt"] = {"tipus": "barres", "u": "", "dec": 0, "noms": "bany_alt", "claus": ["gi"], "a0": a0,
                                   "grups": [{"g": f"{x['n']} ({x['m']})", "c": f"ine:{x['ine']}", "gi": x["alt"]} for _, x in alt]}
    # Municipis amb menys temporades excel·lents
    mu = sorted(((i, x) for i, x in res["mun"].items() if x["pexc"] is not None and x["pexc"] < 100), key=lambda t: (t[1]["pexc"], noms[t[0]]))[:15]
    if mu:
        res["prov"]["bany_munis"] = {"tipus": "barres", "u": "%", "dec": 0, "noms": "bany_munis", "claus": ["gi"], "nu": "bany_zb",
                                     "grups": [{"g": noms[i], "c": f"ine:{i}", "gi": x["pexc"], "n": x["n"]} for i, x in mu]}

    # Xifres
    ug = cgi[cgi["any"] == any_]
    no_exc = [(x["n"], x["m"], x["u"]) for x in res["pb"].values() if x["ua"] == any_ and x["u"] != "E"]
    ma = m[m["any"] == m["any"].max()] if len(m) else m
    res["xifres"] = {"any": any_, "n": len(gi), "n_int": int((gi["tipus"] == "interior").sum()),
                     "n_exc": int((ug["classe"] == "E").sum()), "n_cls": int(len(ug)), "p_exc": _r(pg.get(any_), 1), "p_cat": _r(pc.get(any_), 1),
                     "no_exc": sorted(no_exc, key=lambda t: (ORDRE.get(t[2], 9) * -1, t[1]))[:12], "n_no_exc": len(no_exc),
                     "a0": int(cgi["any"].min()) if len(cgi) else None, "p_exc0": _r(pg.get(int(cgi["any"].min())), 1) if len(cgi) else None,
                     "mo_any": int(ma["any"].max()) if len(ma) and ma["any"].notna().any() else None, "mo_n": int(len(ma)), "mo_alt": int((ma["qualitat"] == "A").sum()) if len(ma) else 0}
    res["resum"] = f"{len(gi)} zones de bany, classificació {int(c['any'].min())}-{any_}, {res['xifres']['n_exc']} de {res['xifres']['n_cls']} excel·lents el {any_}"
    return res
