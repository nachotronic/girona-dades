"""Pensiones contributivas en vigor por provincia (Seguridad Social, estadística mensual).

Página «Pensiones contributivas en vigor» (EST24) de seg-social.es: cada mes publica, entre otros,
  EDPRaaaamm.xlsx  número y pensión media por clase y sexo (y edad), una hoja por provincia + «Total Nacional»
  TRPRaaaamm.xlsx  número de pensiones por tramos de cuantía, una hoja por provincia + «TOTAL NACIONAL»
La URL del Excel necesita la consulta ?MOD=AJPERES. Solo se publica el último mes: se acumula mes a mes.

Salida en data/processed/pensions/:
  classes.csv  mes, prov, classe (total, incap, jub, viud, orf, fam), sexe (t, h, d), n, mitjana (€/mes)
  trams.csv    mes, prov, tram (texto del tramo), n
"""
from __future__ import annotations

import io
import re
import urllib.parse

import pandas as pd

from .comun import carpeta, get

BASE = "https://www.seg-social.es"
PAGINA = BASE + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST23/EST24"
CLASSES = {"total pensiones": "total", "incapacidad permanente": "incap", "jubilación": "jub", "jubilacion": "jub",
           "viudedad": "viud", "orfandad": "orf", "favor de familiares": "fam", "favor familiares": "fam"}
SEXES = {"total": "t", "hombres": "h", "mujeres": "d"}


def _enllacos() -> dict[str, tuple[str, str]]:
    html = get(PAGINA, timeout=120).text
    out = {}
    for h in re.findall(r'href="([^"]+\.xlsx[^"]*)"', html):
        h = h.replace("&amp;", "&")
        nom = urllib.parse.unquote(h.split("?")[0].rsplit("/", 1)[-1])
        m = re.match(r"(EDPR|TRPR)(20\d{4})\.xlsx$", nom, re.I)
        if m:
            out[m.group(1).upper()] = (m.group(2), urllib.parse.urljoin(BASE, h.split("&CONVERT_TO")[0]))
    return out


def _classes(xl: pd.ExcelFile, mes: str) -> pd.DataFrame:
    files = []
    for full in xl.sheet_names[1:]:
        d = pd.read_excel(xl, full, header=None)
        col0 = d.iloc[:, 0].astype(str).str.strip()
        tots = list(d.index[col0 == "Total"])
        for c0 in d.index[col0 == "Grupos de edad"]:
            t = next((x for x in tots if x > c0), None)
            if t is None:
                continue
            classe = sexe = None
            for j in range(1, d.shape[1]):
                cl = str(d.iat[c0, j]).strip().lower()
                if cl and cl != "nan":
                    classe = CLASSES.get(cl)
                sx = str(d.iat[c0 + 1, j]).strip().lower()
                if sx and sx != "nan":
                    sexe = SEXES.get(sx)
                if str(d.iat[c0 + 2, j]).strip() == "Número" and classe and sexe:
                    n, mitj = pd.to_numeric(d.iat[t, j], errors="coerce"), pd.to_numeric(d.iat[t, j + 1], errors="coerce")
                    files.append((mes, full.strip().replace("_", "/"), classe, sexe, n, round(float(mitj), 2) if pd.notna(mitj) else None))
    return pd.DataFrame(files, columns=["mes", "prov", "classe", "sexe", "n", "mitjana"])


def _trams(xl: pd.ExcelFile, mes: str) -> pd.DataFrame:
    files = []
    for full in xl.sheet_names[1:]:
        d = pd.read_excel(xl, full, header=None)
        prov = str(d.iat[1, 0]).strip() if d.shape[0] > 1 else full
        ini = d.index[d.iloc[:, 1].astype(str).str.replace(" ", "").str.upper() == "TOTAL"]
        if not len(ini):
            continue
        for i in range(ini[0] + 1, d.shape[0]):
            tram = str(d.iat[i, 1]).strip()
            if not tram or tram == "nan":
                break
            n = pd.to_numeric(d.iat[i, 2], errors="coerce")
            if pd.isna(n):
                break
            files.append((mes, prov if prov != "nan" else full, tram, int(n)))
    return pd.DataFrame(files, columns=["mes", "prov", "tram", "n"])


def ejecutar() -> str:
    d = carpeta("pensions")
    enl = _enllacos()
    if "EDPR" not in enl:
        raise RuntimeError("no se encuentra el Excel EDPR en la página de pensiones")
    lin = []
    for codi, fitxer, fn in (("EDPR", "classes.csv", _classes), ("TRPR", "trams.csv", _trams)):
        if codi not in enl:
            lin.append(f"ERROR: falta {codi}")
            continue
        am, url = enl[codi]
        mes = f"{am[:4]}-{am[4:]}"
        f = d / fitxer
        ant = pd.read_csv(f, dtype={"mes": str}) if f.exists() else pd.DataFrame(columns=["mes"])
        if mes in set(ant["mes"]):
            lin.append(f"{codi} {mes}: ya estaba")
            continue
        xl = pd.ExcelFile(io.BytesIO(get(url, timeout=180).content))
        nou = fn(xl, mes)
        if nou.empty or not nou["prov"].str.contains("Girona", case=False).any():
            lin.append(f"ERROR: {codi} {mes} sin Girona")
            continue
        pd.concat([ant, nou], ignore_index=True).to_csv(f, index=False)
        lin.append(f"{codi} {mes}: {len(nou)} filas, {nou['prov'].nunique()} provincias")
    return "\n".join(lin)


if __name__ == "__main__":
    print(ejecutar())
