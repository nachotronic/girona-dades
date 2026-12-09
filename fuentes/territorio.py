"""Base territorial: los municipios del ámbito y su comarca.

En Cataluña, la lista de Idescat (con comarcas). Fuera de Cataluña (web de España), el
diccionario de municipios del INE; como no hay comarcas en todas partes, la «comarca» de
cada municipio es su provincia.
"""
from __future__ import annotations

import io

import pandas as pd

from .comun import PROC, carpeta, get, normaliza
from .ambito import AMBITO, PROVINCIAS, en_ambito, nom_provincia

URL_CODIS = "https://www.idescat.cat/codis/?id=50&n=9&f=ssv"
URL_INE = "https://www.ine.es/daco/daco42/codmun/diccionario{aa}.xlsx"
SALIDA = PROC / "territorio" / "municipios.csv"


def parsea_codis(texto: str) -> pd.DataFrame:
    lineas = texto.lstrip("﻿").splitlines()
    inicio = next(i for i, l in enumerate(lineas) if l.startswith("Codi;"))
    df = pd.read_csv(io.StringIO("\n".join(lineas[inicio:])), sep=";", dtype=str)
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    df.columns = ["codi_idescat", "nom", "codi_comarca", "nom_comarca"]
    df = df[en_ambito(df["codi_idescat"])].copy()
    df["codi_ine"] = df["codi_idescat"].str[:5]
    df["nom_normalitzat"] = df["nom"].map(lambda n: normaliza(n) or n.lower())  # «Les» (Aran): solo artículos
    return df[["codi_ine", "codi_idescat", "nom", "codi_comarca", "nom_comarca", "nom_normalitzat"]].sort_values("codi_ine")


def municipios() -> pd.DataFrame:
    """Devuelve la tabla de municipios, descargándola si hace falta."""
    if not SALIDA.exists():
        ejecutar()
    return pd.read_csv(SALIDA, dtype=str)


def parsea_ine(contenido: bytes) -> pd.DataFrame:
    """Diccionario de municipios del INE (CPRO, CMUN, DC, NOMBRE) con las columnas de la lista de Idescat."""
    crudo = pd.read_excel(io.BytesIO(contenido), header=None, dtype=str)
    fila = next(i for i in range(min(10, len(crudo))) if "CPRO" in [str(x).strip() for x in crudo.iloc[i]])
    df = crudo.iloc[fila + 1:].copy()
    df.columns = [str(x).strip() for x in crudo.iloc[fila]]
    df = df.dropna(subset=["CPRO", "CMUN"])
    df["codi_ine"] = df["CPRO"].str.zfill(2) + df["CMUN"].str.zfill(3)
    df = df[en_ambito(df["codi_ine"])].copy()
    df["codi_idescat"] = df["codi_ine"] + df["DC"].fillna("").str.strip()
    df["nom"] = df["NOMBRE"].str.strip()
    df["codi_comarca"] = df["codi_ine"].str[:2]
    df["nom_comarca"] = df["codi_comarca"].map(nom_provincia)
    df["nom_normalitzat"] = df["nom"].map(lambda n: normaliza(n) or n.lower())
    return df[["codi_ine", "codi_idescat", "nom", "codi_comarca", "nom_comarca", "nom_normalitzat"]].sort_values("codi_ine")


def _ine() -> pd.DataFrame:
    import datetime as dt
    hoy = dt.date.today().year
    errores = []
    for a in range(hoy, hoy - 4, -1):
        try:
            return parsea_ine(get(URL_INE.format(aa=str(a)[2:]), timeout=120).content)
        except Exception as e:  # noqa: BLE001
            errores.append(f"{a}: {e}")
    raise RuntimeError("diccionario de municipios del INE: " + "; ".join(errores))


def ejecutar() -> str:
    carpeta("territorio")
    if any(PROVINCIAS[p]["ccaa"] != "09" for p in AMBITO):
        df = _ine()
        df.to_csv(SALIDA, index=False)
        return f"{len(df)} municipios (INE), {df['codi_comarca'].nunique()} provincias"
    r = get(URL_CODIS)
    df = parsea_codis(r.content.decode("utf-8", "replace"))
    df.to_csv(SALIDA, index=False)
    return f"{len(df)} municipios, {df['codi_comarca'].nunique()} comarcas"
