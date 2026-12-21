"""Exploración temporal: fuentes que fallan (dic-2026)."""
import io, json, pathlib, re, sys
sys.path.insert(0, ".")
import requests
from fuentes.comun import get
O = pathlib.Path("exploracion/tmp"); O.mkdir(parents=True, exist_ok=True)
out = []
def p(*a):
    out.append(" ".join(str(x) for x in a)); print(*a, flush=True)
S = "https://analisi.transparenciacatalunya.cat"
for ident, q in [("2b4s-skfm", "autoconsum"), ("8aaj-ypcb", "indicadors territorials observatori"),
                 ("yqwd-vj5e", "metadades estacions meteorològiques"), ("dtpq-6fvw", "àrea bàsica policial municipi")]:
    try:
        r = requests.get(f"{S}/api/views/{ident}.json", timeout=60)
        p("##", ident, r.status_code, r.text[:400].replace("\n", " "))
    except Exception as e:
        p("##", ident, "ERR", e)
    for qq in (q, ident):
        try:
            r = requests.get(f"{S}/api/catalog/v1", params={"q": qq, "limit": 15}, timeout=60)
            for x in r.json().get("results", []):
                res = x["resource"]
                p("   cat", qq, "|", res["id"], "|", res["name"], "|", res.get("updatedAt"), "|", x.get("link"))
        except Exception as e:
            p("   cat ERR", qq, e)
# INE 73035
API = "https://servicios.ine.es/wstempus/js/ES"
for n in (400, 100, 40, 10):
    try:
        js = requests.get(f"{API}/DATOS_TABLA/73035?nult={n}", timeout=300).json()
        p("## INE 73035 nult", n, type(js).__name__, (len(js) if isinstance(js, list) else json.dumps(js)[:300]))
    except Exception as e:
        p("## INE 73035 nult", n, "ERR", e)
# SISLE
SAN = "https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/"
for pag in ("ListaEsperaInfAntCCAA.htm", "listaEspera.htm"):
    try:
        r = requests.get(SAN + pag, timeout=60, allow_redirects=True)
        p("## SISLE", pag, r.status_code, r.url)
        (O / ("sisle_" + pag)).write_text(r.text[:200000], encoding="utf-8")
        p("   pdfs:", re.findall(r'href="([^"]+\.pdf)"', r.text, flags=re.I)[:40])
    except Exception as e:
        p("## SISLE", pag, "ERR", e)
for u in ("https://www.sanidad.gob.es/areas/sistemaInformacionSanitaria/listaEspera/home.htm",
          "https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/docs/",
          "https://www.sanidad.gob.es/estadisticas/sisle.htm"):
    try:
        r = requests.get(u, timeout=60); p("## SAN", u, r.status_code, r.url)
        p("   pdfs:", re.findall(r'href="([^"]+\.pdf)"', r.text, flags=re.I)[:40]); p("   htm:", [h for h in re.findall(r'href="([^"]+)"', r.text) if "spera" in h][:30])
    except Exception as e:
        p("## SAN", u, "ERR", e)
# Seg Social CNAE
try:
    from fuentes import afiliats_ss as a
    ls = a._enllacos(a.PAG_CNAE, r"(?i)\.xlsx?|MUNCNAE")
    p("## SS cnae links", ls[:6])
    import pandas as pd
    d = pd.read_excel(io.BytesIO(get(ls[0], timeout=300).content), dtype=str, nrows=8)
    p("   cols:", list(d.columns)); p(d.head(5).to_string()[:1500])
    d2 = pd.read_excel(io.BytesIO(get(ls[0], timeout=300).content), dtype=str, header=None, nrows=8)
    p(d2.to_string()[:1500])
except Exception as e:
    import traceback; p("## SS ERR", traceback.format_exc()[-800:])
(O / "informe.txt").write_text("\n".join(out), encoding="utf-8")
