"""Exploración de fuentes de mapas de ruido (temporal), ronda 2."""
import pathlib, re, urllib.parse, json
import requests, urllib3
urllib3.disable_warnings()
S = pathlib.Path("exploracion/soroll2"); S.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (girona-dades)"}
inf = ["| id | estado | tipo | bytes | url |", "|---|---|---|---|---|"]
def baja(k, u, verify=True, lim=600_000):
    try:
        r = requests.get(u, headers=UA, timeout=120, verify=verify)
        b = r.content; t = r.headers.get("content-type", "")
        ext = "pdf" if "pdf" in t else "zip" if ("zip" in t or "octet" in t) else "txt"
        (S / f"{k}.{ext}").write_bytes(b[:lim])
        inf.append(f"| {k} | {r.status_code} | {t} | {len(b)} | {r.url} |")
        return r
    except Exception as e:
        inf.append(f"| {k} | ERR | {type(e).__name__}: {str(e)[:150]} | | {u} |")
G = "https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs?service=WFS&version=2.0.0"
BB = "41.60,1.70,42.52,3.35,urn:ogc:def:crs:EPSG::4326"
for tipus in ("carretera", "ferrocarril", "aglomeracion", "aeropuerto"):
    for ind in ("lden", "ln"):
        L = f"evaluacionambiental:mer_{tipus}_{ind}"
        baja(f"hits_{tipus}_{ind}", f"{G}&request=GetFeature&typeNames={L}&resultType=hits&bbox={BB}")
        baja(f"mostra_{tipus}_{ind}", f"{G}&request=GetFeature&typeNames={L}&count=3&bbox={BB}&outputFormat=application/json", lim=200_000)
    L = f"evaluacionambiental:ume_{tipus}"
    baja(f"ume_{tipus}", f"{G}&request=GetFeature&typeNames={L}&bbox={BB}&outputFormat=application/json", lim=3_000_000)
baja("describe", f"{G}&request=DescribeFeatureType&typeNames=evaluacionambiental:mer_carretera_lden,evaluacionambiental:ume_carretera,evaluacionambiental:mer_aglomeracion_lden")
baja("visor_soroll", "https://sig.gencat.cat/visors/soroll.html")
baja("visor_mca", "https://sig.gencat.cat/visors/capacitat_acustica.html")
MA = "https://mediambient.gencat.cat/ca/05_ambits_dactuacio/atmosfera/contaminacio_acustica/gestio_ambiental_del_soroll/"
baja("ma_mes", MA + "mapes-estrategics-plans-accio-soroll/")
baja("ma_mca", MA + "mapes_de_capacitat_acustica/")
baja("nota_100000", "https://govern.cat/salapremsa/notes-premsa/817865/catalunya-redueix-m-100000-persones-exposades-alts-nivells-soroll")
for k, u in {"sica_home": "https://sicaweb.cedex.es/", "sica_docs4": "https://sicaweb.cedex.es/docs/mapas/fase4/",
             "sica_ag": "https://sicaweb.cedex.es/docs/mapas/fase4/aglomeracion/Aglomeraci%c3%b3%20del%20Giron%c3%a8s/",
             "sica_dgi": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/",
             "sica_memo_dgi": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/C_DGI_17_Memoria.pdf",
             "sica_memo_age": "https://sicaweb.cedex.es/docs/mapas/fase4/carretera/RCE%20sin%20peaje%20al%20usuario%20en%20Girona/C_AGE_17_Memoria.pdf",
             "sica_par_ag": "https://sicaweb.cedex.es/docs/planes/Fase3/Aglomeraciones/Resumen_PAR_3F_Ag_Girones.pdf",
             "sica_par_car": "https://sicaweb.cedex.es/docs/planes/Fase4/Carreteras/Resumen_PAR_4F_CarreterasGirona.pdf"}.items():
    baja(k, u, verify=False, lim=8_000_000)
# Enllaços dels visors (js de configuració)
for k in ("visor_soroll", "visor_mca"):
    p = S / f"{k}.txt"
    if p.exists():
        for i, m in enumerate(sorted(set(re.findall(r'(?:src|href)="([^"]+\.(?:js|json))"', p.read_text(errors="ignore"))))[:15]):
            baja(f"{k}_js{i}", urllib.parse.urljoin("https://sig.gencat.cat/visors/", m), lim=400_000)
(S / "informe.md").write_text("\n".join(inf) + "\n")
print("\n".join(inf))
