"""Preu de l'aigua per municipi (Agència Catalana de l'Aigua, Socrata 6st4-ptsi).

Tarifes vigents a 1 de gener de cada any des del 2017, sense IVA, per a un habitatge tipus de tres
persones al nucli urbà amb comptador de tipus C i un consum de 12 m³ al mes. El preu (€/m³) ja reparteix
les quotes fixes (servei, comptador) entre els 12 m³, així que la factura anual és preu × 144 m³.

Conceptes: subministrament, clavegueram i cànon de l'aigua (impost de la Generalitat). Es baixa tota
Catalunya (≈950 municipis × anys) per calcular les referències.

Escriu data/processed/aigua/preus.csv: any, ine (5 xifres), municipi, comarca, subministrament,
canon_aigua, clavegueram, preu_aigua, gestora, gestio_subm, gestio_clav, tarifes_socials.
"""
from __future__ import annotations

import io

import pandas as pd

from .comun import carpeta, get

URL = "https://analisi.transparenciacatalunya.cat/resource/6st4-ptsi.csv"
PAGINA = 50000
NUM = ["subministrament", "canon_aigua", "clavegueram", "preu_aigua"]


def ejecutar() -> str:
    sal = carpeta("aigua")
    parts, off = [], 0
    while True:
        r = get(URL, params={"$order": "any,codi_municipi", "$limit": PAGINA, "$offset": off}, timeout=300)
        df = pd.read_csv(io.BytesIO(r.content), dtype=str)
        parts.append(df)
        if len(df) < PAGINA:
            break
        off += PAGINA
    df = pd.concat(parts, ignore_index=True)
    df = df.rename(columns={"entitat_gestora_principal_subministrament": "gestora", "gestio_subministrament": "gestio_subm",
                            "gestio_clavegueram": "gestio_clav"})
    df["ine"] = df["codi_municipi"].str.zfill(6).str[:5]
    for c in NUM:
        df[c] = pd.to_numeric(df[c].str.replace(",", "."), errors="coerce")
    df["any"] = df["any"].astype(int)
    cols = ["any", "ine", "municipi", "comarca", *NUM, "gestora", "gestio_subm", "gestio_clav", "tarifes_socials"]
    df = df[cols].sort_values(["any", "ine"])
    df.to_csv(sal / "preus.csv", index=False)
    gi = df[df["ine"].str.startswith("17")]
    ult = int(df["any"].max())
    falta = gi[(gi["any"] == ult) & gi["preu_aigua"].isna()]
    res = f"{len(df)} files, {gi['ine'].nunique()} municipis de Girona, anys {df['any'].min()}-{ult}"
    if len(gi[gi["any"] == ult]) < 200:
        res += f"; ERROR: només {len(gi[gi['any'] == ult])} municipis de Girona el {ult}"
    elif len(falta):
        res += f"; {len(falta)} sense preu el {ult}"
    return res
