"""Accidentes de trabajo con baja (Departament d'Empresa i Treball) en el Anuari estadístic de Catalunya (Idescat).

El Ministerio de Trabajo (www.mites.gob.es) no responde desde GitHub, así que se toman las tablas del Idescat:
  15317  accidentes de trabajo por sectores, provincias
  15318  accidentes con baja por tipo (leves, graves, mortales; en jornada / in itinere) y sector, comarcas
  16000  índice de incidencia (accidentes con baja por 100.000 afiliados)
Formato ssv (punto y coma), un bloque «#ANY aaaa» por año publicado.
Salida en data/processed/sinistralitat/:
  aec_<nom>.txt   tablas tal cual
  comarques.csv   any, tipus (total, lleus, greus, mortals), comarca, sector (agri, ind, cons, serv, total), n
  provincies.csv  any, sector (total, agri, ind, cons, serv, itinere), tipus (total, sense, amb, lleus, greus, mortals), zona, n
  incidencia.csv  any, fila (mortals, total), sector, v (accidentes por 100.000 trabajadores, Cataluña)
Solo se publica el último año (a veces provisional): se acumula año a año y se reemplaza el año que se revisa.
"""
from __future__ import annotations

import re

import pandas as pd

from .comun import carpeta, get

SECT = {"agricultura": "agri", "indústria": "ind", "construcció": "cons", "serveis": "serv", "total": "total", "in itinere": "itinere"}
TIPUS = {"total": "total", "sense baixa": "sense", "amb baixa": "amb", "lleus": "lleus", "greus": "greus", "mortals": "mortals"}
TAULES = {15317: "provincies", 15318: "comarques", 16000: "incidencia"}


def _num(v: str):
    v = v.strip()
    if v in ("..", "", "-"):
        return None
    return float(v.replace(".", "").replace(",", "."))


def _blocs(txt: str):
    """(títol, any, capçalera, files) de cada taula del fitxer ssv."""
    titol = any_ = cap = None
    files: list = []
    for lin in txt.splitlines():
        x = lin.split(";")
        if len(x) == 1:
            m = re.search(r"((?:19|20)\d\d)(?: \(p\))?\s*$", lin.strip())
            if lin.startswith("Accidents"):
                if cap:
                    yield titol, any_, cap, files
                titol, cap, files = lin.strip(), None, []
            elif m and titol and not cap and not lin.startswith("http"):
                any_ = int(m.group(1))
            continue
        if x[0] == "":
            cap = [c.strip() for c in x[1:]]
        elif cap:
            files.append((x[0].strip(), [_num(v) for v in x[1:]]))
    if cap:
        yield titol, any_, cap, files


def _taules(sal) -> list[str]:
    res = []
    noves = {"comarques": [], "provincies": [], "incidencia": []}
    for nom in noves:
        f = sal / f"aec_{nom}.txt"
        if not f.exists():
            continue
        for titol, any_, cap, files in _blocs(f.read_text(encoding="utf-8")):
            if nom == "comarques":
                tp = next((v for k, v in TIPUS.items() if f". {k.capitalize()}. " in titol), "total")
                for com, vs in files:
                    for c, v in zip(cap, vs):
                        if v is not None:
                            noves[nom].append((any_, tp, com, SECT.get(c.lower(), c), v))
            elif nom == "provincies":
                sec = "total"
                for fila, vs in files:
                    k = fila.lower()
                    if k in SECT and k != "total" or (k == "total" and sec == "total"):
                        sec, tp = SECT[k], "total"
                    else:
                        tp = TIPUS.get(k, k)
                    for c, v in zip(cap, vs):
                        if v is not None:
                            noves[nom].append((any_, sec, tp, c, v))
            else:
                for fila, vs in files:
                    k = "mortals" if "mortal" in fila.lower() else "total"
                    for c, v in zip(cap, vs):
                        if v is not None:
                            noves[nom].append((any_, k, SECT.get(c.lower(), c), v))
    cols = {"comarques": ["any", "tipus", "comarca", "sector", "n"], "provincies": ["any", "sector", "tipus", "zona", "n"],
            "incidencia": ["any", "fila", "sector", "v"]}
    for nom, files in noves.items():
        if not files:
            res.append(f"ERROR {nom}: sin filas")
            continue
        nou = pd.DataFrame(files, columns=cols[nom])
        f = sal / f"{nom}.csv"
        ant = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=cols[nom])
        ant = ant[~ant["any"].isin(nou["any"].unique())]
        pd.concat([ant, nou], ignore_index=True).sort_values(cols[nom][:-1]).to_csv(f, index=False)
        res.append(f"{nom}: año {sorted(nou['any'].unique())}, {len(nou)} filas")
    return res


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
    res += _taules(sal)
    return "\n".join(res)


if __name__ == "__main__":
    print(ejecutar())
