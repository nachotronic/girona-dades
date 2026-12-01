"""Exploración de fuentes de mapas de ruido (temporal), ronda 4: API de SICA fase 4."""
import pathlib, re, urllib.parse, json
import requests, urllib3
urllib3.disable_warnings()
S = pathlib.Path("exploracion/soroll4"); S.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (girona-dades)"}
log = []
def g(k, u, lim=2_000_000):
    try:
        r = requests.get(u, headers=UA, timeout=120, verify=False)
        (S / f"{k}.txt").write_bytes(r.content[:lim]); log.append(f"GET {k} {r.status_code} {len(r.content)} {r.url}")
        return r
    except Exception as e:
        log.append(f"GET {k} ERR {e}")
for k, u in {"geo4": "https://sicaweb.miteco.gob.es/datos-geoespaciales/4a-fase/pendiente", "geo4b": "https://sicaweb.miteco.gob.es/datos-geoespaciales/4a-fase/",
             "geo3": "https://sicaweb.miteco.gob.es/datos-geoespaciales/3a-fase/", "geo": "https://sicaweb.miteco.gob.es/datos-geoespaciales/"}.items():
    g(k, u)
for p in list(S.glob("geo*.txt")):
    for m in sorted(set(re.findall(r'href="([^"]+)"', p.read_text(errors="ignore")))):
        if re.search(r'gpkg|zip|datos-geo|descarga|Giron|giron', m, re.I):
            log.append(f"  enlace {p.stem}: {m}")
API = "https://gestionsica.miteco.gob.es/api/v1"
res = {}
for fase in (4, 3):
    H = {**UA, "fase": str(fase)}
    def api(path, params=None):
        try:
            r = (requests.post(API + path, json=params, headers=H, timeout=120, verify=False) if params is not None
                 else requests.get(API + path, headers=H, timeout=120, verify=False))
            log.append(f"API f{fase} {path} {json.dumps(params, ensure_ascii=False)[:150]} -> {r.status_code} {len(r.content)}")
            return r.json()
        except Exception as e:
            log.append(f"API f{fase} {path} ERR {e}"); return None
    tm = api("/tipo/mapa"); tc = api("/tipo/consulta")
    res[f"f{fase}_tipos"] = [tm, tc]
    if not tm:
        continue
    for mapa in tm:
        for cons in (tc or [1, 2]):
            cv = cons if not isinstance(cons, dict) else cons.get("id", cons)
            noms = api("/buscar/nombre", {"mapa": mapa, "consulta": cv})
            res[f"f{fase}_{mapa}_{cv}_noms"] = noms
            for n in (noms or []):
                txt = json.dumps(n, ensure_ascii=False)
                if not re.search(r"Giron|Catalu|Generalitat|Estado|AGE|Figueres|Blanes|Lloret|Olot|ADIF|Adif|Ministerio|Transportes", txt):
                    continue
                nid = n.get("id") if isinstance(n, dict) else n
                est = api("/buscar/" + ("institucion" if str(cv) == "1" else "fuente"), {"mapa": mapa, "consulta": cv, "id": nid})
                res[f"f{fase}_{mapa}_{cv}_{nid}_est"] = est
                for e in (est or [])[:40]:
                    eid = e.get("id") if isinstance(e, dict) else e
                    te = json.dumps(e, ensure_ascii=False)
                    if fase == 3 and not re.search(r"Giron|17", te):
                        continue
                    umes = api("/buscar/estudio", {"mapa": mapa, "consulta": cv, "estudio": eid, "id": nid})
                    res[f"f{fase}_{mapa}_{cv}_{nid}_{eid}_umes"] = umes
                    if re.search(r"Giron|_17|Diputaci", te + json.dumps(umes, ensure_ascii=False)[:3000]):
                        for u in (umes or [])[:3]:
                            uid = u.get("id") if isinstance(u, dict) else u
                            res[f"f{fase}_ume_{uid}"] = api("/buscar/ume", {"ume": uid})
    for mapa in tm:
        d = api("/mapa/cargar", {"mapa": mapa})
        res[f"f{fase}_mapa_{mapa}_n"] = len(d) if isinstance(d, list) else d
        if isinstance(d, list):
            (S / f"f{fase}_mapa_{mapa}.json").write_text(json.dumps(d[:3000], ensure_ascii=False)[:3_000_000])
(S / "api.json").write_text(json.dumps(res, ensure_ascii=False, indent=1)[:20_000_000])
(S / "log.txt").write_text("\n".join(log))
print("\n".join(log[-80:]))
