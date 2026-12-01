"""Riesgo de inundación: zonas inundables de la Agència Catalana de l'Aigua (ACA) cruzadas con las viviendas.

WFS público del SIG de la Generalitat (https://sig.gencat.cat/ows/AIGUA/wfs), cartografía de la
planificación de espacios fluviales (PEF) que la ACA envía al SNCZI del Ministerio:
  AIGUA_LI10        zona inundable de alta probabilidad (periodo de retorno de 10 años)
  AIGUA_LI100       probabilidad media (100 años): la que usa la ley del suelo para limitar usos
  AIGUA_LI500       probabilidad baja o excepcional (500 años)
  AIGUA_ZFP         zona de flujo preferente (donde el agua corre más honda o más rápida)
  AIGUA_LIGEO_ZIG   zona potencialmente inundable por criterios geomorfológicos (donde no hay estudio hidráulico)
  AIGUA_CONQUES_ARPSI / AIGUA_PLUVIAL_ARPSI   áreas de riesgo potencial significativo (fluvial y pluvial), 3r ciclo
  AIGUA_INUNDACIONS_HISTORIQUES               episodios y daños de los municipios con más daños de Cataluña
  AIGUA_GLORIA_MAX_AFECTACIO                  máxima extensión inundada por el temporal Gloria (enero 2020)

Se cruzan con los edificios del Catastro (punto de cada edificio y número de viviendas) y con las
secciones censales. Escribe en data/processed/inundacio/:
  seccions.csv     viviendas y edificios en cada zona, superficie inundable (%) por sección
  municipis.csv    lo mismo por municipio (todas las viviendas del municipio, también las de fuera de secciones)
  arpsi.csv        viviendas en zona inundable por cuenca (ARPSI fluvial) y áreas de riesgo pluvial
  historiques.csv  episodios y daños por municipio (toda Cataluña)
  zones_web.geojson  zonas inundables T10 / T100 / T500 de la provincia, disueltas y simplificadas a 8 m (mapa y descarga)

La red de la sesión de Claude no llega a sig.gencat.cat: se ejecuta en la Action (datos.yml).
"""
from __future__ import annotations

import io
import json

import pandas as pd

from .comun import PROC, carpeta, get

WFS = "https://sig.gencat.cat/ows/AIGUA/wfs?service=WFS&version=2.0.0&request=GetFeature&outputFormat=application/json"
PAG = 2000
# Capas de zonas: clave -> capa
ZONES = {"t10": "AIGUA_LI10", "t100": "AIGUA_LI100", "t500": "AIGUA_LI500", "zfp": "AIGUA_ZFP", "geo": "AIGUA_LIGEO_ZIG"}


def _capa(capa: str, bbox=None, props: str | None = None):
    """Descarga una capa del WFS de la ACA por páginas (EPSG:25831)."""
    import geopandas as gpd

    url = f"{WFS}&typeNames=AIGUA:{capa}&srsName=EPSG:25831&sortBy=OBJECTID"
    if bbox is not None:
        url += "&bbox=" + ",".join(str(int(v)) for v in bbox) + ",urn:ogc:def:crs:EPSG::25831"
    if props:
        url += f"&propertyName={props}"
    parts, i = [], 0
    while True:
        r = get(f"{url}&count={PAG}&startIndex={i}", reintentos=5, timeout=600)
        g = gpd.read_file(io.BytesIO(r.content))
        if len(g):
            parts.append(g)
        if len(g) < PAG:
            break
        i += PAG
    if not parts:
        return gpd.GeoDataFrame(geometry=[], crs=25831)
    g = pd.concat(parts, ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs=25831)
    if "OBJECTID" in g.columns:
        g = g.drop_duplicates("OBJECTID")
    return g


def _uneix(g, limit):
    """Disuelve los polígonos de una capa y los recorta a la provincia."""
    from shapely import make_valid, union_all

    if not len(g):
        return None
    geoms = [make_valid(x) for x in g.geometry.values if x is not None and not x.is_empty]
    u = union_all(geoms, grid_size=0.01)
    return u.intersection(limit)


def _dins(pts, geom):
    """Puntos dentro de una geometría (preparada: miles de puntos contra polígonos enormes)."""
    import numpy as np
    import shapely

    if geom is None or geom.is_empty:
        return np.zeros(len(pts), dtype=bool)
    shapely.prepare(geom)
    return shapely.contains_xy(geom, pts["x"].to_numpy(float), pts["y"].to_numpy(float))


def _web(geom, tol: float = 8, min_m2: float = 300, cel: float = 5000):
    """Polígonos ligeros para el mapa: sin trozos pequeños, simplificados y cortados en cuadros de 5 km
    (los polígonos enormes con miles de agujeros se dibujan mal en MapLibre)."""
    import numpy as np
    import shapely
    from shapely.geometry import box

    parts = [p for p in getattr(geom, "geoms", [geom]) if p.geom_type == "Polygon" and p.area >= min_m2]
    g = shapely.make_valid(shapely.MultiPolygon(parts).simplify(tol))
    x0, y0, x1, y1 = g.bounds
    out = []
    for x in np.arange(x0, x1, cel):
        for y in np.arange(y0, y1, cel):
            c = g.intersection(box(x, y, x + cel, y + cel))
            for p in getattr(c, "geoms", [c]):
                if p.geom_type == "Polygon" and p.area >= min_m2:
                    out.append(p)
    return out


def ejecutar() -> str:
    import geopandas as gpd
    import shapely

    d = carpeta("inundacio")
    sec = gpd.read_file(PROC / "geo" / "seccions.geojson")[["cusec", "ine", "geometry"]].to_crs(25831)
    mun = gpd.read_file(PROC / "geo" / "municipis.geojson")[["ine", "geometry"]].to_crs(25831)
    prov = mun.geometry.union_all()
    bbox = prov.bounds
    resum = []

    # Edificios con viviendas (Catastro)
    e = pd.read_csv(PROC / "catastro" / "edificios.csv.gz", usecols=["viviendas", "x", "y", "codi_ine"], dtype={"codi_ine": str})
    e["viviendas"] = pd.to_numeric(e["viviendas"], errors="coerce").fillna(0)
    e = e[e["viviendas"] > 0].dropna(subset=["x", "y"]).reset_index(drop=True)
    pts = gpd.GeoDataFrame(e, geometry=gpd.points_from_xy(e["x"], e["y"]), crs=25831)
    pts["ine"] = pts["codi_ine"].str.zfill(5)
    js = gpd.sjoin(pts, sec[["cusec", "geometry"]], predicate="within", how="left")
    pts["cusec"] = js.loc[~js.index.duplicated(), "cusec"].reindex(pts.index)

    unions = {}
    for k, capa in ZONES.items():
        g = _capa(capa, bbox, "SHAPE")
        u = _uneix(g, prov)
        unions[k] = u
        pts[f"in_{k}"] = _dins(pts, u)
        resum.append(f"{k}: {len(g)} polígonos, {int(pts.loc[pts[f'in_{k}'], 'viviendas'].sum())} viv")

    # Temporal Gloria (enero de 2020): máxima extensión inundada
    try:
        gl = _capa("AIGUA_GLORIA_MAX_AFECTACIO")
        u = _uneix(gl, prov)
        pts["in_gloria"] = _dins(pts, u)
        resum.append(f"gloria: {int(pts.loc[pts['in_gloria'], 'viviendas'].sum())} viv")
    except Exception as ex:  # noqa: BLE001
        pts["in_gloria"] = False
        resum.append(f"ERROR gloria {type(ex).__name__}")

    # Áreas de riesgo potencial significativo (3r ciclo): cuencas fluviales y áreas pluviales
    arpsi_rows = []
    try:
        ca = _capa("AIGUA_CONQUES_ARPSI")
        ca = ca[ca.intersects(prov)]
        pl = _capa("AIGUA_PLUVIAL_ARPSI")
        pl = pl[pl.intersects(prov)]
        pts["in_pluv"] = False
        for _, r in pl.iterrows():
            dins = _dins(pts, r.geometry)
            pts.loc[dins, "in_pluv"] = True
            x = pts[dins]
            arpsi_rows.append({"tipus": "pluvial", "arpsi": r["ARPSI"], "nom": r["NOM_ARPSI"], "viv": int(x["viviendas"].sum()),
                               "edif": len(x), "ine": ",".join(sorted(x["ine"].unique()))})
        for _, r in ca.iterrows():
            x = pts[_dins(pts, r.geometry)]
            arpsi_rows.append({"tipus": "fluvial", "arpsi": r["ARPSI"], "nom": r.get("NOM_CURT") or r["NOM_ARPSI"], "viv": int(x["viviendas"].sum()),
                               "edif": len(x), **{f"viv_{k}": int(x.loc[x[f"in_{k}"], "viviendas"].sum()) for k in ("t10", "t100", "t500", "zfp")},
                               "ine": ",".join(sorted(x["ine"].unique()))})
        resum.append(f"arpsi: {len(ca)} cuencas, {len(pl)} pluviales")
    except Exception as ex:  # noqa: BLE001
        pts["in_pluv"] = False
        resum.append(f"ERROR arpsi {type(ex).__name__}")
    pd.DataFrame(arpsi_rows).to_csv(d / "arpsi.csv", index=False)

    claus = list(ZONES) + ["gloria", "pluv"]

    def agrega(df, col):
        out = df.groupby(col).agg(viv=("viviendas", "sum"), edif=("viviendas", "size"))
        for k in claus:
            m = df[df[f"in_{k}"]]
            out[f"viv_{k}"] = m.groupby(col)["viviendas"].sum()
            out[f"edif_{k}"] = m.groupby(col).size()
        return out.fillna(0).astype(int)

    # Superficie inundable de cada sección y municipio
    def superficie(g, col):
        res = pd.DataFrame({col: g[col].values, "ha": (g.geometry.area / 1e4).round(2).values})
        for k in ("t10", "t100", "t500"):
            u = unions.get(k)
            res[f"ha_{k}"] = g.geometry.intersection(u).area.values / 1e4 if u is not None else 0.0
            res[f"ha_{k}"] = res[f"ha_{k}"].round(2)
        return res.set_index(col)

    s = superficie(sec, "cusec").join(agrega(pts.dropna(subset=["cusec"]), "cusec"), how="left").fillna(0)
    s.insert(0, "ine", sec.set_index("cusec")["ine"])
    s.reset_index().to_csv(d / "seccions.csv", index=False)
    m = superficie(mun, "ine").join(agrega(pts, "ine"), how="left").fillna(0)
    m.reset_index().to_csv(d / "municipis.csv", index=False)

    # Inundaciones históricas (episodios y daños)
    try:
        h = _capa("AIGUA_INUNDACIONS_HISTORIQUES", props="MUNICIPI,EP_05_17,EP_18_23,DANY_05,DANY_18")
        h = pd.DataFrame(h.drop(columns="geometry")).rename(columns={"MUNICIPI": "municipi", "EP_05_17": "ep_05_17", "EP_18_23": "ep_18_23", "DANY_05": "dany_05_17", "DANY_18": "dany_18_23"})
        h = h[["municipi", "ep_05_17", "ep_18_23", "dany_05_17", "dany_18_23"]].sort_values("municipi")
        h.to_csv(d / "historiques.csv", index=False)
        resum.append(f"históricas: {len(h)} municipios")
    except Exception as ex:  # noqa: BLE001
        resum.append(f"ERROR históricas {type(ex).__name__}")

    # Zonas para dibujar en el mapa y descargar: bandas T10, T100 y T500 sin trozos de menos de 300 m²,
    # simplificadas a 8 m y con 5 decimales (~1 m): ~10 MB, ~2 MB comprimido
    feats = []
    for k in ("t500", "t100", "t10"):
        u = unions.get(k)
        if u is not None and not u.is_empty:
            feats += [{"zona": k, "geometry": p} for p in _web(u)]
    if feats:
        z = gpd.GeoDataFrame(feats, geometry="geometry", crs=25831).to_crs(4326)
        z["geometry"] = shapely.make_valid(shapely.set_precision(z.geometry.values, 1e-5))
        z = z[~z.geometry.is_empty & z.geometry.geom_type.isin(["Polygon", "MultiPolygon"])]
        z["geometry"] = shapely.orient_polygons(z.geometry.values) if hasattr(shapely, "orient_polygons") else z.geometry
        js = json.loads(z.to_json(drop_id=True))
        (d / "zones_web.geojson").write_text(json.dumps(js, separators=(",", ":")), encoding="utf-8")

    tot = m.sum()
    meta = {"viv": int(tot["viv"]), **{f"viv_{k}": int(tot[f"viv_{k}"]) for k in claus}}
    (d / "resum.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"{len(s)} secciones, {len(m)} municipios; " + "; ".join(resum)
