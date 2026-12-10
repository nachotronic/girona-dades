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
        m = re.search(r"REO0*(\d{3,4})_", tot)
        reo = m.group(1) if m else next((v for k, v in f.items() if re.search(r"reo", k, re.I) and str(v).strip().isdigit()), None)
        if not reo:
            continue
        urls = re.findall(r"https?://[^\s,;\"']+", tot)
        camp = [v for k, v in f.items() if re.search(r"camp|treball", k, re.I) and re.search(r"\d", str(v))]
        mostra = next((v for k, v in f.items() if re.search(r"mostra", k, re.I) and str(v).strip()), "")
        out.append({"reo": int(reo), "titol": tit.strip(), "camp": " / ".join(camp[:2]), "mostra": mostra,
                    "micro": " ".join(u for u in urls if re.search(r"microdad", u, re.I)),
                    "quest": " ".join(u for u in urls if re.search(r"q[üu]estionari\.pdf", u, re.I))})
    return sorted(out, key=lambda x: x["reo"])


def _candidats(e: dict, tipus: str) -> list[str]:
    """URL del catálogo y, si no hay, los nombres que usa el CEO (con y sin cero delante del número)."""
    n = e["reo"]
    cat = [u for u in e["micro" if tipus != "q" else "quest"].split() if u]
    if tipus == "q":
        pat = [DOCS.format(n=x, f="questionari.pdf") for x in (n, f"{n:04d}")]
    else:
        cat = [u for u in cat if u.lower().endswith(("." + tipus))]
        pat = [DOCS.format(n=x, f=f"microdades_anonimitzades.{tipus}") for x in (n, f"{n:04d}")]
    return list(dict.fromkeys(cat + pat))


def _baixa(urls: list[str]) -> bytes | None:
    for u in urls:
        try:
            return get(u, timeout=300, reintentos=1).content
        except Exception:  # noqa: BLE001
            continue
    return None


def _csv_utf8(c: bytes) -> bytes:
    try:
        c.decode("utf-8")
        return c
    except UnicodeDecodeError:
        return c.decode("latin-1").encode("utf-8")


def _sav(c: bytes, d, reo: int) -> bytes | None:
    """SPSS -> CSV («;», coma decimal) y etiquetas de variables y valores en REO<n>_etiquetes.json."""
    import json
    import tempfile

    import pyreadstat
    with tempfile.NamedTemporaryFile(suffix=".sav") as fh:
        fh.write(c)
        fh.flush()
        df, meta = pyreadstat.read_sav(fh.name)
    et = {"vars": meta.column_names_to_labels, "valors": {k: {str(int(x) if isinstance(x, float) and x.is_integer() else x): v for x, v in vv.items()} for k, vv in meta.variable_value_labels.items()}}
    (d / f"REO{reo}_etiquetes.json").write_text(json.dumps(et, ensure_ascii=False, indent=0))
    return df.to_csv(sep=";", index=False, decimal=",").encode("utf-8")


def ejecutar() -> str:
    d = carpeta("antifrau")
    estudis = _estudis()
    if not estudis:
        return "ERROR: el catálogo del REO no tiene ningún estudio de corrupción"
    lin, ok = [], []
    for e in estudis:
        f = d / f"REO{e['reo']}.csv.gz"
        if not f.exists() or not (d / f"REO{e['reo']}_etiquetes.json").exists():
            c, via = None, ""
            sav = _baixa(_candidats(e, "sav"))
            if sav:
                try:
                    c, via = _sav(sav, d, e["reo"]), "sav"
                except Exception as ex:  # noqa: BLE001
                    lin.append(f"REO{e['reo']}: .sav ilegible ({type(ex).__name__}: {str(ex)[:80]})")
            if c is None and not f.exists():
                c = _baixa(_candidats(e, "csv"))
                via = "csv"
                if c is not None:
                    c = _csv_utf8(c)
            if c is None:
                if not f.exists():
                    lin.append(f"REO{e['reo']}: sin microdatos")
                    continue
            else:
                f.write_bytes(gzip.compress(c))
            cap = gzip.decompress(f.read_bytes())[:6000].decode("utf-8", "replace").splitlines()[0]
            prov = "con" if re.search(r'(^|[;,])"?PROV', cap, re.I) else "SIN"
            lin.append(f"REO{e['reo']} ({via or 'ya estaba'}): {prov} provincia; columnas: {cap[:300]}")
        q = d / f"REO{e['reo']}_questionari.txt"
        if not q.exists():
            try:
                from pypdf import PdfReader
                pdf = PdfReader(io.BytesIO(_baixa(_candidats(e, "q"))))
                q.write_text("\n".join(p.extract_text() or "" for p in pdf.pages))
            except Exception as ex:  # noqa: BLE001
                lin.append(f"REO{e['reo']}: cuestionario no disponible ({type(ex).__name__})")
        ok.append(e)
    with open(d / "estudis.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["reo", "titol", "camp", "mostra", "micro", "quest"])
        w.writeheader()
        w.writerows(estudis)
    res = f"Antifrau (REO del CEO): {len(estudis)} estudios de corrupción, {len(ok)} con microdatos: " + ", ".join(str(e["reo"]) for e in ok)
    if not ok:
        res = "ERROR " + res
    return "\n".join([res, *lin])
