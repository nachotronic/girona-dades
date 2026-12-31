"""Contratos del sector público ejecutados en el ámbito: Plataforma de Contratación del Sector Público (PLACSP).

Datos abiertos de la Plataforma (Ministerio de Hacienda): ficheros ATOM (CODICE) con todas las licitaciones de los
perfiles de contratante alojados en ella (Administración del Estado, organismos, universidades, muchas entidades
locales...). Se publican comprimidos por año (los cerrados) y por mes (el año en curso):
  https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_AAAA.zip
  https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_AAAAMM.zip
Cada licitación aparece varias veces (una por actualización): se queda la última. Se filtran las que se ejecutan
en una provincia del ámbito (NUTS 3 de «RealizedLocation»: Girona = ES512).

Salida en data/processed/placsp/:
  contractes.csv  id, actualitzat, estat, organ, pare (jerarquía de órganos superiores, de arriba abajo, separados por « | »), tipus (1 obras,
                  2 suministros, 3 servicios...), procediment, objecte, nuts, municipi, pressupost (sin IVA), resultat,
                  ofertes, adjudicatari, import_adjudicacio (sin IVA), data_adjudicacio, cpv
  fets.txt        periodos (AAAA o AAAAMM) ya procesados; los meses del año en curso se vuelven a leer

Web de toda España (AMBITO=todas): todas las licitaciones con resultado, también las de las plataformas autonómicas
agregadas (sindicación 1044: Cataluña, País Vasco, Andalucía, Madrid, Galicia, Navarra, La Rioja), con el órgano, su
jerarquía y su código postal para localizar el ayuntamiento que contrata (scripts/placsp_web.py). Los lotes de una
licitación se suman. Salida en data/processed/placsp/:
  es_AAAA.csv.gz  (año de adjudicación; es_x sin fecha) columnas COLS_ES
  fets_es.txt     periodos hechos, «643:AAAA» y «1044:AAAA»
"""
from __future__ import annotations

import datetime as dt
import io
import tempfile
import time
import zipfile

import pandas as pd
from lxml import etree

from .ambito import AMBITO, ESPANA
from .comun import carpeta, fi_font, get

BASE = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_{}.zip"
# Plataformas autonómicas agregadas, sin contratos menores (solo para la web de España)
BASE_AGR = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_1044/PlataformasAgregadasSinMenores_{}.zip"
NUTS = {"08": "ES511", "17": "ES512", "25": "ES513", "43": "ES514"}
DES = 2018
LIMIT_S = 100 * 60  # por ejecución; los años que falten se leen en las siguientes
COLS = ["id", "actualitzat", "estat", "organ", "pare", "tipus", "procediment", "objecte", "nuts", "municipi", "pressupost",
        "resultat", "ofertes", "adjudicatari", "import_adjudicacio", "data_adjudicacio", "cpv"]


def _l(el, *path):
    """Primer texto siguiendo los nombres locales de `path` (cualquier profundidad para el primero)."""
    cand = [el]
    for i, p in enumerate(path):
        nou = []
        for c in cand:
            nou += c.iterfind((".//" if i == 0 else "./") + "{*}" + p)
        cand = nou
        if not cand:
            return None
    t = cand[0].text
    return t.strip() if t else None


def _entrada(e, nuts: set[str]) -> tuple | None:
    llocs = [x.text for x in e.iterfind(".//{*}RealizedLocation/{*}CountrySubentityCode") if x.text]
    if not any(x in nuts for x in llocs):
        return None
    party = next(e.iterfind(".//{*}LocatedContractingParty"), None)
    pares = [x.text for x in party.iterfind(".//{*}ParentLocatedParty/{*}PartyName/{*}Name")] if party is not None else []
    return (
        _l(e, "id"), _l(e, "updated"), _l(e, "ContractFolderStatusCode"),
        _l(party, "Party", "PartyName", "Name") if party is not None else None, " | ".join(reversed(pares)),
        _l(e, "ProcurementProject", "TypeCode"), _l(e, "TenderingProcess", "ProcedureCode"),
        (_l(e, "ProcurementProject", "Name") or "")[:300], next(x for x in llocs if x in nuts),
        _l(e, "RealizedLocation", "Address", "CityName"), _l(e, "ProcurementProject", "BudgetAmount", "TaxExclusiveAmount"),
        _l(e, "TenderResult", "ResultCode"), _l(e, "TenderResult", "ReceivedTenderQuantity"),
        _l(e, "TenderResult", "WinningParty", "PartyName", "Name"),
        _l(e, "TenderResult", "AwardedTenderedProject", "LegalMonetaryTotal", "TaxExclusiveAmount"),
        _l(e, "TenderResult", "AwardDate"), _l(e, "RequiredCommodityClassification", "ItemClassificationCode"),
    )


COLS_ES = ["id", "actualitzat", "estat", "font", "organ", "pare", "cp", "ciutat", "nuts", "tipus", "procediment", "urgencia", "sistema",
           "objecte", "pressupost", "resultat", "ofertes", "lots", "adjudicatari", "import_adjudicacio", "data_adjudicacio", "cpv"]
ADJ = {"8", "9"}


def _num(t):
    try:
        return float(t)
    except (TypeError, ValueError):
        return None


def _entrada_es(e, font: str) -> tuple | None:
    """Licitación de cualquier lugar de España, con todos sus lotes: importe = suma de los lotes adjudicados."""
    estat = _l(e, "ContractFolderStatusCode")
    res = list(e.iterfind(".//{*}TenderResult"))
    if not res and estat != "ANUL":
        return None
    codis, imps, ofs, data, guany = [], [], [], None, None
    for r in res:
        c = _l(r, "ResultCode")
        codis.append(c)
        if c in ADJ:
            v = _num(_l(r, "AwardedTenderedProject", "LegalMonetaryTotal", "TaxExclusiveAmount"))
            if v is not None:
                imps.append(v)
            o = _num(_l(r, "ReceivedTenderQuantity"))
            if o is not None:
                ofs.append(o)
            # Las plataformas agregadas no dan la fecha de adjudicación: la del contrato
            data = data or _l(r, "AwardDate") or _l(r, "Contract", "IssueDate")
            guany = guany or _l(r, "WinningParty", "PartyName", "Name")
    resultat = next((c for c in codis if c in ADJ), codis[0] if codis else None)
    # Algunos órganos repiten en cada lote el importe total: entonces cuenta una vez
    imp = imps[0] if len(imps) > 1 and len(set(imps)) == 1 else sum(imps)
    party = next(e.iterfind(".//{*}LocatedContractingParty"), None)
    pares = [x.text or "" for x in party.iterfind(".//{*}ParentLocatedParty/{*}PartyName/{*}Name")] if party is not None else []
    nuts = [x.text for x in e.iterfind(".//{*}ProcurementProject/{*}RealizedLocation/{*}CountrySubentityCode") if x.text]
    return (
        _l(e, "id"), _l(e, "updated"), estat, font,
        _l(party, "Party", "PartyName", "Name") if party is not None else None, " | ".join(reversed(pares)),
        _l(party, "Party", "PostalAddress", "PostalZone") if party is not None else None,
        _l(party, "Party", "PostalAddress", "CityName") if party is not None else None,
        max(nuts, key=len) if nuts else None,
        _l(e, "ProcurementProject", "TypeCode"), _l(e, "TenderingProcess", "ProcedureCode"), _l(e, "TenderingProcess", "UrgencyCode"),
        _l(e, "TenderingProcess", "ContractingSystemCode"),
        # el objeto, solo de los contratos de 100.000 € o más (los que salen en la ficha): el fichero ocupa la mitad
        (_l(e, "ProcurementProject", "Name") or "")[:100] if imp >= 1e5 else None,
        _l(e, "ProcurementProject", "BudgetAmount", "TaxExclusiveAmount"),
        resultat, (int(ofs[0]) if len(ofs) == 1 else round(sum(ofs) / len(ofs), 1)) if ofs else None, len(res) or None,
        (guany or "")[:80] or None, round(imp, 2) if resultat in ADJ else None, data,
        (_l(e, "RequiredCommodityClassification", "ItemClassificationCode") or "")[:2] or None,
    )


def _periode(p: str, nuts: set[str] | None, base: str = BASE, font: str = "643") -> list[tuple]:
    out = []
    with tempfile.TemporaryFile() as tmp:
        r = get(base.format(p), timeout=1800, stream=True)
        for b in r.iter_content(1 << 20):
            tmp.write(b)
        tmp.seek(0)
        z = zipfile.ZipFile(tmp)
        for n in z.namelist():
            if not n.endswith(".atom"):
                continue
            with z.open(n) as f:
                for _, e in etree.iterparse(io.BufferedReader(f), events=("end",), tag="{*}entry", huge_tree=True):
                    fila = _entrada(e, nuts) if nuts is not None else _entrada_es(e, font)
                    if fila:
                        out.append(fila)
                    e.clear()
                    while e.getprevious() is not None:
                        del e.getparent()[0]
    return out


def _periodes(avui: dt.date) -> list[str]:
    periodes = [str(a) for a in range(DES, avui.year)] + [f"{avui.year}{m:02d}" for m in range(1, avui.month + 1)]
    if avui.month == 1:  # el año anterior quizá aún no tiene el fichero anual: sus meses
        periodes += [f"{avui.year - 1}{m:02d}" for m in range(1, 13)]
    return periodes


LIMIT_ES = 300 * 60  # España: lo pone en práctica LIMIT_FONT_MIN de scripts/actualizar.py


def periodes_es(avui: dt.date) -> list[str]:
    """Todos los meses desde DES hasta el actual (AAAAMM)."""
    return [f"{a}{m:02d}" for a in range(DES, avui.year + 1) for m in range(1, 13) if (a, m) <= (avui.year, avui.month)]


def pendents_es() -> int:
    """Meses (de 643 o 1044) que aún no se han leído nunca: para que la Action de relleno sepa si hace falta."""
    f = carpeta("placsp") / "fets_es.txt"
    fets = set(f.read_text().split()) if f.exists() else set()
    return sum(f"{x}:{p}" not in fets for p in periodes_es(dt.date.today()) for x in ("643", "1044"))


def _llegeix_es(d) -> pd.DataFrame:
    fs = sorted(d.glob("es_*.csv.gz"))
    if not fs:
        return pd.DataFrame(columns=COLS_ES)
    return pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fs], ignore_index=True)


def _escriu_es(d, tot: pd.DataFrame) -> None:
    a = tot["data_adjudicacio"].str[:4]
    # Fechas imposibles («0025», «2034»): al fichero sin año
    a = a.where(a.str.fullmatch(r"\d{4}") & a.between("2000", str(dt.date.today().year + 1)), "x")
    for f in d.glob("es_*.csv.gz"):
        f.unlink()
    for y, g in tot.groupby(a):
        g.sort_values("id").to_csv(d / f"es_{y}.csv.gz", index=False, compression={"method": "gzip", "compresslevel": 6, "mtime": 0})


def ejecutar_es() -> str:
    """Toda España: perfiles de la Plataforma (643) y plataformas autonómicas agregadas (1044)."""
    d = carpeta("placsp")
    avui = dt.date.today()
    fets_f = d / "fets_es.txt"
    fets = set(fets_f.read_text().split()) if fets_f.exists() else set()
    # Mes a mes también los años cerrados: el fichero anual de la Plataforma pesa más de 1 GB y desde el runner baja a
    # unos 100 kB/s (un mes de 643 tarda ~40 min). Lo más reciente primero; el mes en curso y el anterior, siempre
    meses = periodes_es(avui)
    recents = set(meses[-2:])
    pend = [(f, b, p) for p in sorted(meses, reverse=True) for f, b in (("643", BASE), ("1044", BASE_AGR))
            if f"{f}:{p}" not in fets or p in recents]
    tot = _llegeix_es(d)
    lin, t0 = [], time.monotonic()
    fi = fi_font(LIMIT_ES)
    # Lo que tarda un mes (bajada y lectura): no se empieza uno que no vaya a caber
    durada = {"643": 45 * 60, "1044": 6 * 60}
    for i, (font, base, p) in enumerate(pend):
        if time.time() + durada[font] > fi:
            lin.append(f"tiempo agotado: quedan {len(pend) - i} periodos para la próxima vez")
            break
        t1 = time.monotonic()
        try:
            files = _periode(p, None, base, font)
        except Exception as x:  # noqa: BLE001 - un periodo que falta no debe parar los demás
            lin.append(f"ERROR {font}:{p}: {type(x).__name__}: {str(x)[:120]}")
            continue
        nou = pd.DataFrame(files, columns=COLS_ES).astype(str).replace({"None": "", "nan": ""})
        tot = pd.concat([tot, nou], ignore_index=True).sort_values("actualitzat").drop_duplicates("id", keep="last")
        _escriu_es(d, tot)
        durada[font] = max(durada[font], time.monotonic() - t1)
        fets.add(f"{font}:{p}")
        fets_f.write_text("\n".join(sorted(fets)) + "\n")
        lin.append(f"{font}:{p}: {len(files)} entradas ({time.monotonic() - t0:.0f} s); total {len(tot)}")
    return "\n".join(lin) or "PLACSP España: nada nuevo"


def ejecutar(periodes: list[str] | None = None) -> str:
    if ESPANA:
        return ejecutar_es()
    d = carpeta("placsp")
    nuts = {NUTS[p] for p in AMBITO if p in NUTS}
    avui = dt.date.today()
    fets_f = d / "fets.txt"
    fets = set(fets_f.read_text().split()) if fets_f.exists() else set()
    if periodes is None:
        periodes = _periodes(avui)
    # Los años cerrados y los meses ya pasados se leen una vez; el mes en curso, siempre
    actual = f"{avui.year}{avui.month:02d}"
    pend = sorted((p for p in periodes if p not in fets or p == actual), reverse=True)  # lo más reciente primero
    f = d / "contractes.csv"
    lin, t0 = [], time.monotonic()
    fi = fi_font(LIMIT_S)
    for p in pend:
        if time.time() > fi:
            lin.append(f"tiempo agotado: quedan {len(pend) - pend.index(p)} periodos para la próxima vez")
            break
        try:
            files = _periode(p, nuts)
        except Exception as x:  # noqa: BLE001 - un periodo que falta no debe parar los demás
            lin.append(f"ERROR {p}: {type(x).__name__}: {str(x)[:120]}")
            continue
        # Se guarda tras cada periodo: si el trabajo se corta, lo hecho queda
        ant = pd.read_csv(f, dtype=str) if f.exists() else pd.DataFrame(columns=COLS)
        nou = pd.DataFrame(files, columns=COLS).astype(str).replace("None", "")
        tot = pd.concat([ant, nou], ignore_index=True).sort_values("actualitzat").drop_duplicates("id", keep="last")
        tot.to_csv(f, index=False)
        fets.add(p)
        fets_f.write_text("\n".join(sorted(fets)) + "\n")
        lin.append(f"{p}: {len(files)} entradas del ámbito ({time.monotonic() - t0:.0f} s); total {len(tot)}")
    fets_f.write_text("\n".join(sorted(fets)) + "\n")
    return "\n".join(lin) or "PLACSP: nada nuevo"


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["pendents"]:
        print(pendents_es())
    else:
        print(ejecutar(sys.argv[1:] or None))
