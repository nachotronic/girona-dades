"""Oficinas bancarias para la web: mapa por municipio, ficha y gráficos de «La provincia».

Lee data/processed/oficines_banc/ (fuentes/oficines_banc.py), el padrón por municipio y año
(data/processed/padro/poblacio_municipis.csv.gz) y la población semestral por provincia (data/processed/imv/poblacio.csv).

construir(ines) devuelve:
  mun   {ine: {"n": {año: oficinas}, "h": {año: por 10.000 hab}, "e": {año: entidades}, "dif": {año: n - n del 1r año},
               "var": {año: %}, "ent": [[entidad, oficinas], ...]}}   (todos los municipios del ámbito: 0 si no hay oficina)
  anys  {"ofb": último año, "ofb_data": "AAAA-MM-DD", "ofb_0": primer año}
  ref   {"bancs": {"cat": …, "esp": …}}  oficinas por 10.000 habitantes en la última fecha
  prov  {"ofb_h": gráfico trimestral por 10.000 hab, "ofb_sense": % de la población en municipios sin oficina}
Cada año es la última fecha de referencia de ese año (diciembre, y el último trimestre publicado en el año en curso).
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO, ESPANA  # noqa: E402

P = RAIZ / "data" / "processed"
CAT = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _x(d: str) -> float:
    return round(int(d[:4]) + (int(d[5:7]) - 1) / 12, 4)


def _et(d: str) -> str:
    return f"{d[:4]}T{(int(d[5:7]) + 2) // 3}"


def construir(ines: list[str]) -> dict:
    res = {"mun": {}, "anys": {}, "ref": {}, "prov": {}, "resum": "sin datos"}
    d = P / "oficines_banc"
    if not (d / "provincies.csv").exists():
        return res
    pv = pd.read_csv(d / "provincies.csv", dtype={"prov": str, "data": str})
    mu = pd.read_csv(d / "municipis.csv", dtype={"ine": str, "data": str})
    dates = sorted(pv["data"].unique())
    if not dates:
        return res
    # Una fecha por año: la última
    per_any = {}
    for x in dates:
        per_any[int(x[:4])] = x
    anys = sorted(per_any)
    a0, au = anys[0], anys[-1]
    # Padrón por municipio y año
    pob = {}
    fp = P / "padro" / "poblacio_municipis.csv.gz"
    if fp.exists():
        pp = pd.read_csv(fp, dtype={"ine": str, "any": str})
        pp["ine"] = pp["ine"].str.zfill(5)
        for i, a, v in zip(pp["ine"], pp["any"].astype(int), pp["valor"]):
            pob.setdefault(i, {})[a] = v

    def hab(i, a):
        s = pob.get(i)
        if not s:
            return None
        k = min(s, key=lambda y: (abs(y - (a + 1)), -y))  # 31 de diciembre ≈ 1 de enero del año siguiente
        return s[k]

    idx = {(x, i): f for x, i, f in zip(mu["data"], mu["ine"], mu.itertuples())}
    ines = sorted(set(ines))
    for i in ines:
        o = {"n": {}, "h": {}, "e": {}}
        for a in anys:
            f = idx.get((per_any[a], i))
            n = int(f.oficines) if f is not None else 0
            o["n"][str(a)] = n
            o["e"][str(a)] = int(f.entitats) if f is not None else 0
            p = hab(i, a)
            if p:
                o["h"][str(a)] = _r(n / p * 10000, 1)
        n0, nu = o["n"][str(a0)], o["n"][str(au)]
        if au > a0:
            o["dif"] = {str(au): nu - n0}
            if n0 >= 3:
                o["var"] = {str(au): _r((nu / n0 - 1) * 100, 1)}
        res["mun"][i] = o
    fe = d / "entitats.csv"
    if fe.exists():
        e = pd.read_csv(fe, dtype={"ine": str})
        for i, g in e.groupby("ine"):
            if i in res["mun"]:
                res["mun"][i]["ent"] = [[n, int(v)] for n, v in zip(g["entitat"], g["oficines"])]
    res["anys"] = {"ofb": au, "ofb_0": a0, "ofb_data": dates[-1]}

    # Provincias: oficinas por 10.000 habitantes (trimestral)
    fpp = P / "imv" / "poblacio.csv"
    multi = len(AMBITO) > 1
    zones = {"gi": "cat", "bcn": "bcn", "lle": "lle", "tar": "tar", "esp": "esp"} if multi else {"gi": "gi", "cat": "cat", "esp": "esp"}
    if ESPANA:  # en la web de España «gi» es España (como en conjuntura_web)
        zones = {"gi": "esp", "esp": "esp"}
    pv["zona"] = pv["prov"].map(CAT)
    t = pd.concat([pv[pv["zona"].notna()][["data", "zona", "oficines"]],
                   pv[pv["zona"].notna()].groupby("data", as_index=False)["oficines"].sum().assign(zona="cat"),
                   pv.groupby("data", as_index=False)["oficines"].sum().assign(zona="esp")], ignore_index=True)
    if fpp.exists():
        pz = pd.read_csv(fpp)
        pc = pz[pz["zona"].isin(CAT.values())].groupby("data", as_index=False)["tot"].sum().assign(zona="cat")
        pz = pd.concat([pz, pc], ignore_index=True)

        def hz(z, x):
            s = pz[pz["zona"] == z]
            if s.empty:
                return None
            a = int(x[:4]) * 12 + int(x[5:7])
            k = (s["data"].str[:4].astype(int) * 12 + s["data"].str[5:7].astype(int) - a).abs().idxmin()
            return float(s.loc[k, "tot"])

        ser = {}
        for k, z in zones.items():
            s = t[t["zona"] == z].sort_values("data")
            pts = [[_x(x), _et(x), _r(n / hz(z, x) * 10000, 2)] for x, n in zip(s["data"], s["oficines"]) if hz(z, x)]
            if pts:
                ser[k] = pts
        if ser:
            g = t[t["zona"] == zones["gi"]].sort_values("data")
            res["prov"]["ofb_h"] = {"tipus": "linia", "u": "", "dec": 1, "zero": False, "series": ser,
                                    "abs": {"n": int(g["oficines"].iloc[-1]), "n0": int(g["oficines"].iloc[0]), "t0": _et(g["data"].iloc[0])}}
            # Referencias del mapa (indicador «bancs»): Cataluña y España en la última fecha
            res["ref"]["bancs"] = {k: ser[k][-1][2] for k in ("cat", "esp") if k in ser}
            if multi and "gi" in ser:
                res["ref"]["bancs"]["cat"] = ser["gi"][-1][2]

    # % de la población que vive en un municipio sin oficina (municipios del ámbito, padrón de cada año)
    ser = {}
    # Con Cataluña, «gi» es toda Cataluña y van aparte Barcelona, Lleida y Tarragona (como en banca_web)
    grups = {"gi": list(AMBITO)} if not multi else {"gi": list(AMBITO), **{z: [p] for p, z in CAT.items() if p in AMBITO and z != "gi"}}
    if len(AMBITO) > 4:
        grups = {"gi": list(AMBITO)}
    abs_ = {}
    for k, provs in grups.items():
        mm = [i for i in ines if i[:2] in provs]
        pts = []
        for x in dates:
            a = int(x[:4])
            amb = set(mu.loc[mu["data"] == x, "ine"])
            tot = sen = 0.0
            nsen = 0
            for i in mm:
                p = hab(i, a - 1 if x[5:7] != "12" else a)
                if not p:
                    continue
                tot += p
                if i not in amb:
                    sen += p
                    nsen += 1
            if tot:
                pts.append([_x(x), _et(x), _r(sen / tot * 100, 2)])
                if k == "gi":
                    abs_ = {"pob": int(sen), "mun": nsen, "tot": len(mm), "t": _et(x)}
        if pts:
            ser[k] = pts
    if ser:
        res["prov"]["ofb_sense"] = {"tipus": "linia", "u": "%", "dec": 1, "series": ser, "abs": abs_}
    u = mu[mu["data"] == dates[-1]]
    res["resum"] = (f"oficinas: {len(dates)} fechas {dates[0]}–{dates[-1]}, años {a0}–{au}, {int(u['oficines'].sum())} oficinas y "
                    f"{u['ine'].nunique()} de {len(ines)} municipios con oficina en la última fecha")
    return res


if __name__ == "__main__":
    import json
    import glob
    ines = sorted({i for i in pd.read_csv(P / "oficines_banc" / "municipis.csv", dtype={"ine": str})["ine"]})
    r = construir(ines)
    print(r["resum"], r["anys"])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:500])
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False)[:600])
