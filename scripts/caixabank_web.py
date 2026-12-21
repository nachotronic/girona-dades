"""CaixaBank Research (portal «Economía en tiempo real») para la web: gráficos de «La provincia» y bloque de la ficha.

Datos de data/processed/caixabank/ (fuentes/caixabank.py): variaciones interanuales en % y ratios, no euros.
  - Gasto con tarjeta en tiendas (presencial): municipios de más de 35.000 habitantes (en Girona: Girona, Figueres,
    Blanes y Lloret de Mar), comunidades y España; por sector, edad y renta solo comunidades y España.
  - Compras por internet y recibos: comunidades y España.
  - Accesibilidad a la vivienda (años de ingresos netos del hogar mediano para comprar una vivienda de 93,75 m²):
    las 50 capitales de provincia, comunidades y España. Esfuerzo del alquiler y subida del recibo: comunidades,
    España y 11 grandes ciudades.
  - Salarios (mediana de la subida interanual de la nómina) y gasto de turistas: comunidades y España.

La «región» de los gráficos es Cataluña en las webs de Girona y Cataluña, y España en la de España (solo «gi»).
Gráficos (D.prov), claves de serie de provincia.js con nombres propios (noms):
  cbr_cons      gasto en tiendas, variación interanual mes a mes desde 2023 (ciudades, comunidad, España)
  cbr_munis     media de los últimos 12 meses por municipio (España: por comunidad)
  cbr_canal     tiendas, internet y recibos de la región, mes a mes
  cbr_sec       por sector, edad y renta (últimos 12 meses), región frente a España
  cbr_tur       gasto con tarjetas extranjeras y de otras comunidades, mes a mes
  cbr_tur_pais  gasto de los turistas extranjeros por país (últimos 12 meses)
  cbr_acc       años de sueldo para comprar un piso, mes a mes desde 2019
  cbr_acc_cap   las 50 capitales, último mes
  cbr_esf       esfuerzo del alquiler por comunidad, último mes
  cbr_lloguer   subida del recibo del alquiler, mes a mes
  cbr_sal       subida del salario mediano, mes a mes
  cbr_sal_grup  subida del salario por edad, sexo y sector público o privado (último mes)
construir(ines) devuelve {"prov": {...}, "mun": {ine: {...}}, "x": {...}, "resum": texto}.
"""
from __future__ import annotations

import math
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

try:
    from fuentes.ambito import AMBITO, ESPANA  # noqa: E402
except ImportError:  # pragma: no cover
    AMBITO, ESPANA = ["17"], False

P = RAIZ / "data" / "processed" / "caixabank"
DES_CONS = "2023-01"  # antes, la pandemia (caídas del 80 % y subidas del 100 %) aplasta el gráfico
DES_ACC = "2019-01"
DES_MM3 = "2022-11"  # dos meses antes de DES_CONS para la media móvil
# Series de los gráficos de línea por ámbito: clave de color -> (nivel, código)
CIUTATS = {
    "gi": {"gi": ("mun", "17079"), "lle": ("mun", "17066"), "bcn": ("mun", "17023"), "tar": ("mun", "17095"), "cat": ("ccaa", "09")},
    "cat": {"gi": ("ccaa", "09"), "bcn": ("mun", "08019"), "cat": ("mun", "17079"), "lle": ("mun", "25120"), "tar": ("mun", "43148"), "esp": ("esp", "")},
    "esp": {"gi": ("esp", ""), "bcn": ("mun", "28079"), "lle": ("mun", "08019"), "tar": ("mun", "46250"), "cat": ("mun", "41091")},
}
CAPITALS = {
    "gi": {"gi": ("mun", "17079"), "bcn": ("mun", "08019"), "lle": ("mun", "25120"), "tar": ("mun", "43148"), "cat": ("ccaa", "09"), "esp": ("esp", "")},
    "cat": {"gi": ("ccaa", "09"), "bcn": ("mun", "08019"), "cat": ("mun", "17079"), "lle": ("mun", "25120"), "tar": ("mun", "43148"), "esp": ("esp", "")},
    "esp": {"gi": ("esp", ""), "bcn": ("mun", "28079"), "lle": ("mun", "08019"), "tar": ("mun", "07040"), "cat": ("mun", "29067")},
}
LLOGUER = {
    "gi": {"gi": ("ccaa", "09"), "bcn": ("mun", "08019"), "esp": ("esp", "")},
    "cat": {"gi": ("ccaa", "09"), "bcn": ("mun", "08019"), "esp": ("esp", "")},
    "esp": {"gi": ("esp", ""), "bcn": ("mun", "28079"), "lle": ("mun", "08019"), "tar": ("mun", "46250")},
}
CCAA_NOM = {"01": "Andalucía", "02": "Aragón", "03": "Asturias", "04": "Baleares", "05": "Canarias", "06": "Cantabria",
            "07": "Castilla y León", "08": "Castilla-La Mancha", "09": "Cataluña", "10": "C. Valenciana", "11": "Extremadura",
            "12": "Galicia", "13": "Madrid", "14": "Murcia", "15": "Navarra", "16": "País Vasco", "17": "La Rioja", "18": "Ceuta", "19": "Melilla"}
SECTORS = ["PRIMERA NECESIDAD", "COMERCIO MINORISTA", "OCIO Y HOSTELERIA", "TRANSPORTE Y GASOLINERAS"]
EDATS = ["16_29", "30_49", "50_64", "65+"]
RENDES = ["0_1000", "1000_2000", "2000_MAS"]
PAISOS = ["FRANCIA", "ALEMANIA", "REINO UNIDO", "PAISES BAJOS", "ITALIA", "PORTUGAL", "ESTADOS UNIDOS DE AMERICA", "CHINA", "JAPON", "COREA DEL SUR", "AUSTRALIA"]
REGIONS = ["LATINOAMERICA", "EUROPA DEL ESTE", "ORIENTE MEDIO", "AFRICA"]


def _nom(n: str) -> str:
    """«Coruña (A)» -> «A Coruña», «Palmas de Gran Canaria (Las)» -> «Las Palmas de Gran Canaria», «deTenerife» -> «de Tenerife»."""
    import re
    m = re.match(r"^(.*) \((\w+)\)$", n.strip())
    n = f"{m.group(2)} {m.group(1)}" if m else n
    return re.sub(r"de(?=[A-Z])", "de ", n)


def _amb() -> str:
    return "esp" if ESPANA else "cat" if len(AMBITO) > 1 else "gi"


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


def _x(mes: str) -> float:
    return round(int(mes[:4]) + (int(mes[5:7]) - 1) / 12, 4)


def _llegeix(nom: str) -> pd.DataFrame:
    f = P / f"{nom}.csv"
    if not f.exists():
        return pd.DataFrame()
    return pd.read_csv(f, dtype={"codi": str, "mes": str}, keep_default_na=False).assign(valor=lambda d: pd.to_numeric(d["valor"], errors="coerce"))


def _serie(d: pd.DataFrame, nivell: str, codi: str, des: str, dec=1) -> list:
    s = d[(d["nivell"] == nivell) & (d["codi"] == codi) & (d["mes"] >= des)].sort_values("mes")
    return [[_x(m), m, _r(v, dec)] for m, v in zip(s["mes"], s["valor"]) if pd.notna(v)]


def _mm3(s: list) -> list:
    """Media móvil de tres meses (los meses sueltos saltan mucho por el calendario: Semana Santa, días laborables)."""
    out = []
    for i in range(2, len(s)):
        v = [p[2] for p in s[i - 2:i + 1] if p[2] is not None]
        if len(v) == 3:
            out.append([s[i][0], s[i][1], _r(sum(v) / 3, 1)])
    return out


def _ult12(d: pd.DataFrame, ult: str) -> pd.DataFrame:
    """Filas de los últimos 12 meses hasta ult."""
    a = int(ult[:4]) * 12 + int(ult[5:7]) - 12
    des = f"{a // 12}-{a % 12 + 1:02d}"
    return d[(d["mes"] > des) & (d["mes"] <= ult)]


def _consum(c: pd.DataFrame, amb: str, res: dict) -> str | None:
    pres = c[c["canal"] == "pres"]
    tot = pres[pres["grup"] == "tot"]
    if tot.empty:
        return None
    ult = tot[tot["nivell"] == "esp"]["mes"].max()
    reg = "" if amb == "esp" else "09"
    nreg = "esp" if amb == "esp" else "ccaa"
    ser = {k: _mm3(_serie(tot, n, cd, DES_MM3)) for k, (n, cd) in CIUTATS[amb].items()}
    ser = {k: v for k, v in ser.items() if v}
    if ser:
        res["cbr_cons"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": False, "noms": f"cbr_c_{amb}", "series": ser}
    u12 = _ult12(tot, ult)
    mitj = u12.groupby(["nivell", "codi"])["valor"].mean()
    grups = []
    if amb == "esp":
        for cd, nom in CCAA_NOM.items():
            if ("ccaa", cd) in mitj:
                grups.append({"g": nom, "c": f"cbrc:{nom}", "gi": _r(mitj[("ccaa", cd)], 1)})
        grups.sort(key=lambda g: -g["gi"])
        if ("esp", "") in mitj:
            grups.append({"g": "España", "c": "z:esp", "esp": _r(mitj[("esp", "")], 1)})
    else:
        noms = res.setdefault("_noms", {})
        for (n, cd), v in mitj.items():
            if n == "mun":
                grups.append({"g": noms.get(cd, cd), "ine": cd, "gi": _r(v, 1)})
        grups.sort(key=lambda g: -g["gi"])
        if ("ccaa", "09") in mitj:
            grups.append({"g": "Cataluña", "c": "z:cat", "cat": _r(mitj[("ccaa", "09")], 1)})
        if ("esp", "") in mitj:
            grups.append({"g": "España", "c": "z:esp", "esp": _r(mitj[("esp", "")], 1)})
    if grups:
        res["cbr_munis"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": f"cbr_b_{amb}", "claus": ["gi", "cat", "esp"], "mes": ult, "grups": grups}
    # Canales de la región
    ser = {}
    for k, canal in (("gi", "pres"), ("cat", "ecom"), ("esp", "rec")):
        x = c[(c["canal"] == canal) & (c["grup"] == "tot")]
        s = _mm3(_serie(x, nreg, reg, DES_MM3))
        if s:
            ser[k] = s
    if ser:
        res["cbr_canal"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": False, "noms": "cbr_canal", "series": ser}
    # Sector, edad y renta (media de 12 meses)
    m12 = _ult12(pres, ult).groupby(["nivell", "codi", "grup"])["valor"].mean()
    grups = []
    for pref, llista in (("sec", SECTORS), ("edat", EDATS), ("ingr", RENDES)):
        for g in llista:
            k = f"{pref}:{g}"
            fila = {"g": k, "c": f"cbr:{k}"}
            if (nreg, reg, k) in m12:
                fila["gi"] = _r(m12[(nreg, reg, k)], 1)
            if amb != "esp" and ("esp", "", k) in m12:
                fila["esp"] = _r(m12[("esp", "", k)], 1)
            if len(fila) > 2:
                grups.append(fila)
    if grups:
        res["cbr_sec"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": f"cbr_r_{amb}", "claus": ["gi"] if amb == "esp" else ["gi", "esp"], "mes": ult, "grups": grups}
    return ult


def _turisme(t: pd.DataFrame, amb: str, res: dict):
    if t.empty:
        return
    reg, nreg = ("", "esp") if amb == "esp" else ("09", "ccaa")
    ser = {}
    ext = t[(t["tipus"] == "ext") & (t["grup"] == "tot")]
    dom = t[(t["tipus"] == "dom") & (t["grup"] == "tot")]
    # El total de España del turismo interior no viene sin sector: solo comunidades
    s = _mm3(_serie(ext, nreg, reg, DES_MM3))
    if s:
        ser["gi"] = s
    s = _mm3(_serie(dom, "ccaa", "09", DES_MM3)) if amb != "esp" else []
    if s:
        ser["cat"] = s
    if amb != "esp":
        s = _mm3(_serie(ext, "esp", "", DES_MM3))
        if s:
            ser["esp"] = s
    if ser:
        res["cbr_tur"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": False, "noms": f"cbr_t_{amb}", "series": ser}
    e = t[(t["tipus"] == "ext") & (t["nivell"] == nreg) & (t["codi"] == reg)]
    if e.empty:
        return
    ult = e["mes"].max()
    m12 = _ult12(e, ult).groupby("grup")["valor"].mean()
    grups = []
    for g in [*(f"pais:{p}" for p in PAISOS), *(f"reg:{r}" for r in REGIONS)]:
        if g in m12:
            grups.append({"g": g, "c": f"cbr:{g}", "gi": _r(m12[g], 1)})
    grups.sort(key=lambda g: -g["gi"])
    if "tot" in m12:
        grups.append({"g": "tot", "c": "cbr:tot_ext", "esp": _r(m12["tot"], 1)})
    if grups:
        res["cbr_tur_pais"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": f"cbr_tp_{amb}", "claus": ["gi", "esp"], "mes": ult, "grups": grups}


def _habitatge(h: pd.DataFrame, amb: str, res: dict) -> dict:
    x = {}
    if h.empty:
        return x
    acc = h[h["ind"] == "acc"]
    ser = {k: _serie(acc, n, cd, DES_ACC, 1) for k, (n, cd) in CAPITALS[amb].items()}
    ser = {k: v for k, v in ser.items() if v}
    if ser:
        res["cbr_acc"] = {"tipus": "linia", "u": "", "dec": 1, "zero": False, "noms": f"cbr_a_{amb}", "series": ser}
    ult = acc["mes"].max()
    u = acc[acc["mes"] == ult]
    caps = u[u["nivell"] == "mun"].sort_values("valor", ascending=False)
    grups = []
    for cd, nom, v in zip(caps["codi"], caps["nom"], caps["valor"]):
        pr = cd[:2]
        k = ("gi" if cd == "17079" else "cat" if pr in ("08", "25", "43") else "esp") if amb == "gi" else ("gi" if pr in AMBITO else "esp") if amb == "cat" else "gi"
        grups.append({"g": _nom(nom), "ine": cd, k: _r(v, 1)})
    esp = u[u["nivell"] == "esp"]["valor"]
    if grups:
        res["cbr_acc_cap"] = {"tipus": "barres", "u": "", "dec": 1, "noms": f"cbr_ac_{amb}", "claus": ["gi", "cat", "esp"] if amb == "gi" else ["gi", "esp"],
                              "mes": ult, "grups": grups, "abs": {"esp": _r(esp.iloc[0], 1) if len(esp) else None, "n": len(grups)}}
    x["acc_esp"] = _r(esp.iloc[0], 1) if len(esp) else None
    x["acc_mes"] = ult
    # Esfuerzo del alquiler por comunidad
    esf = h[h["ind"] == "esf"]
    ue = esf["mes"].max() if len(esf) else None
    if ue:
        u = esf[esf["mes"] == ue]
        grups = []
        for cd, v in zip(u[u["nivell"] == "ccaa"]["codi"], u[u["nivell"] == "ccaa"]["valor"]):
            nom = CCAA_NOM.get(cd, cd)
            grups.append({"g": nom, "c": f"cbrc:{nom}", ("gi" if cd == "09" and amb != "esp" else "cat" if amb != "esp" else "gi"): _r(v, 1)})
        grups.sort(key=lambda g: -(g.get("gi") if g.get("gi") is not None else g.get("cat")))
        ve = u[u["nivell"] == "esp"]["valor"]
        if len(ve):
            grups.append({"g": "España", "c": "z:esp", "esp": _r(ve.iloc[0], 1)})
        res["cbr_esf"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": f"cbr_e_{amb}", "claus": ["gi", "cat", "esp"], "mes": ue, "grups": grups}
        x["esf_esp"] = _r(ve.iloc[0], 1) if len(ve) else None
        vr = u[(u["nivell"] == "ccaa") & (u["codi"] == "09")]["valor"]
        x["esf_cat"] = _r(vr.iloc[0], 1) if len(vr) else None
        x["esf_mes"] = ue
    rec = h[h["ind"] == "rec"]
    ser = {k: _serie(rec, n, cd, DES_ACC) for k, (n, cd) in LLOGUER[amb].items()}
    ser = {k: v for k, v in ser.items() if v}
    if ser:
        res["cbr_lloguer"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": False, "noms": f"cbr_l_{amb}", "series": ser}
    return x


def _salaris(s: pd.DataFrame, amb: str, res: dict):
    if s.empty:
        return
    reg, nreg = ("", "esp") if amb == "esp" else ("09", "ccaa")
    tot = s[s["grup"] == "tot"]
    ser = {"gi": _serie(tot, nreg, reg, "2018-01")}
    if amb != "esp":
        ser["esp"] = _serie(tot, "esp", "", "2018-01")
    ser = {k: v for k, v in ser.items() if v}
    if ser:
        res["cbr_sal"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": False, "noms": f"cbr_r_{amb}", "series": ser}
    ult = s[(s["nivell"] == nreg) & (s["codi"] == reg)]["mes"].max()
    u = s[s["mes"] == ult]
    grups = []
    for g in ["tot", "edat:1", "edat:2", "edat:3", "gen:M", "gen:V", "pubpri:PRI", "pubpri:PUB"]:
        fila = {"g": g, "c": f"cbrs:{g}"}
        a = u[(u["nivell"] == nreg) & (u["codi"] == reg) & (u["grup"] == g)]["valor"]
        if len(a):
            fila["gi"] = _r(a.iloc[0], 1)
        if amb != "esp":
            b = u[(u["nivell"] == "esp") & (u["grup"] == g)]["valor"]
            if len(b):
                fila["esp"] = _r(b.iloc[0], 1)
        if len(fila) > 2:
            grups.append(fila)
    if grups:
        res["cbr_sal_grup"] = {"tipus": "barres", "u": "%", "dec": 1, "noms": f"cbr_r_{amb}", "claus": ["gi"] if amb == "esp" else ["gi", "esp"], "mes": ult, "grups": grups}
    # Ranking de comunidades en el titular
    cc = u[(u["nivell"] == "ccaa") & (u["grup"] == "tot")].sort_values("valor", ascending=False)
    if len(cc) and "cbr_sal" in res:
        llista = list(cc["codi"])
        res["cbr_sal"]["abs"] = {"pos": llista.index("09") + 1 if "09" in llista else None, "n": len(llista),
                                 "max": CCAA_NOM.get(llista[0]), "vmax": _r(cc["valor"].iloc[0], 1),
                                 "min": CCAA_NOM.get(llista[-1]), "vmin": _r(cc["valor"].iloc[-1], 1)}


def construir(ines: list[str] | None = None, noms: dict[str, str] | None = None) -> dict:
    res = {"prov": {}, "mun": {}, "x": None, "resum": "sin datos"}
    c, h, s, t = _llegeix("consum"), _llegeix("habitatge"), _llegeix("salaris"), _llegeix("turisme")
    if c.empty and h.empty:
        return res
    amb = _amb()
    G = {"_noms": dict(noms or {})}
    ult = _consum(c, amb, G) if len(c) else None
    _turisme(t, amb, G)
    xh = _habitatge(h, amb, G)
    _salaris(s, amb, G)
    G.pop("_noms", None)
    res["prov"] = G
    # Ficha: gasto (36 meses) y vivienda de cada municipio que tenga datos
    ines = set(ines or [])
    pres = c[(c["canal"] == "pres") & (c["grup"] == "tot") & (c["nivell"] == "mun")] if len(c) else c
    mun = {}
    for cd, g in (pres.groupby("codi") if len(pres) else []):
        if ines and cd not in ines:
            continue
        g = g.sort_values("mes")
        g = g[g["mes"] >= DES_CONS]
        mun.setdefault(cd, {})["c"] = {m: _r(v, 1) for m, v in zip(g["mes"], g["valor"])}
        mun[cd]["c12"] = _r(_ult12(g, g["mes"].max())["valor"].mean(), 1)
    for ind in ("acc", "esf", "rec"):
        x = h[(h["ind"] == ind) & (h["nivell"] == "mun")] if len(h) else h
        for cd, g in (x.groupby("codi") if len(x) else []):
            if ines and cd not in ines:
                continue
            g = g[g["mes"] >= DES_ACC].sort_values("mes")
            mun.setdefault(cd, {})[ind] = {m: _r(v, 1) for m, v in zip(g["mes"], g["valor"])}
            if ind == "acc":
                # puesto entre las 50 capitales el último mes
                u = h[(h["ind"] == "acc") & (h["nivell"] == "mun") & (h["mes"] == g["mes"].max())].sort_values("valor", ascending=False)
                mun[cd]["acc_pos"] = [list(u["codi"]).index(cd) + 1, len(u)]
    res["mun"] = mun
    # Región para la ficha y el titular
    reg, nreg = ("", "esp") if amb == "esp" else ("09", "ccaa")
    x = {"mes": ult, **xh}
    if len(c):
        r = c[(c["canal"] == "pres") & (c["grup"] == "tot") & (c["nivell"] == nreg) & (c["codi"] == reg) & (c["mes"] >= DES_CONS)].sort_values("mes")
        x["reg"] = {m: _r(v, 1) for m, v in zip(r["mes"], r["valor"])}
        x["reg12"] = _r(_ult12(r, r["mes"].max())["valor"].mean(), 1) if len(r) else None
    if len(h):
        r = h[(h["ind"] == "acc") & (h["nivell"] == nreg) & (h["codi"] == reg) & (h["mes"] >= DES_ACC)].sort_values("mes")
        x["acc_reg"] = {m: _r(v, 1) for m, v in zip(r["mes"], r["valor"])}
    res["x"] = x
    res["resum"] = f"CaixaBank Research hasta {ult}: {len(G)} gráficos ({', '.join(sorted(G))}); {len(mun)} municipios en la ficha"
    return res


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:500])
    for k, v in list(r["mun"].items())[:3]:
        print(k, json.dumps(v, ensure_ascii=False)[:300])
