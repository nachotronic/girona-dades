"""Profesionales sanitarios colegiados por provincia (INE, Estadística de Profesionales Sanitarios Colegiados).

INE, operación EPS (IOE 30416), anual a 31 de diciembre. Cada año el INE publica tablas nuevas (con otro número),
así que se buscan en el índice de INEbase: «Resultados por comunidad autónoma y provincia de colegiación» de cada
año (el año en curso y «Años anteriores», 2018-) → una carpeta por profesión → la tabla «Nº de <profesión> por
Comunidades, Ciudades autónomas y Provincias de colegiación, situación laboral y sexo». Se leen los totales
(ambos sexos) de colegiados y de colegiados no jubilados.

Población: INE, Estadística Continua de Población, tabla 56945 (por provincia, a 1 de enero). Los colegiados a 31 de
diciembre del año A se comparan con la población a 1 de enero de A + 1 (si aún no está, la de A).

Salida data/processed/colegiats/colegiats.csv: any, prov (código INE de 2 cifras; «esp» = total nacional), prof
(med, inf, far, den), tot (colegiados), act (no jubilados), pob.
"""
from __future__ import annotations

import html
import re

import pandas as pd

from .ambito import PROVINCIAS
from .comun import carpeta, get, normaliza

INE = "https://servicios.ine.es/wstempus/js/ES"
INDEX = "https://www.ine.es/dynt3/inebase/index.htm"
OPERACIO = "https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736176781&menu=resultados&idp=1254735573175"
# Carpeta del año en curso (si no se encuentra en la página de la operación)
PADRE_ACTUAL = 13600
PROFS = {"med": "Médicos", "inf": "Enfermeros", "far": "Farmacéuticos", "den": "Dentistas"}

ZONES = {"total": "esp", "total nacional": "esp", "nacional total": "esp"}
for _c, _p in PROVINCIAS.items():
    for _n in [_p["nom"], *_p["nom"].split("/"), *_p.get("alt", [])]:
        ZONES[normaliza(_n)] = _c


def _zona(nom: str) -> str | None:
    t = re.sub(r"^\d+\s+", "", str(nom).strip())
    # Comunidades uniprovinciales: «Madrid, Comunidad de», «Asturias, Principado de», «Murcia, Región de»…
    t = re.sub(r",\s*(Comunidad Foral de|Comunidad de|Principado de|Región de)$", "", t, flags=re.I)
    m = re.match(r"^(.*), (a|la|las|los|el|les|illes|l')$", t, re.I)
    return ZONES.get(normaliza(t)) or (ZONES.get(normaliza(f"{m.group(2)} {m.group(1)}")) if m else None)


def _enllacos(url: str, **params) -> list[tuple[str, str]]:
    s = get(url, params=params, timeout=120).text
    out = []
    for m in re.finditer(r'<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', s, re.S):
        out.append((html.unescape(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()))
    return out


def _carpetes() -> list[tuple[int, int | None]]:
    """[(padre, capsel)] de «Resultados por comunidad autónoma y provincia» de cada año."""
    res = [(PADRE_ACTUAL, None)]
    try:
        # Los años anteriores están en un desplegable («Años anteriores»): <option value="…index.htm?padre=12553">2024</option>
        s = get(OPERACIO, timeout=120).text
        for m in re.finditer(r'index\.htm\?padre=(\d+)(?:&(?:amp;)?capsel=(\d+))?', s):
            k = (int(m.group(1)), int(m.group(2)) if m.group(2) else None)
            if k not in res:
                res.append(k)
    except Exception as e:  # noqa: BLE001
        print("colegiats: índice de la operación:", e)
    return res


def _taules() -> dict[str, list[int]]:
    """{prof: [tpx de cada año]} buscando en el índice de INEbase."""
    out: dict[str, list[int]] = {k: [] for k in PROFS}
    vistos = set()
    for padre, capsel in _carpetes():
        try:
            ll = _enllacos(INDEX, padre=padre, **({"capsel": capsel} if capsel else {}))
        except Exception as e:  # noqa: BLE001
            print("colegiats:", padre, e)
            continue
        # Carpeta «Resultados por comunidad autónoma y provincia de colegiación» y, dentro, una por profesión
        prov = next((u for u, t in ll if t.startswith("Resultados por comunidad autónoma y provincia")), None)
        if prov is None:
            continue
        mp = re.search(r"padre=(\d+)&capsel=(\d+)", prov)
        if not mp or mp.groups() in vistos:
            continue
        vistos.add(mp.groups())
        for u, t in _enllacos(INDEX, padre=mp.group(1), capsel=mp.group(2)):
            k = next((k for k, n in PROFS.items() if t == n), None)
            mc = re.search(r"padre=(\d+)&capsel=(\d+)", u)
            if not k or not mc:
                continue
            for u2, t2 in _enllacos(INDEX, padre=mc.group(1), capsel=mc.group(2)):
                mt = re.search(r"Tabla\.htm\?tpx=(\d+)", u2)
                if mt and t2.startswith(f"Nº de {PROFS[k]} por Comunidades") and "situación laboral" in t2:
                    out[k].append(int(mt.group(1)))
    return out


def _any_taula(tpx: int) -> int | None:
    s = get("https://www.ine.es/jaxi/Tabla.htm", params={"tpx": tpx, "L": 0}, timeout=120).text
    m = re.search(r"31 de diciembre de (20\d\d)", s) or re.search(r"Año (20\d\d)", s)
    return int(m.group(1)) if m else None


def _llegeix(tpx: int) -> dict[str, dict[str, float]]:
    """{zona: {"tot": colegiados, "act": no jubilados}} (ambos sexos)."""
    d = get(f"{INE}/DATOS_TABLA/{tpx}", params={"nult": 1}, timeout=300).json()
    out: dict[str, dict[str, float]] = {}
    for s in d:
        parts = [p.strip() for p in s["Nombre"].split(",")]
        if len(parts) < 3 or parts[-1] != "Total" or not s.get("Data"):
            continue
        sit = parts[-2]
        k = "tot" if sit == "Total" else "act" if sit == "Colegiados no jubilados" else None
        z = _zona(", ".join(parts[:-2]))
        v = s["Data"][0].get("Valor")
        if k and z and v is not None:
            out.setdefault(z, {})[k] = float(v)
    return out


def _poblacio() -> dict[tuple[str, int], float]:
    """{(zona, año): población a 1 de enero} (INE, Estadística Continua de Población, tabla 56945, como notariado.py)."""
    d = get(f"{INE}/DATOS_TABLA/56945", params=[("nult", 40), ("tv", "356:15668"), ("tv", "18:451"), ("tip", "AM")],
            reintentos=5, timeout=300).json()
    out = {}
    for s in d:
        cod = next((m.get("Codigo") for m in s.get("MetaData", [])
                    if m.get("Codigo") and str(m["Codigo"]).isdigit() and len(str(m["Codigo"])) == 2), None)
        if cod is None:
            continue
        z = "esp" if cod == "00" else cod
        for x in s.get("Data", []):
            # 1 de enero de cada año (la tabla también trae 1 de julio)
            if x.get("Valor") is not None and x.get("FK_Periodo") in (19, None):
                out.setdefault((z, int(x["Anyo"])), float(x["Valor"]))
    return out


def ejecutar() -> str:
    d = carpeta("colegiats")
    f = d / "colegiats.csv"
    ant = pd.read_csv(f, dtype={"prov": str}) if f.exists() else pd.DataFrame(columns=["any", "prov", "prof", "tot", "act", "pob"])
    taules = _taules()
    pob = _poblacio()
    files, errs, anys = [], [], set()
    for k, tpxs in taules.items():
        for tpx in tpxs:
            try:
                a = _any_taula(tpx)
                if a is None:
                    errs.append(f"{tpx}: sin año")
                    continue
                for z, v in _llegeix(tpx).items():
                    p = pob.get((z, a + 1)) or pob.get((z, a))
                    files.append({"any": a, "prov": z, "prof": k, "tot": v.get("tot"), "act": v.get("act"), "pob": p})
                anys.add(a)
            except Exception as e:  # noqa: BLE001
                errs.append(f"{k} {tpx}: {type(e).__name__} {str(e)[:100]}")
    if files:
        nou = pd.DataFrame(files)
        t = pd.concat([ant[~ant.set_index(["any", "prof"]).index.isin(nou.set_index(["any", "prof"]).index)], nou], ignore_index=True)
        t = t.sort_values(["prof", "any", "prov"])
        t.to_csv(f, index=False)
    else:
        t = ant
    lin = [f"Colegiados sanitarios (INE): {sum(len(v) for v in taules.values())} tablas, años {min(anys) if anys else '-'}–{max(anys) if anys else '-'}, "
           f"{t['prov'].nunique() if len(t) else 0} zonas"]
    j = t[(t["prov"] == "23") & (t["prof"] == "med")].tail(1) if len(t) else t
    if len(j):
        lin.append(f"Jaén {int(j['any'].iloc[0])}: {j['tot'].iloc[0]:,.0f} médicos colegiados, {j['act'].iloc[0]:,.0f} no jubilados")
    falten = sorted(set(PROVINCIAS) - set(t["prov"])) if len(t) else sorted(PROVINCIAS)
    if falten:
        lin.append("ERROR provincias sin dato: " + ", ".join(falten))
    if errs:
        lin.append("ERROR " + "; ".join(errs[:8]))
    return "\n".join(lin)
