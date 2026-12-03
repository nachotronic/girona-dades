"""Registros de plantas de GBIF (Global Biodiversity Information Facility), reino Plantae.

GBIF reúne las observaciones y los pliegos de herbario que publican cientos de instituciones:
en Cataluña, sobre todo FloraCAT (bibliografía botánica, Banc de Dades de Biodiversitat de
Catalunya), iNaturalist, Pl@ntNet, Anthos (Real Jardín Botánico) y SIVIM (inventarios de vegetación).

Muchos registros antiguos están georreferenciados solo a una cuadrícula UTM de 1 o 10 km
(FloraCAT no da precisión; SIVIM, 10 km): con ellos no se puede saber en qué municipio están.
Por eso los mapas solo usan los registros con coordenadas precisas:
  · municipio: incertidumbre de la coordenada de 1.000 m o menos
  · sección censal: 100 m o menos
y los totales del ámbito (años, fuentes, especies más citadas) usan todos los registros.

Se pregunta a la API de búsqueda (sin cuenta) con el polígono de cada municipio y sección:
número de registros y lista de especies con sus registros (facet speciesKey). Las especies
introducidas son las plantas de la lista GRIIS de España (Global Register of Introduced and
Invasive Species), con la marca de invasora que da GRIIS.

GBIF cambia cada día, pero poco: se vuelve a descargar si han pasado DIES_REFRESC días desde la
última descarga completa o cambian los polígonos (GBIF_FORCAR=1 para forzarlo).
Escribe en data/processed/gbif/.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from .ambito import AMBITO
from .comun import PROC, carpeta, get

API = "https://api.gbif.org/v1"
FILS = 6
DIES_REFRESC = 25
PREC_MUN = 1000  # metros de incertidumbre como máximo para contar un registro en un municipio
PREC_SEC = 100  # ídem para la sección censal
MAX_WKT = 2800  # GBIF responde 400 si la URL es demasiado larga (falla a partir de unos 3.300 caracteres de WKT)
LIMIT_ESP = 20000  # especies como máximo en la lista de un polígono
GRIIS = "c7873d63-4c63-419f-8d84-a7a6cb29c5e8"  # GRIIS - Spain
GRIIS_DWCA = "https://cloud.gbif.org/griis/archive.do?r=griis-spain"
INAT = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
PLANTNET = ["14d5676a-2c54-4f94-9023-1e8dcd822aa0", "7a3679ef-5582-4aaa-81f0-8c2545cafc81"]  # identificadas por la máquina y por la comunidad
GADM = {"08": "ESP.6.1_1", "17": "ESP.6.2_1", "25": "ESP.6.3_1", "43": "ESP.6.4_1"}
GADM_CAT = "ESP.6_1"
BASE = {"kingdomKey": 6, "hasCoordinate": "true", "hasGeospatialIssue": "false", "occurrenceStatus": "PRESENT"}
TOP_MUN = 5  # especies más citadas que se guardan de cada municipio
VERSIO = 2  # sube cuando cambia lo que se guarda: obliga a descargar otra vez


def _cerca(**p) -> dict:
    q = {**BASE, "limit": 0, **p}
    url = f"{API}/occurrence/search?{urllib.parse.urlencode(q, doseq=True, safe=',()', quote_via=urllib.parse.quote)}"
    for intent in range(5):
        try:
            return get(url, reintentos=1, timeout=120).json()
        except requests.HTTPError as e:
            # Un 400 (polígono que GBIF no acepta) no se arregla repitiendo
            if e.response is not None and e.response.status_code < 500 and e.response.status_code != 429:
                raise
            if intent == 4:
                raise
        except Exception:  # noqa: BLE001
            if intent == 4:
                raise
        time.sleep(5 * (intent + 1))
    raise RuntimeError("inalcanzable")


def _facet(j: dict, camp: str) -> list[tuple[str, int]]:
    for f in j.get("facets", []):
        if f["field"].lower().replace("_", "") == camp.lower().replace("_", ""):
            return [(c["name"], int(c["count"])) for c in f["counts"]]
    return []


def _wkt(g, tol: float, dec: int = 5) -> str:
    """Polígono en WGS84 para GBIF: simplificado en metros, anillo exterior antihorario, 5 decimales."""
    import geopandas as gpd
    from shapely import wkt as swkt
    from shapely.geometry import MultiPolygon, Polygon
    from shapely.geometry.polygon import orient

    for t in (tol, tol * 2, tol * 4, tol * 8, tol * 16, tol * 40, tol * 100):
        s = g.simplify(t, preserve_topology=True)
        s = gpd.GeoSeries([s], crs=25831).to_crs(4326).iloc[0]
        ps = [s] if isinstance(s, Polygon) else list(getattr(s, "geoms", []))
        ps = [orient(p, 1.0) for p in ps if isinstance(p, Polygon) and not p.is_empty]
        if not ps:
            continue
        geo = ps[0] if len(ps) == 1 else MultiPolygon(ps)
        txt = swkt.dumps(geo, rounding_precision=dec, trim=True)
        if len(txt) <= MAX_WKT and swkt.loads(txt).is_valid:
            return txt
    # Último recurso: la envolvente convexa
    h = gpd.GeoSeries([g.convex_hull], crs=25831).to_crs(4326).iloc[0]
    return swkt.dumps(orient(h, 1.0), rounding_precision=dec, trim=True)


def _poligons(nivell: str):
    import geopandas as gpd
    f = PROC / "geo" / ("municipis.geojson" if nivell == "mun" else "seccions.geojson")
    g = gpd.read_file(f).to_crs(25831)
    g = g[g["ine"].astype(str).str[:2].isin(AMBITO)]
    clau = "ine" if nivell == "mun" else "cusec"
    tol, dec = (30, 4) if nivell == "mun" else (5, 5)  # 4 decimales son unos 10 m
    return [(str(r[clau]), str(r["ine"]), _wkt(r.geometry, tol, dec), r.geometry.area / 1e6) for _, r in g.iterrows()]


def _consulta(codi: str, ine: str, wkt: str, km2: float, prec: int, top: int) -> dict:
    j = _cerca(geometry=wkt, coordinateUncertaintyInMeters=f"0,{prec}", facet="speciesKey", facetLimit=LIMIT_ESP, facetMincount=1)
    esp = _facet(j, "speciesKey")
    return {"codi": codi, "ine": ine, "km2": round(km2, 3), "reg": int(j.get("count", 0)), "esp": len(esp),
            "tallat": int(len(esp) >= LIMIT_ESP), "llista": esp, "top": esp[:top]}


def _invasores() -> dict[str, int]:
    """Marca de invasora de GRIIS por taxonID, del archivo Darwin Core (la API de GBIF no la da)."""
    import io
    import zipfile
    r = get(GRIIS_DWCA, timeout=180)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    nom = next((n for n in z.namelist() if "speciesprofile" in n.lower().replace("_", "")), None)
    if not nom:
        raise RuntimeError(f"sin speciesprofile en el archivo GRIIS: {z.namelist()}")
    sp = pd.read_csv(z.open(nom), sep="\t", dtype=str)
    cols = {c.lower(): c for c in sp.columns}
    cid = cols.get("id") or cols.get("taxonid") or sp.columns[0]
    cinv = cols.get("isinvasive")
    if not cinv:
        raise RuntimeError(f"sin isInvasive en {nom}: {list(sp.columns)}")
    v = sp[cinv].fillna("").str.strip().str.lower()
    return {str(t): int(x in ("invasive", "yes", "true", "1")) for t, x in zip(sp[cid], v)}


def _griis(d) -> tuple[dict[int, int], str]:
    """Plantas introducidas en España según GRIIS: {clave GBIF: 1 si es invasora, 0 si no}."""
    files, off = [], 0
    while True:
        j = get(f"{API}/species/search?datasetKey={GRIIS}&limit=1000&offset={off}", timeout=120).json()
        for r in j["results"]:
            if r.get("kingdom") == "Plantae" and r.get("nubKey"):
                files.append({"taxon": str(r.get("taxonID")), "clau": r["nubKey"], "nom": r.get("canonicalName") or r.get("scientificName")})
        off += 1000
        if j.get("endOfRecords") or off >= j.get("count", 0):
            break
    df = pd.DataFrame(files).drop_duplicates("clau")
    if len(df) < 100:
        raise RuntimeError(f"GRIIS: solo {len(df)} plantas")
    avis = ""
    try:
        inv = _invasores()
        df["invasora"] = df["taxon"].map(inv)
    except Exception as e:  # noqa: BLE001
        f = d / "griis.csv"
        ant = pd.read_csv(f) if f.exists() else None
        df["invasora"] = df["clau"].map(dict(zip(ant["clau"], ant["invasora"]))) if ant is not None and "invasora" in ant else None
        avis = f"GRIIS invasoras: ERROR {type(e).__name__} {str(e)[:150]} (se usa la marca anterior)"
    df.to_csv(d / "griis.csv", index=False)
    return {int(c): int(v) if v == v and v is not None else 0 for c, v in zip(df["clau"], df["invasora"])}, avis


def _noms(d, claus: set[int]) -> pd.DataFrame:
    """Nombre científico, familia y nombres comunes en catalán y castellano de cada especie (con caché)."""
    f = d / "noms.csv"
    ant = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["clau", "nom", "familia", "ca", "es"])
    falten = sorted(set(claus) - set(ant["clau"].astype(int)))

    def un(k):
        try:
            s = get(f"{API}/species/{k}", timeout=60).json()
            v = get(f"{API}/species/{k}/vernacularNames?limit=200", timeout=60).json().get("results", [])
        except Exception:  # noqa: BLE001
            return None

        def tria(lang):
            ns = [x["vernacularName"].strip() for x in v if x.get("language") == lang and x.get("vernacularName")]
            if not ns:
                return None
            n = pd.Series([x.lower() for x in ns]).value_counts().index[0]
            return n[:1].upper() + n[1:]
        return {"clau": k, "nom": s.get("canonicalName") or s.get("scientificName"), "familia": s.get("family"), "ca": tria("cat"), "es": tria("spa")}
    with ThreadPoolExecutor(FILS) as ex:
        nous = [r for r in ex.map(un, falten) if r]
    df = pd.concat([ant, pd.DataFrame(nous)], ignore_index=True) if nous else ant
    df.to_csv(f, index=False)
    return df


def _ambit(d, griis: dict[int, int]) -> dict:
    """Totales del ámbito con todos los registros: años, fuentes, tipo de registro, especies."""
    gadm = [GADM[p] for p in AMBITO if p in GADM]
    out = {}
    for clau, g in (("gi", gadm), ("cat", [GADM_CAT])):
        if clau == "cat" and sorted(AMBITO) == ["08", "17", "25", "43"]:
            out["cat"] = out["gi"]
            continue
        tot = _cerca(gadmGid=g, facet=["year", "datasetKey", "basisOfRecord", "iucnRedListCategory"], facetLimit=400)
        cit = _cerca(gadmGid=g, datasetKey=[INAT, *PLANTNET], facet="year", facetLimit=400)
        prec = _cerca(gadmGid=g, coordinateUncertaintyInMeters=f"0,{PREC_MUN}", facet="speciesKey", facetLimit=LIMIT_ESP, facetMincount=1)
        prec_s = _cerca(gadmGid=g, coordinateUncertaintyInMeters=f"0,{PREC_SEC}")
        tots = _cerca(gadmGid=g, facet="speciesKey", facetLimit=LIMIT_ESP, facetMincount=1)
        amen = _cerca(gadmGid=g, iucnRedListCategory=["CR", "EN", "VU"], facet="speciesKey", facetLimit=200, facetMincount=1)
        esp_t = _facet(tots, "speciesKey")
        esp_p = _facet(prec, "speciesKey")
        o = {
            "reg": tot.get("count"), "reg_prec": prec.get("count"), "reg_prec_s": prec_s.get("count"),
            "esp": len(esp_t), "esp_prec": len(esp_p),
            "anys": dict(_facet(tot, "year")), "anys_cit": dict(_facet(cit, "year")),
            "fonts": _facet(tot, "datasetKey")[:15], "tipus": _facet(tot, "basisOfRecord"), "uicn": _facet(tot, "iucnRedListCategory"),
            "top": esp_t[:40], "amen": _facet(amen, "speciesKey")[:40],
            "intro": [(k, n) for k, n in esp_t if int(k) in griis][:40],
            "intro_esp": sum(1 for k, _ in esp_t if int(k) in griis), "inv_esp": sum(1 for k, _ in esp_t if griis.get(int(k))),
            "intro_reg": sum(n for k, n in esp_t if int(k) in griis), "reg_esp": sum(n for _, n in esp_t),
            # Lo mismo con los registros precisos, para comparar con los municipios
            "intro_esp_p": sum(1 for k, _ in esp_p if int(k) in griis), "inv_esp_p": sum(1 for k, _ in esp_p if griis.get(int(k))),
            "intro_reg_p": sum(n for k, n in esp_p if int(k) in griis), "reg_esp_p": sum(n for _, n in esp_p),
        }
        out[clau] = o
    # Títulos de las fuentes
    titols = {}
    for k, _ in out["gi"]["fonts"] + (out["cat"]["fonts"] if out.get("cat") else []):
        if k not in titols:
            try:
                ds = get(f"{API}/dataset/{k}", timeout=60).json()
                titols[k] = {"titol": ds.get("title"), "org": ds.get("publishingOrganizationKey")}
            except Exception:  # noqa: BLE001
                titols[k] = {"titol": None}
    out["titols"] = titols
    return out


def _cal_refrescar(d, mun) -> bool:
    if os.environ.get("GBIF_FORCAR"):
        return True
    f, fm = d / "estat.json", d / "municipis.csv"
    if not f.exists() or not fm.exists():
        return True
    e = json.loads(f.read_text())
    if e.get("versio") != VERSIO:
        return True
    ant = set(pd.read_csv(fm, dtype={"ine": str})["ine"])
    if ant != {m[0] for m in mun}:
        return True
    return (dt.date.today() - dt.date.fromisoformat(e["data"])).days >= DIES_REFRESC


def ejecutar() -> str:
    d = carpeta("gbif")
    mun = _poligons("mun")
    if not _cal_refrescar(d, mun):
        e = json.loads((d / "estat.json").read_text())
        return f"sin cambios: última descarga completa el {e['data']} (se repite cada {DIES_REFRESC} días; GBIF_FORCAR=1 para forzarla)"
    lineas, errors = [], []
    griis, avis = _griis(d)
    lineas.append(f"GRIIS: {len(griis)} plantas introducidas en España, {sum(griis.values())} invasoras")
    if avis:
        lineas.append(avis)

    def tots(polis, prec, top):
        def una(p):
            try:
                return _consulta(*p, prec, top)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{p[0]}: {type(e).__name__} {str(e)[:100]}")
                return None
        with ThreadPoolExecutor(FILS) as ex:
            return [r for r in ex.map(una, polis) if r]

    rm = tots(mun, PREC_MUN, TOP_MUN)
    files = []
    for r in rm:
        intro = [(k, n) for k, n in r["llista"] if int(k) in griis]
        files.append({"ine": r["codi"], "km2": r["km2"], "reg": r["reg"], "esp": r["esp"], "tallat": r["tallat"],
                      "reg_esp": sum(n for _, n in r["llista"]),
                      "intro_esp": len(intro), "intro_reg": sum(n for _, n in intro),
                      "inv_esp": sum(1 for k, _ in intro if griis.get(int(k))),
                      "top": "|".join(f"{k}:{n}" for k, n in r["top"]),
                      "top_intro": "|".join(f"{k}:{n}" for k, n in intro[:3])})
    dm = pd.DataFrame(files)
    if len(dm) < 0.9 * len(mun):
        raise RuntimeError(f"solo {len(dm)} de {len(mun)} municipios: {'; '.join(errors[:3])}")
    dm.to_csv(d / "municipis.csv", index=False)
    lineas.append(f"municipios: {len(dm)}, {int(dm['reg'].sum())} registros precisos (≤{PREC_MUN} m), {int(dm['tallat'].sum())} con la lista de especies cortada")

    sec = _poligons("sec")
    rs = tots(sec, PREC_SEC, 0)
    ds = pd.DataFrame([{"cusec": r["codi"], "ine": r["ine"], "km2": r["km2"], "reg": r["reg"], "esp": r["esp"]} for r in rs])
    if len(ds) >= 0.9 * len(sec):
        ds.to_csv(d / "seccions.csv", index=False)
        lineas.append(f"secciones: {len(ds)}, {int(ds['reg'].sum())} registros precisos (≤{PREC_SEC} m)")
    else:
        lineas.append(f"secciones: ERROR solo {len(ds)} de {len(sec)}")

    amb = _ambit(d, griis)
    (d / "ambit.json").write_text(json.dumps(amb, ensure_ascii=False), encoding="utf-8")
    lineas.append(f"ámbito: {amb['gi']['reg']} registros, {amb['gi']['esp']} especies; precisos {amb['gi']['reg_prec']}")

    claus = {int(k) for t in dm["top"].dropna().tolist() + dm["top_intro"].dropna().tolist() for k in (x.split(":")[0] for x in str(t).split("|")) if k}
    for o in (amb["gi"], amb.get("cat") or {}):
        for camp in ("top", "amen", "intro"):
            claus |= {int(k) for k, _ in o.get(camp, [])}
    noms = _noms(d, claus)
    lineas.append(f"nombres: {len(noms)} especies, {int(noms['ca'].notna().sum())} con nombre en catalán, {int(noms['es'].notna().sum())} en castellano")
    if errors:
        lineas.append(f"ERROR en {len(errors)} polígonos: " + "; ".join(errors[:5]))
    (d / "estat.json").write_text(json.dumps({"data": dt.date.today().isoformat(), "versio": VERSIO, "prec_mun": PREC_MUN, "prec_sec": PREC_SEC}), encoding="utf-8")
    return "\n".join(lineas)
