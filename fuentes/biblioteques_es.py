"""Biblioteca Nacional de España: Directorio de Bibliotecas Españolas (DIBI), toda España.

CSV de datos.gob.es (bibliotecas-cp1252.csv) con todas las bibliotecas registradas: tipo, titularidad,
dirección y municipio. Se guarda entero con el código INE del municipio (por código si lo trae, si no
por nombre dentro de la provincia).
  data/processed/biblioteques_es/biblioteques.csv
"""
from __future__ import annotations

import io
import re

import pandas as pd

from .ambito import PROVINCIAS, es_del_ambito
from .centres_es import _ine, _noms
from .comun import carpeta, get

URL = "https://www.bne.es/media/datosgob/dibi/bibliotecas-cp1252.csv"


def ejecutar() -> str:
    sal = carpeta("biblioteques_es")
    raw = get(URL, timeout=180).content
    txt = raw.decode("cp1252", "replace")
    sep = max([";", ",", "\t", "|"], key=lambda s: txt.splitlines()[0].count(s))
    d = pd.read_csv(io.StringIO(txt), sep=sep, dtype=str)
    d.columns = [str(c).strip() for c in d.columns]
    lineas = [f"columnas: {list(d.columns)}", f"{len(d)} filas"]
    low = {c.lower(): c for c in d.columns}
    cmun = next((low[c] for c in low if re.search(r"(cod|c[oó]digo).*(munic|ine)", c)), None)
    cprov = next((low[c] for c in low if "provincia" in c and "cod" not in c), None)
    nmun = next((low[c] for c in low if re.search(r"municipio|localidad|poblaci", c) and "cod" not in c), None)
    ccp = next((low[c] for c in low if re.search(r"postal|^cp$", c)), None)
    ines = pd.Series([None] * len(d), index=d.index, dtype=object)
    if cmun is not None:
        ines = d[cmun].str.extract(r"(\d{4,5})")[0].str.zfill(5)
    if nmun is not None:
        noms, nprov = _noms(), {}
        for p, v in PROVINCIAS.items():
            for n in [v["nom"], *v.get("alt", [])]:
                nprov[n.lower()] = p
        def prov(i):
            if ccp is not None and isinstance(d.at[i, ccp], str) and re.match(r"^\d{5}$", d.at[i, ccp].strip()):
                return d.at[i, ccp].strip()[:2]
            return nprov.get(str(d.at[i, cprov]).strip().lower()) if cprov else None
        for i in d.index[ines.isna()]:
            p = prov(i)
            if p:
                ines.at[i] = _ine(d.at[i, nmun], noms.get(p, {}))
    d.insert(0, "ine", ines)
    sense = int(d["ine"].isna().sum())
    d = d[d["ine"].isna() | d["ine"].fillna("").map(es_del_ambito)]
    d.to_csv(sal / "biblioteques.csv", index=False)
    lineas.insert(0, f"{len(d)} bibliotecas, {d['ine'].nunique()} municipios, {sense} sin municipio (columnas usadas: {cmun}, {cprov}, {nmun}, {ccp})")
    return "\n".join(lineas)
