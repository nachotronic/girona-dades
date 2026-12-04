"""Accidentes de trabajo con baja (Departament d'Empresa i Treball) en el Anuari estadístic de Catalunya (Idescat).

El Ministerio de Trabajo (www.mites.gob.es) no responde desde GitHub, así que se toman las tablas del Idescat:
  15317  accidentes de trabajo por sectores, provincias
  15318  accidentes con baja por tipo (leves, graves, mortales; en jornada / in itinere) y sector, comarcas
  16000  índice de incidencia (accidentes con baja por 100.000 afiliados)
Formato ssv (punto y coma), un bloque «#ANY aaaa» por año publicado.
Salida en data/processed/sinistralitat/aec_<n>.txt
"""
from __future__ import annotations

import re

from .comun import carpeta, get

TAULES = {15317: "provincies", 15318: "comarques", 16000: "incidencia"}


def ejecutar() -> str:
    sal = carpeta("sinistralitat")
    res = []
    for n, nom in TAULES.items():
        base = f"https://www.idescat.cat/indicadors/?id=aec&n={n}&lang=ca"
        try:
            t = get(base).text
            anys = sorted(set(re.findall(r"[?&](?:amp;)?t=(\d{4})", t)))
            parts = []
            for a in anys or [""]:
                r = get(base + (f"&t={a}" if a else "") + "&f=ssv")
                parts.append(f"#ANY {a}\n" + r.content.decode("utf-8-sig", errors="replace"))
            (sal / f"aec_{nom}.txt").write_text("\n".join(parts), encoding="utf-8")
            res.append(f"Idescat AEC {n} {nom}: {len(anys)} años ({', '.join(anys[:2])}…{', '.join(anys[-2:])})")
        except Exception as e:  # noqa: BLE001
            res.append(f"ERROR Idescat AEC {n}: {type(e).__name__}: {str(e)[:160]}")
    return "\n".join(res)


if __name__ == "__main__":
    print(ejecutar())
