"""Seguridad Social: afiliados en alta laboral el último día del mes, por municipio (toda España).

Dos ficheros mensuales de la web de estadísticas de la Seguridad Social (Afiliación último día del
mes → Información desagregada a nivel municipal):
  - «Total afiliados por régimen» (AfiliadosMuni-MM-AAAA.xlsx, ~500 KB): por municipio, régimen
    general, sistemas agrario y del hogar, mar, autónomos, carbón y total. Los valores menores
    que 5 salen como «<5» y el total entonces como «>=N».
  - «Afiliados por municipios, CNAE 2D, régimen y sexo» (MUNCNAEMMAA.xlsx, ~25 MB): solo el último
    mes, agregado en grandes sectores.
Los afiliados se cuentan en el municipio de la cuenta de cotización (asalariados) o de la
actividad (autónomos), no en el de residencia.

Se guardan los diciembres y los últimos 13 meses:
  data/processed/afiliats_ss/municipis.csv   mes, ine, rg, agr, llar, mar, reta, carbo, total, aprox
  data/processed/afiliats_ss/sectors.csv     mes, ine, total, agri, ind, cons, com, hos, pub
"""
from __future__ import annotations

import io
import re
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup

from .ambito import es_del_ambito
from .comun import carpeta, get

WEB = "https://www.seg-social.es"
PAG = WEB + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST8/EST10/EST305/c43ad8ea-fe79-4329-ac8e-e5758f3c4d7a/"
PAG_MUNI = PAG + "6609c55f-65e4-4e64-b1ab-8917fce27a84"
PAG_CNAE = PAG + "f83fe4aa-2dee-49c5-8317-98d105813796"
MESOS = {m: i + 1 for i, m in enumerate(["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
                                          "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"])}
COLS = ["rg", "agr", "llar", "mar", "reta", "carbo", "total"]
# Grandes sectores por división CNAE (2 dígitos)
SECTORS = {"agri": range(1, 4), "ind": range(5, 40), "cons": range(41, 44), "com": range(45, 48),
           "hos": range(55, 57), "pub": range(84, 89)}


def _enllacos(url: str, patro: str) -> list[str]:
    s = BeautifulSoup(get(url, pausa=0.5).content, "lxml")
    out = []
    for a in s.find_all("a", href=True):
        if re.search(patro, a["href"]) and urljoin(WEB, a["href"]) not in out:
            out.append(urljoin(WEB, a["href"]))
    return out


def _mes_enllac(u: str) -> str | None:
    """Mes del enlace («Muni1026», «Muni092026», «Muni0226R», «MUNCNAE1026.xlsx»)."""
    m = re.search(r"(?i)(?:Muni|MUNCNAE)(\d{2})(\d{4}|\d{2})(?!\d)", u)
    if not m:
        return None
    mes, any_ = int(m.group(1)), int(m.group(2))
    if not 1 <= mes <= 12:
        return None
    return f"{any_ + 2000 if any_ < 100 else any_}-{mes:02d}"


def _num(x):
    """(valor, aproximado): «<5» → (2, True); «>=1.014» → (1014, True)."""
    if x is None or (isinstance(x, float) and x != x):
        return None, False
    if isinstance(x, (int, float)):
        return float(x), False
    t = str(x).strip()
    aprox = t.startswith(("<", ">"))
    if t.startswith("<"):
        return 2.0, True
    t = t.lstrip(">=").replace(".", "").replace(",", ".").strip()
    try:
        return float(t), aprox
    except ValueError:
        return None, False


def _muni(u: str) -> tuple[str, pd.DataFrame]:
    raw = pd.read_excel(io.BytesIO(get(u, pausa=0.5).content), header=None, dtype=str)
    cap = str(raw.iat[0, 0]).upper()
    m = re.search(r"(" + "|".join(MESOS) + r")\s+DE\s+(\d{4})", cap)
    mes = f"{m.group(2)}-{MESOS[m.group(1)]:02d}" if m else _mes_enllac(u)
    files = []
    for r in raw.itertuples(index=False):
        c = re.match(r"^(\d{5})\s", str(r[1]))
        if not c:
            continue
        fila, aprox = {"mes": mes, "ine": c.group(1)}, False
        for k, v in zip(COLS, r[3:10]):
            fila[k], a = _num(v)
            aprox = aprox or (a and k == "total")
        fila["aprox"] = int(aprox)
        files.append(fila)
    return mes, pd.DataFrame(files)


def _cnae(u: str, mes: str) -> pd.DataFrame:
    d = pd.read_excel(io.BytesIO(get(u, pausa=0.5, timeout=300).content), dtype=str)
    d.columns = [c.strip().upper() for c in d.columns]
    d["ine"] = d["COD MUNICIPIO"].str.strip().str.zfill(5)
    d = d[d["ine"].map(es_del_ambito)]
    d["v"] = d["AFILIADOS"].map(lambda x: _num(x)[0] or 0.0)
    # «COD CNAE» (CNAE-2009) o «COD CNAE 25» (CNAE-2025, desde 2026): las divisiones de SECTORS valen para las dos
    col = next(c for c in d.columns if c.startswith("COD CNAE"))
    d["cnae"] = pd.to_numeric(d[col], errors="coerce")
    out = d.groupby("ine")["v"].sum().rename("total").to_frame()
    for s, r in SECTORS.items():
        out[s] = d[d["cnae"].isin(list(r))].groupby("ine")["v"].sum()
    out = out.fillna(0).round(0).astype(int).reset_index()
    out.insert(0, "mes", mes)
    return out


def ejecutar() -> str:
    sal = carpeta("afiliats_ss")
    fm, fs = sal / "municipis.csv", sal / "sectors.csv"
    previ = pd.read_csv(fm, dtype={"ine": str, "mes": str}) if fm.exists() else pd.DataFrame(columns=["mes", "ine"])
    tenim = set(previ["mes"])
    lineas, nous, errors = [], [], 0
    enl = _enllacos(PAG_MUNI, r"/descarga/es/Muni")
    lineas.append(f"{len(enl)} ficheros municipales en la web")
    mesos = {u: _mes_enllac(u) for u in enl}
    coneguts = sorted(m for m in mesos.values() if m)
    ultim = coneguts[-1] if coneguts else None
    # Diciembres y los 13 últimos meses
    vol = set(m for m in coneguts if m.endswith("-12"))
    if ultim:
        a, mm = map(int, ultim.split("-"))
        for i in range(13):
            y, x = divmod(a * 12 + mm - 1 - i, 12)
            vol.add(f"{y}-{x + 1:02d}")
    for u, m in mesos.items():
        if m is not None and (m not in vol or m in tenim):
            continue
        try:
            mes, d = _muni(u)
        except Exception as e:  # noqa: BLE001
            errors += 1
            lineas.append(f"{u.rsplit('/', 1)[-1]}: ERROR {type(e).__name__}: {str(e)[:100]}")
            continue
        if mes in tenim or mes not in vol:
            continue
        tenim.add(mes)
        nous.append(d[d["ine"].map(es_del_ambito)])
        lineas.append(f"{mes}: {len(d)} municipios")
    if nous:
        df = pd.concat([previ, *nous], ignore_index=True)
        df = df[df["mes"].isin(vol | {m for m in df["mes"] if m.endswith("-12")})]
        df.sort_values(["mes", "ine"]).to_csv(fm, index=False)
        lineas.append(f"{df['mes'].nunique()} meses guardados ({df['mes'].min()} a {df['mes'].max()}), {len(df)} filas")
    elif not len(previ):
        lineas.append("ERROR: ningún fichero municipal")
    # Sectores: solo el último mes
    try:
        cn = [(u, _mes_enllac(u)) for u in _enllacos(PAG_CNAE, r"MUNCNAE")]
        cn = sorted((m, u) for u, m in cn if m)
        if cn:
            m, u = cn[-1]
            ja = pd.read_csv(fs, dtype={"ine": str, "mes": str}) if fs.exists() else None
            if ja is not None and (ja["mes"] == m).any():
                lineas.append(f"sectores {m}: ya guardado")
            else:
                s = _cnae(u, m)
                s.to_csv(fs, index=False)
                lineas.append(f"sectores {m}: {len(s)} municipios")
        else:
            lineas.append("sectores: ERROR sin enlaces")
    except Exception as e:  # noqa: BLE001
        lineas.append(f"sectores: ERROR {type(e).__name__}: {str(e)[:120]}")
    if errors and not nous:
        lineas.append("ERROR: no se pudo leer ningún fichero")
    return "\n".join(lineas)
