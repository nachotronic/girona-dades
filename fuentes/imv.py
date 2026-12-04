"""Ingreso Mínimo Vital (IMV): dosier mensual de la Seguridad Social (INSS) por comunidad y provincia.

La Seguridad Social publica cada mes, desde enero de 2024, un Excel «IMV COMPLETO Dosier CA y
provincia» con las prestaciones en nómina (hogares), las personas beneficiarias, los menores y el
importe, por provincia. No hay datos por municipio.

Página: seg-social.es > Estadísticas > Ingreso Mínimo Vital > Año 2024, 2025, 2026…
Se resume en data/processed/imv/imv_provincia.csv (todas las comunidades y provincias, para comparar);
solo se bajan los Excel de los meses que aún no están. La población para las tasas (total y menores de 18,
por provincia catalana y España) va a data/processed/imv/poblacio.csv.
"""
from __future__ import annotations

import io
import pathlib
import re
import urllib.parse

import pandas as pd

from .comun import carpeta, get

BASE = "https://www.seg-social.es"
PORTADA = BASE + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/cbe2fda1-3ac7-4bc8-a5ec-06c178839e11/0e716715-d290-4745-a74a-28cc1c3bc9ea"


def _enlaces(url: str) -> list[tuple[str, str]]:
    html = get(url, timeout=120).text
    return [(h.replace("&amp;", "&"), re.sub(r"<[^>]+>|\s+", " ", t).strip()) for h, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.S)]


def _excels() -> dict[str, str]:
    """{AAAAMM: url del Excel} de todos los años publicados."""
    anys = [(h, t) for h, t in _enlaces(PORTADA) if PORTADA.split(BASE)[1] + "/" in h and re.search(r"A[ñn]o 20\d\d", t)]
    if not anys:
        raise RuntimeError("no se encuentran las páginas por año del IMV")
    out: dict[str, str] = {}
    for h, _ in anys:
        for u, _t in _enlaces(urllib.parse.urljoin(BASE, h)):
            nom = urllib.parse.unquote_plus(u.split("?")[0].rsplit("/", 1)[-1])
            m = re.match(r"(20\d{4})", nom)
            if m and nom.lower().endswith(".xlsx") and "provincia" in nom.lower():
                out.setdefault(m.group(1), urllib.parse.urljoin(BASE, u))  # la consulta (?MOD=AJPERES…) hace falta
    return out


# (hoja, {columna: nombre}) de cada dosier; las columnas cuentan desde 0 (0 = comunidad, 1 = provincia)
HOJAS = [("1.1", {2: "llars", 3: "benef", 5: "import", 6: "quantia_llar"}),
         ("1.4", {2: "llars_capi", 4: "menors_capi"}),
         ("1.5", {4: "tit_dones", 6: "tit_ext"})]


def _full(xl: pd.ExcelFile, codi: str) -> pd.DataFrame:
    nom = next(n for n in xl.sheet_names if re.match(rf"IMV\. ?{re.escape(codi)}\.", n))
    return pd.read_excel(xl, sheet_name=nom, header=None)


def _llegeix(fitxer, mes: str) -> pd.DataFrame:
    """Una fila por zona: España (Total), cada comunidad (prov = «Total») y cada provincia."""
    xl = pd.ExcelFile(fitxer)
    out = None
    for codi, cols in HOJAS:
        x = _full(xl, codi)
        ini = x.index[x[0].astype(str).str.strip() == "Total"][0]
        x = x.loc[ini:].copy()
        x[0] = x[0].ffill()
        x = x[x[1].notna() | (x[0].astype(str).str.strip() == "Total")]
        x = x[pd.to_numeric(x[2], errors="coerce").notna()]
        t = pd.DataFrame({"ccaa": x[0].astype(str).str.strip(), "prov": x[1].fillna("Total").astype(str).str.strip()})
        for c, n in cols.items():
            t[n] = pd.to_numeric(x[c], errors="coerce").values
        out = t if out is None else out.merge(t, on=["ccaa", "prov"], how="outer")
    out.insert(0, "mes", f"{mes[:4]}-{mes[4:]}")
    return out


def ejecutar() -> str:
    d = carpeta("imv")
    f = d / "imv_provincia.csv"
    ant = pd.read_csv(f, dtype={"mes": str}) if f.exists() else pd.DataFrame(columns=["mes"])
    tenim = set(ant["mes"])
    urls = _excels()
    nous, errs = [], []
    for mes, u in sorted(urls.items()):
        if f"{mes[:4]}-{mes[4:]}" in tenim:
            continue
        try:
            nous.append(_llegeix(io.BytesIO(get(u, timeout=300).content), mes))
        except Exception as e:  # noqa: BLE001
            errs.append(f"{mes}: {type(e).__name__} {str(e)[:120]}")
    t = pd.concat([ant, *nous], ignore_index=True).sort_values(["mes", "ccaa", "prov"]) if nous else ant
    t.to_csv(f, index=False)
    gi = t[t["prov"] == "Girona"].tail(1)
    lin = [f"IMV: {len(urls)} dosieres ({min(urls)}–{max(urls)}), {len(nous)} meses nuevos, {t['mes'].nunique()} en total",
           f"Girona {gi['mes'].iloc[0]}: {gi['llars'].iloc[0]:,.0f} hogares, {gi['benef'].iloc[0]:,.0f} personas" if len(gi) else "Girona: ERROR sin fila"]
    if errs:
        lin.append("ERROR " + "; ".join(errs))
    try:
        lin.append(_poblacio(d))
    except Exception as e:  # noqa: BLE001
        lin.append(f"población: ERROR {type(e).__name__}: {str(e)[:200]}")
    return "\n".join(lin)


def _poblacio(d) -> str:
    """Población total y menores de 18 por provincia catalana y España (INE 56947, 1 de enero y 1 de julio).

    En Girona la baja ya la fuente «condemnats»; si no está (web de Cataluña) o tiene más de 40 días, se baja aquí.
    Menores de 18: grupos de 0 a 14 años y 3/5 del de 15 a 19.
    """
    import tempfile
    import time

    f = d.parent / "condemnats" / "poblacio.csv.gz"
    if not f.exists() or time.time() - f.stat().st_mtime > 40 * 86400:
        from . import condemnats
        tmp = pathlib.Path(tempfile.mkdtemp())
        condemnats._poblacio(tmp)
        f = tmp / "poblacio.csv.gz"
    p = pd.read_csv(f)
    p = p[(p["nac"] == "Total") & (p["sexe"] == "Total")]
    w = {"De 0 a 4 años": 1, "De 5 a 9 años": 1, "De 10 a 14 años": 1, "De 15 a 19 años": 0.6}
    tot = p[p["edat"] == "Todas las edades"].groupby(["zona", "data"])["n"].sum()
    men = p[p["edat"].isin(w)].assign(n=lambda x: x["n"] * x["edat"].map(w)).groupby(["zona", "data"])["n"].sum()
    o = pd.DataFrame({"tot": tot, "men": men.round(0)}).reset_index()
    o.to_csv(d / "poblacio.csv", index=False)
    return f"población: {len(o)} filas, {o['data'].min()}–{o['data'].max()}"
