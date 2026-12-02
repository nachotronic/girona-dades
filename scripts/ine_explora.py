"""Exploración temporal: tablas de operaciones del INE (se borra antes del PR)."""
import json, pathlib, sys, requests
API = "https://servicios.ine.es/wstempus/js/ES"
out = pathlib.Path("exploracion/ine"); out.mkdir(parents=True, exist_ok=True)
ops = sys.argv[1].split(",")
res = {}
for op in ops:
    try:
        t = requests.get(f"{API}/TABLAS_OPERACION/{op}", timeout=120).json()
        res[op] = [[x.get("Id"), x.get("Nombre"), x.get("Ultima_Modificacion")] for x in t]
    except Exception as e:
        res[op] = str(e)
(out / "tablas.json").write_text(json.dumps(res, ensure_ascii=False, indent=0))
# segunda parte: muestras de tablas concretas (argumento 2): primera serie y nº de series con Girona
if len(sys.argv) > 2:
    m = {}
    for t in sys.argv[2].split(","):
        try:
            d = requests.get(f"{API}/DATOS_TABLA/{t}?nult=1", timeout=300).json()
            noms = [s.get("Nombre") for s in d]
            m[t] = {"n": len(noms), "ej": noms[:6], "girona": [n for n in noms if "Girona" in n or "Gerona" in n][:40],
                    "ult": d[0].get("Data", [{}])[-1] if d and d[0].get("Data") else None}
        except Exception as e:
            m[t] = str(e)
    (out / "muestras.json").write_text(json.dumps(m, ensure_ascii=False, indent=1))
