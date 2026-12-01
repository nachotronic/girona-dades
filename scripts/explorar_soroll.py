"""Exploración de fuentes de mapas de ruido (temporal), ronda 3."""
import pathlib, re, urllib.parse, json
import requests, urllib3
urllib3.disable_warnings()
S = pathlib.Path("exploracion/soroll3"); S.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (girona-dades)"}
inf = ["| id | estado | tipo | bytes | url |", "|---|---|---|---|---|"]
def baja(k, u, verify=True, lim=600_000, guarda=True):
    try:
        r = requests.get(u, headers=UA, timeout=120, verify=verify)
        b = r.content; t = r.headers.get("content-type", "")
        ext = "pdf" if "pdf" in t else "zip" if ("zip" in t or "octet" in t) else "txt"
        if guarda:
            (S / f"{k}.{ext}").write_bytes(b[:lim])
        inf.append(f"| {k} | {r.status_code} | {t} | {len(b)} | {r.url} |")
        return r
    except Exception as e:
        inf.append(f"| {k} | ERR | {type(e).__name__}: {str(e)[:150]} | | {u} |")
SI = "https://sicaweb.miteco.gob.es/"
for k, u in {"sica_pobl": SI + "poblacion-expuesta/", "sica_f4": SI + "consulta-de-mapas-de-rudio/4a-fase/",
             "sica_f3": SI + "consulta-de-mapas-de-rudio/3a-fase/", "sica_docu": SI + "documentacion/", "sica_mapas": SI + "los-mapas-de-ruido/",
             "sica_wpjson": SI + "wp-json/wp/v2/pages?per_page=100&_fields=id,link,title"}.items():
    r = baja(k, u, verify=False, lim=3_000_000)
# Enlaces de esas páginas que parezcan datos (xls, csv, zip, json, arcgis, wms)
enl = set()
for p in S.glob("sica_*.txt"):
    for m in re.findall(r'(?:href|src|data-src|url)=["\']([^"\']+)["\']', p.read_text(errors="ignore")):
        if re.search(r'\.(xlsx?|csv|zip|json|kmz?)(\?|$)|arcgis|wms|wfs|geoserver|mapserver|visor|girona|Girona|Giron', m, re.I):
            enl.add(urllib.parse.urljoin(SI, m))
(S / "enllacos.txt").write_text("\n".join(sorted(enl)))
for i, u in enumerate(sorted(e for e in enl if re.search(r'\.(xlsx?|csv)(\?|$)', e, re.I))[:12]):
    baja(f"sica_dat{i}", u, verify=False, lim=5_000_000)
# Visor Hipermapa de la Generalitat: buscar configuraciones y servicios de ruido en el JS
r = baja("hm_main", "https://sig.gencat.cat/visorHipermapa/static/js/main.f2b5943c.js", guarda=False)
if r is not None and r.ok:
    js = r.text
    trozos = []
    for pat in (r'soroll', r'acustic', r'config[^"\']{0,40}\.json', r'https?://[^"\'\s]+(?:ows|wms|wfs|api|config)[^"\'\s]*'):
        for m in re.finditer(pat, js, re.I):
            trozos.append(js[max(0, m.start() - 200): m.end() + 200].replace("\n", " "))
    (S / "hm_trozos.txt").write_text("\n----\n".join(trozos[:400]))
    urls = sorted(set(re.findall(r'https?://[^"\'\s\)]+', js)))
    (S / "hm_urls.txt").write_text("\n".join(urls))
for k, u in {"hm_cfg1": "https://sig.gencat.cat/visorHipermapa/config/soroll.json", "hm_cfg2": "https://sig.gencat.cat/visors/soroll.json",
             "hm_cfg3": "https://sig.gencat.cat/visorHipermapa/configs/soroll.json"}.items():
    baja(k, u)
(S / "informe.md").write_text("\n".join(inf) + "\n")
print("\n".join(inf))
