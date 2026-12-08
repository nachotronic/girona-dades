"""Hospitales: Catálogo Nacional de Hospitales (Ministerio de Sanidad), uno por año.

Página: https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/home.htm
El Excel CNH_aaaa.xlsx (situación a 31 de diciembre del año anterior) tiene, entre otras hojas:
  DIRECTORIO DE HOSPITALES  un hospital por fila: municipio, provincia, camas, clase y dependencia funcional
  ESTRUCTURA FUNCIONAL      concierto con el sistema público y equipos de alta tecnología (TAC, RMN, PET...).
                            Los hospitales que forman parte de un complejo llevan «DC» y los datos van en la
                            fila del complejo (Es Complejo = S).

Salida en data/processed/hospitals/:
  hospitals.csv  any, codcnh, nom, muni (código INE de 5 cifras), municipi, prov, llits, classe, dependencia,
                 concert (del hospital o, si es «DC», de su complejo), complex
  equips.csv     any, prov, equip (TAC, RMN, GAM, HEM, ASD, LIT, BCO, ALI, SPECT, PET, MAMO, DO, DIAL), n
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import zipfile

import pandas as pd

from .comun import carpeta, get

BASE = "https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/"
EQUIPS = ["TAC", "RMN", "GAM", "HEM", "ASD", "LIT", "BCO", "ALI", "SPECT", "PET", "MAMO", "DO", "DIAL"]


def _norm(s: str) -> str:
    s = str(s).strip().lower()
    for a, b in zip("áéíóúü", "aeiouu"):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _col(d: pd.DataFrame, *noms: str) -> str | None:
    cols = {_norm(c): c for c in d.columns}
    for n in noms:
        if _norm(n) in cols:
            return cols[_norm(n)]
    return None


def _enllacos() -> dict[int, str]:
    out = {}
    for pag in ("home.htm", "aniosAnteriores.htm"):
        try:
            html = get(BASE + pag, timeout=120).text
        except Exception:  # noqa: BLE001 - la de años anteriores es opcional
            continue
        for h in re.findall(r'href="([^"]*CNH_?(20\d\d)(?:_BD)?\.(xlsx))"', html, re.I):
            a, u = int(h[1]), urllib.parse.urljoin(BASE + pag, h[0])
            if a not in out or (h[2].lower() == "xlsx" and out[a].lower().endswith(".zip")):
                out[a] = u
    return out


class FormatAntic(Exception):
    """Año viejo en un formato que no se puede leer aquí: se omite sin contar como fallo."""


def _mdb(dades: bytes) -> dict[str, pd.DataFrame]:
    """Tablas de una base de datos Access (los años 2013-2019), con mdbtools (lo instala el Action)."""
    if not shutil.which("mdb-export"):
        raise FormatAntic("Access (.mdb) sin mdbtools instalado")
    with tempfile.NamedTemporaryFile(suffix=".mdb") as f:
        f.write(dades)
        f.flush()
        taules = subprocess.run(["mdb-tables", "-1", f.name], capture_output=True, text=True, check=True).stdout.split("\n")
        out = {}
        for t in (t.strip() for t in taules):
            if not t or t.lower().startswith("msys"):
                continue
            csv = subprocess.run(["mdb-export", f.name, t], capture_output=True, check=True).stdout
            out[t] = pd.read_csv(io.BytesIO(csv), header=None, dtype=str)
        return out


def _llibre(contingut: bytes) -> dict[str, pd.DataFrame]:
    """Hojas (o tablas) del catálogo, sin cabecera. Los años viejos vienen en un .zip con un Excel o un Access."""
    if contingut[:2] == b"PK" and not any(n.startswith("xl/") for n in zipfile.ZipFile(io.BytesIO(contingut)).namelist()):
        z = zipfile.ZipFile(io.BytesIO(contingut))
        gran = lambda rx: sorted((n for n in z.namelist() if re.search(rx, n, re.I)), key=lambda n: -z.getinfo(n).file_size)  # noqa: E731
        if gran(r"\.xlsx?$"):
            contingut = z.read(gran(r"\.xlsx?$")[0])
        elif gran(r"\.(mdb|accdb)$"):
            return _mdb(z.read(gran(r"\.(mdb|accdb)$")[0]))
        else:
            raise FormatAntic(f"zip sin Excel ni Access: {z.namelist()[:5]}")
    return pd.read_excel(io.BytesIO(contingut), sheet_name=None, header=None, dtype=str)


def _taula(cru: pd.DataFrame, clau: str) -> pd.DataFrame:
    """La tabla con la cabecera en la primera fila (de las 30 primeras) que tiene la columna «clau»."""
    fila = next((i for i in range(min(30, len(cru))) if any(_norm(x) == _norm(clau) for x in cru.iloc[i])), 0)
    d = cru.iloc[fila + 1:].reset_index(drop=True)
    d.columns = [str(c).strip() for c in cru.iloc[fila]]
    return d


def _amb(fulls: dict[str, pd.DataFrame], clau: str) -> list[str]:
    return [k for k, v in fulls.items() if any(_norm(x) == _norm(clau) for x in v.head(30).to_numpy().ravel())]


def _llegeix(contingut: bytes, any_: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    fulls = _llibre(contingut)
    noms = list(fulls)
    fd = next((s for s in noms if "DIRECTORIO" in s.upper() or "HOSPITALES" in s.upper()), None)
    if fd is None or not _amb({fd: fulls[fd]}, "CAMAS"):
        fd = (_amb(fulls, "CAMAS") or [noms[0]])[0]
    d = _taula(fulls[fd], "CAMAS")
    c = {k: _col(d, *v) for k, v in {
        "codcnh": ["CODCNH"], "nom": ["Nombre Centro", "Nombre"], "muni": ["Cód. Municipio", "Cod Municipio", "CODMUN"],
        "municipi": ["Municipio"], "prov": ["Cód. Provincia", "Cod Provincia", "CODPROV"], "llits": ["CAMAS"],
        "classe": ["Clase de Centro"], "dependencia": ["Dependencia Funcional"], "complex": ["CODIDCOM"]}.items()}
    for k in ("codcnh", "muni", "prov", "llits"):
        if not c[k]:
            raise FormatAntic(f"sin columna {k} en {fd}: {list(d.columns)[:12]}")
    h = pd.DataFrame({k: d[v] if v else None for k, v in c.items()})
    h = h[h["codcnh"].notna()]
    h["prov"] = h["prov"].str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(2)
    h["muni"] = h["muni"].str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(6).str[:5]
    h["llits"] = pd.to_numeric(h["llits"], errors="coerce")
    e = None
    fe = next((s for s in noms if "ESTRUCTURA" in s.upper()), None)
    if fe:
        e = _taula(fulls[fe], "CODCNH")
        cc, ck, cp = _col(e, "CODCNH"), _col(e, "Concierto"), _col(e, "Cód. Provincia", "Cod Provincia", "CODPROV")
        conc = dict(zip(e[cc], e[ck])) if cc and ck else {}
        h["concert"] = h["codcnh"].map(conc)
        dc = h["concert"].isin(["DC", None]) | h["concert"].isna()
        h.loc[dc, "concert"] = h.loc[dc, "complex"].map(conc)
        files = []
        for q in EQUIPS:
            cq = _col(e, q)
            if not cq or not cp:
                continue
            v = pd.to_numeric(e[cq], errors="coerce")
            for p, n in v.groupby(e[cp].astype(str).str.strip().str.zfill(2)).sum().items():
                files.append((any_, p, q, int(n)))
        e = pd.DataFrame(files, columns=["any", "prov", "equip", "n"])
    else:
        h["concert"] = None
    h.insert(0, "any", any_)
    return h, e if e is not None else pd.DataFrame(columns=["any", "prov", "equip", "n"])


def ejecutar() -> str:
    d = carpeta("hospitals")
    enl = _enllacos()
    if not enl:
        enl = {2025: BASE + "docs/CNH_2025.xlsx"}
    fh, fe = d / "hospitals.csv", d / "equips.csv"
    ah = pd.read_csv(fh, dtype=str) if fh.exists() else pd.DataFrame(columns=["any"])
    ae = pd.read_csv(fe, dtype=str) if fe.exists() else pd.DataFrame(columns=["any"])
    fets = set(ah["any"].astype(str))
    lin = []
    nh, ne = [ah], [ae]
    for a in sorted(enl):
        if str(a) in fets:
            continue
        try:
            h, e = _llegeix(get(enl[a], timeout=180).content, a)
        except FormatAntic as x:
            lin.append(f"CNH {a}: omitido, formato no legible ({str(x)[:150]})")
            continue
        except Exception as x:  # noqa: BLE001 - un año viejo con otro formato no debe parar los demás
            if fets and a < min(int(f) for f in fets if str(f).isdigit()):
                lin.append(f"CNH {a}: omitido, formato antiguo no legible ({type(x).__name__}: {str(x)[:100]})")
            else:
                lin.append(f"ERROR CNH {a}: {type(x).__name__}: {str(x)[:100]}")
            continue
        if not (h["prov"] == "17").any():
            lin.append(f"ERROR CNH {a}: sin hospitales de Girona")
            continue
        nh.append(h.astype(str))
        ne.append(e.astype(str))
        lin.append(f"CNH {a}: {len(h)} hospitales, {int(h['llits'].sum())} camas; Girona {int(h[h['prov'] == '17']['llits'].sum())}")
    if len(nh) > 1:
        pd.concat(nh, ignore_index=True).sort_values(["any", "prov", "codcnh"]).to_csv(fh, index=False)
        pd.concat(ne, ignore_index=True).sort_values(["any", "prov", "equip"]).to_csv(fe, index=False)
    return "\n".join(lin) or f"CNH: sin años nuevos ({', '.join(sorted(fets))})"


if __name__ == "__main__":
    print(ejecutar())
