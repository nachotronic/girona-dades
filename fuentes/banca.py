"""Banca: créditos y depósitos por provincia (Banco de España) y Euríbor (Banco Central Europeo).

Banco de España, Boletín Estadístico, cuadro 4.28 (be0428.csv): créditos y depósitos de las entidades de
depósito por provincia, trimestral, en miles de euros. Créditos a las administraciones públicas (AAPP) y a
«otros sectores residentes» (hogares y empresas); depósitos de AAPP y de otros sectores residentes.
  https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/be0428.csv
BCE: Euríbor a un año, media mensual (FM.M.U2.EUR.RT.MM.EURIBOR1YD_.HSTA).

Salida en data/processed/banca/:
  credit_diposit.csv  trimestre (AAAA-MM del último mes), prov (nombre del BdE), serie, valor (miles de €)
  euribor.csv         mes (AAAA-MM), valor (%)
"""
from __future__ import annotations

import csv
import io
import re

import pandas as pd

from .comun import carpeta, get

BDE = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/be0428.csv"
ECB = "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.RT.MM.EURIBOR1YD_.HSTA?format=csvdata"
MESOS = {m: i + 1 for i, m in enumerate(["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"])}
SERIES = [(r"Créditos\. A AAPP y otros sectores residentes\. ", "cred"), (r"Créditos\. A AAPP\. ", "cred_aapp"),
          (r"Créditos\. A otros sectores residentes\. ", "cred_osr"), (r"Depósitos\. De AAPP y otros sectores residentes\. ", "dep"),
          (r"Depósitos\. De AAPP\. ", "dep_aapp"), (r"Depósitos\. De otros sectores residentes\. ", "dep_osr")]


def _bde() -> pd.DataFrame:
    txt = get(BDE, timeout=180).content.decode("latin-1")
    files = list(csv.reader(io.StringIO(txt)))
    desc = next(f for f in files if f and f[0].startswith("DESCRIPCI"))
    cols = []
    for d in desc[1:]:
        for pat, k in SERIES:
            m = re.search(pat + r"(.+)$", d)
            if m:
                cols.append((k, m.group(1).strip()))
                break
        else:
            cols.append(None)
    out = []
    for f in files:
        m = re.match(r"^([A-Z]{3}) (\d{4})$", f[0].strip()) if f else None
        if not m or m.group(1) not in MESOS:
            continue
        t = f"{m.group(2)}-{MESOS[m.group(1)]:02d}"
        for c, v in zip(cols, f[1:]):
            if c and v not in ("_", "", None):
                try:
                    out.append((t, c[1], c[0], float(v)))
                except ValueError:
                    pass
    if not out:
        raise RuntimeError("be0428 sin datos reconocibles")
    return pd.DataFrame(out, columns=["trimestre", "prov", "serie", "valor"])


def _euribor() -> pd.DataFrame:
    d = pd.read_csv(io.StringIO(get(ECB, timeout=120).text))
    return d[["TIME_PERIOD", "OBS_VALUE"]].rename(columns={"TIME_PERIOD": "mes", "OBS_VALUE": "valor"})


def ejecutar() -> str:
    d = carpeta("banca")
    b = _bde()
    b.sort_values(["prov", "serie", "trimestre"]).to_csv(d / "credit_diposit.csv", index=False)
    lin = [f"BdE 4.28: {len(b)} filas, {b['prov'].nunique()} provincias, {b['trimestre'].min()}–{b['trimestre'].max()}"]
    gi = b[b["prov"] == "Girona"]
    if gi.empty:
        lin.append("ERROR: Girona no aparece en el cuadro 4.28")
    e = _euribor()
    e.to_csv(d / "euribor.csv", index=False)
    lin.append(f"Euríbor: {len(e)} meses, {e['mes'].min()}–{e['mes'].max()}, último {e['valor'].iloc[-1]} %")
    return "\n".join(lin)


if __name__ == "__main__":
    print(ejecutar())
