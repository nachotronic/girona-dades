"""Riesgo de incendio forestal: perímetros quemados desde 1986, mapa de peligro básico e interfaz urbano-forestal.

Fuentes (Departament d'Agricultura, Ramaderia, Pesca i Alimentació; bases cartográficas en
https://agricultura.gencat.cat/ca/serveis/cartografia-sig/bases-cartografiques/boscos/):
  incendisAA.zip          perímetros de los incendios forestales de cada año desde 1986 (Agents Rurals; SHP)
  PERILLBASICINCENDI.zip  mapa de peligro básico de incendio forestal 2024 (ráster de 100 m, clases 1-10; solo
                          tiene valor en el terreno forestal, así que también sirve de máscara de bosque)
  alriscin.zip            municipios de alto riesgo de incendio forestal (Decret 64/1995)
  perprot.zip             perímetros de protección prioritaria (zonas donde puede haber grandes incendios)

Interfaz urbano-forestal: edificios residenciales del Catastro (data/processed/catastro/edificios.csv.gz,
con coordenadas UTM 31N) según la distancia al terreno forestal más cercano del ráster de peligro (cuadrícula
de 100 m: 0 = dentro del bosque, 100 = celda vecina) y el peligro máximo del bosque a 200 m.

Escribe en data/processed/incendis/:
  perimetres.geojson      incendios que tocan la provincia (WGS84, simplificados a 20 m): codi, any, data,
                          municipi (de inicio, según la base), ha (superficie total del perímetro)
  cremat.csv              ambit (mun/sec/prov), codi, any, ha quemadas dentro del ámbito ese año
  cremat_unio.csv         ambit, codi, ha quemadas al menos una vez desde 1986, ha desde 2000, ha totales del ámbito
  perill.csv              ambit, codi, ha_ambit, ha de terreno forestal por clase de peligro (c1..c10)
  interficie.csv          ambit, codi, edificios y viviendas residenciales: total, dentro del bosque, a ≤100 m,
                          a ≤500 m, y viviendas a ≤100 m según el peligro máximo a 200 m (v100_c1..c10)
  alt_risc.csv            ine, alt_risc (Decret 64/1995)
  ppp.csv / ppp.geojson   perímetros de protección prioritaria de la provincia y % de cada municipio dentro
"""
from __future__ import annotations

import io
import re
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

from .ambito import ESPANA, en_ambito
from .comun import PROC, carpeta, get, normaliza

BASES = "https://www.gencat.cat/agricultura/sig/bases/"
ANY0 = 1986
CRS = 25831


def _zip(nom: str, dir_: Path) -> Path:
    r = get(BASES + nom, timeout=600)
    d = dir_ / nom.replace(".zip", "")
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        z.extractall(d)
    return d


def _shp(d: Path) -> Path:
    return sorted(d.rglob("*.shp"))[0]


def _llegeix(path: Path):
    import geopandas as gpd
    try:
        g = gpd.read_file(path, encoding="utf-8")
        if g.select_dtypes("object").apply(lambda s: s.astype(str).str.contains("Ã", regex=False).any()).any():
            raise UnicodeError
    except Exception:  # noqa: BLE001
        g = gpd.read_file(path, encoding="latin1")
    if g.crs is None:
        g = g.set_crs(CRS)
    return g.to_crs(CRS)


def _ambits():
    import geopandas as gpd
    mun = gpd.read_file(PROC / "geo" / "municipis.geojson").to_crs(CRS)[["ine", "geometry"]]
    sec = gpd.read_file(PROC / "geo" / "seccions.geojson").to_crs(CRS)[["cusec", "ine", "geometry"]]
    mun["geometry"] = mun.geometry.buffer(0)
    sec["geometry"] = sec.geometry.buffer(0)
    return mun, sec


def _perimetres(tmp: Path, mun, sec, d: Path, lineas: list) -> None:
    import geopandas as gpd
    prov = mun.dissolve().geometry.iloc[0]
    capes, falten = [], []
    import datetime
    for a in range(ANY0, datetime.date.today().year):
        try:
            g = _llegeix(_shp(_zip(f"incendis{a % 100:02d}.zip", tmp)))
        except Exception as e:  # noqa: BLE001 - el último año puede no estar publicado aún
            falten.append(f"{a} ({type(e).__name__})")
            continue
        g.columns = [c.lower() for c in g.columns]
        g = g[g.geometry.notna()].copy()
        g["geometry"] = g.geometry.buffer(0)
        g = g[g.intersects(prov)]
        if not len(g):
            continue
        g["any"] = a
        g["codi"] = g.get("codi_final", pd.Series("", index=g.index)).astype(str)
        g["data"] = g.get("data_incen", pd.Series("", index=g.index)).astype(str)
        g["municipi"] = g.get("municipi", pd.Series("", index=g.index)).astype(str)
        # Un incendio puede venir en varias piezas: se juntan por código
        g = g.dissolve(by=["codi", "any", "data", "municipi"], as_index=False)
        capes.append(g[["codi", "any", "data", "municipi", "geometry"]])
    if not capes:
        raise RuntimeError("sin perímetros")
    p = pd.concat(capes, ignore_index=True)
    p = gpd.GeoDataFrame(p, geometry="geometry", crs=CRS)
    p["ha"] = (p.geometry.area / 10_000).round(2)
    # El mismo perímetro puede venir repetido con dos códigos (un incendio que pasa de un municipio a otro)
    c = p.geometry.centroid
    p["_k"] = list(zip(p["any"], p["ha"].round(0), (c.x / 50).round(), (c.y / 50).round()))
    rep = p["_k"].duplicated()
    p = p[~rep].drop(columns="_k").reset_index(drop=True)
    # Unión de cada año: las zonas que se solapan el mismo año cuentan una vez
    pa = p[["any", "geometry"]].dissolve(by="any", as_index=False)
    p["ha_gi"] = (p.geometry.intersection(prov).area / 10_000).round(2)
    s = p.copy()
    s["geometry"] = s.geometry.simplify(20)
    s = s[~s.geometry.is_empty]
    s = s.to_crs(4326)
    s["geometry"] = s.geometry.set_precision(1e-5)
    s.sort_values(["any", "ha"], ascending=[True, False]).to_file(d / "perimetres.geojson", driver="GeoJSON")
    lineas.append(f"perímetros repetidos quitados: {int(rep.sum())}")
    lineas.append(f"perímetros: {len(p)} incendios {p['any'].min()}-{p['any'].max()} que tocan la provincia, "
                  f"{p['ha_gi'].sum():,.0f} ha dentro; sin descarga: {falten or 'ninguno'}")

    files, unio = [], []
    for ambit, g, codi in (("mun", mun, "ine"), ("sec", sec, "cusec")):
        x = gpd.overlay(pa, g[[codi, "geometry"]], how="intersection", keep_geom_type=True)
        x["ha"] = x.geometry.area / 10_000
        t = x.groupby([codi, "any"])["ha"].sum().reset_index()
        files += [{"ambit": ambit, "codi": r[codi], "any": int(r["any"]), "ha": round(r["ha"], 2)} for _, r in t.iterrows()]
        for codi_v, grup in x.groupby(codi):
            u = grup.geometry.union_all().area / 10_000
            u0 = grup[grup["any"] >= 2000].geometry.union_all().area / 10_000 if (grup["any"] >= 2000).any() else 0
            unio.append({"ambit": ambit, "codi": codi_v, "ha_unio": round(u, 2), "ha_unio_2000": round(u0, 2)})
    t = pd.Series(pa.geometry.intersection(prov).area.to_numpy() / 10_000, index=pa["any"])
    files += [{"ambit": "prov", "codi": "17", "any": int(a), "ha": round(v, 2)} for a, v in t.items()]
    pu = p.geometry.intersection(prov)
    unio.append({"ambit": "prov", "codi": "17", "ha_unio": round(pu.union_all().area / 10_000, 2),
                 "ha_unio_2000": round(pu[p["any"] >= 2000].union_all().area / 10_000, 2)})
    pd.DataFrame(files).to_csv(d / "cremat.csv", index=False)
    u = pd.DataFrame(unio)
    sup = {**{("mun", r.ine): r.geometry.area / 10_000 for r in mun.itertuples()},
           **{("sec", r.cusec): r.geometry.area / 10_000 for r in sec.itertuples()}, ("prov", "17"): prov.area / 10_000}
    u["ha_ambit"] = [round(sup.get((a, c), 0), 1) for a, c in zip(u["ambit"], u["codi"])]
    u.to_csv(d / "cremat_unio.csv", index=False)
    lineas.append(f"quemado al menos una vez desde {ANY0}: {u[u.ambit == 'prov'].iloc[0]['ha_unio']:,.0f} ha; "
                  f"{(u.ambit == 'mun').sum()} municipios y {(u.ambit == 'sec').sum()} secciones con algún incendio")


EFFIS = "https://forest-fire.emergency.copernicus.eu/downloads/data.request.form/effis_layer.zip"
CRS_ES = 3035  # equivalente (áreas) para toda España, Canarias incluida


def _perimetres_effis(tmp: Path, d: Path, lineas: list) -> None:
    """España: áreas quemadas del EFFIS (Copernicus, satélite MODIS a 250 m; incendios de unas 30 ha o más) desde 2016."""
    import geopandas as gpd
    from .comun import descargar
    z = descargar(EFFIS, tmp / "effis_layer.zip", timeout=1800)
    p = gpd.read_file(f"/vsizip/{z}/effis_layer/modis.ba.poly.shp")
    p = p[(p["COUNTRY"] == "ES") & p.geometry.notna()].copy()
    p["any"] = pd.to_numeric(p["FIREDATE"].astype(str).str[:4], errors="coerce")
    p = p.dropna(subset=["any"])
    p["any"] = p["any"].astype(int)
    p["codi"] = p["id"].astype(str)
    p["data"] = p["FIREDATE"].astype(str).str[:10]
    p["municipi"] = p["COMMUNE"].astype(str).str.strip()
    p = p.to_crs(CRS_ES)
    p["geometry"] = p.geometry.buffer(0)
    p = gpd.GeoDataFrame(p[["codi", "any", "data", "municipi", "geometry"]], geometry="geometry", crs=CRS_ES)
    mun = gpd.read_file(PROC / "geo" / "municipis.geojson").to_crs(CRS_ES)[["ine", "geometry"]]
    sec = gpd.read_file(PROC / "geo" / "seccions.geojson").to_crs(CRS_ES)[["cusec", "ine", "geometry"]]
    mun["geometry"] = mun.geometry.buffer(0)
    sec["geometry"] = sec.geometry.buffer(0)
    p["ha"] = (p.geometry.area / 10_000).round(2)
    p["ha_gi"] = p["ha"]
    pa = p[["any", "geometry"]].dissolve(by="any", as_index=False)
    s = p.copy()
    s["geometry"] = s.geometry.simplify(120)
    s = s[~s.geometry.is_empty].to_crs(4326)
    s["geometry"] = s.geometry.set_precision(1e-4)
    s.sort_values(["any", "ha"], ascending=[True, False]).to_file(d / "perimetres.geojson", driver="GeoJSON")
    lineas.append(f"EFFIS: {len(p)} incendios {p['any'].min()}-{p['any'].max()}, {p['ha'].sum():,.0f} ha")
    files, unio = [], []
    for ambit, g, codi in (("mun", mun, "ine"), ("sec", sec, "cusec")):
        x = gpd.overlay(pa, g[[codi, "geometry"]], how="intersection", keep_geom_type=True)
        x["ha"] = x.geometry.area / 10_000
        t = x.groupby([codi, "any"])["ha"].sum().reset_index()
        files += [{"ambit": ambit, "codi": r[codi], "any": int(r["any"]), "ha": round(r["ha"], 2)} for _, r in t.iterrows()]
        for codi_v, grup in x.groupby(codi):
            u = grup.geometry.union_all().area / 10_000
            unio.append({"ambit": ambit, "codi": codi_v, "ha_unio": round(u, 2), "ha_unio_2000": round(u, 2)})
    files += [{"ambit": "prov", "codi": "es", "any": int(r["any"]), "ha": round(r.geometry.area / 10_000, 2)} for r in pa.itertuples()]
    tot = mun.geometry.area.sum() / 10_000
    unio.append({"ambit": "prov", "codi": "es", "ha_unio": round(pa.geometry.union_all().area / 10_000, 2),
                 "ha_unio_2000": round(pa.geometry.union_all().area / 10_000, 2)})
    pd.DataFrame(files).to_csv(d / "cremat.csv", index=False)
    u = pd.DataFrame(unio)
    sup = {**{("mun", r.ine): r.geometry.area / 10_000 for r in mun.itertuples()},
           **{("sec", r.cusec): r.geometry.area / 10_000 for r in sec.itertuples()}, ("prov", "es"): tot}
    u["ha_ambit"] = [round(sup.get((a, c), 0), 1) for a, c in zip(u["ambit"], u["codi"])]
    u.to_csv(d / "cremat_unio.csv", index=False)
    lineas.append(f"quemado al menos una vez: {u[u.ambit == 'prov'].iloc[0]['ha_unio']:,.0f} ha; "
                  f"{(u.ambit == 'mun').sum()} municipios y {(u.ambit == 'sec').sum()} secciones con algún incendio")


def _raster(tmp: Path, mun, sec, d: Path, lineas: list) -> None:
    import numpy as np
    import rasterio
    from rasterio import features
    from scipy import ndimage

    with rasterio.open(sorted(_zip("PERILLBASICINCENDI.zip", tmp).rglob("*.tif"))[0]) as r:
        a = r.read(1)
        tr = r.transform
        nod = r.nodata
        crs = r.crs
    a = a.astype("int16")
    bosc = (a >= 1) & (a <= 10)
    if nod is not None:
        bosc &= a != nod
    a = np.where(bosc, a, 0)
    res = abs(tr.a)
    lineas.append(f"peligro: ráster {a.shape} de {res:.0f} m, CRS {crs}, {bosc.sum():,} celdas forestales; "
                  f"clases {dict(zip(*np.unique(a[bosc], return_counts=True)))}")
    ha_cel = res * res / 10_000

    def zones(g, codi):
        ids = {v: i + 1 for i, v in enumerate(g[codi])}
        z = features.rasterize(((geo, ids[v]) for geo, v in zip(g.geometry, g[codi])), out_shape=a.shape,
                               transform=tr, fill=0, dtype="int32")
        return z, {i: v for v, i in ids.items()}

    files = []
    prov_ha = mun.geometry.area.sum() / 10_000
    for ambit, g, codi in (("mun", mun, "ine"), ("sec", sec, "cusec")):
        sup = dict(zip(g[codi], g.geometry.area / 10_000))
        z, inv = zones(g, codi)
        m = bosc & (z > 0)
        t = pd.crosstab(z[m], a[m])
        for i, row in t.iterrows():
            files.append({"ambit": ambit, "codi": inv[i], "ha_ambit": round(sup[inv[i]], 1), **{f"c{c}": round(float(row.get(c, 0)) * ha_cel, 1) for c in range(1, 11)}})
        if ambit == "mun":
            pm = (z > 0) & bosc
            tp = pd.Series(a[pm]).value_counts()
            files.append({"ambit": "prov", "codi": "17", "ha_ambit": round(prov_ha, 1), **{f"c{c}": round(float(tp.get(c, 0)) * ha_cel, 1) for c in range(1, 11)}})
    pd.DataFrame(files).to_csv(d / "perill.csv", index=False)

    # Interfaz: distancia de cada celda al bosque y peligro máximo a 200 m
    dist = ndimage.distance_transform_edt(~bosc) * res
    disc = np.hypot(*np.mgrid[-2:3, -2:3]) <= 2.01
    pmax = ndimage.maximum_filter(a, footprint=disc, mode="constant", cval=0)
    e = pd.read_csv(PROC / "catastro" / "edificios.csv.gz", dtype={"codi_ine": str})
    e = e[e["uso"].astype(str).str.startswith("1_residential") & e["x"].notna() & e["y"].notna()].copy()
    e["viviendas"] = pd.to_numeric(e["viviendas"], errors="coerce").fillna(0)
    inv = ~tr
    cols, rows = inv * (e["x"].to_numpy(), e["y"].to_numpy())
    cols = np.floor(cols).astype(int); rows = np.floor(rows).astype(int)
    dins = (rows >= 0) & (rows < a.shape[0]) & (cols >= 0) & (cols < a.shape[1])
    e = e[dins].copy(); rows, cols = rows[dins], cols[dins]
    e["dist"] = dist[rows, cols]
    e["pmax"] = pmax[rows, cols]
    # Sección de cada edificio (punto en polígono)
    import geopandas as gpd
    pts = gpd.GeoDataFrame(e[["viviendas"]], geometry=gpd.points_from_xy(e["x"], e["y"]), crs=CRS)
    j = gpd.sjoin(pts, sec[["cusec", "geometry"]], how="left", predicate="within")
    e["cusec"] = j["cusec"].groupby(level=0).first()
    e["ine"] = e["codi_ine"].astype(str).str.zfill(5)

    def resum(gr):
        v = gr["viviendas"]
        o = {"edificis": len(gr), "habitatges": int(v.sum()),
             "e_dins": int((gr["dist"] == 0).sum()), "v_dins": int(v[gr["dist"] == 0].sum()),
             "e100": int((gr["dist"] <= 100).sum()), "v100": int(v[gr["dist"] <= 100].sum()),
             "e500": int((gr["dist"] <= 500).sum()), "v500": int(v[gr["dist"] <= 500].sum())}
        w = gr[gr["dist"] <= 100]
        for c in range(1, 11):
            o[f"v100_c{c}"] = int(w.loc[w["pmax"] == c, "viviendas"].sum())
        # Casas unifamiliares (edificio de una vivienda) cerca del bosque: lo típico de una urbanización
        o["u100"] = int(((gr["dist"] <= 100) & (v == 1)).sum())
        o["u"] = int((v == 1).sum())
        return pd.Series(o)

    files = []
    for ambit, codi in (("mun", "ine"), ("sec", "cusec")):
        t = e.dropna(subset=[codi]).groupby(codi).apply(resum, include_groups=False)
        files += [{"ambit": ambit, "codi": k, **r.to_dict()} for k, r in t.iterrows()]
    files.append({"ambit": "prov", "codi": "17", **resum(e).to_dict()})
    t = pd.DataFrame(files)
    t.to_csv(d / "interficie.csv", index=False)
    p = t[t.ambit == "prov"].iloc[0]
    lineas.append(f"interfaz: {int(p['habitatges']):,} viviendas en {int(p['edificis']):,} edificios; "
                  f"{int(p['v100']):,} a ≤100 m del bosque ({p['v100'] / p['habitatges']:.1%}), {int(p['v_dins']):,} dentro, "
                  f"{int(p['v500']):,} a ≤500 m; edificios sin sección: {e['cusec'].isna().sum()}")


def _decret(tmp: Path, mun, d: Path, lineas: list) -> None:
    g = _llegeix(_shp(_zip("alriscin.zip", tmp)))
    g.columns = [c.lower() for c in g.columns]
    g["ine"] = g["cod_ine"].astype(str).str.zfill(5)
    g = g[en_ambito(g["ine"])]
    g["alt_risc"] = g["alt_risc"].astype(str).map(lambda s: 1 if normaliza(s).startswith("si") else 0)
    t = g.drop_duplicates("ine")[["ine", "alt_risc"]].sort_values("ine")
    t.to_csv(d / "alt_risc.csv", index=False)
    lineas.append(f"Decret 64/1995: {len(t)} municipios de la provincia, {t['alt_risc'].sum()} de alto riesgo")


def _ppp(tmp: Path, mun, d: Path, lineas: list) -> None:
    import geopandas as gpd
    g = _llegeix(_shp(_zip("perprot.zip", tmp)))
    g.columns = [c.lower() if c != "geometry" else c for c in g.columns]
    prov = mun.dissolve().geometry.iloc[0]
    g = g[g.intersects(prov)].copy()
    g["geometry"] = g.geometry.buffer(0)
    g = g.dissolve(by=["identif", "nom"], as_index=False)
    g["ha"] = (g.geometry.area / 10_000).round(0)
    s = g[["identif", "nom", "ha", "geometry"]].copy()
    s["geometry"] = s.geometry.simplify(25)
    s.to_crs(4326).to_file(d / "ppp.geojson", driver="GeoJSON")
    x = gpd.overlay(g[["identif", "nom", "geometry"]], mun, how="intersection", keep_geom_type=True)
    x["ha"] = x.geometry.area / 10_000
    sup = {r.ine: r.geometry.area / 10_000 for r in mun.itertuples()}
    x = x[x["ha"] >= 1]
    x["pct"] = [round(h / sup[i] * 100, 2) for h, i in zip(x["ha"], x["ine"])]
    x[["ine", "identif", "nom", "ha", "pct"]].round({"ha": 1}).sort_values(["ine", "identif"]).to_csv(d / "ppp.csv", index=False)
    lineas.append(f"PPP: {len(g)} perímetros en la provincia ({', '.join(g['identif'] + ' ' + g['nom'])}); "
                  f"{x['ine'].nunique()} municipios tocan alguno")


def ejecutar() -> str:
    d = carpeta("incendis")
    lineas = []
    if ESPANA:
        # Las bases del Departament d'Agricultura son solo de Cataluña: en España, los perímetros del EFFIS
        with tempfile.TemporaryDirectory() as t:
            _perimetres_effis(Path(t), d, lineas)
        return "\n".join(lineas)
    mun, sec = _ambits()
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for nom, f in (("perímetros", lambda: _perimetres(tmp, mun, sec, d, lineas)),
                       ("peligro", lambda: _raster(tmp, mun, sec, d, lineas)),
                       ("Decret 64/1995", lambda: _decret(tmp, mun, d, lineas)),
                       ("PPP", lambda: _ppp(tmp, mun, d, lineas))):
            try:
                f()
            except Exception as e:  # noqa: BLE001 - cada parte es independiente
                import traceback
                lineas.append(f"ERROR {nom}: {type(e).__name__}: {e} {traceback.format_exc()[-600:]}")
    return "\n".join(lineas)
