"""Liquidació dels pressupostos dels ajuntaments al màxim detall (Ministerio de Hacienda, CONPREL).

Cada any és un Access (~50 MB en zip, ~450 MB descomprimit) amb tots els ens locals d'Espanya. Se'n
treuen els drets reconeguts nets (columna «importer») de les taxes dels serveis bàsics:
  300 abastament d'aigua   301 clavegueram   302 recollida d'escombraries   303 tractament de residus
dels ajuntaments (codente «PPMMMAA000»). Cal mdbtools (mdb-export) instal·lat.

Escriu data/processed/liquidacions/:
  serveis.csv     ine, any, pob (de l'inventari de Hisenda), t300, t301, t302, t303 (euros), avanc (1 = dades d'avanç)
  referencies.csv ambit (gi, cat, esp), any, pob, n (ajuntaments amb dades), t300..t303: sumes dels ajuntaments
                  que han enviat la liquidació (Espanya sense el País Basc ni Navarra, que no hi són)
  seguretat.csv   ine, any, pob, s13 (política de despesa 13, seguretat i mobilitat ciutadana) i els programes
                  s130 (administració general de la seguretat), s132 (seguretat i ordre públic: la policia local),
                  s133 (trànsit i aparcament), s134 (mobilitat urbana), s135 (protecció civil), s136 (bombers):
                  obligacions reconegudes netes, consolidades (ajuntament i organismes), de la taula tb_funcional_cons.
                  Els municipis petits sovint només donen la política (13) i no els programes: llavors s13x és buit.
  seguretat_ref.csv ambit (gi, cat, esp), any, pob, n, s13 i pob_p, n_p, s130, s132 (només ajuntaments amb programes)

Els anys tancats ja descarregats no es tornen a baixar: només els dos últims definitius i l'avanç, i com a molt
un cop cada 28 dies (cada any són ~5 minuts de baixada i lectura; Hisenda només publica un cop l'any).
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import zipfile

import pandas as pd

from .ambito import en_ambito
from .comun import carpeta, get

URL = "https://serviciostelematicosext.hacienda.gob.es/SGFAL/CONPREL/Consulta/DescargaFichero"
CODIS = ["300", "301", "302", "303"]
# Despesa per programes (classificació per programes de 2008): política 13 i els seus programes
SEG = ["13", "130", "132", "133", "134", "135", "136"]
# La primera vegada que es baixa la seguretat, n'hi ha prou amb els últims anys
ANYS_SEG = 8
PRIMER = 2010
CAT = ("08", "17", "25", "43")


def _taula(mdb: pathlib.Path, t: str) -> pd.DataFrame:
    out = subprocess.run(["mdb-export", str(mdb), t], capture_output=True, check=True).stdout
    return pd.read_csv(io.BytesIO(out), dtype=str)


def _any(any_: int, tmp: pathlib.Path) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    r = get(URL, params={"CCAA": "", "TipoDato": "Liquidaciones", "Ejercicio": any_, "TipoPublicacion": "Access"}, timeout=1200, reintentos=2)
    if not r.content.startswith(b"PK"):
        return None
    d = tmp / str(any_)
    zipfile.ZipFile(io.BytesIO(r.content)).extractall(d)
    mdb = next((p for p in d.rglob("*") if p.suffix.lower() in (".mdb", ".accdb")), None)
    if mdb is None:
        return None
    inv = _taula(mdb, "tb_inventario")
    inv = inv[inv["codente"].str.match(r"^\d{5}AA000$", na=False)].copy()
    inv["ine"] = inv["codente"].str[:5]
    inv["pob"] = pd.to_numeric(inv["poblacion"], errors="coerce")
    eco = _taula(mdb, "tb_economica")
    try:
        fun = _taula(mdb, "tb_funcional_cons")
    except Exception as e:  # noqa: BLE001
        print("liquidacions: sense tb_funcional_cons", any_, e)
        fun = None
    shutil.rmtree(d, ignore_errors=True)
    eco = eco[eco["tipreig"].str.strip() == "I"]
    eco = eco[eco["id"].isin(inv["id"])]
    amb_dades = set(eco["id"])
    eco["cdcta"] = eco["cdcta"].str.strip()
    eco = eco[eco["cdcta"].isin(CODIS)]
    eco["v"] = pd.to_numeric(eco["importer"], errors="coerce")
    p = eco.pivot_table(index="id", columns="cdcta", values="v", aggfunc="sum").reindex(columns=CODIS)
    p.columns = ["t" + c for c in p.columns]
    inv = inv[inv["id"].isin(amb_dades)].set_index("id")[["ine", "pob"]].join(p)
    inv["any"] = any_
    # Referències: sumes de l'àmbit («gi»), Catalunya i Espanya (els que no tenen la taxa compten com a 0)
    refs = []
    for amb, m in (("gi", en_ambito(inv["ine"])), ("cat", inv["ine"].str[:2].isin(CAT)), ("esp", inv["ine"].notna())):
        x = inv[m]
        refs.append({"ambit": amb, "any": any_, "pob": x["pob"].sum(), "n": len(x), **{c: x[c].sum() for c in p.columns}})
    gi = inv[en_ambito(inv["ine"])].reset_index(drop=True)
    seg, seg_r = _seguretat(fun, inv, any_) if fun is not None else (pd.DataFrame(), pd.DataFrame())
    return gi[["ine", "any", "pob", *p.columns]], pd.DataFrame(refs), seg, seg_r


def _seguretat(fun: pd.DataFrame, inv: pd.DataFrame, any_: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Despesa en seguretat (política 13 i programes 130-136) de cada ajuntament i sumes de referència."""
    fun = fun[fun["id"].isin(inv.index)].copy()
    fun["cdfgr"] = fun["cdfgr"].str.strip()
    fun = fun[fun["cdfgr"].isin(SEG)]
    fun["v"] = pd.to_numeric(fun["importe"], errors="coerce")
    p = fun.pivot_table(index="id", columns="cdfgr", values="v", aggfunc="sum").reindex(columns=SEG)
    p.columns = ["s" + c for c in SEG]
    det = p[[c for c in p.columns if c != "s13"]].notna().any(axis=1)
    # Amb detall per programes, un programa que no surt és 0; sense detall, buit
    for c in p.columns:
        if c != "s13":
            p.loc[det, c] = p.loc[det, c].fillna(0)
    x = inv[["ine", "pob"]].join(p, how="inner")
    x = x[x["s13"].notna()]
    x["any"] = any_
    refs = []
    for amb, m in (("gi", en_ambito(x["ine"])), ("cat", x["ine"].str[:2].isin(CAT)), ("esp", x["ine"].notna())):
        y = x[m]
        yp = y[y["s132"].notna()]
        refs.append({"ambit": amb, "any": any_, "pob": y["pob"].sum(), "n": len(y), "s13": y["s13"].sum(),
                     "pob_p": yp["pob"].sum(), "n_p": len(yp), "s130": yp["s130"].sum(), "s132": yp["s132"].sum()})
    x = x[en_ambito(x["ine"])].reset_index(drop=True)
    return x[["ine", "any", "pob", *p.columns]], pd.DataFrame(refs)


def ejecutar() -> str:
    if not shutil.which("mdb-export"):
        return "ERROR: falta mdbtools (mdb-export)"
    sal = carpeta("liquidacions")
    f_s, f_r = sal / "serveis.csv", sal / "referencies.csv"
    ser = pd.read_csv(f_s, dtype={"ine": str}) if f_s.exists() else pd.DataFrame()
    ref = pd.read_csv(f_r) if f_r.exists() else pd.DataFrame()
    f_g, f_gr = sal / "seguretat.csv", sal / "seguretat_ref.csv"
    seg = pd.read_csv(f_g, dtype={"ine": str}) if f_g.exists() else pd.DataFrame()
    seg_r = pd.read_csv(f_gr) if f_gr.exists() else pd.DataFrame()
    f_e = sal / "baixada.json"
    if len(ser) and len(seg) and f_e.exists() and not os.environ.get("LIQUIDACIONS_FORCAR"):
        ultima = dt.date.fromisoformat(json.loads(f_e.read_text())["data"])
        if (dt.date.today() - ultima).days < 28:
            return f"sense baixar (última baixada {ultima}); anys {int(ser['any'].min())}-{int(ser['any'].max())}"
    avui = dt.date.today().year
    tancats = set(ser.loc[ser["avanc"] == 0, "any"].unique()) if len(ser) else set()
    ult_def = max(tancats) if tancats else None
    fer = [a for a in range(PRIMER, avui) if a not in tancats or (ult_def and a >= ult_def - 1)]
    # Seguretat: si encara no hi és, es tornen a baixar els últims ANYS_SEG anys
    amb_seg = set(seg["any"].unique()) if len(seg) else set()
    fer = sorted(set(fer) | {a for a in range(avui - ANYS_SEG, avui) if a not in amb_seg})
    nous_s, nous_r, nous_g, nous_gr, errors, avancos = [], [], [], [], [], set()
    # (els anys tancats es mantenen; es tornen a baixar els dos últims definitius i l'avanç)
    with tempfile.TemporaryDirectory() as tmp:
        for a in fer:
            try:
                x = _any(a, pathlib.Path(tmp))
            except Exception as e:  # noqa: BLE001
                errors.append(f"{a}: {type(e).__name__}")
                continue
            if x is None:
                continue
            s, r, g, gr = x
            nous_s.append(s)
            nous_r.append(r)
            if len(g):
                nous_g.append(g)
                nous_gr.append(gr)
    if not nous_s and not len(ser):
        return "ERROR: cap any descarregat " + "; ".join(errors)
    if nous_s:
        n_s, n_r = pd.concat(nous_s), pd.concat(nous_r)
        anys_nous = set(n_s["any"])
        mx = max(anys_nous)
        # Hisenda publica l'avanç d'un any a final de l'any següent i el definitiu un any després, pel mateix
        # enllaç: l'any anterior a l'actual sempre és avanç.
        n_s["avanc"] = (n_s["any"] == avui - 1).astype(int)
        avancos = {a for a in anys_nous if a == avui - 1 and a == mx}
        ser = pd.concat([ser[~ser["any"].isin(anys_nous)] if len(ser) else ser, n_s])
        ref = pd.concat([ref[~ref["any"].isin(anys_nous)] if len(ref) else ref, n_r])
    if nous_g:
        n_g, n_gr = pd.concat(nous_g), pd.concat(nous_gr)
        ag = set(n_g["any"])
        n_g["avanc"] = (n_g["any"] == avui - 1).astype(int)
        seg = pd.concat([seg[~seg["any"].isin(ag)] if len(seg) else seg, n_g]).sort_values(["any", "ine"])
        seg_r = pd.concat([seg_r[~seg_r["any"].isin(ag)] if len(seg_r) else seg_r, n_gr]).sort_values(["any", "ambit"])
        seg.to_csv(f_g, index=False, float_format="%.2f")
        seg_r.to_csv(f_gr, index=False, float_format="%.2f")
    ser = ser.sort_values(["any", "ine"])
    ref = ref.sort_values(["any", "ambit"])
    if not errors:
        f_e.write_text(json.dumps({"data": dt.date.today().isoformat()}))
    ser.to_csv(f_s, index=False, float_format="%.2f")
    ref.to_csv(f_r, index=False, float_format="%.2f")
    ult = int(ser["any"].max())
    u = ser[ser["any"] == ult]
    res = (f"anys {int(ser['any'].min())}-{ult}{' (avanç)' if ult in avancos else ''}; {len(u)} ajuntaments el {ult}, "
           f"{int(u['t302'].notna().sum())} amb taxa d'escombraries")
    if len(seg):
        us = seg[seg["any"] == seg["any"].max()]
        res += (f"; seguretat {int(seg['any'].min())}-{int(seg['any'].max())}: {len(us)} ajuntaments, "
                f"{int(us['s132'].notna().sum())} amb el programa de policia local")
    else:
        res += "; seguretat: ERROR sense dades"
    if errors:
        res += "; ERROR en " + ", ".join(errors)
    return res
