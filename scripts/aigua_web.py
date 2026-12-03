"""Aigua i escombraries per a la web: preu de l'aigua (ACA) i taxa d'escombraries (Hisenda, liquidacions).

construir(municipios) retorna:
  mun   {ine: {clau: {any: valor}}}  preu, subm, clav, canon (€/m³), fact (€/any, 144 m³),
                                     esc_h (€ per habitant), esc_v (€ per habitatge), llar (fact + esc_v)
  info  {ine: {g, gs, gc, ts}}       gestora, gestió del subministrament i del clavegueram, tarifes socials (últim any)
  refs  {clau: {any: {gi, cat, esp}}}
  prov  gràfics de la secció Medi ambient
  xifres, anys {aig, esc}, resum
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.ambito import en_ambito  # noqa: E402
P = RAIZ / "data" / "processed"
MIN_ESC = 20  # € per habitatge: per sota, la taxa la cobra un altre ens (consell comarcal) o és residual
M3 = 144  # 12 m³ al mes: el consum de referència de l'ACA (habitatge de 3 persones)
AIG = {"preu": "preu_aigua", "subm": "subministrament", "clav": "clavegueram", "canon": "canon_aigua"}


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _gestora(n: str) -> str:
    """«Cicle De L'Aigua Del Ter, Sa» -> «Cicle de l'Aigua del Ter, SA»."""
    n = re.sub(r"\s+", " ", str(n)).strip()
    n = re.sub(r"(?<=\s)(De|Del|Dels|La|Les|El|Els|I|D'|L')(?=\s|[A-ZÀ-Ú])", lambda m: m.group(1).lower(), n)
    n = re.sub(r",? (Sa|Sl|Slu|Sau|Sau\.)\.?$", lambda m: ", " + m.group(1).upper(), n)
    return n


def _r(v, d=2):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) or pd.isna(v) else round(float(v), d)


def _wavg(g: pd.DataFrame, col: str, w: str = "pob"):
    x = g[[col, w]].dropna()
    x = x[x[w] > 0]
    return (x[col] * x[w]).sum() / x[w].sum() if len(x) else None


def _habitatges() -> dict:
    """Habitatges (unitats urbanes d'ús residencial del Cadastre) per municipi i any: {ine: {any: n}}."""
    f = P / "cadastre" / "municipis.csv.gz"
    if not f.exists():
        return {}
    c = pd.read_csv(f, dtype={"codi_ine": str}, usecols=["codi_ine", "any", "UU_RES"])
    c = c.dropna()
    out = {}
    for ine, g in c.groupby("codi_ine"):
        out[ine] = {int(a): float(v) for a, v in zip(g["any"], g["UU_RES"]) if v > 0}
    return out


def _proper(d: dict, a: int):
    """Valor de l'any a o, si no n'hi ha, del més proper."""
    if not d:
        return None
    if a in d:
        return d[a]
    k = min(d, key=lambda y: (abs(y - a), -y))
    return d[k] if abs(k - a) <= 3 else None


def construir(municipios) -> dict:
    res = {"mun": {}, "info": {}, "refs": {}, "prov": {}, "xifres": {}, "anys": {}, "resum": "sense dades"}
    noms = {m["ine"]: _nom(m["nom"]) for m in municipios}
    mun = res["mun"]

    def posa(ine, k, a, v, d=2):
        v = _r(v, d)
        if v is not None and ine in noms:
            mun.setdefault(ine, {}).setdefault(k, {})[str(a)] = v

    def ref(k, a, z, v, d=2):
        v = _r(v, d)
        if v is not None:
            res["refs"].setdefault(k, {}).setdefault(str(a), {})[z] = v

    # ---------- Aigua (ACA) ----------
    fa = P / "aigua" / "preus.csv"
    aig = pd.DataFrame()
    if fa.exists():
        aig = pd.read_csv(fa, dtype={"ine": str})
        aig = aig[aig["preu_aigua"].notna() & (aig["preu_aigua"] > 0)]
        aig["fact"] = aig["preu_aigua"] * M3
        for _, r in aig[en_ambito(aig["ine"])].iterrows():
            for k, c in AIG.items():
                posa(r["ine"], k, r["any"], r[c], 3)
            posa(r["ine"], "fact", r["any"], r["fact"], 0)
        ult = int(aig["any"].max())
        u = aig[(aig["any"] == ult) & en_ambito(aig["ine"])]
        for _, r in u.iterrows():
            if r["ine"] in noms:
                res["info"][r["ine"]] = {"g": _gestora(r["gestora"]) if pd.notna(r["gestora"]) else None,
                                        "gs": r["gestio_subm"] if pd.notna(r["gestio_subm"]) else None,
                                        "gc": r["gestio_clav"] if pd.notna(r["gestio_clav"]) else None,
                                        "ts": r["tarifes_socials"] if pd.notna(r["tarifes_socials"]) else None}
        for a, g in aig.groupby("any"):
            for z, x in (("gi", g[en_ambito(g["ine"])]), ("cat", g)):
                for k, c in AIG.items():
                    ref(k, a, z, _wavg(x, c), 3)
                ref("fact", a, z, _wavg(x, "fact"), 0)
        res["anys"]["aig"] = ult

    # ---------- Escombraries (Hisenda, liquidacions: taxes 302 + 303) ----------
    fs, fr = P / "liquidacions" / "serveis.csv", P / "liquidacions" / "referencies.csv"
    esc = pd.DataFrame()
    habs = _habitatges()
    if fs.exists():
        esc = pd.read_csv(fs, dtype={"ine": str})
        esc["esc"] = esc[["t302", "t303"]].sum(axis=1, min_count=1)
        esc = esc[esc["esc"].notna() & (esc["esc"] > 0)]
        esc["hab"] = [_proper(habs.get(i, {}), int(a)) for i, a in zip(esc["ine"], esc["any"])]
        esc = esc[~(esc["hab"].notna() & (esc["esc"] / esc["hab"] < MIN_ESC))]
        for _, r in esc.iterrows():
            if r["pob"] > 0:
                posa(r["ine"], "esc_h", r["any"], r["esc"] / r["pob"], 0)
            if r["hab"]:
                posa(r["ine"], "esc_v", r["any"], r["esc"] / r["hab"], 0)
        ref_df = pd.read_csv(fr) if fr.exists() else pd.DataFrame()
        for _, r in ref_df.iterrows():
            e = (r.get("t302") or 0) + (r.get("t303") or 0)
            if r["pob"] > 0:
                ref("esc_h", int(r["any"]), r["ambit"], e / r["pob"], 0)
        for a, g in esc.groupby("any"):
            x = g[g["hab"].notna()]
            if len(x):
                ref("esc_v", int(a), "gi", x["esc"].sum() / x["hab"].sum(), 0)
        res["anys"]["esc"] = int(esc["any"].max())
        if "avanc" in esc.columns and esc.loc[esc["any"] == esc["any"].max(), "avanc"].max() == 1:
            res["anys"]["esc_avanc"] = 1

    # ---------- Una llar: aigua + escombraries del mateix any ----------
    for ine, o in mun.items():
        for a, v in (o.get("esc_v") or {}).items():
            f = (o.get("fact") or {}).get(a)
            if f is not None:
                o.setdefault("llar", {})[a] = _r(f + v, 0)
    for a, r in (res["refs"].get("esc_v") or {}).items():
        f = (res["refs"].get("fact") or {}).get(a, {}).get("gi")
        if f is not None and r.get("gi") is not None:
            ref("llar", int(a), "gi", f + r["gi"], 0)

    # ---------- Gràfics de la secció ----------
    R = res["refs"]

    def serie(k, z):
        o = R.get(k) or {}
        return [[int(a), a, o[a][z]] for a in sorted(o) if o[a].get(z) is not None]

    if len(aig):
        ult = res["anys"]["aig"]
        res["prov"]["aig_evol"] = {"tipus": "linia", "u": "€", "dec": 0, "noms": "aig_z", "zero": False,
                                   "series": {z: serie("fact", z) for z in ("gi", "cat")}}
        gs = []
        for k in ("subm", "clav", "canon"):
            v = (R.get(k) or {}).get(str(ult), {})
            gs.append({"g": k, "c": "aig:" + k, "gi": v.get("gi"), "cat": v.get("cat")})
        res["prov"]["aig_conc"] = {"tipus": "barres", "u": "€/m³", "dec": 2, "noms": "aig_z", "claus": ["gi", "cat"], "grups": gs, "any": ult}
        u = aig[(aig["any"] == ult) & en_ambito(aig["ine"]) & aig["ine"].isin(noms)].sort_values("fact", ascending=False)
        sel = pd.concat([u.head(8), u.tail(8)])
        res["prov"]["aig_munis"] = {"tipus": "barres", "u": "€", "dec": 0, "claus": ["gi"], "noms": "aig_m", "any": ult,
                                    "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": _r(r["fact"], 0)} for _, r in sel.iterrows()]}
        gg = []
        for gst, x in u.groupby(u["gestio_subm"].fillna("?")):
            if gst == "?" or len(x) < 3:
                continue
            gg.append({"g": gst, "c": "gest:" + gst, "gi": _r(_wavg(x, "fact"), 0), "n": len(x)})
        gg.sort(key=lambda g: -(g["gi"] or 0))
        if len(gg) >= 2:
            res["prov"]["aig_gestio"] = {"tipus": "barres", "u": "€", "dec": 0, "claus": ["gi"], "noms": "aig_m", "nu": "aig_mun", "any": ult, "grups": gg}
        fg = R["fact"][str(ult)]
        mx, mn = u.iloc[0], u.iloc[-1]
        prim = R["fact"].get(str(int(aig["any"].min())), {}).get("gi")
        res["xifres"].update({"fact": fg.get("gi"), "fact_cat": fg.get("cat"), "preu": R["preu"][str(ult)].get("gi"),
                              "max": [noms[mx["ine"]], _r(mx["fact"], 0)], "min": [noms[mn["ine"]], _r(mn["fact"], 0)],
                              "any": ult, "prim": prim, "any0": int(aig["any"].min())})
    if len(esc):
        ue = res["anys"]["esc"]
        res["prov"]["esc_evol"] = {"tipus": "linia", "u": "€", "dec": 0, "noms": "esc_z", "zero": False,
                                   "series": {z: serie("esc_h", z) for z in ("gi", "cat", "esp")}}
        u = esc[(esc["any"] == ue) & esc["hab"].notna() & esc["ine"].isin(noms)].copy()
        u["v"] = u["esc"] / u["hab"]
        u = u.sort_values("v", ascending=False)
        sel = pd.concat([u.head(8), u.tail(8)])
        res["prov"]["esc_munis"] = {"tipus": "barres", "u": "€", "dec": 0, "claus": ["gi"], "noms": "esc_m", "any": ue,
                                    "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": _r(r["v"], 0)} for _, r in sel.iterrows()]}
        rv = (R.get("esc_v") or {}).get(str(ue), {})
        rh = (R.get("esc_h") or {}).get(str(ue), {})
        res["xifres"].update({"esc_v": rv.get("gi"), "esc_h": rh.get("gi"), "esc_h_cat": rh.get("cat"), "esc_h_esp": rh.get("esp"),
                              "esc_any": ue, "esc_max": [noms[u.iloc[0]["ine"]], _r(u.iloc[0]["v"], 0)],
                              "esc_n": int(len(u)), "esc_avanc": res["anys"].get("esc_avanc", 0)})
        ll = (R.get("llar") or {}).get(str(ue), {}).get("gi")
        if ll is not None:
            res["xifres"].update({"llar": ll, "llar_any": ue})
    res["resum"] = (f"{len(mun)} municipis; aigua {res['anys'].get('aig')}: {res['xifres'].get('fact')} €/any; "
                    f"escombraries {res['anys'].get('esc')}: {res['xifres'].get('esc_v')} € per habitatge")
    return res


if __name__ == "__main__":
    import json
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False)[:800], r["info"].get("17079"))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:500])
