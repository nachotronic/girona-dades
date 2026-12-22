"""Cataluña frente a España (y la provincia, cuando hay dato): indicadores que el INE, el Banco de España y
Sanidad solo dan por comunidad autónoma, más la población trimestral por provincia.

INE (API Tempus, servicios.ine.es):
  76847  ECV: riesgo de pobreza o exclusión (AROPE, objetivo 2030) y sus componentes por CCAA
  76846  ECV: desigualdad (S80/S20 y Gini) por CCAA
  9972   ECV: personas con carencia material por CCAA (vacaciones, imprevistos, temperatura, retrasos…)
  9990   ECV: personas según dificultad para llegar a fin de mes por CCAA
  28191  Encuesta anual de estructura salarial: ganancia media anual por sexo y CCAA
  79662  ETCL: coste laboral por trabajador y mes por CCAA (trimestral)
  75808  Índice de comercio al por menor por CCAA, precios constantes (mensual)
  59589  Estadística Continua de Población: población residente por provincia (trimestral; se filtra
         «todas las edades» porque la tabla entera supera el límite de la API)

Banco de España, Boletín estadístico, capítulo 13 (deuda según el Protocolo de Déficit Excesivo):
  be1309.csv  deuda PDE de las CCAA (miles de euros), trimestral
  be1310.csv  deuda PDE de las CCAA en % del PIB, trimestral

Ministerio de Sanidad, SISLE-SNS: «Datos por comunidad autónoma» (PDF semestral, junio y diciembre). Se leen la
lista de espera quirúrgica (pacientes, tasa por 1.000 habitantes, días de espera, % con más de 6 meses) y la de
consultas externas (pacientes, tasa, días). Los informes de cada semestre salen de listaEsperaInfAntCCAA.htm y el
último de listaEspera.htm. El PDF no trae el total de España: se calcula con todas las comunidades (pacientes:
suma; días: media ponderada por pacientes; tasa: pacientes / población implícita en la tasa).

Salida en data/processed/comparativa/ine.csv: taula, serie (nombre del INE sin la zona), zona, periodo, valor.
  zona: cat, esp y, en la ECP, gi/bcn/lle/tar (provincias).
  data/processed/comparativa/bde.csv: serie (deute = miles de €, deute_pib = % del PIB), zona (cat = Cataluña,
  ccaa = todas las comunidades), trimestre (AAAA-MM del último mes), valor.
  data/processed/comparativa/sisle.csv: serie (pacients, taxa, dies, mes6; cons_pacients, cons_taxa, cons_dies),
  zona (cat, esp y las otras comunidades con su nombre en minúsculas), periodo (AAAA-06 o AAAA-12), valor.
  periodo: AAAA (anual), AAAAT1..4 (trimestral), AAAA-MM (mensual) o AAAA-MM-DD (ECP).
"""
from __future__ import annotations

import csv
import io
import re

import pandas as pd

from .comun import carpeta, get

API = "https://servicios.ine.es/wstempus/js/ES"
TAULES = {
    "76847": ("ecv_arope", "anual"),
    "76846": ("ecv_desig", "anual"),
    "9972": ("ecv_carencia", "anual"),
    "9990": ("ecv_finmes", "anual"),
    "28191": ("eaes", "anual"),
    "79662": ("etcl", "trim"),
    "75808": ("icm", "mes"),
}
ZONES = {"Cataluña": "cat", "Total Nacional": "esp", "Total nacional": "esp", "Nacional": "esp"}
PROV = {"Girona": "gi", "Barcelona": "bcn", "Lleida": "lle", "Tarragona": "tar", "Total Nacional": "esp"}
# Filtros de series por tabla (para no guardar miles de series que no se usan)
FILTRE = {
    "79662": lambda n: n.startswith(("Cataluña. Industria, construcción y servicios", "Total Nacional. Industria, construcción y servicios")),
    "75808": lambda n: "General." in n and ("Índice." in n or "Variación anual." in n),
    "28191": lambda n: "Dato base" in n,
}


def _zona(nom: str, mapa: dict) -> tuple[str | None, str]:
    parts = [p.strip() for p in nom.split(".")]
    for i, p in enumerate(parts):
        if p in mapa:
            resta = ". ".join(x for j, x in enumerate(parts) if j != i and x)
            return mapa[p], resta
    return None, nom


def _periode(p: dict, freq: str) -> str:
    a, f = p.get("Anyo"), p.get("FK_Periodo")
    if freq == "anual":
        return str(a)
    if freq == "trim":
        return f"{a}T{int(f) - 18}"  # FK_Periodo 19..22 = T1..T4
    return f"{a}-{int(f):02d}"  # mensual: FK_Periodo 1..12


def _taula(ident: str, freq: str, nult: int = 400) -> list[tuple]:
    d = get(f"{API}/DATOS_TABLA/{ident}?nult={nult}", timeout=600).json()
    if isinstance(d, dict):
        raise RuntimeError(str(d)[:200])
    filtre = FILTRE.get(ident, lambda n: True)
    out = []
    for s in d:
        nom = s.get("Nombre", "")
        z, serie = _zona(nom, ZONES)
        if not z or not filtre(nom):
            continue
        for p in s.get("Data", []):
            if p.get("Valor") is None:
                continue
            out.append((TAULES[ident][0], serie, z, _periode(p, freq), float(p["Valor"])))
    return out


def _ecp() -> list[tuple]:
    """Población residente por provincia, todas las edades (59589, con los trimestres provisionales). La tabla entera supera el límite de volumen
    de la API: se pide provincia a provincia (tv=115:<id>) con «todas las edades» (tv=356:15668)."""
    out = []
    for z, tv in {"gi": "115:18", "bcn": "115:9", "lle": "115:26", "tar": "115:43", "esp": "349:16473"}.items():
        d = get(f"{API}/DATOS_TABLA/59589?tv=356:15668&tv={tv}&nult=300&tip=A", timeout=600).json()
        if isinstance(d, dict):
            raise RuntimeError(f"{z}: {str(d)[:200]}")
        s = next((x for x in d if x.get("Nombre", "").startswith("Total") and "Hombres" not in x["Nombre"] and "Mujeres" not in x["Nombre"]), None)
        if s is None:
            raise RuntimeError(f"{z}: sin la serie de ambos sexos")
        out += [("ecp", "Población", z, p["Fecha"][:10], float(p["Valor"])) for p in s.get("Data", []) if p.get("Valor") is not None]
    return out


BDE = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{}.csv"
MESOS = {m: i + 1 for i, m in enumerate(["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC"])}


def _bde_csv(txt: str, serie: str) -> list[tuple]:
    files = list(csv.reader(io.StringIO(txt)))
    desc = next(f for f in files if f and f[0].startswith("DESCRIPCI") and "SERIE" in f[0])
    cols = {}
    for i, d in enumerate(desc[1:], 1):
        if re.search(r"CCAA\. Deuda PDE\. Total", d):
            cols[i] = "ccaa"
        elif re.search(r"CCAA\. Catalu.a\. Deuda PDE\. Total", d):
            cols[i] = "cat"
    if set(cols.values()) != {"ccaa", "cat"}:
        raise RuntimeError(f"{serie}: no se encuentran las columnas de Cataluña y del total de CCAA")
    out = []
    for f in files:
        m = re.match(r"^([A-Z]{3}) (\d{4})$", f[0].strip()) if f else None
        if not m or m.group(1) not in MESOS:
            continue
        for i, z in cols.items():
            try:
                out.append((serie, z, f"{m.group(2)}-{MESOS[m.group(1)]:02d}", float(f[i])))
            except (ValueError, IndexError):
                pass
    return out


def _bde() -> list[tuple]:
    out = []
    for fitxer, serie in (("be1309", "deute"), ("be1310", "deute_pib")):
        out += _bde_csv(get(BDE.format(fitxer), timeout=180).content.decode("latin-1"), serie)
    return out


SAN = "https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/"
CCAA_SISLE = ["ANDALUC", "ARAG", "ASTURIAS", "BALEARES", "CANARIAS", "CANTABRIA", "CASTILLA Y LE", "CASTILLA-LA MANCHA",
              "CASTILLA LA MANCHA", "CATALU", "VALENCIANA", "EXTREMADURA", "GALICIA", "MADRID", "MURCIA", "NAVARRA",
              "PA[IÍ]S VASCO", "RIOJA", "CEUTA", "MELILLA"]
FILA = re.compile(r"^([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\.,' -]*?)\s+((?:[\d\.,]+|-+)(?:\s+(?:[\d\.,]+|-+))*)\s*$")
NOM_CCAA = re.compile("|".join(CCAA_SISLE))
MESOS_SISLE = {"ene": 1, "jun": 6, "junio": 6, "dic": 12, "diciembre": 12}


def _num(x: str) -> float | None:
    x = x.strip()
    if x == "" or set(x) == {"-"}:
        return None
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", x):  # 208.214
        return float(x.replace(".", ""))
    return float(x.replace(".", "").replace(",", "."))


def _zona_sisle(nom: str) -> str:
    import unicodedata
    n = unicodedata.normalize("NFKD", nom.strip().lower()).encode("ascii", "ignore").decode()
    n = re.sub(r"\s+", " ", n)
    if "catalu" in n:
        return "cat"
    for pat, z in (("asturias", "asturias"), ("navarra", "navarra"), ("rioja", "rioja"), ("valencian", "valencia"),
                   ("la mancha", "castilla-la mancha"), ("castilla y leon", "castilla y leon"), ("murcia", "murcia")):
        if pat in n:
            return z
    return n


def _sisle_blocs(text_pagines: list[str]) -> dict:
    """Bloques de filas por comunidad de cada lista: {"q": [bloque, ...], "c": [...]}, bloque = {zona: [valores]}.
    Un bloque se cierra cuando una comunidad se repite o cuando, con la tabla ya completa, aparece otra línea."""
    blocs, llista, act, cap = {"q": [], "c": []}, None, None, []
    for txt in text_pagines:
        for l in (txt or "").splitlines():
            u = l.strip()
            if not u:
                continue
            up = u.upper()
            if "ESPERA DE CONSULTAS" in up or "CONSULTAS EXTERNAS" in up:
                if llista != "c":
                    llista, act = "c", None
            elif "ESPERA QUIR" in up:
                if llista != "q":
                    llista, act = "q", None
            m = FILA.match(u)
            if not (m and llista and NOM_CCAA.search(m.group(1))):
                if act is not None and len(act) >= 17:
                    act = None
                if act is None:
                    cap.append(u)
                continue
            z = _zona_sisle(m.group(1))
            if act is None or z in act:
                act = {"_cap": " ".join(cap[-12:])}
                cap = []
                blocs[llista].append(act)
            act[z] = [_num(x) for x in m.group(2).split()]
    return blocs


def _sisle_pdf(contingut: bytes) -> dict:
    """{(serie, zona): valor} de un PDF «Datos por comunidad autónoma».

    Quirúrgica: bloques 1-4 = pacientes, tasa, días y % de más de 6 meses por especialidad. Consultas: bloques 1-3 =
    pacientes, tasa y días. La columna TOTAL va al final (informes recientes), al principio (consultas antiguas) o no
    existe (quirúrgica antigua): se detecta con la suma de los pacientes y, si falta, se calcula (tasa = suma; días y %
    = media ponderada por los pacientes de cada especialidad)."""
    import pypdf
    r = pypdf.PdfReader(io.BytesIO(contingut))
    return _sisle_valors(_sisle_blocs([pg.extract_text() or "" for pg in r.pages]))


def _sisle_valors(blocs: dict) -> dict:
    out = {}
    for llista, caps in (("q", ["pacients", "taxa", "dies", "mes6"]), ("c", ["pacients", "taxa", "dies"])):
        bs = [b for b in blocs[llista] if len(b) >= 16][: len(caps)]
        if not bs:
            continue
        pac = {z: v for z, v in bs[0].items() if z != "_cap"}
        cap0 = bs[0]["_cap"]
        if re.search(r"(Aut[oó]noma|^)\s*TOTAL\b", cap0):
            pos = "ini"
        elif re.search(r"\bTOTAL\b", cap0):
            pos = "fi"
        else:
            pos = None
        pre = "" if llista == "q" else "cons_"
        for cap, b in zip(caps, bs):
            for z, v in b.items():
                if z == "_cap":
                    continue
                if pos == "fi":
                    val = v[-1]
                elif pos == "ini":
                    val = v[0]
                else:
                    pz = pac.get(z)
                    if cap == "pacients":
                        val = sum(x or 0 for x in v)
                    elif cap == "taxa":
                        val = sum(x or 0 for x in v)
                    elif pz and len(pz) == len(v) and sum(a or 0 for a, x in zip(pz, v) if x is not None):
                        val = sum((a or 0) * (x or 0) for a, x in zip(pz, v)) / sum(a or 0 for a, x in zip(pz, v) if x is not None)
                    else:
                        val = None
                if val is not None:
                    out[(pre + cap, z)] = val
    return out


def _sisle_esp(d: dict) -> dict:
    """Añade el total de España calculado con todas las comunidades (días y %: media ponderada por pacientes con las
    comunidades que tienen el dato, si suman al menos el 95 % de los pacientes)."""
    for pre in ("", "cons_"):
        zs = [z for (k, z) in d if k == pre + "pacients" and z != "esp"]
        pac = {z: d[(pre + "pacients", z)] for z in zs}
        if len(pac) < 15:
            continue
        tot = sum(pac.values())
        d[(pre + "pacients", "esp")] = tot
        for k in ("dies", "mes6") if pre == "" else ("dies",):
            ok = [z for z in zs if d.get((pre + k, z)) is not None]
            pes = sum(pac[z] for z in ok)
            if pes >= 0.95 * tot:
                d[(pre + k, "esp")] = sum(pac[z] * d[(pre + k, z)] for z in ok) / pes
        ok = [z for z in zs if d.get((pre + "taxa", z))]
        pes = sum(pac[z] for z in ok)
        if pes >= 0.95 * tot:
            d[(pre + "taxa", "esp")] = pes / sum(pac[z] / d[(pre + "taxa", z)] for z in ok)
    return d


def _sesion_head(u: str) -> bool:
    import requests
    r = requests.head(u, timeout=60, allow_redirects=True)
    return r.ok and "pdf" in r.headers.get("content-type", "")


def _sisle(fets: set[str] = frozenset()) -> tuple[list[tuple], list[str]]:
    """Semestres de SISLE. Las páginas con la lista de PDF desaparecieron en dic-2026 (404), pero los PDF siguen en
    SAN/docs/: si no hay lista, se prueban los nombres habituales de los semestres que aún no están en `fets`."""
    import datetime as dt
    import urllib.parse
    enllacos = {}
    for pag in ("ListaEsperaInfAntCCAA.htm", "listaEspera.htm"):
        try:
            h = get(SAN + pag, timeout=120, reintentos=1).text
        except Exception:  # noqa: BLE001 - página retirada
            continue
        for href in re.findall(r'href="([^"]+\.pdf)"', h, flags=re.I):
            u = urllib.parse.urljoin(SAN + pag, href.strip())
            n = u.rsplit("/", 1)[-1].lower()
            if not re.search(r"ccaa|comunidades", n):
                continue
            m = re.search(r"(ene|jun|dic|junio|diciembre)[_ ]?(\d{2,4})", n)
            if not m:
                continue
            a = int(m.group(2)) + (2000 if len(m.group(2)) == 2 else 0)
            enllacos[f"{a}-{MESOS_SISLE[m.group(1)]:02d}"] = u
    avui = dt.date.today()
    for a in range(avui.year - 1, avui.year + 1):
        for m, mm in (("jun", 6), ("dic", 12)):
            per = f"{a}-{mm:02d}"
            if per in enllacos or per in fets or (a, mm) > (avui.year, avui.month):
                continue
            for nom in (f"Datos_ccaa_{m}{a}", f"Datos_ccaa_{m}{a}_", f"Datos_ccaa_{m}{a % 100}", f"Datos_ccaa_{m}{a}_rectificado"):
                u = f"{SAN}docs/{nom}.pdf"
                try:
                    if _sesion_head(u):
                        enllacos[per] = u
                        break
                except Exception:  # noqa: BLE001
                    pass
    out, lin = [], []
    for per, u in sorted(enllacos.items()):
        try:
            d = _sisle_esp(_sisle_pdf(get(u, timeout=180).content))
            if ("dies", "cat") not in d:
                lin.append(f"SISLE {per}: sin datos de Cataluña")
                continue
            out += [(k, z, per, v) for (k, z), v in d.items()]
        except Exception as e:  # noqa: BLE001 - un semestre roto no para los demás
            lin.append(f"SISLE {per}: ERROR {type(e).__name__}: {str(e)[:80]}")
    return out, lin


def ejecutar() -> str:
    d = carpeta("comparativa")
    files, lin = [], []
    for ident, (k, freq) in TAULES.items():
        try:
            f = _taula(ident, freq)
            files += f
            pers = sorted({x[3] for x in f})
            lin.append(f"INE {ident} ({k}): {len(f)} valores, {pers[0]}–{pers[-1]}" if f else f"INE {ident} ({k}): ERROR sin series de Cataluña")
        except Exception as e:  # noqa: BLE001 - cada tabla por separado
            lin.append(f"INE {ident} ({k}): ERROR {type(e).__name__}: {str(e)[:120]}")
    try:
        f = _ecp()
        files += f
        lin.append(f"INE 59589 (ecp): {len(f)} valores, último {max(x[3] for x in f)}")
    except Exception as e:  # noqa: BLE001
        lin.append(f"INE 59589 (ecp): ERROR {type(e).__name__}: {str(e)[:120]}")
    try:
        b = _bde()
        pd.DataFrame(b, columns=["serie", "zona", "trimestre", "valor"]).to_csv(d / "bde.csv", index=False)
        lin.append(f"BdE deuda de las CCAA: {len(b)} valores, último {max(x[2] for x in b)}")
    except Exception as e:  # noqa: BLE001
        lin.append(f"BdE deuda de las CCAA: ERROR {type(e).__name__}: {str(e)[:120]}")
    try:
        f_sl = d / "sisle.csv"
        vell = pd.read_csv(f_sl, dtype={"periodo": str}) if f_sl.exists() else pd.DataFrame(columns=["serie", "zona", "periodo", "valor"])
        sl, err = _sisle(set(vell["periodo"]))
        nou = pd.DataFrame(sl, columns=["serie", "zona", "periodo", "valor"])
        tot = pd.concat([vell[~vell["periodo"].isin(set(nou["periodo"]))], nou]).sort_values(["periodo", "serie", "zona"])
        if len(tot):
            tot.to_csv(f_sl, index=False)
        sl = list(tot.itertuples(index=False, name=None))
        pers = sorted({x[2] for x in sl})
        lin.append(f"SISLE por comunidad: {len(pers)} semestres, {pers[0] if pers else '-'}–{pers[-1] if pers else '-'}")
        lin += err
    except Exception as e:  # noqa: BLE001
        lin.append(f"SISLE por comunidad: ERROR {type(e).__name__}: {str(e)[:120]}")
    if not files:
        raise RuntimeError("comparativa: ninguna tabla del INE")
    pd.DataFrame(files, columns=["taula", "serie", "zona", "periodo", "valor"]).to_csv(d / "ine.csv", index=False)
    return "\n".join(lin)


if __name__ == "__main__":
    print(ejecutar())
