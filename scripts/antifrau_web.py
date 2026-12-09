"""Baròmetre de la corrupció (Oficina Antifrau, microdatos del REO del CEO) para la sección Diners públics.

Lee data/processed/antifrau/REO<n>.csv.gz (fuentes/antifrau.py): una fila por persona entrevistada, con la
provincia (PROVINCIA 1 Barcelona, 2 Girona, 3 Lleida, 4 Tarragona) y el peso (PONDERA). Los porcentajes son
ponderados; «gi» = provincias del ámbito y «cat» = toda Cataluña. Con unas 200 entrevistas en Girona, el margen
de error de la provincia ronda los ±7 puntos: cada barra lleva la marca «más/menos que Cataluña» solo si la
diferencia con el resto de Cataluña es estadísticamente significativa (95 %).

Las preguntas cambian entre ediciones: VARS dice qué variable es cada indicador en cada estudio (REO).
construir() devuelve {"dp": {id: gráfico}, "resum": texto}; ids ac_*.
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
P = RAIZ / "data" / "processed" / "antifrau"
sys.path.insert(0, str(RAIZ))
PROV = {"08": 1, "17": 2, "25": 3, "43": 4}

# Cuestionario 2024 (REO 1116). Claves de grupo = sufijo de la variable (P16a -> «a»).
V2024 = {
    "quanta": "P4",           # 1 mucha 2 bastante 3 poca 4 nada
    "evol": "P6",             # 1 ha aumentado 2 se ha mantenido 3 ha disminuido
    "inst": [f"P16{x}" for x in "abcdefghijk"],   # 1 muy 2 bastante extendida 3 poco 4 nada 98 NS
    "ambits": [f"P15{x}" for x in "abcdefghi"],
    "tramits": [f"P17{x}" for x in "abcdefghi"],
    "just": [f"P2{x}" for x in "abcdefghijk"],     # 1 muy 2 bastante justificable
    "conf": [f"P31{x}" for x in "abcde"],          # 0-10
    "actituds": {"antifrau": ("P30", [1]), "finan": ("P11", [1]), "polit": ("P13", [3, 4]), "funcio": ("P14", [3, 4]),
                 "apartar": ("P12", [1]), "vota": ("P29", [1]), "ajudar": ("P20", [1]), "privilegi": ("P26", [1, 2]),
                 "transp": ("P25", [3, 4])},
}
VARS = {1116: V2024}


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))) else round(float(v), d)


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False).str.strip(), errors="coerce")


def _llegeix(f: pathlib.Path) -> pd.DataFrame:
    d = pd.read_csv(f, sep=None, engine="python", dtype=str, encoding="utf-8-sig")
    d.columns = [c.strip() for c in d.columns]
    d = d.apply(_num)
    w = d["PONDERA"] if "PONDERA" in d else pd.Series(1.0, index=d.index)
    d["_w"] = (w / w.mean()).fillna(0)
    return d


def _any(reo: int) -> int | None:
    f = P / "estudis.csv"
    if f.exists():
        e = pd.read_csv(f)
        t = e.loc[e["reo"] == reo, "titol"]
        m = re.search(r"(20\d\d)", str(t.iloc[0])) if len(t) else None
        if m:
            return int(m.group(1))
    return None


class Enq:
    def __init__(self, d: pd.DataFrame, prov: list[int]):
        self.d, self.gi = d, d["PROVINCIA"].isin(prov)
        self.resta = ~self.gi
        self.tot = len(prov) == 4

    @staticmethod
    def _p(d, var, codis, excl=()):
        x = d[[var, "_w"]].dropna()
        x = x[~x[var].isin(excl)]
        if x.empty or x["_w"].sum() == 0:
            return None, 0
        neff = x["_w"].sum() ** 2 / (x["_w"] ** 2).sum()
        return float(x.loc[x[var].isin(codis), "_w"].sum() / x["_w"].sum()), neff

    def pct(self, var, codis, excl=()):
        """{gi, cat, s}: porcentajes ponderados y signo de la diferencia significativa de Girona con el resto."""
        if var not in self.d:
            return None
        g, ng = self._p(self.d[self.gi], var, codis, excl)
        c, _ = self._p(self.d, var, codis, excl)
        o = {"gi": _r(g * 100 if g is not None else None), "cat": _r(c * 100 if c is not None else None)}
        if not self.tot and g is not None:
            q, nq = self._p(self.d[self.resta], var, codis, excl)
            if q is not None and ng and nq:
                pp = (g * ng + q * nq) / (ng + nq)
                se = math.sqrt(pp * (1 - pp) * (1 / ng + 1 / nq)) if 0 < pp < 1 else 0
                if se and abs(g - q) / se > 1.96:
                    o["s"] = 1 if g > q else -1
        return o

    def mitjana(self, var):
        if var not in self.d:
            return None
        def m(d):
            x = d[[var, "_w"]].dropna()
            x = x[(x[var] >= 0) & (x[var] <= 10)]
            if x.empty:
                return None, None, 0
            mu = (x[var] * x["_w"]).sum() / x["_w"].sum()
            sd = math.sqrt(((x[var] - mu) ** 2 * x["_w"]).sum() / x["_w"].sum())
            return mu, sd, x["_w"].sum() ** 2 / (x["_w"] ** 2).sum()
        g, sg, ng = m(self.d[self.gi])
        c, _, _ = m(self.d)
        o = {"gi": _r(g), "cat": _r(c)}
        if not self.tot and g is not None:
            q, sq, nq = m(self.d[self.resta])
            if q is not None and ng and nq:
                se = math.sqrt(sg ** 2 / ng + sq ** 2 / nq)
                if se and abs(g - q) / se > 1.96:
                    o["s"] = 1 if g > q else -1
        return o

    def n(self):
        ng = int(self.gi.sum())
        w = self.d.loc[self.gi, "_w"]
        neff = w.sum() ** 2 / (w ** 2).sum() if ng else 0
        return {"n_gi": ng, "n_cat": len(self.d), "marge": _r(196 * math.sqrt(0.25 / neff), 0) if neff else None}


def _barres(e: Enq, items, codis, excl=(), pref="", ordena=True, base=None):
    gs = []
    for var in items:
        o = e.pct(var, codis, excl)
        if o and o["cat"] is not None:
            suf = re.sub(r"^P\d+", "", var)
            gs.append({"g": var, "c": f"{pref}:{suf}", **o})
    if ordena:
        gs.sort(key=lambda x: -(x["gi"] if x["gi"] is not None else x["cat"] or 0))
    return {"tipus": "barres", "u": "%", "dec": 0, "claus": ["gi", "cat"], "noms": "ac", "grups": gs, **(base or {})}


def construir() -> dict:
    res = {"dp": {}, "resum": "sin datos"}
    fs = sorted(P.glob("REO*.csv.gz"), key=lambda f: int(re.search(r"\d+", f.name).group()))
    if not fs:
        return res
    from fuentes.ambito import AMBITO
    prov = [PROV[a] for a in AMBITO if a in PROV]
    edicions = {}
    for f in fs:
        reo = int(re.search(r"\d+", f.name).group())
        if reo in VARS:
            edicions[reo] = Enq(_llegeix(f), prov)
    if not edicions:
        return {**res, "resum": f"ERROR: microdatos sin mapa de variables ({', '.join(f.name for f in fs)})"}
    reo = max(edicions)
    e, V, a = edicions[reo], VARS[reo], _any(reo)
    base = {"any": a, "abs": {"any": a, "reo": reo, **e.n()}}
    out = res["dp"]
    # Cuánta corrupción hay y si ha aumentado: reparto de respuestas
    out["ac_quanta"] = {**_barres(e, [], []), **base, "grups": [{"g": k, "c": f"acq:{k}", **e.pct(V["quanta"], [i])} for i, k in enumerate(["molta", "bastant", "poca", "gens"], 1)]}
    out["ac_evol"] = {**_barres(e, [], []), **base, "grups": [{"g": k, "c": f"ace:{k}", **e.pct(V["evol"], [i])} for i, k in enumerate(["augment", "igual", "baixa"], 1)]}
    out["ac_inst"] = _barres(e, V["inst"], [1, 2], pref="aci", base=base)
    out["ac_tramits"] = _barres(e, V["tramits"], [1, 2], pref="act", base=base)
    out["ac_ambits"] = _barres(e, V["ambits"], [1, 2], pref="aca", base=base)
    out["ac_just"] = _barres(e, V["just"], [1, 2], pref="acj", base=base)
    gc = [{"g": v, "c": f"acc:{v[-1]}", **e.mitjana(v)} for v in V["conf"] if e.mitjana(v)]
    out["ac_conf"] = {"tipus": "barres", "u": "", "dec": 1, "claus": ["gi", "cat"], "noms": "ac", **base,
                      "grups": sorted(gc, key=lambda x: -(x["gi"] or 0))}
    ga = []
    for k, (var, codis) in V["actituds"].items():
        o = e.pct(var, codis)
        if o and o["cat"] is not None:
            ga.append({"g": k, "c": f"acx:{k}", **o})
    out["ac_actituds"] = {"tipus": "barres", "u": "%", "dec": 0, "claus": ["gi", "cat"], "noms": "ac", **base, "grups": ga}
    # Evolución entre ediciones (solo si hay más de una con microdatos)
    if len(edicions) > 1:
        series = {"gi": [], "cat": []}
        for r_, en in sorted(edicions.items()):
            o = en.pct(VARS[r_]["quanta"], [1, 2])
            y = _any(r_)
            if o and y:
                for z in series:
                    series[z].append([y, str(y), o[z]])
        out["ac_evol_quanta"] = {"tipus": "linia", "u": "%", "dec": 0, "noms": "ac", "series": series}
    for k in list(out):
        sp = out[k]
        if sp.get("tipus") == "barres" and not sp.get("grups"):
            del out[k]
    n = base["abs"]
    res["resum"] = f"{len(edicions)} ediciones ({', '.join(map(str, sorted(edicions)))}); {a}: {n['n_gi']} entrevistas en el ámbito de {n['n_cat']}, ±{n['marge']} puntos; {len(out)} gráficos"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    print(json.dumps(r["dp"], ensure_ascii=False)[:3000])
