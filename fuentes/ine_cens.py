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

Es baixa cada taula sencera (API Tempus amb metadades) i es guarden, en llarg, només les files del municipi, la província,
Catalunya i el total nacional, amb totes les dimensions de la taula. La forma final la fa scripts/ine_cens_web.py.
Escriu data/processed/ine_cens/<clau>.csv.gz
"""
from __future__ import annotations

import pandas as pd

from .ambito import AMBITO, CCAA
from .comun import carpeta, get

_MOSTRA: list = []
API = "https://servicios.ine.es/wstempus/js/ES"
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


_MUNIS: list = []


def _munis() -> list:
    """Ids dels valors de la variable Municipios (19) de l'àmbit, per filtrar les taules massa grans."""
    if not _MUNIS:
        v = get(f"{API}/VALORES_VARIABLE/19", timeout=300).json()
        _MUNIS.extend(x["Id"] for x in v if str(x.get("Codigo", ""))[:2] in AMBITO and len(str(x.get("Codigo", ""))) == 5)
    return _MUNIS


def _dades(ident: int, nult: int) -> list:
    d = get(f"{API}/DATOS_TABLA/{ident}", params={"tip": "AM", "nult": nult}, timeout=900).json()
    if isinstance(d, list):
        return d
    if "volumen" not in str(d):
        raise ValueError(f"taula {ident}: resposta inesperada {str(d)[:200]}")
    # «No puede mostrarse por restricciones de volumen»: municipi a municipi
    res = []
    for i in _munis():
        try:
            x = get(f"{API}/DATOS_TABLA/{ident}", params={"tip": "AM", "nult": nult, "tv": f"19:{i}"}, timeout=300, pausa=0.1).json()
        except Exception:  # noqa: BLE001
            continue
        if isinstance(x, list):
            res.extend(x)
    return res


def _llegeix(ident: int, nult: int = 30) -> pd.DataFrame:
    """Taula sencera per l'API Tempus amb metadades (tip=AM): el codi de cada municipi i província ve a MetaData.
    (El CSV de www.ine.es falla des dels runners de GitHub per la cadena del certificat.)"""
    d = _dades(ident, nult)
    files = []
    for s in d:
        terr, dims = None, {}
        for md in s.get("MetaData") or []:
            var = md.get("Variable") or {}
            fk = int(md.get("FK_Variable") or var.get("Id") or 0)
            nv = str(md.get("T3_Variable") or var.get("Nombre") or "")
            cv = {19: "MUN", 115: "PROV", 70: "CCAA", 349: "NAC"}.get(fk) or next(
                (k for k, pre in (("MUN", "Municipio"), ("PROV", "Provincia"), ("CCAA", "Comunidad"), ("NAC", "Total Nacional"), ("NAC", "Totales Territoriales")) if nv.startswith(pre)), nv)
            if cv in ("MUN", "PROV", "CCAA", "NAC") and terr is None:
                c = str(md.get("Codigo") or "")
                if c in ("", "00") or cv == "NAC":
                    terr = "esp"
                elif cv == "MUN" and c[:2] in AMBITO:
                    terr = c[:5]
                elif cv == "PROV" and c.zfill(2) in AMBITO:
                    terr = "p" + c.zfill(2)
                elif cv == "CCAA" and c.zfill(2) in CCAA:
                    terr = "c" + c.zfill(2)
                else:
                    terr = ""
            elif cv not in ("MUN", "PROV", "CCAA", "NAC"):
                dims[nv or f"v{fk}"] = md.get("Nombre")
        if not terr:
            continue
        for o in s.get("Data") or []:
            if o.get("Valor") is None or o.get("Secreto"):
                continue
            files.append({"ambit": terr, **dims, "any": o.get("Anyo"), "fk_periode": o.get("FK_Periodo"), "valor": o["Valor"]})
    global _MOSTRA
    _MOSTRA = (d[0].get("MetaData") or [])[:6] if d else []
    if not files:
        raise ValueError(f"taula {ident}: cap sèrie de l'àmbit ({len(d)} sèries)")
    return pd.DataFrame(files)


def ejecutar() -> str:
    sal = carpeta("ine_cens")
    lineas = []
    for clau, ident in TAULES.items():
        try:
            df = _llegeix(ident, 4 if clau.startswith("cens_") else 30)
            df.to_csv(sal / f"{clau}.csv.gz", index=False)
            dims = [c for c in df.columns if c not in ("ambit", "valor", "any", "fk_periode")]
            mostra = {c: sorted(df[c].dropna().astype(str).unique())[:14] for c in dims}
            lineas.append(f"{clau} ({ident}): {len(df)} files, anys {df['any'].min()}-{df['any'].max()}, "
                          f"{df['ambit'].nunique()} àmbits; dimensions {mostra}")
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{clau} ({ident}): ERROR {type(e).__name__}: {str(e)[:300]}")
            lineas.append(f"  metadades de la primera sèrie: {str(_MOSTRA)[:400]}")
    return "\n".join(lineas)
