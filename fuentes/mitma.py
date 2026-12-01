"""Boletín estadístico del Ministerio de Transportes/Vivienda: tablas Excel con URL fija.

Las tablas provinciales se guardan completas. De las municipales se guardan las filas
de los municipios de Girona (por nombre) o que mencionan Girona.
"""
from __future__ import annotations

import pathlib

import pandas as pd
import yaml

from .comun import RAIZ, RAW, carpeta, descargar, normaliza, slug
from .territorio import municipios
from .ambito import AMBITO, PROVINCIAS

# El Boletín se mudó a boletinestadistico.transportes.gob.es en 2026: la dirección antigua
# (apps.fomento.gob.es/BoletinOnline2/sedal/) devuelve una página HTML en lugar del Excel
URL = "https://cdn.transportes.gob.es/estadistica/BoletinOnline2/{codigo}.xls"


def _codigos() -> dict[str, list[str]]:
    reg = yaml.safe_load((RAIZ / "fuentes.yml").read_text(encoding="utf-8"))
    res = {"municipio": [], "provincia": []}
    for f in reg["vivienda"]:
        if f["id"].startswith("mitma_"):
            res["municipio"] += f.get("tablas_municipio", []) + f.get("tablas_tamano_municipio", [])
            res["provincia"] += f.get("tablas_provincia", [])
    return res


PROVINCIAS_SIGUIENTES = {"huesca", "lleida", "lerida", "tarragona", "barcelona", "teruel", "zaragoza"}


def _filtra(df: pd.DataFrame, nombres: set[str]) -> pd.DataFrame:
    """Filas de cada provincia del ámbito, una tras otra (con su fila de cabecera)."""
    if AMBITO == ["17"]:
        return _filtra_prov(df, nombres, {"girona", "gerona"})
    mun = municipios()
    trozos = []
    for p in AMBITO:
        claus = {normaliza(n) for n in [PROVINCIAS[p]["nom"], *PROVINCIAS[p].get("alt", [])]}
        noms_p = set(mun.loc[mun["codi_ine"].str[:2] == p, "nom_normalitzat"].dropna()) - {""}
        trozos.append(_filtra_prov(df, noms_p, claus))
    return pd.concat(trozos)


def _filtra_prov(df: pd.DataFrame, nombres: set[str], claus: set[str]) -> pd.DataFrame:
    """Las tablas municipales agrupan los municipios bajo una fila con el nombre de la
    provincia. Se toman las filas entre la cabecera 'Girona' y la siguiente provincia."""
    primera = df.iloc[:, 0].astype(str).str.strip()
    vacias = df.iloc[:, 1:].isna().all(axis=1)
    cabeceras = [i for i, (v, vac) in enumerate(zip(primera, vacias)) if vac and v not in ("", "nan")]
    ini = next((i for i in cabeceras if normaliza(primera.iloc[i]) in claus), None)
    if ini is None:
        # Sin cabecera de provincia: filas que nombran municipios de Girona en alguna de las
        # tres primeras columnas (la tabla 35103500 lleva provincia y municipio en columnas 2 y 3)
        # Si una columna lleva la provincia solo en la primera fila de cada grupo, se rellena
        # hacia abajo y se toman las filas de Girona (evita el Torrent de Valencia o el Mieres de Asturias)
        for c in range(min(3, df.shape[1])):
            col = df.iloc[:, c]
            ff = col.ffill().astype(str).str.strip().map(normaliza)
            if col.isna().mean() >= 0.5 and ff.isin(claus).any():
                return df[ff.isin(claus)]
        cols = df.iloc[:, :3].astype(str).apply(lambda c: c.str.strip().map(normaliza))
        return df[cols.isin(nombres).any(axis=1)]
    fin = next((i for i in cabeceras if i > ini and normaliza(primera.iloc[i]) not in nombres), len(df))
    return df.iloc[ini:fin]


def ejecutar() -> str:
    salida = carpeta("mitma")
    nombres = set(municipios()["nom_normalitzat"]) - {""}
    lineas = []
    for nivel, codigos in _codigos().items():
        for codigo in codigos:
            try:
                xls = descargar(URL.format(codigo=codigo), RAW / "mitma" / f"{codigo}.xls")
                hojas = pd.read_excel(xls, sheet_name=None, header=None, dtype=str)
                filas = 0
                for hoja, df in hojas.items():
                    df = df.dropna(how="all").dropna(axis=1, how="all")
                    if nivel == "municipio":
                        # Conservar las filas de cabecera (primeras 8) para poder interpretar columnas
                        df = pd.concat([df.head(8), _filtra(df.iloc[8:], nombres)])
                    df.to_csv(salida / f"{codigo}_{slug(str(hoja), 30)}.csv", index=False, header=False)
                    filas += len(df)
                lineas.append(f"{codigo} ({nivel}): {len(hojas)} hojas, {filas} filas")
            except Exception as e:  # noqa: BLE001
                lineas.append(f"{codigo}: ERROR {type(e).__name__}: {str(e)[:120]}")
    return "\n".join(lineas)
