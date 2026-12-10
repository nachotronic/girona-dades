"""Eurostat para la web: sección «Europa», la provincia frente a las regiones de la UE (NUTS 3).

Lee data/processed/eurostat/ (fuentes/eurostat.py) y devuelve {"prov": {id: gráfico}, "x": cifras,
"noms": {código: [ca, es]}, "resum": texto}. Los gráficos usan el formato de web/provincia.js
(linia: series {clave: [[x, etiqueta, valor]]}; barres: grups [{g, c, gi, cat, esp}]).

En Girona la serie «gi» es la provincia (ES512) y «cat» Cataluña (ES51); en la web de Cataluña «gi» es
Cataluña y se añaden las cuatro provincias (bcn, gi→Cataluña, lle, tar).
Las posiciones («la región X de N») cuentan solo las regiones NUTS 3 de los 27 países de la UE con dato.
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from fuentes.ambito import AMBITO, ESPANA  # noqa: E402

D = RAIZ / "data" / "processed" / "eurostat"
UE = {"BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY", "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT", "RO", "SI", "SK", "FI", "SE"}
PROVS = {"bcn": "ES511", "gi": "ES512", "lle": "ES513", "tar": "ES514"}
# Regiones con las que se compara: vecinas y destinos de costa mediterránea parecidos
VEINES = ["ES511", "ES512", "ES513", "ES514", "FRJ15", "FRJ11", "ES532", "ES521", "ES617", "FRL05", "FRL03", "ITH59", "ITC32"]
NOMS = {"ES511": ["Barcelona", "Barcelona"], "ES512": ["Girona", "Girona"], "ES513": ["Lleida", "Lleida"], "ES514": ["Tarragona", "Tarragona"],
        "FRJ15": ["Pirineus Orientals (Catalunya Nord)", "Pirineos Orientales (Cataluña Norte)"], "FRJ11": ["Aude", "Aude"],
        "ES532": ["Mallorca", "Mallorca"], "ES521": ["Alacant", "Alicante"], "ES617": ["Màlaga", "Málaga"], "FRL05": ["Var (Costa Blava)", "Var (Costa Azul)"],
        "FRL03": ["Alps Marítims (Niça)", "Alpes Marítimos (Niza)"], "ITH59": ["Rímini", "Rímini"], "ITC32": ["Savona (Ligúria)", "Savona (Liguria)"],
        "ES51": ["Catalunya", "Cataluña"], "ES": ["Espanya", "España"], "EU27_2020": ["Unió Europea", "Unión Europea"]}
# Eurostat solo da a nivel NUTS 3 estas seis ramas
SECTORS = [("A", "agri"), ("B-E", "ind"), ("F", "cons"), ("G-J", "com"), ("K-N", "fin"), ("O-U", "pub")]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _ue3(geo: pd.Series) -> pd.Series:
    return (geo.str.len() == 5) & geo.str[:2].isin(UE)


def construir() -> dict:
    res = {"prov": {}, "x": {}, "noms": {}, "resum": "sin datos"}
    if not (D / "nama_10r_3gdp.csv").exists():
        return res
    multi = len(AMBITO) > 1
    # Web de toda España: «gi» es España (ES) y se compara con las provincias españolas y la UE
    terr = "ES" if ESPANA else "ES51" if multi else "ES512"
    noms_eu = pd.read_csv(D / "noms.csv").set_index("geo")["nom"].to_dict()
    nom = lambda g: NOMS.get(g, [noms_eu.get(g, g)] * 2)  # noqa: E731
    zones = {"gi": "ES"} if ESPANA else ({"gi": "ES51", "bcn": "ES511", "lle": "ES513", "tar": "ES514", "esp": "ES"} if multi
             else {"gi": "ES512", "cat": "ES51", "esp": "ES"})
    P, X = res["prov"], res["x"]

    def serie(df, f=lambda v: v, dec=1):
        out = {}
        for k, g in zones.items():
            s = df[df["geo"] == g].sort_values("time")
            pts = [[int(t), str(t), _r(f(v), dec)] for t, v in zip(s["time"], s["value"]) if pd.notna(v)]
            if pts:
                out[k] = pts
        return out

    # 1. PIB por habitante en PPA (% de la UE)
    pib = pd.read_csv(D / "nama_10r_3gdp.csv")
    pps = pib[pib["unit"] == "PPS_HAB_EU27_2020"]
    P["eu_pib"] = {"tipus": "linia", "u": "idx", "dec": 0, "series": serie(pps, dec=0)}
    any_ = int(pps[pps["geo"] == "ES512"]["time"].max())  # último año con provincias
    cand = pps[(pps["time"] == any_) & _ue3(pps["geo"])].sort_values("value", ascending=False).reset_index(drop=True)
    pos = int(cand.index[cand["geo"] == terr][0]) + 1 if not multi else None
    v = lambda g, t=any_, u="PPS_HAB_EU27_2020": pib[(pib["geo"] == g) & (pib["time"] == t) & (pib["unit"] == u)]["value"]  # noqa: E731
    grups = []
    veines = VEINES
    if ESPANA:  # las cinco provincias más ricas y las cinco más pobres
        es3 = cand[cand["geo"].str.startswith("ES")]["geo"].tolist()
        veines = es3[:5] + es3[-5:]
    for g in veines:
        s = v(g)
        if len(s):
            grups.append({"g": nom(g)[0], "c": f"eu:{g}", "gi": _r(s.iloc[0], 0)})
    grups.sort(key=lambda x: -x["gi"])
    for g in (("ES", "EU27_2020") if ESPANA else ("ES51", "ES", "EU27_2020")):
        s = v(g)
        if len(s):
            grups.append({"g": nom(g)[0], "c": f"eu:{g}", "gi": _r(s.iloc[0], 0)})
    P["eu_regions"] = {"tipus": "barres", "u": "", "dec": 0, "claus": ["gi"], "noms": "eu_regions", "any": any_, "grups": grups}
    eur = v(terr, u="EUR_HAB")
    X["pib"] = {"any": any_, "pps": _r(v(terr).iloc[0], 0), "eur": _r(eur.iloc[0], 0) if len(eur) else None,
                "pos": pos, "n": len(cand), "esp": _r(v("ES").iloc[0], 0) if len(v("ES")) else None,
                "pps0": _r(v(terr, 2008).iloc[0], 0) if len(v(terr, 2008)) else None}
    for c in veines + ["ES51", "ES", "EU27_2020"]:
        res["noms"][c] = nom(c)

    # 2. Valor añadido por sector y productividad
    if (D / "nama_10r_3gva.csv").exists() and (D / "nama_10r_3empers.csv").exists():
        vab = pd.read_csv(D / "nama_10r_3gva.csv")
        vab = vab[vab["unit"] == "CP_MEUR"]
        emp = pd.read_csv(D / "nama_10r_3empers.csv")
        emp = emp[emp["wstatus"] == "EMP"]
        av = int(vab[(vab["geo"] == terr) & (vab["nace_r2"] == "TOTAL")]["time"].max())
        claus = ["gi"] if ESPANA else ["gi", "esp"] if multi else ["gi", "cat", "esp"]
        grups = []
        for codi, k in SECTORS:
            fila = {"g": k, "c": f"nace:{k}"}
            for cl in claus:
                gz = zones[cl]
                tot = vab[(vab["geo"] == gz) & (vab["time"] == av) & (vab["nace_r2"] == "TOTAL")]["value"]
                x = vab[(vab["geo"] == gz) & (vab["time"] == av) & (vab["nace_r2"] == codi)]["value"]
                fila[cl] = _r(100 * x.iloc[0] / tot.iloc[0], 1) if len(x) and len(tot) else None
            if fila.get("gi") is not None:
                grups.append(fila)
        P["eu_vab"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": claus, "any": av, "grups": grups}
        # VAB por persona ocupada (miles de €) y ocupados (índice 2000 = 100)
        tv = vab[vab["nace_r2"] == "TOTAL"][["geo", "time", "value"]]
        te = emp[emp["nace_r2"] == "TOTAL"][["geo", "time", "value"]]
        m = tv.merge(te, on=["geo", "time"], suffixes=("_v", "_e"))
        m["value"] = m["value_v"] / m["value_e"]  # millones / miles = miles de € por ocupado
        P["eu_prod"] = {"tipus": "linia", "u": "", "dec": 1, "series": serie(m)}
        te = te.copy()
        base = te[te["time"] == 2000].set_index("geo")["value"]
        te["value"] = 100 * te["value"] / te["geo"].map(base)
        P["eu_ocup"] = {"tipus": "linia", "u": "idx", "dec": 0, "series": serie(te, dec=0)}
        ae = int(emp[(emp["geo"] == terr) & (emp["nace_r2"] == "TOTAL")]["time"].max())
        oc = emp[(emp["geo"] == terr) & (emp["nace_r2"] == "TOTAL") & (emp["time"] == ae)]["value"]
        pr = m[(m["geo"] == terr) & (m["time"] == av)]["value"]
        pre = m[(m["geo"] == "ES") & (m["time"] == av)]["value"]
        X["vab"] = {"any": av, "ocup": _r(oc.iloc[0] * 1000, 0) if len(oc) else None, "any_ocup": ae,
                    "prod": _r(pr.iloc[0], 1) if len(pr) else None, "prod_esp": _r(pre.iloc[0], 1) if len(pre) else None,
                    "com": next((g["gi"] for g in P["eu_vab"]["grups"] if g["g"] == "com"), None)}

    # 3. Turismo: pernoctaciones por habitante, primeras regiones de la UE
    if (D / "tour_occ_nin3.csv").exists():
        t = pd.read_csv(D / "tour_occ_nin3.csv")
        tt = t[(t["unit"] == "P_THAB") & (t["c_resid"] == "TOTAL") & (t["nace_r2"] == "I551-I553")]
        at = int(tt[tt["geo"] == "ES512"]["time"].max())
        c = tt[(tt["time"] == at) & _ue3(tt["geo"])].sort_values("value", ascending=False).reset_index(drop=True)
        top = c.head(10)
        grups = [{"g": noms_eu.get(g, g), "c": f"eu:{g}", "gi": _r(val / 1000, 1), "pos": i + 1} for i, (g, val) in enumerate(zip(top["geo"], top["value"]))]
        for k, g in PROVS.items():
            if not ESPANA and g not in set(top["geo"]) and (g == "ES512" or multi):
                s = c[c["geo"] == g]
                if len(s):
                    grups.append({"g": nom(g)[0], "c": f"eu:{g}", "gi": _r(s["value"].iloc[0] / 1000, 1), "pos": int(s.index[0]) + 1})
                    res["noms"][g] = nom(g)
        for g in (("ES", "EU27_2020") if ESPANA else ("ES51", "ES", "EU27_2020")):
            s = tt[(tt["geo"] == g) & (tt["time"] == at)]
            if len(s):
                grups.append({"g": nom(g)[0], "c": f"eu:{g}", "gi": _r(s["value"].iloc[0] / 1000, 1)})
        P["eu_tur"] = {"tipus": "barres", "u": "", "dec": 1, "claus": ["gi"], "noms": "eu_tur", "any": at, "grups": grups}
        for g in top["geo"]:
            res["noms"].setdefault(g, [noms_eu.get(g, g)] * 2)
        geos = list(PROVS.values()) if multi and not ESPANA else [terr]
        sel = t[(t["unit"] == "NR") & (t["nace_r2"] == "I551-I553") & t["geo"].isin(geos) & (t["time"] == at)]
        nr, fo = sel[sel["c_resid"] == "TOTAL"]["value"].sum(), sel[sel["c_resid"] == "FOR"]["value"].sum()
        ph = tt[tt["geo"].isin(geos) & (tt["time"] == at)].set_index("geo")["value"]
        hab = sel[sel["c_resid"] == "TOTAL"].set_index("geo")["value"].div(ph / 1000).sum()  # habitantes implícitos
        s = c[c["geo"] == terr]
        X["tur"] = {"any": at, "pern": _r(nr, 0) if nr else None, "hab": _r(nr / hab, 1) if hab else None,
                    "pos": int(s.index[0]) + 1 if len(s) and not multi else None, "n": len(c),
                    "ext": _r(100 * fo / nr, 0) if nr and fo else None}

    # 4. Población: crecimiento natural y migratorio (por 1.000 habitantes)
    if (D / "demo_r_gind3.csv").exists():
        dm = pd.read_csv(D / "demo_r_gind3.csv")
        ad = int(dm[(dm["geo"] == terr) & (dm["indic_de"] == "GROWRT")]["time"].max())
        claus = ["gi"] if ESPANA else ["gi", "esp"] if multi else ["gi", "cat", "esp"]
        z = dict(zones)
        grups = []
        for ind, k in (("NATGROWRT", "nat"), ("CNMIGRATRT", "mig"), ("GROWRT", "tot")):
            fila = {"g": k, "c": f"dem:{k}"}
            for cl in claus:
                s = dm[(dm["geo"] == z[cl]) & (dm["time"] == ad) & (dm["indic_de"] == ind)]["value"]
                fila[cl] = _r(s.iloc[0], 1) if len(s) else None
            grups.append(fila)
        P["eu_pob"] = {"tipus": "barres", "u": "", "dec": 1, "claus": claus, "any": ad, "grups": grups}
        c = dm[(dm["time"] == ad) & (dm["indic_de"] == "CNMIGRATRT") & _ue3(dm["geo"])].sort_values("value", ascending=False).reset_index(drop=True)
        s = c[c["geo"] == terr]
        X["pob"] = {"any": ad, "mig": grups[1].get("gi"), "nat": grups[0].get("gi"),
                    "pos": int(s.index[0]) + 1 if len(s) and not multi else None, "n": len(c)}

    res["resum"] = f"Eurostat: gráficos {sorted(P)}; PIB {X.get('pib')}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    print(json.dumps(r["x"], ensure_ascii=False))
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:700])
