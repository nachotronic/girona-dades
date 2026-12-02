"""INE: cens anual de població, índex de preus del lloguer, divorcis i nacionalitzacions.

Operacions de l'INE que encara no es feien servir (vistes al catàleg del servidor MCP oficial de l'INE,
github.com/es-ine/mcp, que fa servir la mateixa API Tempus):
- Censo de Población anual (CENSOP, 463), municipis de 500 habitants o més, 2021-:
    69993  ocupats per situació professional (empresaris, autònoms, assalariats fixos i temporals)
    69992  ocupats per activitat (secció CNAE, 1 lletra)
    76306  població de 16 anys i més per estat civil
    70381  població per any d'arribada a Espanya
    70382  població per residència anterior (on vivia l'any anterior)
- Índice de Precios de Vivienda en Alquiler (IPVA, 432), a partir de les declaracions de l'IRPF, 2015-:
    59060  índex i variació anual per municipi (municipis de més de 10.000 habitants)
    59058  índex i variació anual per província
- Nulidades, separaciones y divorcios (ENSD, 66), 20173: per província des del 2013
- Adquisiciones de nacionalidad española de residentes (ANES, 336), 70011: només per comunitat autònoma

Es baixa el CSV complet de cada taula i es guarden, en llarg, només les files del municipi, la província,
Catalunya i el total nacional, amb totes les dimensions de la taula. La forma final la fa scripts/ine_cens_web.py.
Escriu data/processed/ine_cens/<clau>.csv.gz
"""
from __future__ import annotations

import io
import re

import pandas as pd

from .ambito import AMBITO, PROVINCIAS
from .comun import carpeta, get

CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
TAULES = {
    "cens_sitprof": 69993,
    "cens_activitat": 69992,
    "cens_civil": 76306,
    "cens_arribada": 70381,
    "cens_residencia": 70382,
    "ipva_mun": 59060,
    "ipva_prov": 59058,
    "divorcis": 20173,
    "nacionalitat_esp": 70011,
}


def _etiquetes() -> set[str]:
    """Etiquetes de província, comunitat i total nacional que es guarden."""
    s = {"Total Nacional", "Total nacional", "09 Cataluña", "Cataluña"}
    for p in AMBITO:
        for n in [PROVINCIAS[p]["nom"], *PROVINCIAS[p].get("alt", [])]:
            s |= {f"{p} {n}", n, f"Resto {n}", f"Resto de {n}"}
    return s


def _llegeix(ident: int) -> pd.DataFrame:
    r = get(CSV.format(ident), timeout=900)
    df = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    dims = [c for c in df.columns if c not in ("Total", "Periodo")]
    for c in dims:
        df[c] = df[c].str.strip()
    codi = re.compile(r"^(" + "|".join(AMBITO) + r")\d{3}\b")
    et = _etiquetes()
    terr = None  # columna territorial més detallada: municipi si n'hi ha, si no província o comunitat
    for c in dims:
        if df[c].str.match(codi).any():
            terr = c
            break
    if terr is None:
        for c in dims:
            if df[c].isin(et).any():
                terr = c
    if terr is None:
        raise ValueError(f"taula {ident}: no trobo la columna territorial ({dims})")
    v = df[terr]
    # municipis: el codi és a la mateixa columna; agregats: es busca a la columna territorial i a les superiors
    mun = v.str.match(codi)
    agr = v.isin(et) | (v.eq("") & df[[c for c in dims if c != terr]].isin(et).any(axis=1))
    df = df[mun | agr].copy()
    df["ambit"] = [x[:5] if re.match(r"^\d{5}\b", x) else x for x in df[terr]]
    # Agregats amb la columna territorial buida (Total Nacional en una columna superior)
    buits = df["ambit"].eq("")
    if buits.any():
        sup = [c for c in dims if c != terr]
        df.loc[buits, "ambit"] = df.loc[buits, sup].apply(lambda r: next((x for x in r if x in et), ""), axis=1)
    df["valor"] = pd.to_numeric(df["Total"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
    df["periode"] = df["Periodo"]
    fora = [c for c in dims if c == terr or c.startswith(("Total Nacional", "Comunidades", "Provincias", "Municipios"))]
    return df.drop(columns=[*fora, "Total", "Periodo"]).rename(columns=lambda c: c.split(" (")[0])


def ejecutar() -> str:
    sal = carpeta("ine_cens")
    lineas = []
    for clau, ident in TAULES.items():
        try:
            df = _llegeix(ident)
            df.to_csv(sal / f"{clau}.csv.gz", index=False)
            dims = [c for c in df.columns if c not in ("ambit", "valor", "periode")]
            mostra = {c: sorted(df[c].unique())[:12] for c in dims}
            lineas.append(f"{clau} ({ident}): {len(df)} files, períodes {df['periode'].min()}-{df['periode'].max()}, "
                          f"{df['ambit'].nunique()} àmbits; dimensions {mostra}")
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{clau} ({ident}): ERROR {type(e).__name__}: {str(e)[:300]}")
    return "\n".join(lineas)
