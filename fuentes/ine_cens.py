"""INE: cens anual de població, índex de preus del lloguer, divorcis i nacionalitzacions.

Operacions de l'INE que encara no es feien servir (vistes al catàleg del servidor MCP oficial de l'INE,
github.com/es-ine/mcp, que fa servir la mateixa API Tempus):
- Censo de Población anual (CENSOP, 463), municipis de 500 habitants o més, 2021-:
    69993  ocupats per situació professional (empresaris, autònoms, assalariats fixos i temporals)
    (les altres taules municipals del cens, com estat civil o any d'arribada, l'API no les serveix senceres
    i municipi a municipi és massa lent: es podran afegir pel CSV quan www.ine.es torni a passar el certificat)
- Índice de Precios de Vivienda en Alquiler (IPVA, 432), a partir de les declaracions de l'IRPF, 2015-:
    59060  índex i variació anual per municipi (municipis de més de 10.000 habitants)
    59058  índex i variació anual per província
- Nulidades, separaciones y divorcios (ENSD, 66), 20173: per província des del 2013
- Adquisiciones de nacionalidad española de residentes (ANES, 336), 70011: només per comunitat autònoma
- Censo de Población y Viviendas 2021 (CENSOPV): habitatges principals i no principals de tots els municipis (59525) i
    habitatges buits i d'ús esporàdic segons el consum elèctric (59531, municipis grans i mitjans)
- Estadística de Migraciones y Cambios de Residencia (EMCR, 455), 69767: saldo migratori total, interior i exterior
    de tots els municipis, 2021- (només «Ambos sexos», filtre tv=18:451)
- Contabilidad Regional de España (CRE, 257): PIB per habitant (82285) i valor afegit per branques (80151) de totes les
    províncies, 2000-
- Matrimonis (MNP, 305): de diferent sexe (6528), entre homes (9107), entre dones (9108) i amb algun cònjuge estranger
    (53572), per província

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
    "ipva_mun": 59060,
    "ipva_prov": 59058,
    "divorcis": 20173,
    "nacionalitat_esp": 70011,
    "cv_tipus": 59525,
    "cv_consum": 59531,
    "mig_mun": 69767,
    "pib_pc": 82285,
    "pib_vab": 80151,
    "mat_dif": 6528,
    "mat_h": 9107,
    "mat_m": 9108,
    "mat_ext": 53572,
}
# Quants anys es baixen de cada taula (per defecte, 30) i filtres de l'API (tv)
NULT = {"cv_tipus": 1, "cv_consum": 1, "mig_mun": 10, "mat_dif": 50, "mat_h": 50, "mat_m": 50, "mat_ext": 50}
FILTRE = {"mig_mun": "18:451"}
# Taules de les quals es guarden totes les províncies (per comparar-les), no només les de l'àmbit
TOTES_PROV = {"pib_pc", "pib_vab"}
# Taules del cens 2021 sense any a les dades
ANY_FIX = {"cv_tipus": 2021, "cv_consum": 2021}


def _dades(ident: int, nult: int, tv: str | None = None) -> list:
    params = {"tip": "AM", "nult": nult}
    if tv:
        params["tv"] = tv
    d = get(f"{API}/DATOS_TABLA/{ident}", params=params, timeout=900).json()
    if not isinstance(d, list):
        raise ValueError(f"taula {ident}: resposta inesperada {str(d)[:200]}")
    return d


def _llegeix(ident: int, nult: int = 30, tv: str | None = None, totes_prov: bool = False, any_fix: int | None = None) -> pd.DataFrame:
    """Taula sencera per l'API Tempus amb metadades (tip=AM): el codi de cada municipi i província ve a MetaData.
    (El CSV de www.ine.es falla des dels runners de GitHub per la cadena del certificat.)"""
    d = _dades(ident, nult, tv)
    files = []
    for s in d:
        terr, dims, nom = None, {}, None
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
                elif cv == "PROV" and (c.zfill(2) in AMBITO or totes_prov):
                    terr = "p" + c.zfill(2)
                    nom = md.get("Nombre")
                elif cv == "CCAA" and (c.zfill(2) in CCAA or totes_prov):
                    terr = "c" + c.zfill(2)
                    nom = md.get("Nombre")
                else:
                    terr = ""
            elif cv not in ("MUN", "PROV", "CCAA", "NAC"):
                dims[nv or f"v{fk}"] = md.get("Nombre")
        if not terr:
            continue
        for o in s.get("Data") or []:
            if o.get("Valor") is None or o.get("Secreto"):
                continue
            fila = {"ambit": terr, **dims, "any": o.get("Anyo") or any_fix, "fk_periode": o.get("FK_Periodo") or o.get("T3_Periodo"), "valor": o["Valor"]}
            if totes_prov:
                fila["nom"] = nom
            files.append(fila)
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
            df = _llegeix(ident, 4 if clau.startswith("cens_") else NULT.get(clau, 30), FILTRE.get(clau), clau in TOTES_PROV, ANY_FIX.get(clau))
            df.to_csv(sal / f"{clau}.csv.gz", index=False)
            dims = [c for c in df.columns if c not in ("ambit", "valor", "any", "fk_periode", "nom")]
            mostra = {c: sorted(df[c].dropna().astype(str).unique())[:14] for c in dims}
            lineas.append(f"{clau} ({ident}): {len(df)} files, anys {df['any'].min()}-{df['any'].max()}, "
                          f"{df['ambit'].nunique()} àmbits; dimensions {mostra}")
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{clau} ({ident}): ERROR {type(e).__name__}: {str(e)[:300]}")
            lineas.append(f"  metadades de la primera sèrie: {str(_MOSTRA)[:400]}")
    return "\n".join(lineas)
