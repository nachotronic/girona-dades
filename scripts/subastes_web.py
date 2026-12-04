"""Subastas de inmuebles del Portal de Subastas del BOE para la web: «La provincia».

Lee data/processed/subastes/subastes.csv (fuentes/subastes.py). El año es el de la referencia de la subasta
(SUB-JA-2019-...: año en que se publicó), que también tienen las canceladas.
construir() devuelve {"prov": {id: gráfico}, "resum": texto}; ids:
  sub_evol    subastas de inmuebles publicadas cada año
  sub_origen  quién subasta (juzgados, Agencia Tributaria, notarios, registradores...), últimos cinco años
"""
from __future__ import annotations

import datetime as dt
import pathlib

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
D = RAIZ / "data" / "processed" / "subastes"
ORIGEN = {"JA": "jud", "JV": "jud", "JC": "conc", "AT": "aeat", "SS": "ss", "NE": "not", "NV": "not", "NN": "not", "RC": "reg"}


def construir() -> dict:
    res = {"prov": {}, "resum": "sin datos"}
    f = D / "subastes.csv"
    if not f.exists():
        return res
    s = pd.read_csv(f, dtype=str)
    s["any"] = pd.to_numeric(s["id"].str.extract(r"SUB-\w\w-(\d{4})-")[0], errors="coerce")
    s["orig"] = s["id"].str[4:6].map(ORIGEN).fillna("alt")
    s["canc"] = s["estat"].fillna("").str.startswith("Cancel")
    s = s[s["any"].notna()]
    s["any"] = s["any"].astype(int)
    avui = dt.date.today()
    anys = [int(a) for a in sorted(s["any"].unique()) if a >= 2016]
    serie = [[str(a), str(a) + ("*" if a == avui.year else ""), int((s["any"] == a).sum())] for a in anys]
    res["prov"]["sub_evol"] = {"tipus": "linia", "u": "", "dec": 0, "zero": True, "noms": "sub", "series": {"gi": serie},
                               "abs": {"canc": round(100 * s["canc"].mean(), 1), "max": max(serie, key=lambda x: x[2])[:3:2],
                                       "any_actual": avui.year}}
    ult = [a for a in anys if a < avui.year][-5:]
    r = s[s["any"].isin(ult)]
    grups = []
    for k in ("jud", "aeat", "ss", "not", "reg", "conc", "alt"):
        n = int((r["orig"] == k).sum())
        if n:
            grups.append({"g": k, "c": f"sub:{k}", "gi": round(100 * n / len(r), 1), "n": n})
    grups.sort(key=lambda g: -g["gi"])
    res["prov"]["sub_origen"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "grups": grups, "nu": "subs",
                                 "abs": {"des": ult[0], "fins": ult[-1], "n": len(r)}}
    res["resum"] = f"subastas de inmuebles: {len(s)} ({anys[0]}–{anys[-1]}), {serie[-2][2] if len(serie) > 1 else '-'} en {serie[-2][0] if len(serie) > 1 else '-'}"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, x in r["prov"].items():
        print(k, json.dumps(x, ensure_ascii=False)[:800])
