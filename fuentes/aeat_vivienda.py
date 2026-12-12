"""Agencia Tributaria: Estadística de viviendas declaradas en el IRPF (desde el ejercicio 2023).

Tabla «Rentabilidad y precios de alquiler como vivienda habitual para municipios de más de 20.000
habitantes»: por municipio (texto «Nombre-<código INE>»), viviendas con valor catastral, viviendas
arrendadas, alquiler medio mensual, alquiler por m² y mes, superficie media, días de alquiler,
valor de referencia medio y rentabilidad bruta. Son páginas HTML («jrubik<hash>.html») con hash
distinto cada año: se llega desde la portada del año siguiendo los enlaces por su texto.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup

from .ambito import es_del_ambito
from .comun import carpeta, get

BASE = "https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/irpfvivienda/"
DESDE = 2023
COLS = ["viv", "arr", "alq_mes", "alq_m2", "m2", "dies", "vref", "rent"]
TAULA = re.compile(r"(?i)precios? (medios? )?de(l)? alquiler.*municipios")


def _sopa(url: str) -> BeautifulSoup:
    return BeautifulSoup(get(url, pausa=0.4).content.decode("utf-8", "replace"), "lxml")


def _taula(any_: int) -> str | None:
    """URL de la tabla municipal del año: recorre la portada y sus «home_parcial»."""
    cola, vistes = [f"{BASE}{any_}/home.html"], set()
    while cola and len(vistes) < 25:
        u = cola.pop(0)
        if u in vistes:
            continue
        vistes.add(u)
        s = _sopa(u)
        for a in s.find_all("a", href=True):
            t = a.get_text(" ", strip=True)
            if "jrubik" in a["href"] and TAULA.search(t) and not t.lower().startswith("comparativa"):
                return urljoin(u, a["href"])
        cola += [urljoin(u, a["href"]) for a in s.find_all("a", href=True) if "home_parcial" in a["href"]]
    return None


def _num(x: str):
    x = x.strip().replace(".", "").replace(",", ".")
    try:
        return float(x)
    except ValueError:
        return None


def _files(url: str, any_: int) -> tuple[list[dict], str]:
    s = _sopa(url)
    files, cap = [], ""
    for t in s.find_all("table"):
        for tr in t.find_all("tr"):
            c = [x.get_text(" ", strip=True) for x in tr.find_all(["td", "th"])]
            if not c:
                continue
            m = re.search(r"^(.*)-(\d{5})$", c[0])
            if not m:
                if not files and len(c) > 3:
                    cap = cap or " | ".join(c)[:300]
                continue
            nums = [_num(x) for x in c[1:]]
            fila = {"any": any_, "ine": m.group(2), "nom": m.group(1).strip()}
            fila.update({k: v for k, v in zip(COLS, nums)})
            files.append(fila)
    return files, cap


def ejecutar() -> str:
    sal = carpeta("aeat_vivienda")
    f = sal / "alquiler_mun.csv"
    previ = pd.read_csv(f, dtype={"ine": str}) if f.exists() else pd.DataFrame(columns=["any"])
    lineas, nous = [], []
    import datetime
    for any_ in range(DESDE, datetime.date.today().year):
        if (previ["any"] == any_).sum() > 50:
            lineas.append(f"{any_}: ya guardado")
            continue
        try:
            u = _taula(any_)
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{any_}: sin publicar ({type(e).__name__}: {str(e)[:80]})")
            continue
        if not u:
            lineas.append(f"{any_}: sin tabla municipal de alquiler")
            continue
        files, cap = _files(u, any_)
        lineas.append(f"{any_}: {len(files)} municipios ({u.rsplit('/', 1)[-1]}); cabecera: {cap}")
        nous += files
    if not nous and not len(previ):
        lineas.append("ERROR: ningún año con datos")
    if nous:
        d = pd.DataFrame(nous)
        d = d[d["ine"].map(es_del_ambito)]
        df = pd.concat([previ[~previ["any"].isin(d["any"])], d], ignore_index=True).sort_values(["any", "ine"])
        df.to_csv(f, index=False)
        lineas.append(f"{len(df)} filas en el ámbito")
    return "\n".join(lineas)
