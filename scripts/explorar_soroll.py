"""Exploración de fuentes de mapas de ruido (temporal)."""
import pathlib, re, urllib.parse
import requests
S = pathlib.Path("exploracion/soroll"); S.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (girona-dades)"}
q = urllib.parse.quote
C = {
 "eea_noise": "https://noise.discomap.eea.europa.eu/arcgis/rest/services/Noise?f=pjson",
 "eea_root": "https://noise.discomap.eea.europa.eu/arcgis/rest/services?f=pjson",
 "eea_trial": "https://trial.discomap.eea.europa.eu/arcgis/rest/services/noise?f=pjson",
 "eea_trial_rl": "https://trial.discomap.eea.europa.eu/arcgis/rest/services/noise/Noise_Contours_Roads_Lden/MapServer/layers?f=pjson",
 "disco_tabs": "https://discodata.eea.europa.eu/sql?query=" + q("SELECT TABLE_CATALOG,TABLE_SCHEMA,TABLE_NAME FROM [NoiseData].INFORMATION_SCHEMA.TABLES") + "&p=1&nrOfHits=500",
 "disco_dbs": "https://discodata.eea.europa.eu/sql?query=" + q("SELECT name FROM sys.databases") + "&p=1&nrOfHits=500",
 "miteco_ws_wfs": "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs?service=WFS&request=GetCapabilities",
 "miteco_lden_wfs": "https://gis.miteco.gob.es/geoserver/evaluacionambiental/mer_carretera_lden/wfs?service=WFS&request=GetCapabilities",
 "miteco_lden_wms": "https://gis.miteco.gob.es/geoserver/evaluacionambiental/mer_carretera_lden/wms?request=getcapabilities&service=wms",
 "miteco_ows": "https://gis.miteco.gob.es/geoserver/ows?service=WFS&request=GetCapabilities",
 "miteco_info_lden": "https://gis.miteco.gob.es/descargas/info/Ruido_MER_Lden.pdf",
 "miteco_dl": "https://gis.miteco.gob.es/descargas/app/DescargaFichero?f=mer-carreteras_lden.zip",
 "miteco_mer_page": "https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/calidad-y-evaluacion-ambiental/mer.html",
 "sica_home": "https://sicaweb.cedex.es/",
 "sica_mapas": "https://sicaweb.cedex.es/mapas-fase4.php",
 "sica_docs4": "https://sicaweb.cedex.es/docs/mapas/fase4/",
 "sica_ag": "https://sicaweb.cedex.es/docs/mapas/fase4/aglomeracion/Aglomeraci%c3%b3%20del%20Giron%c3%a8s/",
 "sica_dgi": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/",
 "sica_memo_dgi": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/C_DGI_17_Memoria.pdf",
 "sica_memo_age": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/RCE%20sin%20peaje%20al%20usuario%20en%20Girona/C_AGE_17_Memoria.pdf",
 "gc_soroll_wms": "https://sig.gencat.cat/ows/SOROLL/wms?service=WMS&request=GetCapabilities",
 "gc_soroll_wfs": "https://sig.gencat.cat/ows/SOROLL/wfs?service=WFS&request=GetCapabilities",
 "gc_cap_wms": "https://sig.gencat.cat/ows/CAPACITAT_ACUSTICA/wms?service=WMS&request=GetCapabilities",
 "gc_acust_wfs": "https://sig.gencat.cat/ows/ACUSTICA/wfs?service=WFS&request=GetCapabilities",
 "gc_atmos_wfs": "https://sig.gencat.cat/ows/ATMOSFERA/wfs?service=WFS&request=GetCapabilities",
 "gc_ows_root": "https://sig.gencat.cat/ows/",
 "gc_visors": "https://sig.gencat.cat/visors/",
 "gc_mediamb_soroll": "https://mediambient.gencat.cat/ca/05_ambits_dactuacio/atmosfera/contaminacio_acustica/",
 "gc_repo_318": "https://mediambient.repositori.gencat.cat/handle/20.500.14343/318",
 "gc_repo_287": "https://mediambient.repositori.gencat.cat/handle/20.500.14343/287",
 "gc_repo_273": "https://mediambient.repositori.gencat.cat/handle/20.500.14343/273",
 "girona_mes3": "https://web.girona.cat/documents/20147/280355/Memoria-mapa-estrategic-soroll-Fase+3.pdf",
 "socrata_soroll": "https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=soroll&limit=50",
 "socrata_acustica": "https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=acustica&limit=50",
 "dadesobertes_girona": "https://www.girona.cat/opendata/?q=soroll",
 "datosgob_ruido": "https://datos.gob.es/apidata/catalog/dataset/title/ruido?_pageSize=50",
 "datosgob_soroll": "https://datos.gob.es/apidata/catalog/dataset/title/soroll?_pageSize=50",
}
inf = ["| id | estado | tipo | bytes | url |", "|---|---|---|---|---|"]
for k, u in C.items():
    try:
        r = requests.get(u, headers=UA, timeout=60)
        b = r.content
        t = r.headers.get("content-type", "")
        ext = "pdf" if "pdf" in t else "zip" if "zip" in t or "octet" in t else "txt"
        (S / f"{k}.{ext}").write_bytes(b[:400_000])
        inf.append(f"| {k} | {r.status_code} | {t} | {len(b)} | {r.url} |")
    except Exception as e:
        inf.append(f"| {k} | ERR | {type(e).__name__}: {str(e)[:120]} | | {u} |")
(S / "informe.md").write_text("\n".join(inf) + "\n")
print("\n".join(inf))
