"""Novetats: qué datos han cambiado de verdad y cuándo (para el cintillo «Últimes actualitzacions» de la web).

Dos ficheros en data/:
  empremtes.json  huella de cada fichero de data/processed: hash del contenido (descomprimido: el .gz cambia de
                  bytes en cada escritura aunque los datos sean los mismos), filas y último periodo que contiene.
  novetats.json   lista de cambios, el más reciente primero: fecha, fuente, ficheros cambiados, último periodo
                  (y si es nuevo o es una revisión de datos ya publicados).

scripts/actualizar.py llama a `registra(font, fitxers)` después de cada fuente con los ficheros que ha tocado, y a
`revisa_tot()` al empezar, que apunta lo que ha cambiado fuera del Action (cargas manuales, PR con datos nuevos).

Uso a mano:
  python scripts/novetats.py --revisa             compara todo data/processed con empremtes.json y apunta los cambios
  python scripts/novetats.py --historia [DIES]    reconstruye novetats.json con el historial de git (por defecto 60 días)
"""
from __future__ import annotations

import calendar
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PROC = RAIZ / "data" / "processed"
F_EMP = RAIZ / "data" / "empremtes.json"
F_NOV = RAIZ / "data" / "novetats.json"
MAX_FETS = 300
# Columnas que pueden llevar el periodo de los datos, en orden de preferencia
COLS_PERIODE = ["periode", "periodo", "fk_periode", "mes", "data", "fecha", "trimestre", "trim", "fins", "dia", "any", "year", "año", "anyo"]
IGNORA = (".gitkeep", ".txt")  # cuestionarios, notas: no son datos
# Ficheros que escribe una fuente en la carpeta de otra (para atribuir los cambios que no pasan por actualizar.py)
FONT_PER_FITXER = [
    (r"^conjuntura/aena", "aena"), (r"^conjuntura/afiliacio", "afiliacio"), (r"^conjuntura/dgt", "dgt"),
    (r"^conjuntura/", "conjuntura"), (r"^geo/", "geometria"), (r"^incendis/", "risc_incendi"),
]


# ---------- Periodos ----------
def normalitza(v: str) -> str | None:
    """'2026-11', '202611', '2026M11' -> '2026-11'; '2026T3', '2026-Q3' -> '2026-T3'; '2026-11-30' -> '2026-11-30';
    '2026' -> '2026'. Lo que no parece un periodo -> None."""
    v = str(v).strip()
    m = re.fullmatch(r"((?:19|20)\d\d)(?:\.0)?", v)
    if m:
        return m[1]
    m = re.fullmatch(r"((?:19|20)\d\d)[-/]?M?(0[1-9]|1[0-2])", v)
    if m:
        return f"{m[1]}-{m[2]}"
    m = re.fullmatch(r"((?:19|20)\d\d)[-/ ]?[TQ]([1-4])", v, re.I)
    if m:
        return f"{m[1]}-T{m[2]}"
    m = re.fullmatch(r"((?:19|20)\d\d)-(0[1-9]|1[0-2])-([0-3]\d)(?:[T ].*)?", v)
    if m:
        return f"{m[1]}-{m[2]}-{m[3]}"
    m = re.fullmatch(r"([0-3]\d)/(0[1-9]|1[0-2])/((?:19|20)\d\d)", v)
    if m:
        return f"{m[3]}-{m[2]}-{m[1]}"
    return None


def clau(p: str | None) -> tuple:
    """Para ordenar periodos de granularidad distinta: fecha en que acaba y, a igualdad, el más fino."""
    if not p:
        return (0, 0, 0, 0)
    a = int(p[:4])
    if len(p) == 4:
        return (a, 12, 31, 0)
    if "-T" in p:
        m = 3 * int(p[-1])
        return (a, m, calendar.monthrange(a, m)[1], 1)
    if len(p) == 7:
        m = int(p[5:7])
        return (a, m, calendar.monthrange(a, m)[1], 2)
    return (a, int(p[5:7]), int(p[8:10]), 3)


def periode_csv(text: str) -> str | None:
    try:
        r = csv.reader(io.StringIO(text))
        cap = [c.strip().lower() for c in next(r)]
    except (StopIteration, csv.Error):
        return None
    idx = [(c, cap.index(c)) for c in COLS_PERIODE if c in cap]
    if not idx:
        return None
    i_any, i_mes = (cap.index("any") if "any" in cap else None), (cap.index("mes") if "mes" in cap else None)
    millor = None
    try:
        for fila in r:
            for _, i in idx:
                if i >= len(fila):
                    continue
                v = fila[i]
                if i == i_mes and i_any is not None and i_any < len(fila) and re.fullmatch(r"\d{1,2}", v.strip()):
                    v = f"{fila[i_any].strip()[:4]}-{int(v):02d}"
                p = normalitza(v)
                if p and (millor is None or clau(p) > clau(millor)):
                    millor = p
                if p:
                    break  # la primera columna con periodo de la fila manda
    except csv.Error:
        pass
    # Un periodo en el futuro lejano es una previsión o un error: no cuenta
    if millor and clau(millor)[0] > dt.date.today().year + 1:
        return None
    return millor


def empremta(nom: str, dades: bytes) -> dict:
    if nom.endswith(".gz"):
        try:
            dades = gzip.decompress(dades)
        except OSError:
            pass
        nom = nom[:-3]
    e = {"h": hashlib.md5(dades).hexdigest()}
    if nom.endswith(".csv"):
        text = dades.decode("utf-8", errors="replace")
        e["files"] = max(text.count("\n") - 1, 0)
        p = periode_csv(text)
        if p:
            e["p"] = p
    return e


# ---------- Ficheros ----------
def llegeix(f: pathlib.Path, defecte):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecte


def desa(f: pathlib.Path, dades) -> None:
    f.write_text(json.dumps(dades, ensure_ascii=False, indent=0 if f == F_EMP else 1, sort_keys=f == F_EMP) + "\n",
                 encoding="utf-8")


def rel(p: pathlib.Path) -> str:
    return str(p.relative_to(PROC)).replace(os.sep, "/")


def fitxers() -> list[pathlib.Path]:
    return [p for p in PROC.rglob("*") if p.is_file() and not p.name.endswith(IGNORA)] if PROC.exists() else []


def font_de(ruta: str) -> str:
    for pat, f in FONT_PER_FITXER:
        if re.match(pat, ruta):
            return f
    return ruta.split("/")[0]


def compara(antic: dict | None, nou: dict | None) -> dict | None:
    """Qué ha cambiado en un fichero. None si nada."""
    if nou is None:
        return None  # borrado: no es una novedad
    if antic and antic.get("h") == nou.get("h"):
        return None
    c = {"nou": antic is None}
    if nou.get("p"):
        c["p"] = nou["p"]
        if antic and antic.get("p") and clau(nou["p"]) > clau(antic["p"]):
            c["p_ant"] = antic["p"]
    if antic and nou.get("files") is not None and antic.get("files") is not None:
        c["dif"] = nou["files"] - antic["files"]
    return c


def fet(font: str, data: str, canvis: dict[str, dict]) -> dict:
    """Un cambio de una fuente: lo más nuevo de sus ficheros."""
    f = {"d": data, "font": font, "n": len(canvis)}
    amb_p = [c for c in canvis.values() if c.get("p_ant")]
    if amb_p:
        # Periodo nuevo: el más reciente de los que han avanzado
        c = max(amb_p, key=lambda c: clau(c["p"]))
        f["p"], f["p_ant"], f["tipus"] = c["p"], c["p_ant"], "periode"
    elif any(c["nou"] for c in canvis.values()):
        f["tipus"] = "nou"  # ficheros que no existían: datos nuevos
        ps = [c["p"] for c in canvis.values() if c.get("p")]
        if ps:
            f["p"] = max(ps, key=clau)
    else:
        f["tipus"] = "revisio"  # mismos periodos, valores revisados o ampliados
        ps = [c["p"] for c in canvis.values() if c.get("p")]
        if ps:
            f["p"] = max(ps, key=clau)
    files = sum(c.get("dif", 0) for c in canvis.values() if c.get("dif", 0) > 0)
    if files:
        f["files"] = files
    return f


def afegeix(fets: list[dict]) -> None:
    if not fets:
        return
    tots = llegeix(F_NOV, [])
    # Si la misma fuente ya tiene un cambio el mismo día, se juntan
    for f in fets:
        prev = next((x for x in tots if x["font"] == f["font"] and x["d"][:10] == f["d"][:10]), None)
        if prev:
            tots.remove(prev)
            if prev.get("tipus") == "periode" and f.get("tipus") != "periode":
                f = {**prev, "d": f["d"], "n": prev["n"] + f["n"]}
        tots.append(f)
    tots.sort(key=lambda x: x["d"], reverse=True)
    desa(F_NOV, tots[:MAX_FETS])


def ara() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- Uso desde actualizar.py ----------
def marca() -> dict[str, tuple[int, int]]:
    """Tamaño y fecha de modificación de cada fichero, para saber luego cuáles ha tocado una fuente."""
    res = {}
    for p in fitxers():
        s = p.stat()
        res[rel(p)] = (s.st_size, s.st_mtime_ns)
    return res


def registra(font: str, abans: dict[str, tuple[int, int]]) -> dict | None:
    """Después de ejecutar una fuente: compara los ficheros que ha tocado con su huella y apunta el cambio."""
    emp = llegeix(F_EMP, {})
    canvis = {}
    for p in fitxers():
        r = rel(p)
        s = p.stat()
        if abans.get(r) == (s.st_size, s.st_mtime_ns):
            continue
        nou = empremta(p.name, p.read_bytes())
        c = compara(emp.get(r), nou)
        emp[r] = nou
        if c:
            canvis[r] = c
    desa(F_EMP, emp)
    if not canvis:
        return None
    f = fet(font, ara(), canvis)
    afegeix([f])
    return f


def revisa_tot(origen: str = "") -> list[dict]:
    """Compara todo data/processed con las huellas: lo que ha cambiado fuera de actualizar.py."""
    emp = llegeix(F_EMP, {})
    primera = not emp
    per_font: dict[str, dict] = {}
    vistos = set()
    for p in fitxers():
        r = rel(p)
        vistos.add(r)
        nou = empremta(p.name, p.read_bytes())
        c = compara(emp.get(r), nou)
        emp[r] = nou
        if c:
            per_font.setdefault(font_de(r), {})[r] = c
    for r in set(emp) - vistos:
        del emp[r]
    desa(F_EMP, emp)
    if primera:
        return []  # la primera vez solo se guardan las huellas
    data = ara()
    fets = [fet(f, data, c) for f, c in per_font.items()]
    for f in fets:
        if origen:
            f["origen"] = origen
    afegeix(fets)
    return fets


# ---------- Historial de git ----------
def git(*a: str, binari: bool = False):
    r = subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, check=True)
    return r.stdout if binari else r.stdout.decode("utf-8", errors="replace")


def historia(dies: int = 60) -> list[dict]:
    """Reconstruye los cambios de los últimos días a partir de los commits que tocan data/processed."""
    des = (dt.date.today() - dt.timedelta(days=dies)).isoformat()
    commits = git("log", f"--since={des}", "--reverse", "--format=%H %cI", "--", "data/processed").split("\n")
    fets = []
    for linia in filter(None, commits):
        sha, data = linia.split(" ", 1)
        data = dt.datetime.fromisoformat(data).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        noms = git("diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--first-parent", sha, "--", "data/processed").split()
        per_font: dict[str, dict] = {}
        for ruta in sorted(set(noms)):
            if ruta.endswith(IGNORA):
                continue
            r = ruta[len("data/processed/"):]

            def blob(ref):
                try:
                    return empremta(r, git("show", f"{ref}:{ruta}", binari=True))
                except subprocess.CalledProcessError:
                    return None
            c = compara(blob(f"{sha}^"), blob(sha))
            if c:
                per_font.setdefault(font_de(r), {})[r] = c
        fets += [fet(f, data, c) for f, c in per_font.items()]
    return fets


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--historia"]:
        fs = historia(int(a[1]) if len(a) > 1 else 60)
        if F_NOV.exists():
            F_NOV.unlink()
        afegeix(fs)
        print(f"{len(fs)} cambios en el historial")
        revisa_tot()  # huellas al día
    else:
        fs = revisa_tot("manual")
        print(f"{len(fs)} cambios: " + ", ".join(f["font"] for f in fs))
