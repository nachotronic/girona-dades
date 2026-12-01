"""Exploración de fuentes de mapas de ruido (temporal), ronda 5: WFS ATMOSFERA de la Generalitat."""
import pathlib, json
import requests
S = pathlib.Path("exploracion/soroll5"); S.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (girona-dades)"}
W = "https://sig.gencat.cat/ows/ATMOSFERA/wfs"
BB = "410000,4600000,535000,4720000,EPSG:25831"
CAPES = ["ATMOSFERA_SOROLL_C_LDEN17_22", "ATMOSFERA_SOROLL_CAR_LN17_22", "ATMOSFERA_SOROLL_MUNI_T_2023", "ATMOSFERA_SOROLL_MUNI_V_2023",
         "ATMOSFERA_SOROLL_MUNI_F_2023", "ATMOSFERA_SOROLL_MUNI_I_2023", "ATMOSFERA_SOROLL_MUNI_O_2023", "ATMOSFERA_SOROLL_MUNI_A_2023",
         "ATMOSFERA_MAPSOROLL_GRN2018", "ATMOSFERA_MAPA_SOROLL_2018", "ATMOSFERA_MES_MUNICIPAL_2018", "ATMOSFERA_MES_SUPRAMUN_2018",
         "ATMOSFERA_MCA_ZONES_ACUSTICA", "ATMOSFERA_MCA_ZONES_SOROLL", "ATMOSFERA_MCA_ZONES_CREIX", "ATMOSFERA_MCA_ZONES_ZEPQA",
         "ATMOSFERA_ESTATMUNI_MCA", "ATMOSFERA_ZONA_QUAL_ACUSTICA", "ATMOSFERA_AGLO_SOROLL_2022", "ATMOSFERA_SOROLL_LDEN_2012", "ATMOSFERA_SOR_VIARI_LDEN_2012"]
log = []
for c in CAPES:
    L = "ATMOSFERA:" + c
    try:
        h = requests.get(W, params={"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": L, "resultType": "hits", "bbox": BB}, headers=UA, timeout=180)
        import re
        n = re.search(r'numberMatched="([^"]+)"', h.text)
        d = requests.get(W, params={"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": L, "count": 4, "bbox": BB, "outputFormat": "application/json"}, headers=UA, timeout=180)
        try:
            j = d.json()
            for f in j.get("features", []):
                g = f.get("geometry") or {}
                f["geometry"] = {"type": g.get("type"), "n": len(json.dumps(g))}
            (S / f"{c}.json").write_text(json.dumps(j, ensure_ascii=False, indent=1)[:200000])
            props = j["features"][0]["properties"] if j.get("features") else {}
        except Exception as e:
            (S / f"{c}.txt").write_text(d.text[:20000]); props = f"no json {e}"
        log.append(f"{c}: hits={n and n.group(1)} {h.status_code} | {json.dumps(props, ensure_ascii=False)[:600]}")
    except Exception as e:
        log.append(f"{c}: ERR {e}")
(S / "log.txt").write_text("\n".join(log))
print("\n".join(log))
