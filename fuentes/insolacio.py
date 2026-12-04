"""Sol y potencial fotovoltaico: horas de sol, irradiación y producción de una placa solar.

- PVGIS (Comisión Europea, JRC), base de datos de satélite SARAH3 (2005-2023):
  · PVcalc: producción anual y mensual de 1 kWp con la inclinación óptima, con y sin la sombra
    del relieve (horizonte calculado con el modelo digital del terreno), e irradiación sobre el panel
  · tmy (año meteorológico tipo, hora a hora): horas de sol (irradiancia directa normal > 120 W/m²,
    criterio de la OMM) e irradiación horizontal
  · MRcalc: irradiación horizontal de cada mes y año en Girona y en las referencias
  Se calcula en un punto por sección censal: el edificio de viviendas más cercano al centro de las
  viviendas de la sección (Catastro), para medir el sol donde vive la gente y no en la montaña.
- Meteocat (XEMA, dades diàries): irradiación solar global medida en las estaciones de la provincia.

Los valores de PVGIS son medias climáticas: solo se vuelven a descargar si cambian las secciones
o con INSOLACIO_FORCAR=1. Escribe en data/processed/insolacio/.
"""
from __future__ import annotations

import io
import os
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .ambito import AMBITO
from .comun import PROC, carpeta, get

PVGIS = "https://re.jrc.ec.europa.eu/api/v5_3"
SOCRATA = "https://analisi.transparenciacatalunya.cat"
FILS = 6  # PVGIS admite 30 peticiones por segundo
# Referencias para comparar (lat, lon)
REFS = {"barcelona": (41.3870, 2.1700), "lleida": (41.6176, 0.6200), "madrid": (40.4168, -3.7038), "sevilla": (37.3891, -5.9845),
        "bilbao": (43.2630, -2.9350), "coruna": (43.3623, -8.4115), "almeria": (36.8340, -2.4637), "berlin": (52.5200, 13.4050),
        "paris": (48.8566, 2.3522), "perpinya": (42.6887, 2.8948)}
ANUALS = {"girona": (41.9794, 2.8214), "puigcerda": (42.4317, 1.9283), "figueres": (42.2665, 2.9617)}


def _pvgis(eina: str, **p) -> dict:
    p.setdefault("outputformat", "json")
    url = f"{PVGIS}/{eina}?{urllib.parse.urlencode(p)}"
    return get(url, reintentos=5, timeout=180).json()


def _punts() -> pd.DataFrame:
    """Un punto por sección: el edificio residencial más cercano al centro ponderado por viviendas."""
    import geopandas as gpd
    sec = gpd.read_file(PROC / "geo" / "seccions.geojson")[["cusec", "ine", "geometry"]].to_crs(25831)
    e = pd.read_csv(PROC / "catastro" / "edificios.csv.gz", usecols=["uso", "viviendas", "x", "y"])
    e = e[e["uso"].astype(str).str.startswith("1_") & (pd.to_numeric(e["viviendas"], errors="coerce") > 0)].dropna(subset=["x", "y"])
    pts = gpd.GeoDataFrame(e, geometry=gpd.points_from_xy(e["x"], e["y"]), crs=25831)
    j = gpd.sjoin(pts, sec, predicate="within", how="inner")
    files = []
    for _, s in sec.iterrows():
        g = j[j["cusec"] == s["cusec"]]
        if len(g):
            w = g["viviendas"].astype(float)
            cx, cy = (g["x"] * w).sum() / w.sum(), (g["y"] * w).sum() / w.sum()
            k = ((g["x"] - cx) ** 2 + (g["y"] - cy) ** 2).idxmin()
            x, y, viv, orig = g.at[k, "x"], g.at[k, "y"], int(w.sum()), "edifici"
        else:
            p = s.geometry.representative_point()
            x, y, viv, orig = p.x, p.y, 0, "seccio"
        files.append({"cusec": s["cusec"], "ine": s["ine"], "x": x, "y": y, "viv": viv, "origen": orig})
    df = pd.DataFrame(files)
    ll = gpd.GeoSeries(gpd.points_from_xy(df["x"], df["y"]), crs=25831).to_crs(4326)
    df["lat"], df["lon"] = ll.y.round(5), ll.x.round(5)
    return df.drop(columns=["x", "y"])


def _sin_elevacio(temps: pd.Series, lat: float, lon: float) -> np.ndarray:
    """Seno de la altura del sol a la mitad de cada hora (UTC), con las fórmulas de la NOAA."""
    t0 = pd.to_datetime(temps, format="%Y%m%d:%H%M").dt.floor("h")
    dia = t0.dt.dayofyear.to_numpy()
    hora = t0.dt.hour.to_numpy() + 0.5
    g = 2 * np.pi / 365 * (dia - 1 + (hora - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    decl = 0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g)
    ha = np.radians((hora * 60 + eqt + 4 * lon) / 4 - 180)
    la = np.radians(lat)
    return np.sin(la) * np.sin(decl) + np.cos(la) * np.cos(decl) * np.cos(ha)


def _hores_sol(h: pd.DataFrame, lat: float, lon: float) -> pd.Series:
    """Parte de cada hora con sol: radiación directa normal de esa hora dividida por la que habría con el
    cielo despejado (modelo ESRA, turbidez de Linke 2,5 en enero y 4 en julio), hasta 1. Contar entera
    cada hora con más de 120 W/m² de media (el umbral de la OMM es para un instante) da un 20 % más de
    horas que los heliógrafos de AEMET, porque las horas con nubes y claros cuentan enteras; así, Barcelona,
    Madrid y Sevilla quedan a un 5 % o menos de sus normales. La sombra del relieve ya viene en Gb(n)."""
    se = _sin_elevacio(h["time(UTC)"], lat, lon)
    mes = h["time(UTC)"].str[4:6].astype(int).to_numpy()
    tl = 2.5 + 1.5 * (1 - np.cos(2 * np.pi * (mes - 1) / 12)) / 2
    el = np.clip(np.degrees(np.arcsin(np.clip(se, -1, 1))), 0.5, 90)
    m = 1 / (np.sin(np.radians(el)) + 0.50572 * (el + 6.07995) ** -1.6364)
    dr = np.where(m <= 20, 1 / (6.6296 + 1.7513 * m - 0.1202 * m ** 2 + 0.0065 * m ** 3 - 0.00013 * m ** 4), 1 / (10.4 + 0.718 * m))
    clar = 1361 * np.exp(-0.8662 * tl * m * dr)
    dni = h["Gb(n)"].to_numpy(dtype=float)
    return pd.Series(np.where((se > 0.01) & (dni > 0), np.clip(dni / clar, 0, 1), 0.0), index=h.index)


def _calcula(lat: float, lon: float, guarda_hores: list | None = None) -> dict:
    o = {}
    pv = _pvgis("PVcalc", lat=lat, lon=lon, peakpower=1, loss=14, optimalangles=1, usehorizon=1)
    fx = pv["outputs"]["totals"]["fixed"]
    ms = pv["inputs"]["mounting_system"]["fixed"]
    o.update({"kwh": fx["E_y"], "hi": fx["H(i)_y"], "incl": ms["slope"]["value"], "azim": ms["azimuth"]["value"],
              "alt": pv["inputs"]["location"].get("elevation")})
    for m in pv["outputs"]["monthly"]["fixed"]:
        o[f"kwh_{m['month']:02d}"] = m["E_m"]
    nh = _pvgis("PVcalc", lat=lat, lon=lon, peakpower=1, loss=14, angle=o["incl"], aspect=o["azim"], usehorizon=0)
    o["kwh_sense_relleu"] = nh["outputs"]["totals"]["fixed"]["E_y"]
    tmy = _pvgis("tmy", lat=lat, lon=lon, usehorizon=1)
    h = pd.DataFrame(tmy["outputs"]["tmy_hourly"])
    h["mes"] = h["time(UTC)"].str[4:6].astype(int)
    h["sol"] = _hores_sol(h, lat, lon)
    o["hores_sol"] = int(round(h["sol"].sum()))
    o["hores_sol_brut"] = int((h["Gb(n)"] > 120).sum())  # horas enteras con más de 120 W/m², para comparar
    o["metode_sol"] = "esra"
    if guarda_hores is not None:
        guarda_hores.append(h[["time(UTC)", "G(h)", "Gb(n)"]].assign(lat=lat, lon=lon))
    o["ghi"] = round(h["G(h)"].sum() / 1000, 1)
    for mes, g in h.groupby("mes"):
        o[f"sol_{mes:02d}"] = int(round(g["sol"].sum()))
        o[f"ghi_{mes:02d}"] = round(g["G(h)"].sum() / 1000, 1)
    return o


def _pvgis_tot(d) -> str:
    punts = _punts()
    f = d / "seccions.csv"
    if f.exists() and not os.environ.get("INSOLACIO_FORCAR"):
        ant = pd.read_csv(f, dtype={"cusec": str, "ine": str})
        if set(ant["cusec"]) == set(punts["cusec"]) and "metode_sol" in ant and (ant["metode_sol"] == "esra").all() and ant["hores_sol"].notna().all():
            return f"PVGIS: sin cambios ({len(ant)} secciones ya calculadas; INSOLACIO_FORCAR=1 para recalcular)"
    errors = []

    hores_refs: list = []

    def una(r):
        for intent in range(3):
            try:
                return {**r, **_calcula(r["lat"], r["lon"], hores_refs if "zona" in r else None)}
            except Exception as e:  # noqa: BLE001
                if intent == 2:
                    errors.append(f"{r.get('cusec') or r.get('zona')}: {type(e).__name__} {str(e)[:120]}")
                    return dict(r)
                time.sleep(5 * (intent + 1))

    with ThreadPoolExecutor(FILS) as ex:
        res = list(ex.map(una, punts.to_dict("records")))
    out = pd.DataFrame(res)
    out.to_csv(f, index=False)
    refs = [{"zona": z, "lat": la, "lon": lo} for z, (la, lo) in REFS.items()]
    with ThreadPoolExecutor(FILS) as ex:
        rr = pd.DataFrame(list(ex.map(una, refs)))
    rr.to_csv(d / "referencies.csv", index=False)
    if hores_refs:  # año tipo hora a hora de las referencias, para poder revisar el cálculo de las horas de sol
        pd.concat(hores_refs).to_csv(d / "referencies_horari.csv.gz", index=False, compression="gzip")
    ok = out["hores_sol"].notna().sum() if "hores_sol" in out else 0
    txt = f"PVGIS: {ok}/{len(out)} secciones, {len(rr)} referencias"
    if errors:
        txt += f"\nERROR en {len(errors)} puntos: " + "; ".join(errors[:5])
    return txt


def _anuals(d) -> str:
    """Irradiación horizontal de cada mes y año (2005-2023) en unos cuantos puntos."""
    files = []
    for z, (la, lo) in ANUALS.items():
        j = _pvgis("MRcalc", lat=la, lon=lo, horirrad=1)
        for m in j["outputs"]["monthly"]:
            files.append({"zona": z, "any": m["year"], "mes": m["month"], "ghi": m.get("H(h)_m")})
    df = pd.DataFrame(files)
    df.to_csv(d / "anys.csv", index=False)
    return f"PVGIS anual: {df['any'].min()}-{df['any'].max()}, {df['zona'].nunique()} puntos"


def _soql(ident: str, **params) -> pd.DataFrame:
    params.setdefault("$limit", 5_000_000)
    r = get(f"{SOCRATA}/resource/{ident}.csv?{urllib.parse.urlencode(params)}", timeout=900)
    return pd.read_csv(io.BytesIO(r.content), dtype=str, low_memory=False)


def _meteocat(d) -> str:
    """Irradiación global medida (Meteocat). Busca la variable en los metadatos de la XEMA."""
    var = _soql("4fb2-n3yi")
    var.to_csv(d / "meteocat_variables.csv", index=False)
    nom = next(c for c in var.columns if "nom" in c.lower())
    cod = next(c for c in var.columns if "codi" in c.lower())
    cand = var[var[nom].str.contains(r"(?i)irradiaci|radiaci|insolaci", na=False)]
    if not len(cand):
        return "meteocat: ERROR sin variable de irradiación en 4fb2-n3yi"
    est = _soql("yqwd-vj5e", **{"$where": "codi_provincia in (" + ",".join(f"'{q}'" for p in AMBITO for q in sorted({p, p.lstrip("0")})) + ")"})
    codis = ",".join(f"'{c}'" for c in est["codi_estacio"])
    vars_ = ",".join(f"'{c}'" for c in cand[cod])
    df = _soql("7bvh-jvq2", **{"$select": "codi_estacio,codi_variable,date_extract_y(data_lectura) as any,date_extract_m(data_lectura) as mes,sum(valor) as suma,count(valor) as n",
                                "$where": f"codi_variable in({vars_}) and codi_estacio in({codis})", "$group": "codi_estacio,codi_variable,any,mes"})
    df.to_csv(d / "meteocat_mensual.csv", index=False)
    return f"meteocat: variables {', '.join(cand[cod] + '=' + cand[nom])}; {df['codi_estacio'].nunique()} estaciones, {len(df)} filas"


def ejecutar() -> str:
    d = carpeta("insolacio")
    lineas = []
    for f in (_pvgis_tot, _anuals, _meteocat):
        try:
            lineas.append(f(d))
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{f.__name__}: ERROR {type(e).__name__}: {str(e)[:300]}")
    return "\n".join(lineas)
