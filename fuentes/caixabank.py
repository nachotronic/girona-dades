"""CaixaBank Research, portal «Economía en tiempo real» (realtimeeconomics.caixabankresearch.com).

Indicadores mensuales hechos con datos internos anonimizados de CaixaBank (pagos con tarjeta, nóminas, recibos):
el portal los dibuja a partir de CSV públicos en /deployedfiles/cabk_realtime/Estaticos/assets/data/<tema>/.
Todas las cifras son variaciones interanuales o ratios, no euros. Columnas de los CSV:
  DES_INDICATOR, GEO_LEVEL (TOTAL | CC.AA. | MUN | capital de provincia), DATE (AAAA-MM-01), DES_TYPE,
  ID_CCAA (110 + código INE de la comunidad), ID_MUNI (código INE), DES_MUNI,
  DES_CLUSTER_1/2/3 (+ _OPTION: sector, edad, renta, país...), DES_VALUE (variacion_interanual, ratio...), VALUE.

Ficheros que se usan (el de la curva de Lorenz y los de desigualdad no: el Gini es una diferencia frente a
febrero de 2020, difícil de explicar):
  consumer/RTE_CONS_PRES.csv     gasto con tarjeta en tienda (presencial): España, comunidades y 207 municipios
                                 de más de 35.000 habitantes; por sector, edad y renta (España y comunidades)
  consumer/RTE_CONS_ECOM.csv     compras por internet (España y comunidades)
  consumer/RTE_CONS_REC.csv      recibos domiciliados (España y comunidades)
  housing/RTE_INMO.csv           ratio de accesibilidad: años de renta bruta del hogar para comprar una vivienda
                                 (España, comunidades y las 50 capitales de provincia; media móvil)
  housing/RTE_INMO_ESFUERZO.csv  esfuerzo del alquiler: parte de los ingresos que se va en el alquiler
  housing/RTE_INMO_RECIBO_A_RECIBO.csv  subida interanual del recibo del alquiler (mismo contrato)
  wages/RTE_SALARIOS_VIS.csv     subida interanual del salario mediano (media de dos meses), España y comunidades
  tourism/RTE_TUR_INT_EXTRANJEROS.csv  gasto con tarjetas extranjeras, por país y sector (comunidades)
  tourism/RTE_TUR_INT_DOMESTICO.csv    gasto de residentes en España fuera de su comunidad, por sector

Salida en data/processed/caixabank/ (valores en %, salvo el ratio de accesibilidad, en años):
  consum.csv     mes, nivell (esp|ccaa|mun), codi, canal (pres|ecom|rec), grup, valor
  habitatge.csv  mes, ind (acc|esf|rec), nivell (esp|ccaa|mun), codi, nom, valor
  salaris.csv    mes, nivell (esp|ccaa), codi, grup, valor
  turisme.csv    mes, tipus (ext|dom), nivell (esp|ccaa), codi, grup, valor
Los municipios del gasto se guardan solo si son del ámbito; comunidades y capitales, siempre todas (rankings).
"""
from __future__ import annotations

import io

import pandas as pd

from .ambito import es_del_ambito
from .comun import carpeta, get

BASE = "https://realtimeeconomics.caixabankresearch.com/deployedfiles/cabk_realtime/Estaticos/assets/data"
NIVELL = {"TOTAL": "esp", "CC.AA.": "ccaa", "MUN": "mun", "capital de provincia": "mun"}
# Grupos de los cortes: columna DES_CLUSTER_1 -> prefijo
CLUSTER = {"AGRUPACION_SECTORES": "sec", "FRANJA_EDAD": "edat", "FRANJA_INGRESOS": "ingr", "COD_FRANJA_EDAD": "edat",
           "COD_GENERO": "gen", "COD_SECTOR_PUBPRI": "pubpri", "DES_SECTOR": "sec", "DES_PAIS": "pais"}


def _csv(ruta: str) -> pd.DataFrame:
    r = get(f"{BASE}/{ruta}", timeout=300)
    return pd.read_csv(io.BytesIO(r.content), dtype=str, keep_default_na=False, encoding="utf-8", encoding_errors="replace")


def _arregla(txt: str) -> str:
    """Algunos nombres vienen con la codificación doble («MÃ¡laga»): se deshace si se puede."""
    try:
        return txt.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return txt


def _base(d: pd.DataFrame) -> pd.DataFrame:
    """Columnas comunes: mes, nivell, codi (comunidad '09' o municipio '17079'; '' para España) y valor numérico."""
    d = d.copy()
    d["mes"] = d["DATE"].str[:7].where(d["DATE"].str.contains("-"), d["DATE"].str[:4] + "-" + d["DATE"].str[4:6])
    d["nivell"] = d["GEO_LEVEL"].map(NIVELL)
    d["codi"] = ""
    cc = d["nivell"] == "ccaa"
    d.loc[cc, "codi"] = d.loc[cc, "ID_CCAA"].str[-2:]
    mu = d["nivell"] == "mun"
    d.loc[mu, "codi"] = d.loc[mu, "ID_MUNI"].str.zfill(5)
    d["valor"] = pd.to_numeric(d["VALUE"], errors="coerce")
    return d[d["nivell"].notna() & d["valor"].notna()]


def _grup(d: pd.DataFrame) -> pd.Series:
    """'tot', 'sec:OCIO Y HOSTELERIA', 'edat:16_29', 'pais:FRANCIA' (el nivel más fino del corte)..."""
    c1 = d["DES_CLUSTER_1"].map(CLUSTER)
    o1 = d["DES_CLUSTER_1_OPTION"]
    o2 = d.get("DES_CLUSTER_2_OPTION", pd.Series("TOTAL", index=d.index))
    # Países: DES_CLUSTER_1_OPTION es la región y DES_CLUSTER_2_OPTION el país (o TOTAL si la fila es la región)
    fi = o2.where(d["DES_CLUSTER_1"].eq("DES_PAIS") & o2.ne("TOTAL") & o2.ne(""), o1)
    reg = d["DES_CLUSTER_1"].eq("DES_PAIS") & (o2.eq("TOTAL") | o2.eq(""))
    g = c1.where(~reg, "reg") + ":" + fi
    return g.where(c1.notna() & o1.ne("TOTAL"), "tot")


def _consum() -> pd.DataFrame:
    parts = []
    for fitxer, canal in (("RTE_CONS_PRES", "pres"), ("RTE_CONS_ECOM", "ecom"), ("RTE_CONS_REC", "rec")):
        d = _csv(f"consumer/{fitxer}.csv")
        d = _base(d[d["DES_VALUE"] == "variacion_interanual"])
        d = d[(d["nivell"] != "mun") | d["codi"].map(es_del_ambito)]
        d["canal"] = canal
        d["grup"] = _grup(d)
        parts.append(d)
    t = pd.concat(parts, ignore_index=True)
    t["valor"] = (t["valor"] * 100).round(2)
    return t[["mes", "nivell", "codi", "canal", "grup", "valor"]].drop_duplicates(["mes", "nivell", "codi", "canal", "grup"], keep="last")


def _habitatge() -> pd.DataFrame:
    parts = []
    for fitxer, ind, f in (("RTE_INMO", "acc", 1), ("RTE_INMO_ESFUERZO", "esf", 100), ("RTE_INMO_RECIBO_A_RECIBO", "rec", 100)):
        d = _base(_csv(f"housing/{fitxer}.csv"))
        d["ind"] = ind
        d["nom"] = d["DES_MUNI"].map(_arregla).where(d["nivell"] == "mun", "")
        d["valor"] = (d["valor"] * f).round(3 if ind == "acc" else 2)
        parts.append(d)
    t = pd.concat(parts, ignore_index=True)
    return t[["mes", "ind", "nivell", "codi", "nom", "valor"]].drop_duplicates(["mes", "ind", "nivell", "codi"], keep="last")


def _salaris() -> pd.DataFrame:
    d = _csv("wages/RTE_SALARIOS_VIS.csv")
    d = _base(d[(d["DES_VALUE"] == "variacion_interanual") & d["DES_INDICATOR"].isin(["TOTAL", "CCAA", "EDAD", "GENERO", "SECTPUBPRI", "CCAA_EDAD", "CCAA_GENERO", "CCAA_SECTPUBPRI"])])
    d["grup"] = _grup(d)
    d["valor"] = (d["valor"] * 100).round(2)
    return d[["mes", "nivell", "codi", "grup", "valor"]].drop_duplicates(["mes", "nivell", "codi", "grup"], keep="last")


def _turisme() -> pd.DataFrame:
    parts = []
    for fitxer, tipus in (("RTE_TUR_INT_EXTRANJEROS", "ext"), ("RTE_TUR_INT_DOMESTICO", "dom")):
        d = _csv(f"tourism/{fitxer}.csv")
        d = _base(d[d["DES_VALUE"] == "variacion_interanual"])
        d["tipus"] = tipus
        d["grup"] = _grup(d)
        parts.append(d)
    t = pd.concat(parts, ignore_index=True)
    t["valor"] = (t["valor"] * 100).round(2)
    return t[["mes", "tipus", "nivell", "codi", "grup", "valor"]].drop_duplicates(["mes", "tipus", "nivell", "codi", "grup"], keep="last")


def ejecutar() -> str:
    dir_ = carpeta("caixabank")
    res = {}
    for nom, fn in (("consum", _consum), ("habitatge", _habitatge), ("salaris", _salaris), ("turisme", _turisme)):
        t = fn()
        t = t.sort_values([c for c in t.columns if c != "valor"])
        if t.empty:
            raise RuntimeError(f"CaixaBank Research: {nom} sin filas")
        t.to_csv(dir_ / f"{nom}.csv", index=False)
        res[nom] = (len(t), t["mes"].max())
    c = res["consum"]
    return f"CaixaBank Research: gasto {c[0]} filas hasta {c[1]}; vivienda hasta {res['habitatge'][1]}, salarios hasta {res['salaris'][1]}, turismo hasta {res['turisme'][1]}"
