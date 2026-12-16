"""Nivel de estudios por municipio y sección censal (INE, Censo anual de población, operación 463).

Tabla «Población de 15 y más años por sexo y nivel de estudios (agrupado)», una por provincia, 2021-:
cuatro niveles (primaria e inferior, primera etapa de secundaria, segunda etapa de secundaria y
postsecundaria no superior, superior) por provincia, municipio y sección censal, para hombres, mujeres y total.

Sustituye al fichero de indicadores del Censo 2021 por sección (C2021_Indicadores.csv), que el INE retiró
en 2026, y además da la serie de cada año. La tabla de cada provincia se localiza por su primer valor
territorial (como en nacionalitat._cens_seccio) y se baja el CSV completo.

Se bajan las 52 provincias (unos 4 minutos) para tener siempre las referencias de la provincia, Cataluña y
España; los municipios y las secciones solo se guardan los del ámbito.

Escribe data/processed/estudis_cens/estudis.csv.gz en largo-ancho:
  codi (2 cifras provincia, 5 municipio, 10 sección), any, sexe (T/H/D), tot, pri, sec1, sec2, sup
"""
from __future__ import annotations

import io
import json

import pandas as pd

from .ambito import AMBITO, PROVINCIAS
from .comun import carpeta, get

API = "https://servicios.ine.es/wstempus/js/ES"
CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
NOM = "Población de 15 y más años por sexo y nivel de estudios (agrupado)"
NIVELLS = {
    "Total": "tot",
    "Educación primaria e inferior": "pri",
    "Primera etapa de Educación Secundaria y similar": "sec1",
    "Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior": "sec2",
    "Educación superior": "sup",
}
SEXE = {"Total": "T", "Hombres": "H", "Mujeres": "D"}


def _taules(sal) -> dict[str, int]:
    """Id de la tabla de cada provincia (con caché: los ids no cambian al añadir años)."""
    cache = sal / "taules.json"
    ids = json.loads(cache.read_text()) if cache.exists() else {}
    if all(p in ids for p in PROVINCIAS):
        return ids
    taules = get(f"{API}/TABLAS_OPERACION/463", timeout=120).json()
    for t in taules:
        if t["Nombre"].strip() != NOM or t["Id"] in ids.values():
            continue
        try:
            g = get(f"{API}/GRUPOS_TABLA/{t['Id']}", pausa=0.1).json()
            v = get(f"{API}/VALORES_GRUPOSTABLA/{t['Id']}/{g[0]['Id']}", pausa=0.1).json()
        except Exception:  # noqa: BLE001
            continue
        provs = [x["Codigo"] for x in v if x.get("FK_Variable") == 115]
        # La tabla nacional lleva las 52 provincias; la de cada provincia, solo la suya
        if len(provs) == 1:
            ids[provs[0]] = t["Id"]
        if all(p in ids for p in PROVINCIAS):
            break
    cache.write_text(json.dumps(ids, indent=1, sort_keys=True))
    return ids


def _llegeix(ident: int) -> pd.DataFrame:
    r = get(CSV.format(ident), params={"nocab": 1}, timeout=600)
    df = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig")
    df.columns = ["prov", "mun", "secc", "sexe", "nivell", "any", "valor"]
    terr = df["secc"].fillna(df["mun"]).fillna(df["prov"])
    df["codi"] = terr.str.split(" ").str[0]
    df["sexe"] = df["sexe"].map(SEXE)
    df["nivell"] = df["nivell"].map(NIVELLS)
    df["valor"] = pd.to_numeric(df["valor"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
    df = df.dropna(subset=["sexe", "nivell", "valor"])
    t = df.pivot_table(index=["codi", "any", "sexe"], columns="nivell", values="valor", aggfunc="first").reset_index()
    for c in NIVELLS.values():
        if c not in t.columns:
            t[c] = pd.NA
    t = t[["codi", "any", "sexe", *NIVELLS.values()]]
    # Fuera del ámbito solo hace falta la fila de la provincia (referencias)
    return t[(t["codi"].str.len() == 2) | t["codi"].str[:2].isin(AMBITO)]


def ejecutar() -> str:
    sal = carpeta("estudis_cens")
    ids = _taules(sal)
    falten = [p for p in PROVINCIAS if p not in ids]
    parts, errs = [], []
    for p, ident in ids.items():
        try:
            parts.append(_llegeix(ident))
        except Exception as e:  # noqa: BLE001
            errs.append(f"{p} ({ident}): {type(e).__name__}: {str(e)[:150]}")
    if not parts:
        raise ValueError(f"sin datos: {errs or falten}")
    df = pd.concat(parts, ignore_index=True)
    for c in NIVELLS.values():
        df[c] = df[c].astype("Int64")
    if errs or falten:
        # Una provincia que falla conserva lo que había (no se pierde con una descarga a medias)
        ant = sal / "estudis.csv.gz"
        if ant.exists():
            vell = pd.read_csv(ant, dtype={"codi": str, "any": str})
            nous = set(df["codi"].str[:2])
            df = pd.concat([df, vell[~vell["codi"].str[:2].isin(nous)]], ignore_index=True)
    df.to_csv(sal / "estudis.csv.gz", index=False)
    n_sec = df.loc[df["codi"].str.len() == 10, "codi"].nunique()
    n_mun = df.loc[df["codi"].str.len() == 5, "codi"].nunique()
    txt = f"{len(ids)} provincias, años {df['any'].min()}-{df['any'].max()}: {n_mun} municipios y {n_sec} secciones"
    if falten:
        txt += f"; sin tabla: {falten}"
    if errs:
        txt += "; ERROR " + "; ".join(errs)
    return txt
