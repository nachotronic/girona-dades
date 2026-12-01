"""Mapas de ruido: población expuesta al ruido en Girona y Salt, en las carreteras y mapas de capacidad acústica.

Fuentes:
- Generalitat de Catalunya (Direcció General de Qualitat Ambiental), WFS público del SIG corporativo
  https://sig.gencat.cat/ows/ATMOSFERA/wfs:
  · ATMOSFERA_SOROLL_MUNI_{T,V,F,I,O}_2023: mapa estratégico de ruido de la aglomeración del Gironès
    (Girona y Salt), 4.ª fase (2022, aprobado en 2023): isófonas Lden y Ln del ruido total, del tráfico,
    del ferrocarril, de la industria y del ocio. Se cruzan con los edificios de viviendas del Catastro
    para saber qué parte de las viviendas de cada sección censal queda en cada banda de ruido.
  · ATMOSFERA_SOROLL_C_LDEN17_22 y ATMOSFERA_SOROLL_CAR_LN17_22: mapas estratégicos de las carreteras
    de la Generalitat (4.ª fase): cada tramo con su tráfico y las personas expuestas fuera de las aglomeraciones.
  · ATMOSFERA_ESTATMUNI_MCA: estado del mapa de capacidad acústica de cada municipio (aprobado, fecha).
  · ATMOSFERA_AGLO_SOROLL_2022: aglomeraciones de la 4.ª fase.
- Ministerio para la Transición Ecológica, SICA (sicaweb.miteco.gob.es): mapas estratégicos de las carreteras
  del Estado en Girona (4.ª fase): geometría de cada tramo (API de la consulta gráfica) y personas expuestas
  (tablas de la memoria resumen en PDF, en centenas).

Escribe en data/processed/soroll/:
  aglo_edificis.csv   cusec, ine, banda de ruido de cada capa en los edificios de viviendas (viviendas por banda)
  aglo_seccions.csv   cusec, ine, viviendas y % de viviendas en cada umbral por capa
  trams.csv           tramos de carretera (Generalitat y Estado): titular, carretera, tráfico, personas Lden/Ln
  trams.geojson       líneas de los tramos (WGS84, simplificadas)
  trams_seccions.csv.gz reparto de las personas expuestas de cada tramo entre secciones (viviendas a ≤ 300 m)
  mca.csv             ine, estado y fecha de aprobación del mapa de capacidad acústica
  aglomeracions.csv   aglomeraciones de la 4.ª fase con municipios de Girona
"""
from __future__ import annotations

import io
import json
import re
import urllib.parse

import numpy as np
import pandas as pd

from .comun import PROC, carpeta, get

WFS = "https://sig.gencat.cat/ows/ATMOSFERA/wfs"
# Caja de la provincia de Girona (EPSG:25831)
BBOX = "410000,4600000,535000,4720000,EPSG:25831"
CAPES_AGLO = {"t": "T", "v": "V", "f": "F", "i": "I", "o": "O"}  # total, viari, ferroviari, industrial, oci
SICA_API = "https://gestionsica.miteco.gob.es/api/v1"
SICA = "https://sicaweb.miteco.gob.es/"
DISTS = (100, 200, 300, 500, 750, 1000, 1500, 2000)  # m: distancias de reparto de las personas expuestas de cada tramo
AGLO_INE = ("17079", "17155")  # Girona y Salt: su ruido sale del mapa de la aglomeración


def _wfs(capa: str, cql: str | None = None, bbox: bool = True):
    import geopandas as gpd
    p = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": "ATMOSFERA:" + capa,
         "outputFormat": "application/json", "srsName": "EPSG:25831"}
    if cql:
        p["cql_filter"] = cql
    elif bbox:
        p["bbox"] = BBOX
    r = get(WFS + "?" + urllib.parse.urlencode(p), timeout=900, reintentos=4)
    g = gpd.read_file(io.BytesIO(r.content))
    return g.set_crs(25831, allow_override=True)


def _edificis():
    """Edificios de viviendas del Catastro (puntos) con su sección censal."""
    import geopandas as gpd
    e = pd.read_csv(PROC / "catastro" / "edificios.csv.gz", usecols=["uso", "viviendas", "x", "y", "codi_ine"], dtype={"codi_ine": str})
    e["viviendas"] = pd.to_numeric(e["viviendas"], errors="coerce")
    e = e[e["uso"].astype(str).str.startswith("1_") & (e["viviendas"] > 0)].dropna(subset=["x", "y"]).reset_index(drop=True)
    pts = gpd.GeoDataFrame(e, geometry=gpd.points_from_xy(e["x"], e["y"]), crs=25831)
    sec = gpd.read_file(PROC / "geo" / "seccions.geojson")[["cusec", "ine", "geometry"]].to_crs(25831)
    j = gpd.sjoin(pts, sec, predicate="within", how="left").drop(columns=["index_right"])
    j = j[~j.index.duplicated()]
    return j


def _banda(txt) -> float | None:
    """«55-60» -> 55; «>75» o «75-80» -> 75; None si no hay valor."""
    if txt is None or (isinstance(txt, float) and np.isnan(txt)):
        return None
    m = re.search(r"(\d{2})", str(txt))
    return float(m.group(1)) if m else None


def _aglomeracio(d, ed) -> str:
    import geopandas as gpd
    res = []
    edif = ed[["cusec", "ine", "viviendas", "geometry"]].copy()
    mostra = []
    for k, c in CAPES_AGLO.items():
        g = _wfs(f"ATMOSFERA_SOROLL_MUNI_{c}_2023", "AGLO='Gironès'")
        if not len(g):
            res.append(f"{k}: 0 polígonos")
            continue
        mostra.append(f"{k}: {len(g)} polígonos, bandas Lden {sorted(set(map(str, g['INDEX_LDEN'].dropna())))} Ln {sorted(set(map(str, g['INDEX_LN'].dropna())))}")
        for ind in ("LDEN", "LN"):
            gi = g[g[f"INDEX_{ind}"].notna()][[f"INDEX_{ind}", "geometry"]].copy()
            if not len(gi):
                continue
            gi["b"] = gi[f"INDEX_{ind}"].map(_banda)
            gi["geometry"] = gi.geometry.buffer(0)
            # Solo edificios cerca de la aglomeración, para que el cruce sea rápido
            j = gpd.sjoin(edif, gi[["b", "geometry"]], predicate="within", how="inner")
            b = j.groupby(level=0)["b"].max()
            edif[f"{k}_{ind.lower()}"] = b
        res.append(f"{k}: ok")
    # Solo las viviendas de los municipios de la aglomeración
    agl = edif[edif["ine"].isin(["17079", "17155"])].copy()
    agl.drop(columns="geometry").to_csv(d / "aglo_edificis.csv", index=False)
    files = []
    for (cusec, ine), g in agl.groupby(["cusec", "ine"]):
        w = g["viviendas"].astype(float)
        f = {"cusec": cusec, "ine": ine, "viv": int(w.sum())}
        for k in CAPES_AGLO:
            for ind, llindars in (("lden", (55, 60, 65, 70, 75)), ("ln", (50, 55, 60, 65, 70))):
                col = f"{k}_{ind}"
                if col not in g:
                    continue
                v = g[col]
                for u in llindars:
                    f[f"{col}_{u}"] = round(100 * w[v >= u].sum() / w.sum(), 2) if w.sum() else None
        files.append(f)
    pd.DataFrame(files).to_csv(d / "aglo_seccions.csv", index=False)
    (d / "aglo_info.txt").write_text("\n".join(mostra) + "\n")
    return "aglomeració " + ", ".join(res) + f"; {len(files)} secciones"


def _decode_polyline(s: str, prec: int = 5) -> list:
    """Polilínea codificada de Google -> [(lon, lat), ...]."""
    coords, i, lat, lon, f = [], 0, 0, 0, 10 ** prec
    while i < len(s):
        vals = []
        for _ in range(2):
            shift = res = 0
            while True:
                b = ord(s[i]) - 63
                i += 1
                res |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            vals.append(~(res >> 1) if res & 1 else res >> 1)
        lat += vals[0]
        lon += vals[1]
        coords.append((lon / f, lat / f))
    return coords


def _trams_generalitat():
    """Tramos de las carreteras de la Generalitat en Girona con personas expuestas (Lden y Ln)."""
    lden = _wfs("ATMOSFERA_SOROLL_C_LDEN17_22")
    ln = _wfs("ATMOSFERA_SOROLL_CAR_LN17_22")
    lden = lden.rename(columns=lambda c: c.lower())
    ln = ln.rename(columns=lambda c: c.lower())
    clau = ["carretera", "pkinici", "minici", "pkfi", "mfi"]
    cols_ln = [c for c in ln.columns if c.startswith("pob_ln") or c.startswith("ptotal_ln")]
    t = lden.merge(ln[clau + cols_ln], on=clau, how="left")
    import geopandas as gpd
    prov = gpd.read_file(PROC / "geo" / "municipis.geojson").to_crs(25831).union_all()
    t = t[t.intersects(prov)].copy()
    t["titular"] = "Generalitat"
    t["id"] = "G_" + t["carretera"].astype(str) + "_" + t["pkinici"].astype(str) + "_" + t["minici"].astype(str)
    ren = {"trafic_anual_veh_any": "transit", "longitud": "km", "pob_lden_55_59_fora_aglom": "lden_55", "pob_lden_60_64_fora_aglom": "lden_60",
           "pob_lden_65_69_fora_aglom": "lden_65", "pob_lden_70_74_fora_aglom": "lden_70", "pob_lden_mesde75_fora_aglom": "lden_75",
           "pob_ln_50_54_fora_aglom": "ln_50", "pob_ln_55_59_fora_aglom": "ln_55", "pob_ln_60_64_fora_aglom": "ln_60",
           "pob_ln_65_69_fora_aglom": "ln_65", "pob_ln_mesde70_f_aglom": "ln_70"}
    t = t.rename(columns=ren)
    # La Generalitat da las personas en centenas
    for c in [v for v in ren.values() if v.startswith("l")]:
        if c in t:
            t[c] = pd.to_numeric(t[c], errors="coerce") * 100
    t["pk"] = t["pkinici"].astype(str) + "+" + t["minici"].astype(int).astype(str).str.zfill(3) + " - " + t["pkfi"].astype(str) + "+" + t["mfi"].astype(int).astype(str).str.zfill(3)
    return t[["id", "titular", "carretera", "pk", "km", "transit"] + [c for c in ren.values() if c in t and c.startswith("l")] + ["geometry"]]


def _sica(path: str, params=None):
    import requests
    h = {"User-Agent": "Mozilla/5.0 (girona-dades)", "fase": "4"}
    u = SICA_API + path
    r = (requests.post(u, json=params, headers=h, timeout=600, verify=False) if params is not None
         else requests.get(u, headers=h, timeout=600, verify=False))
    r.raise_for_status()
    return r.json()


RANG = r"(?:\d{2}-\d{2}|>\s?\d{2})"


def _ordre(codi: str):
    """Orden natural de los códigos (N-2_004 < N-2A_001 < N-152 < N-260_001)."""
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", codi.replace("_", " "))]


def _memoria_estat(text: str) -> pd.DataFrame:
    """Tramos de la memoria de las carreteras del Estado: tabla 4.1 (código, IMD, km, PK) y fichas del anejo 1
    (personas expuestas en unidades, fuera y dentro de las aglomeraciones, y municipios por los que pasa)."""
    a, b = text.find("Tabla 4.1"), text.find("Tabla 4.2")
    t41 = re.sub(r"(C_AGE_17_[A-Z0-9]+-)\s+", r"\1", text[a:b])
    taula = {}
    for car, codi, imd, km, pki, pkf in re.findall(r"17 Girona ES512 (\S+) .*?(C_AGE_17_\S+) (\d+) ([\d,]+) (\d+\+\d+) (\d+\+\d+)", t41):
        taula[codi] = {"carretera": car, "imd": int(imd), "km": float(km.replace(",", ".")), "pk": f"{pki} - {pkf}"}
    ordre = sorted(taula, key=_ordre)
    per_imd = {}
    for c, x in taula.items():
        per_imd.setdefault(x["imd"], []).append(c)
    usats, files = set(), []
    parts = re.split(r"UME Carretera Provincia P\.K\. inicio P\.K\. final Tipo\s*\n", text)[1:]
    for n, p in enumerate(parts):
        m = re.match(r"\s*(C_AGE_17_[A-Za-z0-9\-\s_]+?)\s+[A-Z]+-\d+[A-Z]?\s+Girona", p)
        cand = []
        if m:
            cand.append(re.sub(r"\s+", "", m.group(1)))
        mi = re.search(r"IMD\s+(\d+)\s+Longitud", p)
        if mi:
            cand += per_imd.get(int(mi.group(1)), [])
        if n < len(ordre):
            cand.append(ordre[n])  # las fichas van en orden natural de código
        codi = next((c for c in cand if c in taula and c not in usats), None)
        if not codi:
            continue
        usats.add(codi)
        j = p.find("Ln \nRango dB \nLden")
        rows = re.findall(rf"({RANG})\s+(\d+)\s+(\d+)\s+(\d+)\s+({RANG})\s+(\d+)\s+(\d+)\s+(\d+)", p[j: j + 900]) if j >= 0 else []
        if len(rows) < 5:
            continue
        f = {"codi": codi, **taula[codi]}
        for i, u in enumerate((50, 55, 60, 65, 70)):
            f[f"ln_{u}"] = int(rows[i][1])
            f[f"ln_{u}_aglo"] = int(rows[i][2])
        for i, u in enumerate((55, 60, 65, 70, 75)):
            f[f"lden_{u}"] = int(rows[i][5])
            f[f"lden_{u}_aglo"] = int(rows[i][6])
        f["munis"] = ";".join(dict.fromkeys(re.findall(r"\((17\d{3})\)", p[: p.find("Número de personas")])))
        files.append(f)
    return pd.DataFrame(files)


def _trams_estat(d):
    """Carreteras del Estado en Girona (SICA, 4.ª fase): personas expuestas de la memoria y geometría de la consulta gráfica."""
    import geopandas as gpd
    import pypdf
    import requests
    from shapely.geometry import LineString
    est = _sica("/buscar/institucion", {"mapa": "Carretera", "consulta": "1", "id": 905})
    est = [e for e in est or [] if re.search("sin peaje.*Giron", e["nombre"])]
    if not est:
        return None, "Estado: sin estudio de Girona"
    umes = _sica("/buscar/estudio", {"mapa": "Carretera", "consulta": "1", "estudio": est[0]["id"], "id": 905})
    det = _sica("/buscar/ume", {"ume": umes[0]["id"]})
    memo = SICA + urllib.parse.quote(det["memoria"]["archivo"])
    r = requests.get(memo, headers={"User-Agent": "Mozilla/5.0"}, timeout=900, verify=False)
    r.raise_for_status()
    text = "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(r.content)).pages)
    (d / "memoria_estat.txt").write_text(text)
    mem = _memoria_estat(text)
    if not len(mem):
        return None, "Estado: ERROR no se han podido leer las fichas de la memoria"
    # Geometría: polilíneas de la consulta gráfica del SICA (nombre de UME = código sin «C_AGE_17_»)
    geo = {}
    noms = {u["id"]: u["nombre"] for u in umes}
    car, err = [], ""
    for _ in range(3):
        try:
            car = _sica("/mapa/cargar", {"mapa": "Carretera"})
            break
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__} {str(e)[:200]}"
    mostra = [x for x in car or [] if (x.get("ume") or {}).get("id") in noms][:2]
    (d / "sica_geo_debug.txt").write_text(f"{len(car or [])} elementos; error: {err}\n" + json.dumps(
        [{k: (str(v)[:300]) for k, v in x.items()} for x in ((car or [])[:2] + mostra)], ensure_ascii=False, indent=1))
    from shapely.geometry import MultiLineString
    for x in car or []:
        u = x.get("ume") or {}
        codi = u.get("codigo_ume") or ("C_AGE_17_" + noms[u["id"]] if u.get("id") in noms else None)
        if not codi or not codi.startswith("C_AGE_17_"):
            continue
        linies = []
        if x.get("GPolyline_points"):
            linies.append(_decode_polyline(x["GPolyline_points"]))
        elif x.get("geoJson"):
            gj = json.loads(x["geoJson"])
            gs = gj.get("geometry") or []
            for g in gs if isinstance(gs, list) else [gs]:
                cs = g.get("coordinates") or []
                parts = cs if g.get("type") == "MultiLineString" else [cs]
                for c in parts:
                    linies.append([(float(p[0]), float(p[1])) for p in c])
        linies = [line for line in linies if len(line) >= 2]
        if linies:
            geo[codi] = MultiLineString(linies) if len(linies) > 1 else LineString(linies[0])
    mem["geometry"] = mem["codi"].map(geo)
    mem["id"] = "E_" + mem["codi"].str.replace("C_AGE_17_", "", regex=False)
    mem["titular"] = "Estat"
    mem["transit"] = mem["imd"] * 365
    g = gpd.GeoDataFrame(mem, geometry="geometry", crs=4326).to_crs(25831)
    return g, f"Estado: {len(g)} tramos de la memoria, {int(g.geometry.notna().sum())} con geometría"


def _persones(ed):
    """Personas estimadas en cada edificio: viviendas × (población de la sección / viviendas de la sección)."""
    pts = ed[~ed["ine"].isin(AGLO_INE)][["ine", "cusec", "viviendas", "geometry"]].dropna(subset=["cusec"]).copy()
    pob = {}
    try:
        a = pd.read_csv(PROC / "ine" / "atlas_renta" / "31024.csv.gz", dtype=str)
        col = a.columns[3]
        a = a[a["Secciones"].notna() & (a[col] == "Población")]
        a = a[a["Periodo"] == a["Periodo"].max()]
        pob = {f["Secciones"][:10]: pd.to_numeric(str(f["Total"]).replace(".", ""), errors="coerce") for _, f in a.iterrows()}
    except Exception:  # noqa: BLE001
        pass
    vs = pts.groupby("cusec")["viviendas"].sum()
    ratio = {c: min(4.0, pob[c] / v) for c, v in vs.items() if pob.get(c) and v}
    pts["pers"] = pts["viviendas"] * pts["cusec"].map(ratio).fillna(2.4)
    return pts


def _reparteix(trams, ed, d) -> str:
    """Reparte las personas expuestas de cada tramo (fuera de Girona y Salt) entre municipios y secciones,
    en proporción a los vecinos estimados cerca del tramo. La distancia crece (DISTS) hasta que dentro caben
    las personas expuestas de cada umbral; así la AP-7, con más ruido, llega más lejos que una carretera local.
    Sin geometría, entre los municipios de la ficha."""
    import geopandas as gpd
    files = []
    pts = _persones(ed)
    for _, t in trams.iterrows():
        val = lambda pre, us: sum(float(t.get(f"{pre}_{u}")) for u in us if pd.notna(t.get(f"{pre}_{u}")))  # noqa: E731
        tots = {"lden_55": val("lden", (55, 60, 65, 70, 75)), "lden_65": val("lden", (65, 70, 75)), "ln_50": val("ln", (50, 55, 60, 65, 70))}
        if not (tots["lden_55"] or tots["ln_50"]):
            continue
        pesos, dist = {}, {}
        if t.geometry is not None and not t.geometry.is_empty:
            prop = {}
            for dd in DISTS:
                b = gpd.GeoDataFrame(geometry=[t.geometry.buffer(dd)], crs=25831)
                w = gpd.sjoin(pts, b, predicate="within", how="inner").groupby(["ine", "cusec"])["pers"].sum()
                prop[dd] = w
            for k, tot in tots.items():
                dd = next((x for x in DISTS if prop[x].sum() >= tot), DISTS[-1])
                w = prop[dd]
                if w.sum():
                    pesos[k], dist[k] = w / w.sum(), dd
            metode = "geo"
        else:
            w = pts[pts["ine"].isin(str(t.get("munis") or "").split(";"))].groupby(["ine", "cusec"])["pers"].sum()
            if w.sum():
                pesos = {k: w / w.sum() for k in tots}
            metode = "munis"
        if not pesos:
            continue
        claus = sorted(set().union(*[set(p.index) for p in pesos.values()]))
        for ine, cusec in claus:
            files.append({"id": t["id"], "ine": ine, "cusec": cusec, "metode": metode, "dist": dist.get("lden_55"),
                          **{k: round(tots[k] * float(pesos[k].get((ine, cusec), 0)), 2) if k in pesos else 0 for k in tots}})
    df = pd.DataFrame(files)
    df.to_csv(d / "trams_seccions.csv.gz", index=False)
    return f"reparto en {df['ine'].nunique() if len(df) else 0} municipios"


def _mca(d) -> str:
    g = _wfs("ATMOSFERA_ESTATMUNI_MCA")
    df = pd.DataFrame(g.drop(columns="geometry")).rename(columns=lambda c: c.lower())
    df["ine"] = df["municipi"].astype(str).str.zfill(6).str[:5]
    df = df[df["ine"].str.startswith("17")]
    df = df[["ine", "nom_muni", "estat_mca", "aprovacio"]].drop_duplicates("ine")
    df.to_csv(d / "mca.csv", index=False)
    return f"MCA: {len(df)} municipios ({(df['estat_mca'] == 'Aprovat').sum()} aprobados)"


def _aglomeracions(d) -> str:
    g = _wfs("ATMOSFERA_AGLO_SOROLL_2022", bbox=False)
    df = pd.DataFrame(g.drop(columns="geometry")).rename(columns=lambda c: c.lower())
    df.to_csv(d / "aglomeracions.csv", index=False)
    return f"{len(df)} aglomeraciones"


def ejecutar() -> str:
    import geopandas as gpd
    d = carpeta("soroll")
    res = []
    ed = _edificis()
    for nom, f in (("aglomeracions", lambda: _aglomeracions(d)), ("mca", lambda: _mca(d)), ("aglomeracio", lambda: _aglomeracio(d, ed))):
        try:
            res.append(f())
        except Exception as e:  # noqa: BLE001
            res.append(f"{nom}: ERROR {type(e).__name__} {e}")
    trams = []
    try:
        tg = _trams_generalitat()
        trams.append(tg)
        res.append(f"Generalitat: {len(tg)} tramos")
    except Exception as e:  # noqa: BLE001
        res.append(f"Generalitat: ERROR {type(e).__name__} {e}")
    try:
        te, msg = _trams_estat(d)
        res.append(msg)
        if te is not None:
            trams.append(te)
    except Exception as e:  # noqa: BLE001
        res.append(f"Estado: ERROR {type(e).__name__} {e}")
    if trams:
        t = gpd.GeoDataFrame(pd.concat(trams, ignore_index=True), crs=25831)
        cols = [c for c in t.columns if c != "geometry"]
        t[cols].to_csv(d / "trams.csv", index=False)
        try:
            res.append(_reparteix(t, ed, d))
        except Exception as e:  # noqa: BLE001
            res.append(f"reparto: ERROR {type(e).__name__} {e}")
        w = t[t.geometry.notna()][["id", "geometry"]].copy()
        w["geometry"] = w.geometry.simplify(15)
        w.to_crs(4326).to_file(d / "trams.geojson", driver="GeoJSON", COORDINATE_PRECISION=5)
    return "; ".join(res)
