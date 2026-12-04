"""Eurostat: la provincia frente a las regiones europeas (NUTS 3).

Eurostat publica cuentas regionales, empleo, población y turismo de las 1.100+ regiones NUTS 3 de la UE,
con el mismo método para todas. Girona es ES512 (Barcelona ES511, Lleida ES513, Tarragona ES514,
Cataluña ES51). API de difusión (JSON-stat 2.0), sin clave:
  https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/<tabla>?...

Tablas (data/processed/eurostat/<tabla>.csv, formato largo: geo, time, dimensiones, value):
  nama_10r_3gdp     PIB por habitante: en PPA (% de la media de la UE) y en euros; todas las regiones NUTS 3
  nama_10r_3gva     valor añadido bruto por rama (millones de €), Cataluña y España
  nama_10r_3empers  personas ocupadas por rama (miles), Cataluña y España
  tour_occ_nin3     pernoctaciones en alojamientos turísticos por 1.000 habitantes; todas las regiones NUTS 3
  demo_r_gind3      balance demográfico (crecimiento natural, migración neta); todas las regiones NUTS 3
noms.csv guarda el nombre de cada región.
"""
from __future__ import annotations

import urllib.parse

import pandas as pd

from .comun import carpeta, get

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
CAT = ["ES51", "ES511", "ES512", "ES513", "ES514"]
REF = ["ES", "EU27_2020"]

# (tabla, filtros, geo): geo = "nuts3" (todas las regiones NUTS 3 + CAT + REF) o lista de regiones
CONSULTES = [
    ("nama_10r_3gdp", {"unit": ["PPS_HAB_EU27_2020", "EUR_HAB", "MIO_EUR"]}, "nuts3"),
    ("nama_10r_3gva", {"unit": ["CP_MEUR"]}, CAT + ["ES"]),
    ("nama_10r_3empers", {"wstatus": ["EMP"]}, CAT + ["ES"]),
    ("tour_occ_nin3", {"unit": ["P_THAB", "NR"], "nace_r2": ["I551-I553"], "c_resid": ["TOTAL", "FOR"]}, "nuts3"),
    ("demo_r_gind3", {"indic_de": ["JAN", "GROWRT", "NATGROWRT", "CNMIGRATRT", "GBIRTHRT", "GDEATHRT"]}, "nuts3"),
]


def _jsonstat(j: dict) -> pd.DataFrame:
    """JSON-stat 2.0 → tabla larga (una columna por dimensión + value)."""
    ids, mida = j["id"], j["size"]
    cats = []
    for d in ids:
        idx = j["dimension"][d]["category"]["index"]
        orden = sorted(idx, key=idx.get) if isinstance(idx, dict) else list(idx)
        cats.append(orden)
    val = j.get("value", {})
    if isinstance(val, list):
        val = {str(i): v for i, v in enumerate(val) if v is not None}
    files = []
    pes = [1] * len(mida)
    for i in range(len(mida) - 2, -1, -1):
        pes[i] = pes[i + 1] * mida[i + 1]
    for k, v in val.items():
        n = int(k)
        fila = []
        for i in range(len(mida)):
            fila.append(cats[i][n // pes[i] % mida[i]])
        files.append((*fila, v))
    df = pd.DataFrame(files, columns=[*ids, "value"])
    return df.drop(columns=[c for c in ("freq",) if c in df.columns])


def _url(taula: str, filtres: dict, geo) -> str:
    q = [(k, v) for k, vs in filtres.items() for v in vs]
    if geo == "nuts3":
        q.append(("geoLevel", "nuts3"))
    else:
        q += [("geo", g) for g in geo]
    q += [("sinceTimePeriod", "2000"), ("lang", "EN")]
    return API + taula + "?" + urllib.parse.urlencode(q)


def _noms(j: dict) -> dict:
    return dict(j["dimension"]["geo"]["category"]["label"])


def ejecutar() -> str:
    d = carpeta("eurostat")
    noms: dict[str, str] = {}
    lin = []
    for taula, filtres, geo in CONSULTES:
        parts = []
        geos = [geo] if geo != "nuts3" else ["nuts3", CAT + REF]
        for g in geos:
            j = get(_url(taula, filtres, g), timeout=180).json()
            if "error" in j:
                raise RuntimeError(f"{taula}: {j['error']}")
            noms.update(_noms(j))
            parts.append(_jsonstat(j))
        df = pd.concat(parts, ignore_index=True).drop_duplicates()
        df["time"] = df["time"].astype(str)
        df.sort_values([c for c in df.columns if c != "value"]).to_csv(d / f"{taula}.csv", index=False)
        lin.append(f"{taula}: {len(df)} filas, {df['geo'].nunique()} regiones, {df['time'].min()}–{df['time'].max()}")
    pd.DataFrame(sorted(noms.items()), columns=["geo", "nom"]).to_csv(d / "noms.csv", index=False)
    return "\n".join(lin)


if __name__ == "__main__":
    print(ejecutar())
