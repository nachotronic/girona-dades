"""Exploración de fuentes de mapas de ruido (temporal), ronda 6: SICA carreteras del Estado y ferrocarril en Girona."""
import pathlib, json, re, io
import requests, urllib3
urllib3.disable_warnings()
S = pathlib.Path("exploracion/soroll6"); S.mkdir(parents=True, exist_ok=True)
API = "https://gestionsica.miteco.gob.es/api/v1"
H = {"User-Agent": "Mozilla/5.0 (girona-dades)", "fase": "4"}
out = {}
def api(path, params=None):
    r = (requests.post(API + path, json=params, headers=H, timeout=300, verify=False) if params is not None else requests.get(API + path, headers=H, timeout=300, verify=False))
    try:
        return r.json()
    except Exception:
        return None
for mapa, inst in (("Carretera", 905), ("Ferrocarril", 915), ("Ferrocarril", 936), ("Ferrocarril", 937)):
    est = api("/buscar/institucion", {"mapa": mapa, "consulta": "1", "id": inst})
    out[f"{mapa}_{inst}_est"] = est
    for e in est or []:
        um = api("/buscar/estudio", {"mapa": mapa, "consulta": "1", "estudio": e["id"], "id": inst})
        out[f"{mapa}_{inst}_{e['id']}_umes"] = um
        if re.search(r"Giron", e["nombre"]) and um:
            out[f"{mapa}_{inst}_{e['id']}_ume0"] = api("/buscar/ume", {"ume": um[0]["id"]})
(S / "out0.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
car = None
for _ in range(3):
    car = api("/mapa/cargar", {"mapa": "Carretera"})
    if car: break
car = car or []
ids = set()
for k, v in out.items():
    if k.endswith("_umes") and v:
        for u in v: ids.add(u["id"])
sel = [x for x in car if x.get("ume", {}).get("id") in ids]
out["car_mostra"] = [{k: (v if k != "GPolyline_points" else (v or "")[:80]) for k, v in x.items()} for x in sel[:5]]
out["car_keys"] = list(car[0].keys()) if car else None
out["car_n_sel"] = len(sel)
fer = api("/mapa/cargar", {"mapa": "Ferrocarril"}) or []
out["fer_mostra"] = [{k: (v if k not in ("GPolyline_points", "geoJson") else str(v)[:120]) for k, v in x.items()} for x in fer[:3]]
(S / "out.json").write_text(json.dumps(out, ensure_ascii=False, indent=1)[:5_000_000])
# Memoria de carreteras del Estado en Girona
r = requests.get("https://sicaweb.miteco.gob.es/docs/mapas/fase4/carretera/RCE%20sin%20peaje%20al%20usuario%20en%20Girona/C_AGE_17_Memoria.pdf", headers=H, timeout=600, verify=False)
import pypdf
t = "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(r.content)).pages)
(S / "memo_age.txt").write_text(t)
print(len(t), out.get("car_n_sel"))
