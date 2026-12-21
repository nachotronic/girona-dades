"""Exploración temporal: fuentes que fallan (dic-2026), 2.ª ronda."""
import json, pathlib, re
import requests
O = pathlib.Path("exploracion/tmp"); O.mkdir(parents=True, exist_ok=True)
out = []
def p(*a):
    out.append(" ".join(str(x) for x in a)); print(*a, flush=True)
S = "https://analisi.transparenciacatalunya.cat"
for ident in ("8aaj-ypcb", "yqwd-vj5e", "dtpq-6fvw", "2b4s-skfm", "arbg-m6sq", "nex3-7nnw"):
    for u in (f"{S}/api/views/{ident}/rows.csv?accessType=DOWNLOAD", f"{S}/resource/{ident}.csv?$limit=3"):
        try:
            r = requests.get(u, timeout=120)
            p("##", ident, r.status_code, u.split("/")[-1][:40], "|", r.text[:500].replace("\n", " ⏎ "))
        except Exception as e:
            p("##", ident, "ERR", e)
    try:
        cols = requests.get(f"{S}/api/views/{ident}.json", timeout=60).json().get("columns", [])
        p("   cols:", [(c["name"], c["fieldName"]) for c in cols][:40])
    except Exception as e:
        p("   cols ERR", e)
for q in ("autoconsum", "instal·lacions d'autoconsum", "registre autoconsum", "fotovoltaica"):
    r = requests.get(f"{S}/api/catalog/v1", params={"q": q, "limit": 10}, timeout=60)
    for x in r.json().get("results", []):
        p("   cat", q, "|", x["resource"]["id"], "|", x["resource"]["name"], "|", x["resource"].get("updatedAt"))
B = "https://www.sanidad.gob.es"
for u in ("/estadEstudios/sistInfSanit/atHospitalaria/sisle/home.htm", "/ca/estadEstudios/sistInfSanit/atHospitalaria/sisle/home.htm",
          "/estadEstudios/estadisticas/inforRecopilaciones/listaEspera.htm", "/ca/estadEstudios/estadisticas/inforRecopilaciones/listaEspera.htm",
          "/estadEstudios/estadisticas/inforRecopilaciones/docs/Datos_ccaa_jun2026_.pdf", "/estadEstudios/estadisticas/inforRecopilaciones/docs/Datos_ccaa_dic2025.pdf"):
    for h in ({}, {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}):
        try:
            r = requests.get(B + u, timeout=60, headers=h)
            p("## SAN", u, "UA" if h else "-", r.status_code, r.url, r.headers.get("content-type"), len(r.content))
            if r.ok and "html" in r.headers.get("content-type", ""):
                p("   pdfs:", re.findall(r'href="([^"]+\.pdf)"', r.text, flags=re.I)[:60])
                p("   htm:", sorted({x for x in re.findall(r'href="([^"]+\.htm)"', r.text) if re.search("(?i)sisle|espera", x)})[:30])
        except Exception as e:
            p("## SAN", u, "ERR", e)
(O / "informe.txt").write_text("\n".join(out), encoding="utf-8")
