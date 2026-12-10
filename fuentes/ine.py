"""INE: Atlas de distribución de renta de los hogares (operación ADRH) para las provincias del ámbito.

El INE publica una tabla por provincia con el mismo nombre. Para encontrar las de
Girona se miran las primeras series de cada tabla y se comprueba si sus nombres son
municipios de la provincia. El resultado se guarda en tablas_girona.json para no
repetir la búsqueda.
"""
from __future__ import annotations

import io
import json

import pandas as pd

from .comun import RAW, carpeta, get, normaliza
from .territorio import municipios
from .ambito import AMBITO, ESPANA

API = "https://servicios.ine.es/wstempus/js/ES"
CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{id}.csv"


def _prov_tabla(tid, nombres) -> tuple[str | None, int]:
    """Provincia de una tabla del Atlas por los nombres de municipio de sus primeras series."""
    series = get(f"{API}/SERIES_TABLA/{tid}", params={"page": 1}, pausa=1).json()
    if not isinstance(series, list):
        return None, 0
    cabezas = {normaliza(s.get("Nombre", "").split(".")[0].split(" sección")[0].split(" distrito")[0]) for s in series[:300]}
    aciertos = {p: len(cabezas & n) for p, n in nombres.items()}
    prov = max(aciertos, key=aciertos.get)
    return (prov, aciertos[prov]) if aciertos[prov] >= 5 else (None, 0)


def _tablas_espana(tablas, nombres) -> list[dict]:
    """Toda España: las tablas de cada provincia van seguidas por id. Basta con mirar la primera de cada bloque
    («Indicadores de renta media y mediana») y las de Gini, y el resto del bloque es de la misma provincia.
    Así son unas cien consultas y no miles (el INE corta con 503 si se le piden muchas)."""
    ts = sorted(tablas, key=lambda t: t["Id"])
    primera = "Indicadores de renta media y mediana"
    gini = "Índice de Gini y Distribución de la renta P80/P20"
    bases = []
    for t in ts:
        if t["Nombre"].strip() in (primera, gini):
            prov, n = _prov_tabla(t["Id"], nombres)
            if prov:
                bases.append((t["Id"], prov, n, t["Nombre"].strip() == gini))
    res = []
    for t in ts:
        nom = t["Nombre"].strip()
        if nom == gini:
            b = next((b for b in bases if b[0] == t["Id"]), None)
        else:
            b = max((b for b in bases if not b[3] and b[0] <= t["Id"]), key=lambda b: b[0], default=None)
        # Solo las tablas del bloque (unas diez seguidas) y con los nombres de las del Atlas de Girona
        conegut = nom in (primera, gini) or nom.startswith(("Distribución por fuente de ingresos", "Porcentaje de población con ingresos", "Indicadores demográficos"))
        if b and conegut and t["Id"] - b[0] < 20 and (nom != gini or b[0] == t["Id"]):
            res.append({"id": t["Id"], "nombre": t["Nombre"], "aciertos": b[2], "prov": b[1]})
    return res


def _tablas(salida) -> list[dict]:
    """Tablas del Atlas de cada provincia del ámbito: [{id, nombre, aciertos, prov}]."""
    cache = salida / ("tablas_girona.json" if AMBITO == ["17"] else f"tablas_{'-'.join(AMBITO)}.json")
    if ESPANA:
        cache = salida / "tablas_espana.json"
    if cache.exists():
        return json.loads(cache.read_text())
    if ESPANA:
        mun = municipios()
        nombres = {p: set(mun.loc[mun["codi_ine"].str[:2] == p, "nom_normalitzat"]) for p in AMBITO}
        res = _tablas_espana(get(f"{API}/TABLAS_OPERACION/ADRH").json(), nombres)
        cache.write_text(json.dumps(res, ensure_ascii=False, indent=1))
        return res
    mun = municipios()
    nombres = {p: set(mun.loc[mun["codi_ine"].str[:2] == p, "nom_normalitzat"]) for p in AMBITO}
    # Girona ya se sabe que tiene 10 tablas; con eso se puede parar la búsqueda antes de recorrerlas todas
    objetivo = len(json.loads((salida / "tablas_girona.json").read_text())) if (salida / "tablas_girona.json").exists() else None
    tablas = get(f"{API}/TABLAS_OPERACION/ADRH").json()
    encontradas = []
    for t in tablas:
        try:
            series = get(f"{API}/SERIES_TABLA/{t['Id']}", params={"page": 1}, pausa=0.3).json()
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(series, list):  # algunas tablas devuelven un mensaje de error
            continue
        cabezas = {normaliza(s.get("Nombre", "").split(".")[0].split(" sección")[0].split(" distrito")[0]) for s in series[:300]}
        aciertos = {p: len(cabezas & n) for p, n in nombres.items()}
        prov = max(aciertos, key=aciertos.get)
        if aciertos[prov] >= 5:
            encontradas.append({"id": t["Id"], "nombre": t["Nombre"], "aciertos": aciertos[prov], "prov": prov})
        if objetivo and all(sum(e["prov"] == p for e in encontradas) >= objetivo for p in AMBITO):
            break
    cache.write_text(json.dumps(encontradas, ensure_ascii=False, indent=1))
    return encontradas


def _completa(tablas: list[dict], salida) -> list[dict]:
    """Las tablas de cada provincia van seguidas y en el mismo orden (Girona: 31016-31024). Si a una
    provincia le falta alguna (pocos nombres de municipio en sus primeras series), se deduce su id
    a partir de la primera tabla de su bloque y del orden de las de Girona."""
    ref = salida / "tablas_girona.json"
    if not ref.exists():
        return tablas
    gi = [t for t in json.loads(ref.read_text()) if t["nombre"] != "Índice de Gini y Distribución de la renta P80/P20"]
    base_gi = min(t["id"] for t in gi)
    for p in AMBITO:
        propias = [t for t in tablas if t.get("prov", "17") == p]
        primera = next((t for t in propias if t["nombre"] == next(g["nombre"] for g in gi if g["id"] == base_gi)), None)
        if not primera:
            continue
        tenen = {t["nombre"] for t in propias}
        for g in gi:
            if g["nombre"] not in tenen:
                tablas.append({"id": primera["id"] + g["id"] - base_gi, "nombre": g["nombre"], "aciertos": 0, "prov": p, "deducida": True})
    return tablas


def ejecutar() -> str:
    salida = carpeta("ine", "atlas_renta")
    tablas = _tablas(salida)
    for t in tablas:
        t.setdefault("prov", "17")
    if AMBITO != ["17"] and not ESPANA:
        tablas = _completa(tablas, salida)
    # Cada tabla se guarda con el id de la de Girona (o la primera) y con las filas de todas las provincias
    grupos: dict[str, list[dict]] = {}
    for t in tablas:
        grupos.setdefault(t["nombre"], []).append(t)
    lineas = [f"{len(tablas)} tablas del Atlas ({', '.join(AMBITO)})"]
    for nombre, ts in grupos.items():
        canon = next((t["id"] for t in ts if t["prov"] == "17"), ts[0]["id"])
        trozos = []
        for t in ts:
            try:
                r = get(CSV.format(id=t["id"]), timeout=900)
                (RAW / "ine").mkdir(parents=True, exist_ok=True)
                (RAW / "ine" / f"{t['id']}.csv").write_bytes(r.content)
                d = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig")
                if ESPANA:
                    # Toda España no cabe en un fichero (GitHub no acepta más de 100 MB): uno por provincia
                    d.to_csv(salida / f"{canon}_{t['prov']}.csv.gz", index=False, compression="gzip")
                    trozos.append(len(d))
                    continue
                trozos.append(d)
            except Exception as e:  # noqa: BLE001
                lineas.append(f"{t['id']} ({t['prov']}): ERROR {type(e).__name__}: {str(e)[:120]}")
        if ESPANA:
            lineas.append(f"{canon} {nombre}: {sum(trozos)} filas de {len(trozos)} provincias")
            continue
        if trozos:
            df = pd.concat(trozos, ignore_index=True)
            df.to_csv(salida / f"{canon}.csv.gz", index=False, compression="gzip")
            lineas.append(f"{canon} {nombre}: {len(df)} filas de {len(trozos)} provincias")
    return "\n".join(lineas)
