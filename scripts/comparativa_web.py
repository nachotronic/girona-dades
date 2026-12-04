"""Cataluña frente a España para la web (sección «La provincia»): pobreza y desigualdad (ECV), salarios (EAES),
coste laboral (ETCL), comercio minorista (ICM), deuda de la Generalitat (Banco de España), listas de espera
quirúrgica por comunidad (SISLE) y población trimestral por provincia (ECP).

Lee data/processed/comparativa/ (fuentes/comparativa.py). Casi todo es dato de comunidad autónoma: las series van
con las claves «cat» (Cataluña) y «esp» (España). La población sí es provincial: «gi» es el ámbito de la web
(Girona, o Cataluña en la web de Cataluña) y en la de Cataluña se añaden bcn, lle y tar.

construir() devuelve {"prov": {id: gráfico}, "resum": texto}; ids cv_*.
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO  # noqa: E402

P = RAIZ / "data" / "processed" / "comparativa"
CARENCIA = [  # (patrón en el nombre del INE, clave del grupo)
    (r"^No tiene capacidad para afrontar gastos imprevistos", "imprevistos"),
    (r"^No puede permitirse ir de vacaciones", "vacances"),
    (r"^No puede sustituir los muebles", "mobles"),
    (r"^No puede permitirse mantener la vivienda con una temperatura", "temperatura"),
    (r"^Ha tenido retrasos en el pago de gastos relacionados con la vivienda principal .* en los últimos 12 meses", "retards"),
    (r"^No puede permitirse disponer de un automóvil", "cotxe"),
    (r"^No puede permitirse disponer de un ordenador", "ordinador"),
    (r"^No puede permitirse una comida de carne", "carn"),
]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _x(p: str) -> float:
    """Posición en el eje: año + fracción (AAAA, AAAAT1, AAAA-MM o AAAA-MM-DD)."""
    if re.fullmatch(r"\d{4}", p):
        return float(p)
    m = re.fullmatch(r"(\d{4})T(\d)", p)
    if m:
        return round(int(m[1]) + (int(m[2]) * 3 - 1) / 12, 4)
    return round(int(p[:4]) + (int(p[5:7]) - 1) / 12, 4)


def _serie(d: pd.DataFrame, patro: str, dec=1, desde=None) -> dict:
    """{zona: [[x, periodo, valor]]} de las series cuyo nombre casa con el patrón (cat y esp)."""
    s = d[d["serie"].str.contains(patro, regex=True)]
    out = {}
    for z in ("cat", "esp"):
        t = s[s["zona"] == z].drop_duplicates("periodo").sort_values("periodo")
        if desde:
            t = t[t["periodo"] >= desde]
        if len(t):
            out[z] = [[_x(p), p, _r(v, dec)] for p, v in zip(t["periodo"], t["valor"])]
    return out


def _ult(series: dict, z: str):
    s = series.get(z) or []
    return s[-1] if s else None


def construir() -> dict:
    res = {"prov": {}, "resum": "sin datos"}
    f = P / "ine.csv"
    if not f.exists():
        return res
    d = pd.read_csv(f, dtype={"periodo": str})
    G = res["prov"]
    multi = len(AMBITO) > 1

    # Población trimestral (ECP): variación anual (%), y la cifra en el titular
    e = d[d["taula"] == "ecp"].copy()
    if len(e):
        cat = e[e["zona"].isin(["gi", "bcn", "lle", "tar"])].groupby("periodo", as_index=False)["valor"].sum().assign(zona="cat")
        e = pd.concat([e[["zona", "periodo", "valor"]], cat], ignore_index=True)
        zones = {"gi": "cat", "bcn": "bcn", "lle": "lle", "tar": "tar", "esp": "esp"} if multi else {"gi": "gi", "cat": "cat", "esp": "esp"}
        series, abs_ = {}, {}
        for k, z in zones.items():
            t = e[e["zona"] == z].set_index("periodo")["valor"].sort_index()
            pts = []
            for p, v in t.items():
                p0 = f"{int(p[:4]) - 1}{p[4:]}"
                if p0 in t.index and p >= "1980":
                    pts.append([_x(p), p, _r((v / t[p0] - 1) * 100, 2)])
            if pts:
                series[k] = pts
                u = t.index[-1]
                abs_[k] = {"n": int(t.iloc[-1]), "d": int(t.iloc[-1] - t.get(f"{int(u[:4]) - 1}{u[4:]}", float("nan"))) if f"{int(u[:4]) - 1}{u[4:]}" in t.index else None}
        if series:
            G["cv_pob"] = {"tipus": "linia", "u": "%", "dec": 2, "zero": False, "series": series, "abs": abs_}

    # ECV: pobreza o exclusión (AROPE), con sus componentes en el titular
    v = d[d["taula"] == "ecv_arope"]
    s = _serie(v, r"indicador AROPE")
    if s:
        comp = {}
        for k, pat in (("pob", r"En riesgo de pobreza"), ("car", r"carencia material y social severa"), ("bit", r"baja intensidad")):
            c = _serie(v, pat)
            comp[k] = {z: (_ult(c, z) or [None, None, None])[2] for z in ("cat", "esp")}
        G["cv_arope"] = {"tipus": "linia", "u": "%", "dec": 1, "series": s, "abs": comp}
    # ECV: desigualdad (Gini, con S80/S20 en el titular)
    v = d[d["taula"] == "ecv_desig"]
    s = _serie(v, r"^(?:Total\. )?Gini\. Base 2013")
    if s:
        s8 = _serie(v, r"^(?:Total\. )?Desigualdad \(S80/S20\)\. Base 2013")
        G["cv_gini"] = {"tipus": "linia", "u": "", "dec": 1, "zero": False, "series": s,
                        "abs": {z: (_ult(s8, z) or [None, None, None])[2] for z in ("cat", "esp")}}
    # ECV: carencia material, último año (barras Cataluña / España)
    v = d[d["taula"] == "ecv_carencia"]
    if len(v):
        any_ = v["periodo"].max()
        u = v[v["periodo"] == any_]
        grups = []
        for pat, k in CARENCIA:
            r = u[u["serie"].str.contains(pat, regex=True)]
            g = {"g": k, "c": "cv:" + k}
            for z in ("cat", "esp"):
                x = r[r["zona"] == z]["valor"]
                g[z] = _r(x.iloc[0]) if len(x) else None
            if g["cat"] is not None:
                grups.append(g)
        if grups:
            G["cv_carencia"] = {"tipus": "barres", "u": "%", "claus": ["cat", "esp"], "grups": grups, "any": any_}
    # ECV: dificultad para llegar a fin de mes («con dificultad» + «con mucha dificultad»)
    v = d[d["taula"] == "ecv_finmes"]
    if len(v):
        w = v[v["serie"].str.contains(r"^Con (?:mucha )?dificultad\. Total", regex=True)].groupby(["zona", "periodo"], as_index=False)["valor"].sum()
        w["serie"] = "x"
        s = _serie(w, "x")
        mucha = _serie(v, r"^Con mucha dificultad\. Total")
        if s:
            G["cv_finmes"] = {"tipus": "linia", "u": "%", "dec": 1, "series": s,
                              "abs": {z: (_ult(mucha, z) or [None, None, None])[2] for z in ("cat", "esp")}}

    # Salario medio anual (EAES), con mediana y brecha en el titular
    v = d[d["taula"] == "eaes"]
    s = _serie(v, r"^Ambos sexos\. Dato base\. Media$", dec=0)
    if s:
        ab = {}
        for k, pat in (("med", r"^Ambos sexos\. Dato base\. Mediana$"), ("d", r"^Mujeres\. Dato base\. Media$"), ("h", r"^Hombres\. Dato base\. Media$")):
            c = _serie(v, pat, dec=0)
            ab[k] = {z: (_ult(c, z) or [None, None, None])[2] for z in ("cat", "esp")}
        G["cv_salari"] = {"tipus": "linia", "u": "€", "dec": 0, "series": s, "abs": ab}
    # Coste laboral por trabajador y mes (ETCL): media de 4 trimestres para quitar la paga extra
    v = d[d["taula"] == "etcl"]
    tot = v[v["serie"].str.contains(r"\. Coste laboral total\.", regex=True)]
    sal = v[v["serie"].str.contains(r"\. Coste salarial total\.", regex=True)]
    if len(tot):
        series, ab = {}, {}
        for z in ("cat", "esp"):
            t = tot[tot["zona"] == z].drop_duplicates("periodo").set_index("periodo")["valor"].sort_index()
            m = t.rolling(4).mean().dropna()
            if len(m):
                series[z] = [[_x(p), p, _r(x, 0)] for p, x in m.items()]
                ss = sal[sal["zona"] == z].drop_duplicates("periodo").set_index("periodo")["valor"].sort_index()
                ab[z] = {"tot": _r(t.iloc[-1], 0), "sal": _r(ss.iloc[-1], 0) if len(ss) else None, "per": t.index[-1]}
        if series:
            G["cv_cost"] = {"tipus": "linia", "u": "€", "dec": 0, "zero": False, "series": series, "abs": ab}
    # Comercio minorista (ICM, precios constantes): índice, media de 12 meses; variación anual en el titular
    v = d[d["taula"] == "icm"]
    idx = v[v["serie"].str.contains(r"excepto de vehículos", regex=True) & v["serie"].str.endswith("Índice") & ~v["serie"].str.contains("sin Estaciones")]
    var = v[v["serie"].str.contains(r"excepto de vehículos", regex=True) & v["serie"].str.endswith("Variación anual") & ~v["serie"].str.contains("sin Estaciones")]
    if len(idx):
        series, ab = {}, {}
        for z in ("cat", "esp"):
            t = idx[idx["zona"] == z].drop_duplicates("periodo").set_index("periodo")["valor"].sort_index()
            m = t.rolling(12).mean().dropna()
            if len(m):
                series[z] = [[_x(p), p, _r(x, 1)] for p, x in m.items()]
                vv = var[var["zona"] == z].drop_duplicates("periodo").set_index("periodo")["valor"].sort_index()
                ab[z] = {"var": _r(vv.iloc[-1], 1) if len(vv) else None, "mes": vv.index[-1] if len(vv) else None,
                         "var12": _r((m.iloc[-1] / m.iloc[-13] - 1) * 100, 1) if len(m) > 12 else None}
        if series:
            G["cv_comerc"] = {"tipus": "linia", "u": "idx", "dec": 1, "zero": False, "series": series, "abs": ab}

    # Deuda de la Generalitat (Banco de España, PDE): % del PIB, Cataluña frente al conjunto de comunidades
    fb = P / "bde.csv"
    if fb.exists():
        b = pd.read_csv(fb, dtype={"trimestre": str})
        series = {}
        for z, k in (("cat", "cat"), ("ccaa", "esp")):
            t = b[(b["serie"] == "deute_pib") & (b["zona"] == z)].sort_values("trimestre")
            if len(t):
                series[k] = [[_x(p), f"{p[:4]}T{(int(p[5:7]) + 2) // 3}", _r(x, 1)] for p, x in zip(t["trimestre"], t["valor"])]
        eu = b[(b["serie"] == "deute") & (b["zona"] == "cat")].sort_values("trimestre")
        if series and len(eu):
            u = eu.iloc[-1]
            pc = d[(d["taula"] == "ecp") & d["zona"].isin(["gi", "bcn", "lle", "tar"])]
            pc = pc[pc["periodo"] == pc["periodo"].max()]["valor"].sum() if len(pc) else None
            mx = eu.loc[eu["valor"].idxmax()]
            G["cv_deute"] = {"tipus": "linia", "u": "%", "dec": 1, "noms": "cv_deute", "series": series,
                             "abs": {"mm": _r(u["valor"] / 1e3, 0), "hab": _r(u["valor"] * 1000 / pc, 0) if pc else None,
                                     "tri": f"{u['trimestre'][:4]}T{(int(u['trimestre'][5:7]) + 2) // 3}"}}

    # Listas de espera quirúrgica por comunidad (SISLE, Ministerio de Sanidad)
    fs = P / "sisle.csv"
    if fs.exists():
        s_ = pd.read_csv(fs, dtype={"periodo": str})
        series = {}
        for z in ("cat", "esp"):
            t = s_[(s_["zona"] == z) & (s_["serie"] == "dies")].sort_values("periodo")
            if len(t):
                series[z] = [[_x(p), p, _r(x, 0)] for p, x in zip(t["periodo"], t["valor"])]
        if series:
            ab = {}
            for z in ("cat", "esp"):
                for k in ("taxa", "pacients", "mes6", "cons_dies"):
                    t = s_[(s_["zona"] == z) & (s_["serie"] == k)].sort_values("periodo")
                    ab.setdefault(z, {})[k] = _r(t["valor"].iloc[-1], 1 if k in ("taxa", "mes6") else 0) if len(t) else None
            rk = s_[(s_["serie"] == "dies") & (s_["periodo"] == s_["periodo"].max()) & ~s_["zona"].isin(["esp"])].sort_values("valor", ascending=False)
            ab["pos"] = int(rk["zona"].tolist().index("cat") + 1) if "cat" in rk["zona"].tolist() else None
            ab["n"] = len(rk)
            ab["per"] = s_["periodo"].max()
            G["cv_espera"] = {"tipus": "linia", "u": "dies", "dec": 0, "series": series, "abs": ab}

    res["resum"] = f"comparativa: {sorted(G)}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:500])
