"""Ámbito territorial de la ejecución: qué provincias se descargan y procesan.

Se elige con la variable de entorno AMBITO (códigos INE de provincia separados por comas).
Por defecto es Girona ("17"), así que sin la variable todo se comporta como hasta ahora.
  AMBITO=17               Girona
  AMBITO=08,17,25,43      Cataluña

La clave "gi" de los ficheros de agregados sigue significando «el total del ámbito» para
no romper construir_web.py; se renombrará cuando la web sepa trabajar con varias provincias.
"""
from __future__ import annotations

import os

import pandas as pd

PROVINCIAS = {
    "08": {"nom": "Barcelona", "ccaa": "09", "dgt": "B"},
    "17": {"nom": "Girona", "ccaa": "09", "dgt": "GI", "alt": ["Gerona"]},
    "25": {"nom": "Lleida", "ccaa": "09", "dgt": "L", "alt": ["Lérida"]},
    "43": {"nom": "Tarragona", "ccaa": "09", "dgt": "T"},
}

AMBITO: list[str] = [p.strip().zfill(2) for p in os.environ.get("AMBITO", "17").split(",") if p.strip()]
desconocidas = [p for p in AMBITO if p not in PROVINCIAS]
if desconocidas:
    raise ValueError(f"AMBITO con provincias no configuradas: {desconocidas}")

CCAA = sorted({PROVINCIAS[p]["ccaa"] for p in AMBITO})
NOMBRE = "Girona" if AMBITO == ["17"] else ("Catalunya" if sorted(AMBITO) == ["08", "17", "25", "43"] else ", ".join(PROVINCIAS[p]["nom"] for p in AMBITO))


def en_ambito(codigos: pd.Series) -> pd.Series:
    """Máscara de los códigos INE (municipio, sección o provincia) que caen en el ámbito."""
    return codigos.astype(str).str.zfill(2).str[:2].isin(AMBITO)


def es_del_ambito(codigo: str) -> bool:
    return str(codigo).zfill(2)[:2] in AMBITO


def nombres_provincia() -> list[str]:
    """Nombres con que el INE y otras fuentes llaman a las provincias del ámbito."""
    return [n for p in AMBITO for n in [PROVINCIAS[p]["nom"], *PROVINCIAS[p].get("alt", [])]]


def socrata_prefijos(columna: str) -> str:
    """Condición SoQL: la columna empieza por alguno de los códigos de provincia del ámbito.

    Algunos conjuntos guardan el código sin el cero inicial (Barcelona = 8xxx), así que para
    las provincias que empiezan por 0 se aceptan las dos formas. En Cataluña no hay ambigüedad:
    ningún otro código de provincia catalana empieza por 8.
    """
    pref = [x for p in AMBITO for x in ([p, p.lstrip("0")] if p.startswith("0") else [p])]
    return "(" + " OR ".join(f"starts_with({columna}, '{x}')" for x in pref) + ")"


# Nombres que la tabla municipal del Ministerio de Vivienda da con el nombre antiguo o cortado (normalizados)
ALIAS_MITMA = {"bara roda": "43131", "carles rapita sant": "43136", "corco maria santa": "08254",
               "bisbal falset": "43027", "cruilles he monells sadurni sant": "17901"}


def filas_mitma(df: pd.DataFrame, noms: dict[str, dict[str, str]]):
    """Recorre la tabla municipal del Ministerio de Vivienda y da (ine, fila) de los municipios del ámbito.

    Las filas de cada provincia van tras su cabecera («Girona», fila casi vacía). Los nombres se buscan
    solo entre los municipios de esa provincia (`noms`: {provincia: {nombre normalizado: ine}}), para
    no confundir homónimos como Calonge (Girona) y Calonge de Segarra (Barcelona).
    """
    from .comun import normaliza
    provs = {PROVINCIAS[p]["nom"]: p for p in AMBITO}
    vistos, prov = set(), None
    for i in range(df.shape[0]):
        f = df.iloc[i]
        if f.iloc[1:].notna().sum() <= 2:
            # Cabecera de provincia o de comunidad (a veces con una celda suelta)
            prov = provs.get(str(f.iloc[0]).strip())
            continue
        if prov is None:
            continue
        nombres = noms.get(prov, {})
        n = normaliza(f.iloc[0]) or str(f.iloc[0]).strip().lower()
        ine = nombres.get(n) or (ALIAS_MITMA.get(n) if ALIAS_MITMA.get(n, "")[:2] == prov else None)
        if not ine and n:
            # Municipios renombrados tras fusiones ("Palamós" -> "Palamós i Sant Joan")
            cand = [k for k in nombres if set(n.split()) <= set(k.split())]
            ine = nombres[cand[0]] if len(cand) == 1 else None
        # La tabla repite algunos bloques: vale la primera fila
        if ine and ine not in vistos:
            vistos.add(ine)
            yield ine, f
