"""Ingreso Mínimo Vital (IMV): dosier mensual de la Seguridad Social (INSS) por comunidad y provincia.

La Seguridad Social publica cada mes, desde enero de 2024, un Excel «IMV COMPLETO Dosier CA y
provincia» con las prestaciones en nómina (hogares), las personas beneficiarias, los menores y el
importe, por provincia. No hay datos por municipio.

Página: seg-social.es > Estadísticas > Ingreso Mínimo Vital > Año 2024, 2025, 2026…
Se guardan los Excel en data/processed/imv/xlsx/ (solo se bajan los meses nuevos) y se resume
en data/processed/imv/imv_provincia.csv (todas las provincias, para comparar).
"""
from __future__ import annotations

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


def ejecutar() -> str:
    d = carpeta("imv")
    dx = carpeta("imv", "xlsx")
    urls = _excels()
    nous = []
    for mes, u in sorted(urls.items()):
        f = dx / f"{mes}.xlsx"
        if f.exists() and f.stat().st_size > 1000:
            continue
        f.write_bytes(get(u, timeout=300).content)
        nous.append(mes)
    lin = [f"IMV: {len(urls)} dosieres ({min(urls)}–{max(urls)}), nuevos {nous or 'ninguno'}"]
    try:
        t = _resumen(dx)
        t.to_csv(d / "imv_provincia.csv", index=False)
        lin.append(f"resumen: {len(t)} filas, {t['mes'].nunique()} meses")
    except Exception as e:  # noqa: BLE001
        x = pd.ExcelFile(dx / f"{max(urls)}.xlsx")
        lin.append(f"resumen: ERROR {type(e).__name__}: {str(e)[:200]}; hojas {x.sheet_names}")
    return "\n".join(lin)


def _resumen(dx) -> pd.DataFrame:
    raise NotImplementedError("pendiente de ver el formato")
