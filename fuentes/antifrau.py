"""Baròmetre de la corrupció de l'Oficina Antifrau de Catalunya: microdatos de la encuesta.

La Oficina Antifrau encarga cada dos años la encuesta «La corrupció a Catalunya: percepcions i actituds
ciutadanes». El informe (antifrau.cat) solo da resultados de toda Cataluña, pero el Registre d'Estudis
d'Opinió del CEO publica los microdatos anonimizados de las ediciones recientes, con la provincia de cada
persona entrevistada (variable PROVINCIA: 1 Barcelona, 2 Girona, 3 Lleida, 4 Tarragona) y su peso (PONDERA).

Catálogo del REO (datos abiertos de la Generalitat, m5mb-xt5e): se buscan los estudios con «corrupció» en el
título y se bajan sus microdatos (CSV) y el cuestionario (PDF, se guarda el texto para comprobar los códigos).
Salida en data/processed/antifrau/:
  estudis.csv            REO, título, fechas del trabajo de campo, muestra
  REO<n>.csv.gz          microdatos tal cual (separador «;», coma decimal)
  REO<n>_questionari.txt texto del cuestionario
"""
from __future__ import annotations

import csv
import gzip
import io
import re

from .comun import carpeta, get

CATALEG = "https://analisi.transparenciacatalunya.cat/api/views/m5mb-xt5e/rows.csv?accessType=DOWNLOAD"
DOCS = "https://documents.dadesobertes.gencat.cat/ceo/docs/REO{n}_{f}"


def _estudis() -> list[dict]:
    t = get(CATALEG, timeout=300).content.decode("utf-8-sig")
    files = list(csv.DictReader(io.StringIO(t)))
    out = []
    for f in files:
        tit = next((v for k, v in f.items() if re.search(r"t[ií]tol|titulo|title", k, re.I) and v), "")
        tot = " ".join(str(v) for v in f.values())
        if not re.search(r"corrupci", tit, re.I):
            continue
        reo = next((v for k, v in f.items() if re.fullmatch(r"(codi_)?reo|n[uú]mero.*reo|reo.*", k.strip(), re.I) and str(v).strip().isdigit()), None)
        if not reo:
            m = re.search(r"REO(\d{3,4})_", tot)
            reo = m.group(1) if m else None
        if not reo:
            continue
        micro = re.findall(r"https?://\S+?microdades\S*?\.csv", tot)
        quest = re.findall(r"https?://\S+?questionari\S*?\.pdf", tot)
        camp = [v for k, v in f.items() if re.search(r"camp|treball", k, re.I) and re.search(r"\d", str(v))]
        mostra = next((v for k, v in f.items() if re.search(r"mostra", k, re.I) and str(v).strip()), "")
        out.append({"reo": int(reo), "titol": tit.strip(), "camp": " / ".join(camp[:2]), "mostra": mostra,
                    "micro": micro[0] if micro else DOCS.format(n=reo, f="microdades_anonimitzades.csv"),
                    "quest": quest[0] if quest else DOCS.format(n=reo, f="questionari.pdf")})
    return sorted(out, key=lambda x: x["reo"])


def ejecutar() -> str:
    d = carpeta("antifrau")
    estudis = _estudis()
    if not estudis:
        return "ERROR: el catálogo del REO no tiene ningún estudio de corrupción"
    lin, ok = [], []
    for e in estudis:
        f = d / f"REO{e['reo']}.csv.gz"
        if not f.exists():
            try:
                c = get(e["micro"], timeout=300).content
                if b"PROVINCIA" not in c[:5000]:
                    lin.append(f"REO{e['reo']}: microdatos sin PROVINCIA")
                    continue
                f.write_bytes(gzip.compress(c))
            except Exception as ex:  # noqa: BLE001
                lin.append(f"REO{e['reo']}: sin microdatos ({type(ex).__name__})")
                continue
        q = d / f"REO{e['reo']}_questionari.txt"
        if not q.exists():
            try:
                from pypdf import PdfReader
                pdf = PdfReader(io.BytesIO(get(e["quest"], timeout=300).content))
                q.write_text("\n".join(p.extract_text() or "" for p in pdf.pages))
            except Exception as ex:  # noqa: BLE001
                lin.append(f"REO{e['reo']}: cuestionario no disponible ({type(ex).__name__})")
        ok.append(e)
    with open(d / "estudis.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["reo", "titol", "camp", "mostra", "micro", "quest"])
        w.writeheader()
        w.writerows(estudis)
    res = f"Antifrau (REO del CEO): {len(estudis)} estudios de corrupción, {len(ok)} con microdatos por provincia: " + ", ".join(str(e["reo"]) for e in ok)
    if not ok:
        res = "ERROR " + res
    return "\n".join([res, *lin])
