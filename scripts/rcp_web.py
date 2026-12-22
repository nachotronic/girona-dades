"""Personal de las administraciones públicas por provincia (Registro Central de Personal) para la web de España.

Lee data/processed/rcp/rcp.csv (fuentes/rcp.py). provincies() devuelve {código de provincia: {clave: {año: valor}}}
en el nivel «com» (= provincias en la web de España). Para cada año, el boletín de enero (si no lo hay, el último).
  ap_tot    empleados públicos (Estado + comunidad + ayuntamientos y diputaciones) por 1.000 habitantes
  ap_est    sector público del Estado por 1.000 habitantes
  ap_ccaa   comunidad autónoma por 1.000 habitantes
  ap_loc    ayuntamientos, diputaciones y cabildos por 1.000 habitantes
  ap_pol    Guardia Civil + Policía Nacional + policía autonómica por 1.000 habitantes
  ap_gc     guardias civiles por 1.000 habitantes      ap_gc_n  guardias civiles (número)
  ap_pn     policías nacionales por 1.000 habitantes   ap_pn_n  policías nacionales (número)
  ap_pa     policías autonómicos por 1.000 habitantes (solo Cataluña, País Vasco, Navarra y Canarias)
  ap_ffaa   militares de las Fuerzas Armadas por 1.000 habitantes
Solo en la web de España.
"""
from __future__ import annotations

import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.ambito import ESPANA  # noqa: E402

F = RAIZ / "data" / "processed" / "rcp" / "rcp.csv"
TAXES = {"tot": "ap_tot", "est": "ap_est", "ccaa": "ap_ccaa", "loc": "ap_loc", "gc": "ap_gc", "pn": "ap_pn", "pa": "ap_pa", "ffaa": "ap_ffaa"}
NUMS = {"gc": "ap_gc_n", "pn": "ap_pn_n"}
# Hasta 2022 el boletín no separaba la policía autonómica y contaba menos personal de las comunidades (en 2023 pasan
# de 1,6 a 1,8 millones): esas series empiezan en 2023
DES_2023 = {"tot", "ccaa", "pa", "pol"}


def taula() -> pd.DataFrame:
    if not F.exists():
        return pd.DataFrame(columns=["periodo", "prov", "grup", "n", "pob"])
    return pd.read_csv(F, dtype={"prov": str, "periodo": str})


def _periodes(t: pd.DataFrame) -> dict[str, str]:
    """{año: periodo}: enero si lo hay; si no, el último boletín del año."""
    out: dict[str, str] = {}
    for p in sorted(t["periodo"].unique()):
        a = p[:4]
        if a not in out or not out[a].endswith("-01"):
            out[a] = p
    return out


def provincies() -> dict:
    if not ESPANA:
        return {}
    t = taula()
    if not len(t):
        return {}
    per = _periodes(t)
    out: dict = {}
    for a, p in per.items():
        u = t[(t["periodo"] == p) & (t["prov"] != "esp")]
        for prov, g in u.groupby("prov"):
            n = dict(zip(g["grup"], g["n"]))
            pob = g["pob"].dropna()
            pob = float(pob.iloc[0]) if len(pob) else None
            o = out.setdefault(prov, {})
            if pob:
                for k, cl in TAXES.items():
                    if (k == "pa" and not n.get("pa")) or (k in DES_2023 and int(a) < 2023):
                        continue
                    if k in n:
                        o.setdefault(cl, {})[a] = round(n[k] / pob * 1000, 2)
                if int(a) >= 2023:
                    pol = n.get("gc", 0) + n.get("pn", 0) + n.get("pa", 0)
                    o.setdefault("ap_pol", {})[a] = round(pol / pob * 1000, 2)
            for k, cl in NUMS.items():
                if k in n:
                    o.setdefault(cl, {})[a] = int(n[k])
    return out


if __name__ == "__main__":
    p = provincies()
    print(len(p), p.get("23"))
