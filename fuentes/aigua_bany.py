"""Qualitat de les aigües de bany: platges i zones de bany interior de la província (Agència Catalana de l'Aigua).

L'ACA controla cada temporada (de juny a setembre) totes les zones de bany oficials de Catalunya amb mostres
quinzenals d'Escherichia coli i enterococs intestinals, i en acabar la temporada les classifica (excel·lent,
bona, suficient, insuficient) amb els resultats de les quatre últimes temporades (Directiva 2006/7/CE).
Ho publica a PlatgesCat (https://platgescat.aca.gencat.cat/platgescat/), que llegeix la seva pròpia API
pública; la clau d'accés pública és la que la mateixa web carrega a assets/env.js (es llegeix d'allà cada vegada).

  front/ca                 totes les zones de bany: id, nom, municipi, costa, coordenades
  playadetalle/{id}/ca     punts de mostreig, resultats analítics des del 2022 i classificació anual des del 2008

Escriu a data/processed/aigua_bany/:
  zones.csv           id, codi ACA, nom, municipi, ine (només província de Girona), tipus (mar/interior), costa, lat, lon,
                      des_de (any des que es controla), risc_pluja (risc d'alteració per pluges segons el perfil de l'ACA)
  classificacio.csv   id, any, classe (E excel·lent, B bona, S suficient, I insuficient), de totes les zones de Catalunya
  mostres.csv         id, punt, data, ec, ef (NMP/100 ml), qualitat (E excel·lent, B bona, A alteració), estat (codi ACA)
  detall_mostra.json  la resposta d'una zona, per revisar l'estructura si l'ACA la canvia
"""
from __future__ import annotations

import json
import re
import time

import pandas as pd

from .ambito import en_ambito, es_del_ambito
from .comun import PROC, carpeta, get, normaliza

WEB = "https://platgescat.aca.gencat.cat/platgescat/"
API = "https://platgescat.aca.gencat.cat/api/public/"
FORA = "fora"


def _token() -> str:
    t = get(WEB + "assets/env.js", timeout=60).text
    m = re.search(r"PUBLIC_API_TOKEN['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]", t)
    if not m:
        raise RuntimeError("no trobo la clau pública a env.js")
    return m.group(1)


def _api(ruta: str, tok: str):
    r = get(API + ruta, headers={"api-token": tok, "Accept": "application/json", "Referer": WEB}, timeout=120, reintentos=4)
    return r.json()


CLASSES = {"excel": "E", "bona": "B", "bueno": "B", "buena": "B", "sufic": "S", "insuf": "I", "mala": "I"}


def _classe(v) -> str | None:
    if v is None:
        return None
    s = normaliza(str(v))
    for k, c in CLASSES.items():
        if k in s:
            return c
    m = re.search(r"_(?:cm|ca|cl|q)_?(\d)_?", s)
    return None if not m else {"3": "E", "2": "B", "1": "S", "0": "I"}.get(m.group(1))


def _qualitat(cs, estat) -> str | None:
    try:
        n = int(cs)
    except (TypeError, ValueError):
        return None
    return "E" if n >= 9 else "B" if n == 8 else "A"


def _classificacions(p: dict) -> dict[int, str]:
    """Busca dins el detall la classificació anual (any → classe), sigui quina sigui la clau que la porta."""
    out: dict[int, str] = {}

    def mira(x):
        if isinstance(x, dict):
            any_ = next((x[k] for k in ("anyo", "any", "anio", "year", "temporada") if k in x), None)
            cls = next((x[k] for k in x if re.search(r"calif|clasif|classif|qualif|calidad_?anual|valor", k, re.I) and isinstance(x[k], str)), None)
            if any_ is not None and cls is not None and "ec" not in x and "ef" not in x:
                c = _classe(cls)
                try:
                    a = int(str(any_)[:4])
                except ValueError:
                    a = None
                if c and a:
                    out[a] = c
            for v in x.values():
                mira(v)
        elif isinstance(x, list):
            for v in x:
                mira(v)
    for k, v in p.items():
        if k not in ("tablaAnalisis",):
            mira(v)
    return out


def ejecutar() -> str:
    d = carpeta("aigua_bany")
    tok = _token()
    front = _api("front/ca", tok)
    pl = front.get("playas") if isinstance(front, dict) else front
    t = pd.read_csv(PROC / "territorio" / "municipios.csv", dtype=str) if (PROC / "territorio" / "municipios.csv").exists() else None
    ine_nom = {}
    if t is not None:
        ine_nom = {normaliza(n): str(i).zfill(5) for i, n in zip(t["codi_ine"], t["nom"])}
    zones, classif, mostres, errors = [], [], [], 0
    mostra_desada = False
    for p in pl:
        pid = p.get("id")
        try:
            det = _api(f"playadetalle/{pid}/ca", tok)
        except Exception:  # noqa: BLE001 - una zona que falla no atura la resta
            errors += 1
            continue
        it = (det.get("items") or {}).get("playa") or {}
        punts = it.get("coordenadasPC") or []
        codi = punts[0]["id"][:-1] if punts and punts[0].get("id") else None
        ine = codi[:5] if codi and es_del_ambito(codi[:5]) else None
        if not ine and str(p.get("municipio") or ""):
            ine = ine_nom.get(normaliza(p["municipio"]))
        costa = str(p.get("costa") or "")
        zones.append({"id": pid, "codi": codi, "nom": p.get("nombre"), "municipi": p.get("municipio"), "ine": ine,
                      "tipus": "interior" if "interior" in normaliza(costa) else "mar", "costa": costa,
                      "lat": p.get("latitud"), "lon": p.get("longitud"), "des_de": it.get("calidadcontroladadesde"),
                      "risc_pluja": (it.get("caracteristicasAmbientales") or {}).get("riesgoalteracioncalidadporlluvias")})
        cl = {}
        for x in it.get("tablaValoracionPlaya") or []:
            k = _classe(x.get("traduccion"))
            if k and x.get("anyo"):
                cl[int(x["anyo"])] = k
        if not cl:
            cl = _classificacions(it)
        for a, c in sorted(cl.items()):
            classif.append({"id": pid, "any": a, "classe": c})
        if ine and es_del_ambito(ine):
            for bloc in (it.get("tablaAnalisis") or []) + (it.get("tablaAnalisisTemporadaCurso") or []):
                for r in bloc.get("datos") or []:
                    mostres.append({"id": pid, "punt": r.get("id_punto"), "data": str(r.get("fechadato") or "")[:10],
                                    "ec": r.get("ec"), "ef": r.get("ef"), "qualitat": _qualitat(r.get("calidadsanitaria"), r.get("codigoestado")),
                                    "estat": r.get("codigoestado")})
            if not mostra_desada:
                det2 = json.loads(json.dumps(det))
                for bloc in ((det2.get("items") or {}).get("playa") or {}).get("tablaAnalisis") or []:
                    bloc["datos"] = (bloc.get("datos") or [])[:3]
                (d / "detall_mostra.json").write_text(json.dumps(det2, ensure_ascii=False, indent=1), encoding="utf-8")
                mostra_desada = True
        time.sleep(0.3)
    z = pd.DataFrame(zones)
    z.to_csv(d / "zones.csv", index=False)
    c = pd.DataFrame(classif, columns=["id", "any", "classe"])
    c.to_csv(d / "classificacio.csv", index=False)
    m = pd.DataFrame(mostres, columns=["id", "punt", "data", "ec", "ef", "qualitat", "estat"])
    m.to_csv(d / "mostres.csv", index=False)
    gi = z[z["ine"].notna() & en_ambito(z["ine"].fillna("xx"))]
    anys = sorted(c["any"].unique()) if len(c) else []
    res = (f"{len(z)} zones de bany a Catalunya, {len(gi)} a l'àmbit ({(gi['tipus'] == 'interior').sum()} interiors); "
           f"classificació {anys[0] if anys else '–'}-{anys[-1] if anys else '–'} ({len(c)} files); {len(m)} mostres a l'àmbit")
    if errors:
        res += f"; ERROR en {errors} zones"
    if not len(c):
        res += "; ERROR: no trobo la classificació anual al detall"
    return res
