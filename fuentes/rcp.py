"""Personal al servicio de las administraciones públicas por provincia (Registro Central de Personal).

Ministerio para la Transformación Digital y de la Función Pública, Boletín Estadístico del Personal al Servicio de
las Administraciones Públicas (BEPSAP), semestral (enero y julio). Desde julio de 2021 cada boletín trae un zip de
«Microdatos» con el fichero Agrupaciones_Total_<Mes>_<año>.xlsx: una fila por administración, organismo, provincia
(lugar de destino), tipo de personal, sexo… con el número de personas («Suma de Num_NIF»).

Se suman por provincia:
  tot   todo el personal (Estado + comunidades autónomas + entidades locales)
  est   sector público del Estado (Administración del Estado, Fuerzas Armadas, Guardia Civil, Policía Nacional y
        tribunales)
  ccaa  sector público de las comunidades autónomas (sanidad, docencia, justicia, universidades, policía…)
  loc   ayuntamientos, diputaciones, cabildos y consejos insulares
  ffaa  Fuerzas Armadas
  gc    Guardia Civil
  pn    Policía Nacional
  pa    policías autonómicas (Mossos d'Esquadra, Ertzaintza, Policía Foral, Policía Canaria)
        (los cuatro sin el personal en formación o en prácticas, que va en ffaa_f, gc_f, pn_f y pa_f: las academias
        de Baeza o Ávila inflarían Jaén y Ávila)
  san   instituciones sanitarias de las comunidades
  doc   docencia no universitaria de las comunidades

Población: INE, tabla 56945 (la misma que colegiats), a 1 de enero del año del boletín.

Salida data/processed/rcp/rcp.csv: periodo (AAAA-MM), prov (código INE; «esp» = total, sin el personal en el
extranjero), grup, n, pob.
"""
from __future__ import annotations

import io
import re
import unicodedata
import zipfile

import pandas as pd

from .ambito import PROVINCIAS
from .colegiats import ZONES, _poblacio
from .comun import carpeta, get, normaliza

PORTAL = "https://digital.gob.es"
BOLETIN = PORTAL + "/funcion-publica/dgfp/registro-central-personal/boletin"
DAM = PORTAL + "/content/dam/portal-mtdfp/funcion-publica/rcp/boletin"
MESOS = {1: "Enero", 7: "Julio"}
PRIMER = (2021, 7)


def _txt(x) -> str:
    """Minúsculas sin acentos, palabras en su orden (normaliza() las ordena)."""
    return " ".join(unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower().split())


def _zona(nom) -> str | None:
    n = str(nom).strip()
    return ZONES.get(normaliza(n)) or next((ZONES[normaliza(x)] for x in n.split("/") if normaliza(x) in ZONES), None)


def _zips() -> dict[str, str]:
    """{AAAA-MM: url del zip de microdatos}. Del listado del boletín y, si no aparece, con el nombre habitual."""
    out: dict[str, str] = {}
    try:
        s = get(BOLETIN, timeout=120, headers={"User-Agent": "Mozilla/5.0"}).text
        for m in re.finditer(r'href="([^"]*?/(20\d\d)_(\d\d)/[^"]*?\.zip)"', s, re.I):
            u = m.group(1)
            out.setdefault(f"{m.group(2)}-{m.group(3)}", u if u.startswith("http") else PORTAL + u)
    except Exception as e:  # noqa: BLE001
        print("rcp: listado del boletín:", e)
    a, mes = PRIMER
    hoy = pd.Timestamp.today()
    while (a, mes) <= (hoy.year, hoy.month):
        out.setdefault(f"{a}-{mes:02d}", f"{DAM}/{a}_{mes:02d}/Microdatos_{MESOS[mes]}_{a}.zip")
        a, mes = (a, 7) if mes == 1 else (a + 1, 1)
    return dict(sorted(out.items()))


def _grups(d: pd.DataFrame) -> pd.DataFrame:
    """Suma por provincia y grupo."""
    d = d.copy()
    d.columns = [re.sub(r"\s+", "_", str(c).strip().upper()) for c in d.columns]
    v = next((c for c in d.columns if "NIF" in c or "EFECTIVOS" in c or c.startswith("SUMA")), None) \
        or [c for c in d.columns if pd.api.types.is_numeric_dtype(d[c])][-1]
    d["n"] = pd.to_numeric(d[v], errors="coerce").fillna(0)
    d["prov"] = d["PROVINCIA"].map(_zona)
    d = d[d["prov"].notna()]
    ta = d["TIPO_ADMINISTRACION"].map(_txt)
    sa = d["SUBTIPO_ADMINISTRACION"].map(_txt)
    to = d["TIPO_ORGANISMO"].map(_txt)
    # Alumnos en prácticas o en formación (academias de Baeza, Ávila, militares…): aparte, para no inflar la provincia
    fo = d["SUBTIPO_PERSONAL"].map(_txt).str.contains("formacion|practicas") if "SUBTIPO_PERSONAL" in d.columns else ta == "_"
    filtres = {
        "tot": ta.notna(),
        "est": ta.str.contains("estado"),
        "ccaa": ta.str.contains("comunidades autonomas"),
        "loc": ta.str.contains("entidades locales"),
        "ffaa": ta.str.contains("estado") & (to == "fuerzas armadas") & ~fo,
        "gc": ta.str.contains("estado") & (to == "guardia civil") & ~fo,
        "pn": ta.str.contains("estado") & (to == "policia nacional") & ~fo,
        "pa": ta.str.contains("comunidades autonomas") & (sa == "policia") & ~fo,
        "ffaa_f": ta.str.contains("estado") & (to == "fuerzas armadas") & fo,
        "gc_f": ta.str.contains("estado") & (to == "guardia civil") & fo,
        "pn_f": ta.str.contains("estado") & (to == "policia nacional") & fo,
        "pa_f": ta.str.contains("comunidades autonomas") & (sa == "policia") & fo,
        "san": ta.str.contains("comunidades autonomas") & sa.str.contains("sanitari"),
        "doc": ta.str.contains("comunidades autonomas") & sa.str.contains("docencia no universitaria"),
    }
    files = []
    for g, f in filtres.items():
        s = d[f].groupby("prov")["n"].sum()
        files += [{"prov": p, "grup": g, "n": int(n)} for p, n in s.items()]
        files.append({"prov": "esp", "grup": g, "n": int(s.sum())})
    return pd.DataFrame(files)


def _llegeix(url: str) -> pd.DataFrame | None:
    r = get(url, timeout=300, headers={"User-Agent": "Mozilla/5.0"})
    if r.status_code != 200 or not r.content.startswith(b"PK"):
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    nom = next((n for n in z.namelist() if re.search(r"total.*\.xlsx$", n, re.I)), None) \
        or next((n for n in z.namelist() if n.lower().endswith(".xlsx") and "edad" not in n.lower()), None)
    if nom is None:
        return None
    x = pd.read_excel(io.BytesIO(z.read(nom)), sheet_name=None)
    d = next((t for t in x.values() if any(str(c).strip().upper() == "PROVINCIA" for c in t.columns)), None)
    if d is None:
        print("rcp: sin columna PROVINCIA en", nom, {k: list(t.columns)[:12] for k, t in x.items()})
        return None
    return _grups(d)


def ejecutar() -> str:
    dd = carpeta("rcp")
    f = dd / "rcp.csv"
    ant = pd.read_csv(f, dtype={"prov": str}) if f.exists() else pd.DataFrame(columns=["periodo", "prov", "grup", "n", "pob"])
    fets = set(ant["periodo"].astype(str))
    pob = _poblacio()
    nous, errs = [], []
    zips = _zips()
    for per, u in zips.items():
        # Los boletines ya leídos no cambian, salvo el último (el ministerio lo revisa)
        if per in fets and per != max(zips):
            continue
        try:
            t = _llegeix(u)
        except Exception as e:  # noqa: BLE001
            # El último boletín (con el nombre supuesto) puede no estar publicado todavía
            if per != max(zips) or "404" not in str(e):
                errs.append(f"{per}: {type(e).__name__} {str(e)[:80]}")
            continue
        if t is None:
            if per != max(zips):
                errs.append(f"{per}: sin microdatos")
            continue
        a = int(per[:4])
        t["periodo"] = per
        t["pob"] = [pob.get((p, a)) or pob.get((p, a - 1)) for p in t["prov"]]
        nous.append(t)
    if nous:
        nou = pd.concat(nous, ignore_index=True)
        t = pd.concat([ant[~ant["periodo"].astype(str).isin(nou["periodo"])], nou], ignore_index=True)
        t = t[["periodo", "prov", "grup", "n", "pob"]].sort_values(["periodo", "grup", "prov"])
        t.to_csv(f, index=False)
    else:
        t = ant
    if not len(t):
        return "ERROR Registro Central de Personal: sin datos " + "; ".join(errs[:5])
    ult = str(t["periodo"].max())
    u = t[t["periodo"] == ult]
    lin = [f"Registro Central de Personal: {t['periodo'].nunique()} boletines ({t['periodo'].min()} a {ult}), {u['prov'].nunique() - 1} provincias"]
    g = u.set_index(["prov", "grup"])["n"]
    if ("23", "tot") in g:
        lin.append(f"Jaén {ult}: {g[('23', 'tot')]:,} empleados públicos, {g.get(('23', 'gc'), 0):,} guardias civiles, "
                   f"{g.get(('23', 'pn'), 0):,} policías nacionales")
    falten = sorted(set(PROVINCIAS) - set(u["prov"]))
    if falten:
        lin.append("ERROR provincias sin dato: " + ", ".join(falten))
    if errs:
        lin.append("ERROR " + "; ".join(errs[:8]))
    return "\n".join(lin)
