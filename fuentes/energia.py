"""Energía y conectividad: certificados energéticos, puntos de recarga y banda ancha.

Los precios de las gasolineras van aparte, en fuentes/carburants.py, porque se descargan cada día.

- j6ii-t3w2  certificados de eficiencia energética de edificios (ICAEN), con coordenadas UTM -> sección censal
- tb2m-m33b  estaciones de recarga para vehículo eléctrico (Generalitat)
- Ministerio para la Transformación Digital, cobertura de banda ancha por municipio (Excel anual, 2013-)

Escribe en data/processed/energia/.
"""
from __future__ import annotations

import io
import re
import urllib.parse

import pandas as pd

from .ambito import AMBITO, ESPANA, PROVINCIAS
from .comun import PROC, RAW, carpeta, descargar, get

DOMINIO = "https://analisi.transparenciacatalunya.cat"
COB_PAGINA = "https://digital.gob.es/telecomunicaciones-infraestructuras-digitales/areas-interes/banda-ancha/informacion-cobertura.html"
CAMPS_CERT = ["num_cas", "referencia_cadastral", "codi_poblacio", "us_edifici", "qualificaci_de_consum_d", "qualificacio_d_emissions",
              "energia_prim_ria_no_renovable", "emissions_de_co2", "consum_d_energia_final", "metres_cadastre", "any_construccio",
              "utm_x", "utm_y", "longitud", "latitud", "data_entrada", "solar_fotovoltaica", "solar_termica", "vehicle_electric",
              "motiu_de_la_certificacio", "tipus_tramit", "rehabilitacio_energetica"]


def soql(ident: str, **params) -> pd.DataFrame:
    params.setdefault("$limit", 5_000_000)
    q = urllib.parse.urlencode(params)
    r = get(f"{DOMINIO}/resource/{ident}.csv?{q}", timeout=1800)
    return pd.read_csv(io.BytesIO(r.content), dtype=str, low_memory=False)


def _seccions():
    import geopandas as gpd
    return gpd.read_file(PROC / "geo" / "seccions.geojson")[["cusec", "ine", "geometry"]]


def _certificats(d) -> str:
    import geopandas as gpd
    c = soql("j6ii-t3w2", **{"$select": ",".join(CAMPS_CERT), "$where": "codi_provincia in (" + ",".join(f"'{q}'" for p in AMBITO for q in {p, p.lstrip("0")}) + ")"})
    c["data_entrada"] = c["data_entrada"].str[:10]
    # Un certificado nuevo de la misma referencia catastral sustituye al anterior
    c = c.sort_values("data_entrada")
    amb_ref = c["referencia_cadastral"].fillna("").str.len() >= 14
    c = pd.concat([c[amb_ref].drop_duplicates("referencia_cadastral", keep="last"), c[~amb_ref]], ignore_index=True)
    x, y = pd.to_numeric(c["utm_x"], errors="coerce"), pd.to_numeric(c["utm_y"], errors="coerce")
    ok = (x.between(380_000, 540_000) & y.between(4_580_000, 4_720_000)) if list(AMBITO) == ["17"] else (x.between(240_000, 540_000) & y.between(4_480_000, 4_760_000))
    pts = gpd.GeoDataFrame(c[ok].copy(), geometry=gpd.points_from_xy(x[ok], y[ok]), crs=25831).to_crs(4326)
    sec = _seccions()
    j = gpd.sjoin(pts, sec, predicate="within", how="left")
    c["cusec"] = None
    c.loc[j.index, "cusec"] = j["cusec"].to_numpy()
    c["ine"] = c["codi_poblacio"].str.zfill(5)
    cols = ["ine", "cusec", "us_edifici", "qualificaci_de_consum_d", "qualificacio_d_emissions", "energia_prim_ria_no_renovable",
            "emissions_de_co2", "metres_cadastre", "any_construccio", "data_entrada", "solar_fotovoltaica", "solar_termica",
            "vehicle_electric", "motiu_de_la_certificacio", "tipus_tramit", "rehabilitacio_energetica"]
    c[cols].to_csv(d / "certificats.csv.gz", index=False, compression="gzip")
    return f"certificados: {len(c)} únicos, {c['cusec'].notna().mean():.0%} con sección, hasta {c['data_entrada'].max()}"


def _recarrega(d) -> str:
    r = soql("tb2m-m33b", **{"$where": "codiprov in (" + ",".join(f"'{q}'" for p in AMBITO for q in {p, p.lstrip("0")}) + ")"})
    r.drop(columns=[k for k in r.columns if k.startswith(":@") or k == "geocoded_column"], errors="ignore").to_csv(d / "recarrega.csv", index=False)
    return f"recarga: {len(r)} puntos"


def _cobertura(d) -> str:
    """Cobertura de banda ancha por municipio, en formato largo: ine, fitxer, base (llars/habitatges), tecnologia, data, pct."""
    html = get(COB_PAGINA).text
    enllacos = [urllib.parse.urljoin(COB_PAGINA, h) for h in re.findall(r'href="([^"]+\.xlsx)"', html) if re.search(r"cobertura", h, re.I)]
    if not enllacos:
        raise RuntimeError("no hay enlaces .xlsx en la página de cobertura")
    lineas, files = [], []
    for url in enllacos:
        nom = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        x = descargar(url, RAW / "energia" / nom, timeout=900)
        xl = pd.ExcelFile(x)
        for full in xl.sheet_names:
            if not re.match(r"(?i)^municipio", full):
                continue
            df = xl.parse(full, header=None, dtype=str)
            cap = next((i for i in range(min(30, len(df))) if (df.iloc[i].astype(str).str.strip() == "CMUN").any()), None)
            if cap is None:
                lineas.append(f"{nom}/{full}: ERROR sin columna CMUN")
                continue
            t = df.iloc[cap + 1:].copy()
            t.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in df.iloc[cap]]
            t = t.loc[:, ~pd.Index(t.columns).duplicated()]
            cm = t["CMUN"].astype(str).str.strip().str.replace(r"\.0$", "", regex=True)
            if cm.str.match(r"^\d{5}$").any():
                ine = cm.str.zfill(5)
            else:
                # Sense codi de província: es dedueix del nom de la província
                from .comun import normaliza
                noms_p = {}
                for codi, o in PROVINCIAS.items():
                    for n_ in [o["nom"], *o.get("alt", []), *o["nom"].split("/")]:
                        noms_p[normaliza(n_)] = codi
                    if ", " in o["nom"]:
                        a, b = o["nom"].split(", ", 1)
                        noms_p[normaliza(f"{b} {a}")] = codi
                noms_p.update({normaliza("Gerona"): "17", normaliza("Lérida"): "25", normaliza("Orense"): "32", normaliza("La Coruña"): "15"})
                cp = t["Provincia"].astype(str).map(lambda x: noms_p.get(normaliza(x.strip())))
                ine = cp + cm.str.zfill(3)
            t["ine"] = ine
            t = t[t["ine"].fillna("").str[:2].isin(AMBITO) & t["ine"].fillna("").str.match(r"^\d{5}$")]
            base = "habitatges" if re.search(r"(?i)vivienda", full) else "llars"
            cols = [c for c in t.columns if re.search(r"\((?:[a-zA-Záéíóú]+\.?\s+)?\d{4}\)$", c)]
            for c in cols:
                m = re.match(r"^(.*?)\s*\((?:([a-zA-Záéíóú]+)\.?\s+)?(\d{4})\)$", c)
                v = pd.to_numeric(t[c].astype(str).str.replace(",", ".").str.replace("%", ""), errors="coerce")
                if v.max() is not None and v.max() > 1.5:
                    v = v / 100
                files.append(pd.DataFrame({"ine": t["ine"], "fitxer": nom[:40], "base": base, "tecnologia": m.group(1).strip(),
                                           "mes": (m.group(2) or "").lower()[:3], "any": int(m.group(3)), "pct": v.round(4)}))
            lineas.append(f"{nom}/{full}: {t['ine'].nunique()} municipios, {len(cols)} columnas ({', '.join(sorted({re.sub(r' *\(.*', '', c) for c in cols}))[:300]})")
    if files:
        out = pd.concat(files, ignore_index=True).dropna(subset=["pct"])
        out.to_csv(d / "cobertura.csv.gz", index=False, compression="gzip")
    (d / "cobertura_fulls.txt").write_text("\n".join(lineas), encoding="utf-8")
    return "cobertura: " + "; ".join(lineas)[:1500]


def ejecutar() -> str:
    d = carpeta("energia")
    lineas = []
    # Certificados y puntos de recarga son de la Generalitat: en la web de España solo saldría Cataluña
    for f in ((_cobertura,) if ESPANA else (_certificats, _recarrega, _cobertura)):
        try:
            lineas.append(f(d))
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{f.__name__}: ERROR {type(e).__name__}: {str(e)[:300]}")
    return "\n".join(lineas)
