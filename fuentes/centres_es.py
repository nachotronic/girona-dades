"""Ministerio de Educación: Registro Estatal de Centros Docentes no Universitarios (toda España).

El buscador (www.educacion.gob.es/centros) exporta a Excel el listado de una provincia con un POST
a «exportarListadoCentrosExcel» (comunidad + provincia, resto de filtros a 0). Se baja provincia a
provincia, se guardan todas las columnas y se busca el código INE del municipio por su nombre dentro
de la provincia.
  data/processed/centres_es/centres.csv   ine + columnas del Excel
"""
from __future__ import annotations

import io

import pandas as pd

from .ambito import AMBITO, PROVINCIAS
from .comun import _sesion, carpeta, normaliza
from .territorio import municipios

URL = "https://www.educacion.gob.es/centros/exportarListadoCentrosExcel"
# El buscador numera las comunidades a su manera en Extremadura, Galicia, La Rioja, C. Valenciana y País Vasco
CCAA_RCD = {"06": "10", "10": "10", "15": "11", "27": "11", "32": "11", "36": "11", "26": "12",
            "03": "16", "12": "16", "46": "16", "01": "17", "20": "17", "48": "17"}
DETALL = "https://www.educacion.gob.es/centros/detalleCentro"
FORM = {"nivel": "0", "naturaleza": "0", "concertado": "", "familia": "0", "ensenanza": "0", "modalidad": "0",
        "tipoCentro": "0", "provincial": "", "comarca": "", "pais": "", "localidad": "0", "codCentro": "",
        "nombreCentro": "", "denominacion": "0", "ensenanzaFP": ""}


def _noms() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for _, m in municipios().iterrows():
        d = out.setdefault(m["codi_ine"][:2], {})
        for n in [m["nom"], *str(m["nom"]).split("/")]:
            d.setdefault(normaliza(n), m["codi_ine"])
    return out


def _ine(nom: str, noms: dict[str, str]) -> str | None:
    n = normaliza(nom)
    if n in noms:
        return noms[n]
    for part in str(nom).split("/"):
        if normaliza(part) in noms:
            return noms[normaliza(part)]
    cand = [k for k in noms if n and (set(n.split()) <= set(k.split()) or set(k.split()) <= set(n.split()))]
    return noms[cand[0]] if len(cand) == 1 else None


def _fitxa(codi: str) -> dict:
    """Municipio, denominación genérica y tipo de centro de la ficha del centro."""
    import re
    from bs4 import BeautifulSoup
    r = _sesion.post(DETALL, data={"codCentro": codi}, timeout=60)
    t = BeautifulSoup(r.content, "lxml").get_text(" ", strip=True)
    out = {}
    for k, a, b in (("municipio", "Municipio:", "Localidad:"), ("tipo", "Tipo de centro:", "Denominación genérica:"),
                    ("generica", "Denominación genérica:", "Enseñanzas impartidas")):
        m = re.search(re.escape(a) + r"\s*(.*?)\s*" + re.escape(b), t)
        out[k] = m.group(1).strip() if m and m.group(1).strip() else None
    return out


def _municipi_detall(codi: str) -> str | None:
    return _fitxa(codi)["municipio"]


def ejecutar() -> str:
    sal = carpeta("centres_es")
    noms = _noms()
    parts, lineas, sense = [], [], 0
    for p in AMBITO:
        try:
            r = _sesion.post(URL, data={"idComunidad": CCAA_RCD.get(p, PROVINCIAS[p]["ccaa"]), "idProvincia": p, **FORM}, timeout=180)
            r.raise_for_status()
            d = pd.read_excel(io.BytesIO(r.content), dtype=str)
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{p}: ERROR {type(e).__name__}: {str(e)[:120]}")
            continue
        # La cabecera puede no estar en la primera fila
        clau = lambda x: "localidad" in str(x).lower() or "municipio" in str(x).lower()  # noqa: E731
        if not any(clau(c) for c in d.columns):
            fila = next((i for i in range(min(10, len(d))) if any(clau(x) for x in d.iloc[i])), None)
            if fila is not None:
                d.columns = [str(x).strip() for x in d.iloc[fila]]
                d = d.iloc[fila + 1:]
        d.columns = [str(c).strip() for c in d.columns]
        col = next((c for c in d.columns if "municipio" in c.lower()), None) or next((c for c in d.columns if "localidad" in c.lower()), None)
        if col is None:
            lineas.append(f"{p}: ERROR sin columna de municipio ({list(d.columns)[:12]})")
            continue
        d = d.rename(columns={col: "localidad"})
        codi = next((c for c in d.columns if c.lower().startswith(("código", "codigo"))), None)
        if codi:
            d = d[d[codi].astype(str).str.match(r"^\d{8}$")]
            fora = int((d[codi].str[:2] != p).sum())
            if fora:
                lineas.append(f"{p}: {fora} centros de otra provincia (descartados)")
                d = d[d[codi].str[:2] == p]
        lineas.append(f"{p}: {len(d)} centros")
        if len(d) < 20:
            lineas.append(f"{p}: ERROR casi sin centros (¿código de comunidad?)")
        d.insert(0, "ine", d["localidad"].map(lambda x: _ine(x, noms.get(p, {}))))
        sense += int(d["ine"].isna().sum())
        parts.append(d)
        if p == AMBITO[0]:
            lineas.append(f"columnas: {list(d.columns)}")
    if not parts:
        return "ERROR: ninguna provincia\n" + "\n".join(lineas)
    df = pd.concat(parts, ignore_index=True)
    # Localidades que no son municipios (entidades de población): el municipio sale en la ficha de un centro
    fl = sal / "localitats.csv"
    loc = pd.read_csv(fl, dtype=str) if fl.exists() else pd.DataFrame(columns=["p", "localidad", "ine"])
    conegut = {(r.p, r.localidad): r.ine for r in loc.itertuples()}
    codi = next((c for c in df.columns if c.lower().startswith(("código", "codigo"))), None)
    nous, fitxes = [], 0
    for (p, l), g in df[df["ine"].isna()].groupby([df[codi].str[:2], "localidad"]):
        if (p, l) not in conegut and fitxes < 3000:
            fitxes += 1
            try:
                nom = _municipi_detall(g[codi].iloc[0])
            except Exception:  # noqa: BLE001
                nom = None
            conegut[(p, l)] = _ine(nom, noms.get(p, {})) if nom else None
            nous.append({"p": p, "localidad": l, "ine": conegut[(p, l)], "municipio": nom})
        df.loc[g.index, "ine"] = conegut.get((p, l))
    if nous:
        pd.concat([loc, pd.DataFrame(nous)], ignore_index=True).to_csv(fl, index=False)
    lineas.append(f"{fitxes} fichas consultadas para localidades que no son municipios")
    # Centros sin denominación genérica en el listado (Cataluña): tipo desde la ficha, guardado en fitxes.csv
    gen = next((c for c in df.columns if "gen" in c.lower() and "denomina" in c.lower()), None)
    ff = sal / "fitxes.csv"
    fx = pd.read_csv(ff, dtype=str) if ff.exists() else pd.DataFrame(columns=["codi", "generica", "tipo"])
    tenim = set(fx["codi"])
    falten = [c for c in df.loc[df[gen].isna() if gen else [], codi] if c not in tenim] if gen else []
    nous_fx, t0 = [], __import__("time").time()
    for c in falten:
        if __import__("time").time() - t0 > 50 * 60:
            break
        try:
            f = _fitxa(c)
        except Exception:  # noqa: BLE001
            continue
        nous_fx.append({"codi": c, "generica": f["generica"], "tipo": f["tipo"]})
    if nous_fx:
        fx = pd.concat([fx, pd.DataFrame(nous_fx)], ignore_index=True)
        fx.to_csv(ff, index=False)
    if gen:
        g = {c: (a if isinstance(a, str) and a else b) for c, a, b in zip(fx["codi"], fx["generica"], fx["tipo"])}
        buit = df[gen].isna()
        df.loc[buit, gen] = df.loc[buit, codi].map(g)
        lineas.append(f"tipo desde la ficha: {len(nous_fx)} nuevas, {int(df[gen].isna().sum())} centros siguen sin tipo")
    sense = int(df["ine"].isna().sum())
    df.to_csv(sal / "centres.csv", index=False)
    lineas.insert(0, f"{len(df)} centros, {df['ine'].nunique()} municipios, {sense} sin municipio")
    if sense:
        lineas.append("sin municipio (muestra): " + ", ".join(df[df['ine'].isna()]['localidad'].astype(str).value_counts().index[:30]))
    return "\n".join(lineas)
