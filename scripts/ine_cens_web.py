"""INE, operacions noves (font ine_cens) per a la web: cens anual, índex del lloguer (IPVA), divorcis i nacionalitzacions.

construir(municipios) retorna:
  mun   {ine: {clau: {any: valor}}}   claus de MUN (ipva_*, sp_*, ec_*, ar_*, rs_*, ac_*)
  refs  {clau: {any: {gi, esp}}}      província (o total dels municipis del cens) i Espanya
  prov  gràfics de «La província»      ipva_evol, ipva_munis, div_evol, nac_evol, cens_sitprof
  xifres, anys, resum
"""
from __future__ import annotations

import math
import re
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.ambito import AMBITO, ESPANA  # noqa: E402

P = RAIZ / "data" / "processed" / "ine_cens"
# Zones de la població (condemnats/poblacio.csv.gz) de cada província
ZONA_POB = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}
POB = RAIZ / "data" / "processed" / "condemnats" / "poblacio.csv.gz"

# Censo anual: categories de cada taula -> clau (percentatge sobre el total de la taula)
SITPROF = {
    "Trabajador por cuenta propia que emplea personal": "sp_emp",
    "Trabajador por cuenta propia que no emplea personal": "sp_aut",
    "Trabajador por cuenta ajena fijo o indefinido, y otra situación": "sp_fix",
    "Trabajador por cuenta ajena temporal": "sp_temp",
}


def _nom(n: str) -> str:
    """«Escala, l'» -> «l'Escala»."""
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) or pd.isna(v) else round(float(v), d)


def _llegeix(nom: str) -> pd.DataFrame:
    f = P / f"{nom}.csv.gz"
    if not f.exists():
        return pd.DataFrame()
    df = pd.read_csv(f, dtype={"ambit": str})
    df["any"] = df["any"].astype(int)
    return df


def _poblacio() -> dict:
    """Població resident a 1 de juliol (o 1 de gener) per zona, any i nacionalitat: {(zona, any, nac): n}."""
    if not POB.exists():
        return {}
    p = pd.read_csv(POB)
    p = p[(p["edat"] == "Todas las edades") & (p["sexe"] == "Total") & p["nac"].isin(["Total", "Extranjera"])]
    p["any"] = p["data"].str[:4].astype(int)
    p["mes"] = p["data"].str[5:7]
    out = {}
    for (z, a, n), g in p.groupby(["zona", "any", "nac"]):
        g = g.sort_values("mes")
        x = g[g["mes"] == "07"]
        out[(z, a, n)] = float((x if len(x) else g)["n"].iloc[0])
    return out


def construir(municipios) -> dict:
    res = {"mun": {}, "refs": {}, "prov": {}, "xifres": {}, "anys": {}, "resum": "sense dades"}
    noms = {m["ine"]: _nom(m["nom"]) for m in municipios}
    mun, R = res["mun"], res["refs"]

    def posa(ine, k, a, v, d=1):
        v = _r(v, d)
        if v is not None and ine in noms:
            mun.setdefault(ine, {}).setdefault(k, {})[str(a)] = v

    def ref(k, a, z, v, d=1):
        v = _r(v, d)
        if v is not None:
            R.setdefault(k, {}).setdefault(str(a), {})[z] = v

    def serie(k, z):
        o = R.get(k) or {}
        return [[int(a), a, o[a][z]] for a in sorted(o) if o[a].get(z) is not None]

    # ---------- IPVA: índex de preus del lloguer (IRPF) ----------
    im, ip = _llegeix("ipva_mun"), _llegeix("ipva_prov")
    if len(im):
        im = im[im["Tamaño de la vivienda"] == "Total"]
        for (amb, tipus), g in im.groupby(["ambit", "Tipo de dato"]):
            for _, r in g.iterrows():
                if tipus == "Variación anual":
                    posa(amb, "ipva_var", r["any"], r["valor"])
                    if amb == "esp":
                        ref("ipva_var", r["any"], "esp", r["valor"])
            if tipus == "Índice":
                b = g.set_index("any")["valor"]
                if 2015 in b.index:
                    for a, v in b.items():
                        if a >= 2015:
                            posa(amb, "ipva_15", a, (v / b[2015] - 1) * 100)
                            if amb == "esp":
                                ref("ipva_15", a, "esp", (v / b[2015] - 1) * 100)
        res["anys"]["ipva"] = int(im["any"].max())
    if len(ip):
        ip = ip[(ip["Tamaño de la vivienda"] == "Total") & ip["Tipo de vivienda"].isna()] if "Tipo de vivienda" in ip else ip
        # Amb una sola província, la província; amb més, la comunitat autònoma (si la taula la té)
        pr = ip[ip["ambit"].str.startswith("p")] if len(AMBITO) == 1 else ip[ip["ambit"].str.startswith("c")]
        for _, r in pr[pr["Tipo de dato"] == "Variación anual"].iterrows():
            ref("ipva_var", r["any"], "gi", r["valor"])
        b = pr[pr["Tipo de dato"] == "Índice"].set_index("any")["valor"]
        if 2015 in b.index:
            for a, v in b.items():
                if a >= 2015:
                    ref("ipva_15", a, "gi", (v / b[2015] - 1) * 100)
    if R.get("ipva_var"):
        ua = res["anys"].get("ipva") or max(int(a) for a in R["ipva_var"])
        res["prov"]["ipva_evol"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": True, "series": {z: serie("ipva_var", z) for z in ("gi", "esp")}}
        u = sorted([(i, noms[i], o["ipva_15"][str(ua)]) for i, o in mun.items() if (o.get("ipva_15") or {}).get(str(ua)) is not None], key=lambda x: -x[2])
        if u:
            res["prov"]["ipva_munis"] = {"tipus": "barres", "u": "%", "dec": 0, "claus": ["gi"], "noms": "ipva_m", "any": ua,
                                         "grups": [{"g": n, "c": "ine:" + i, "gi": _r(v, 1)} for i, n, v in u]}
        rv = (R.get("ipva_var") or {}).get(str(ua), {})
        r15 = (R.get("ipva_15") or {}).get(str(ua), {})
        res["xifres"].update({"ipva_any": ua, "ipva_var": rv.get("gi"), "ipva_var_esp": rv.get("esp"), "ipva_15": r15.get("gi"),
                              "ipva_15_esp": r15.get("esp"), "ipva_max": list(u[0][1:]) if u else None, "ipva_min": list(u[-1][1:]) if u else None, "ipva_n": len(u)})

    pob = _poblacio()
    zgi = "gi"

    # ---------- Divorcis, separacions i nul·litats (per província) ----------
    dv = _llegeix("divorcis")
    if len(dv):
        dv = dv[dv["Tipo de dato"] == "Dato base"]
        dv = dv.assign(z=dv["ambit"].map(lambda amb: "esp" if amb == "esp" else zgi if str(amb).startswith("p") else None)).dropna(subset=["z"])
        for (z, tipus, a), v in dv.groupby(["z", "Tipo de disolución matrimonial", "any"])["valor"].sum().items():
            k = {"Total": "div_tot", "Divorcios": "div_div", "Separaciones": "div_sep", "Nulidades": "div_nul"}.get(tipus)
            if not k:
                continue
            ref(k + "_n", a, z, v, 0)
            ns = [pob.get((q, int(a), "Total")) for q in ([ZONA_POB.get(x, x) for x in AMBITO] if z == zgi and not ESPANA else ["esp"])]
            n = sum(ns) if all(ns) else None
            if n:
                ref(k, a, z, v / n * 1000, 2)
        # Amb diverses províncies a l'àmbit es sumen abans de calcular la taxa
        if R.get("div_tot"):
            res["prov"]["div_evol"] = {"tipus": "linia", "u": "", "dec": 2, "zero": True, "series": {z: serie("div_tot", z) for z in ("gi", "esp")}}
            ua = max(int(a) for a in R["div_tot_n"])
            x = R["div_tot_n"][str(ua)]
            res["xifres"].update({"div_any": ua, "div_n": x.get("gi"), "div_taxa": R["div_tot"].get(str(ua), {}).get("gi"),
                                  "div_taxa_esp": R["div_tot"].get(str(ua), {}).get("esp"), "div_div": (R.get("div_div_n") or {}).get(str(ua), {}).get("gi"),
                                  "div_sep": (R.get("div_sep_n") or {}).get(str(ua), {}).get("gi"),
                                  "div_max": max(((int(a), o["gi"]) for a, o in R["div_tot_n"].items() if o.get("gi") is not None), key=lambda t: t[1])})
        res["anys"]["div"] = int(dv["any"].max())

    # ---------- Adquisicions de nacionalitat espanyola (per comunitat autònoma) ----------
    na = _llegeix("nacionalitat_esp")
    if len(na):
        na = na[(na["Sexo"] == "Total") & (na["Tipo de dato"] == "Dato base")]
        for (amb, mode, a), v in na.groupby(["ambit", "Modo de adquisición de la nacionalidad", "any"])["valor"].sum().items():
            z = "esp" if amb == "esp" else "cat" if amb.startswith("c") else None
            if z is None:
                continue
            k = {"Total": "nac_tot", "Residencia": "nac_res", "Otros": "nac_alt"}.get(mode)
            ref(k + "_n", a, z, v, 0)
            if k == "nac_tot":
                zz = ["bcn", "gi", "lle", "tar"] if z == "cat" else ["esp"]
                # Estrangers residents l'1 de gener de l'any (o el juliol de l'anterior)
                e = [pob.get((q, int(a), "Extranjera")) for q in zz]
                if all(e):
                    ref("nac_tot", a, z, v / sum(e) * 1000, 1)
        if R.get("nac_tot_n"):
            res["prov"]["nac_evol"] = {"tipus": "linia", "u": "", "dec": 1, "zero": True, "noms": "nac_z", "series": {z: serie("nac_tot", z) for z in ("cat", "esp")}}
            ua = max(int(a) for a in R["nac_tot_n"])
            x = R["nac_tot_n"][str(ua)]
            res["xifres"].update({"nac_any": ua, "nac_n": x.get("cat"), "nac_esp": x.get("esp"),
                                  "nac_taxa": (R.get("nac_tot") or {}).get(str(ua), {}).get("cat"),
                                  "nac_taxa_esp": (R.get("nac_tot") or {}).get(str(ua), {}).get("esp"),
                                  "nac_res": (R.get("nac_res_n") or {}).get(str(ua), {}).get("cat")})
        res["anys"]["nac"] = int(na["any"].max())

    # ---------- Cens anual: percentatges per municipi (municipis de 500 habitants o més) ----------
    def cens(nom, col, cats, filtre=None, claus_prov=None, id_prov=None):
        df = _llegeix(nom)
        if not len(df) or col not in df:
            return
        if "Sexo" in df:
            df = df[df["Sexo"] == "Total"]
        if filtre:
            for c, v in filtre.items():
                if c in df:
                    df = df[df[c] == v]
        tot = df[df[col] == "Total"].groupby(["ambit", "any"])["valor"].sum()
        sumes = {}
        for cat, k in cats.items():
            x = df[df[col] == cat].groupby(["ambit", "any"])["valor"].sum()
            for (amb, a), v in x.items():
                t = tot.get((amb, a))
                if t and t > 0:
                    posa(amb, k, a, v / t * 100)
                    if amb in noms:
                        s = sumes.setdefault((k, a), [0, 0])
                        s[0] += v
                        s[1] += t
        for (k, a), (v, t) in sumes.items():
            ref(k, a, "gi", v / t * 100)
        res["anys"]["cens"] = max(res["anys"].get("cens", 0), int(df["any"].max()))
        if id_prov:
            ua = int(df["any"].max())
            res["prov"][id_prov] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "noms": "cens_m", "any": ua,
                                    "grups": [{"g": k, "c": "cens:" + k, "gi": (R.get(k) or {}).get(str(ua), {}).get("gi")} for k in cats.values()]}

    cens("cens_sitprof", "SITUACIÓN PROFESIONAL", SITPROF, {"Relación con la actividad": "Ocupado/a"}, id_prov="cens_sitprof")
    if R.get("sp_temp"):
        ua = max(int(a) for a in R["sp_temp"])
        t = sorted([(noms[i], o["sp_temp"][str(ua)]) for i, o in mun.items() if (o.get("sp_temp") or {}).get(str(ua)) is not None], key=lambda x: -x[1])
        res["xifres"].update({"cens_any": ua, "sp_temp": R["sp_temp"][str(ua)].get("gi"), "sp_aut": (R.get("sp_aut") or {}).get(str(ua), {}).get("gi"),
                              "sp_emp": (R.get("sp_emp") or {}).get(str(ua), {}).get("gi"),
                              "sp_temp0": R["sp_temp"][min(R["sp_temp"])].get("gi"), "cens_any0": int(min(R["sp_temp"])), "sp_temp_max": list(t[0]) if t else None, "sp_n": len(t)})

    res["resum"] = (f"{len(mun)} municipis; IPVA {res['anys'].get('ipva')}: {res['xifres'].get('ipva_var')} % ({res['xifres'].get('ipva_n')} municipis); "
                    f"divorcis {res['anys'].get('div')}: {res['xifres'].get('div_n')}; nacionalitzacions {res['anys'].get('nac')}: {res['xifres'].get('nac_n')}; "
                    f"cens {res['anys'].get('cens')}: temporals {res['xifres'].get('sp_temp')} %")
    return res


if __name__ == "__main__":
    import json
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False)[:1200])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:600])
