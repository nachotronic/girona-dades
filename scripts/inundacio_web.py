"""Riesgo de inundación para la web (fuente inundacio: zonas inundables de la ACA × viviendas del Catastro).

construir(municipios, sortida) devuelve un dict con:
  mun    {ine: {viv, v10, v100, v500, zfp, geo, glo, plu, p10, p100, p500, pzfp, a100}}
  sec    {cusec: {"inu_p100": .., "inu_v100": .., ...}}
  com    {comarca: {"inu_p100": .., ...}}
  refs   {"inu_p100": {"gi": ..}, ...}
  prov   gráficos de la sección Medi ambient
  xifres cifras de cabecera
y copia las zonas (T10, T100, T500) a web/datos/inundacio.geojson para el mapa.
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.comun import normaliza  # noqa: E402

D = RAIZ / "data" / "processed" / "inundacio"
# Viviendas por zona: clave web -> columna
VIV = {"v10": "viv_t10", "v100": "viv_t100", "v500": "viv_t500", "zfp": "viv_zfp", "geo": "viv_geo", "glo": "viv_gloria", "plu": "viv_pluv"}
# Indicadores de sección (prefijo inu_)
SEC = ("p10", "p100", "p500", "v100", "zfp", "a100")


def _nom(n: str) -> str:
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _pct(a, b, d=1):
    return _r(100 * a / b, d) if b else None


def _fila(r) -> dict:
    viv = int(r["viv"])
    o = {"viv": viv, **{k: int(r[c]) for k, c in VIV.items() if c in r}}
    o.update({"p10": _pct(o["v10"], viv), "p100": _pct(o["v100"], viv), "p500": _pct(o["v500"], viv), "pzfp": _pct(o["zfp"], viv),
              "a100": _pct(r["ha_t100"], r["ha"]), "a500": _pct(r["ha_t500"], r["ha"])})
    return o


def construir(municipios, sortida: pathlib.Path | None = None) -> dict:
    res = {"mun": {}, "sec": {}, "com": {}, "refs": {}, "prov": {}, "xifres": {}, "resum": "sin datos"}
    fm, fs = D / "municipis.csv", D / "seccions.csv"
    if not fm.exists() or not fs.exists():
        return res
    m = pd.read_csv(fm, dtype={"ine": str})
    s = pd.read_csv(fs, dtype={"cusec": str, "ine": str})
    if not len(m) or m["viv_t500"].sum() == 0:
        return res
    noms = {x["ine"]: _nom(x["nom"]) for x in municipios}
    comarca = {x["ine"]: x["comarca"] for x in municipios}
    m = m[m["ine"].isin(noms)]
    for _, r in m.iterrows():
        res["mun"][r["ine"]] = _fila(r)
    for _, r in s.iterrows():
        o = _fila(r)
        res["sec"][r["cusec"]] = {"inu_" + k: o[k] for k in SEC}
    # Comarcas (solo la parte de la provincia)
    m["comarca"] = m["ine"].map(comarca)
    for c, g in m.groupby("comarca"):
        o = _fila(g.drop(columns=["ine", "comarca"]).sum())
        res["com"][c] = {"inu_" + k: o[k] for k in ("p10", "p100", "p500", "v100", "zfp", "glo", "a100") if k in o}
    tot = _fila(m.drop(columns=["ine", "comarca"]).sum())
    res["refs"] = {"inu_" + k: {"gi": tot[k]} for k in ("p10", "p100", "p500", "pzfp", "a100")}

    mun = pd.DataFrame([{"ine": i, **v} for i, v in res["mun"].items()])
    # Gráfico: municipios con más viviendas en zona inundable (100 años)
    top = mun.sort_values("v100", ascending=False).head(15)
    res["prov"]["inu_munis"] = {"tipus": "barres", "u": "", "dec": 0, "noms": "inu_t", "claus": ["gi", "cat", "esp"],
                                "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": r["v10"], "cat": r["v100"], "esp": r["v500"]} for _, r in top.iterrows()]}
    # Gráfico: % de las viviendas en zona inundable (100 años), municipios con al menos 200 viviendas
    pc = mun[mun["viv"] >= 200].sort_values("p100", ascending=False).head(15)
    res["prov"]["inu_pct"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": "inu_p", "claus": ["gi"],
                              "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": r["p100"]} for _, r in pc.iterrows()]}
    # Gráfico: viviendas en zona inundable por cuenca (áreas de riesgo potencial significativo)
    fa = D / "arpsi.csv"
    if fa.exists():
        a = pd.read_csv(fa)
        fl = a[a["tipus"] == "fluvial"].copy()
        if len(fl) and "viv_t100" in fl.columns:
            fl = fl.sort_values("viv_t500", ascending=False)
            fl = fl[fl["viv_t500"] > 0]
            res["prov"]["inu_conques"] = {"tipus": "barres", "u": "", "dec": 0, "noms": "inu_t", "claus": ["gi", "cat", "esp"],
                                          "grups": [{"g": r["nom"], "c": f"arpsi:{r['arpsi']}", "gi": int(r["viv_t10"]), "cat": int(r["viv_t100"]), "esp": int(r["viv_t500"])} for _, r in fl.iterrows()]}
        pl = a[a["tipus"] == "pluvial"]
        res["xifres"]["pluv"] = [{"nom": r["nom"], "viv": int(r["viv"])} for _, r in pl.sort_values("viv", ascending=False).iterrows()]
    # Gráfico: episodios y daños (municipios de la provincia en la capa de inundaciones históricas)
    fh = D / "historiques.csv"
    if fh.exists():
        h = pd.read_csv(fh)
        clau = {normaliza(v): k for k, v in noms.items()}
        h["ine"] = h["municipi"].map(lambda x: clau.get(normaliza(x)))
        h = h[h["ine"].notna()].copy()
        h["dany"] = h["dany_05_17"].fillna(0) + h["dany_18_23"].fillna(0)
        h = h.sort_values("dany", ascending=False)
        if len(h):
            res["prov"]["inu_danys"] = {"tipus": "barres", "u": "M", "dec": 1, "noms": "inu_d", "claus": ["gi", "cat"],
                                        "grups": [{"g": noms[r["ine"]], "c": f"ine:{r['ine']}", "gi": _r(r["dany_05_17"] / 1e6, 2), "cat": _r(r["dany_18_23"] / 1e6, 2)} for _, r in h.iterrows()]}
            for _, r in h.iterrows():
                res["mun"][r["ine"]]["hist"] = [int(float(r["ep_05_17"] or 0)), int(float(r["ep_18_23"] or 0)), _r(r["dany_05_17"], 0), _r(r["dany_18_23"], 0)]
    # Cifras de cabecera
    mx = mun.loc[mun["v100"].idxmax()]
    pc1 = pc.iloc[0] if len(pc) else None
    res["xifres"].update({
        "viv": tot["viv"], "v10": tot["v10"], "v100": tot["v100"], "v500": tot["v500"], "zfp": tot["zfp"], "glo": tot["glo"], "plu": tot["plu"],
        "p10": tot["p10"], "p100": tot["p100"], "p500": tot["p500"], "a100": tot["a100"],
        "n_mun": int((mun["v100"] > 0).sum()), "max": [noms[mx["ine"]], int(mx["v100"]), mx["p100"]],
        **({"pmax": [noms[pc1["ine"]], pc1["p100"]]} if pc1 is not None else {}),
    })
    if sortida is not None and (D / "zones_web.geojson").exists():
        (sortida / "inundacio.geojson").write_bytes((D / "zones_web.geojson").read_bytes())
    res["resum"] = f"{len(res['mun'])} municipios, {len(res['sec'])} secciones; {tot['v100']} viviendas en zona inundable de 100 años ({tot['p100']} %)"
    return res


if __name__ == "__main__":
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False)[:1500])
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False), json.dumps(r["com"], ensure_ascii=False)[:600])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:600])
