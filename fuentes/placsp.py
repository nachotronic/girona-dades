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
"""
from __future__ import annotations

import datetime as dt
import io
import tempfile
import time
import zipfile

import pandas as pd
from lxml import etree

from .ambito import AMBITO
from .comun import carpeta, fi_font, get

BASE = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3_{}.zip"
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


def _periode(p: str, nuts: set[str]) -> list[tuple]:
    out = []
    with tempfile.TemporaryFile() as tmp:
        r = get(BASE.format(p), timeout=1800, stream=True)
        for b in r.iter_content(1 << 20):
            tmp.write(b)
        tmp.seek(0)
        z = zipfile.ZipFile(tmp)
        for n in z.namelist():
            if not n.endswith(".atom"):
                continue
            with z.open(n) as f:
                for _, e in etree.iterparse(io.BufferedReader(f), events=("end",), tag="{*}entry", huge_tree=True):
                    fila = _entrada(e, nuts)
                    if fila:
                        out.append(fila)
                    e.clear()
                    while e.getprevious() is not None:
                        del e.getparent()[0]
    return out


def ejecutar(periodes: list[str] | None = None) -> str:
    d = carpeta("placsp")
    nuts = {NUTS[p] for p in AMBITO if p in NUTS}
    avui = dt.date.today()
    fets_f = d / "fets.txt"
    fets = set(fets_f.read_text().split()) if fets_f.exists() else set()
    if periodes is None:
        periodes = [str(a) for a in range(DES, avui.year)] + [f"{avui.year}{m:02d}" for m in range(1, avui.month + 1)]
        if avui.month == 1:  # el año anterior quizá aún no tiene el fichero anual: sus meses
            periodes += [f"{avui.year - 1}{m:02d}" for m in range(1, 13)]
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
    print(ejecutar(sys.argv[1:] or None))
