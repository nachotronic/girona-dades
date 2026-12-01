"""Zones de qualitat de l'aire (ZQA) de la Generalitat: a qué zona pertenece cada municipio.

Cataluña está dividida en 14 ZQA (15 hasta la revisión del 2021, cuando el Alt Llobregat se repartió
entre la Catalunya Central y el Pirineu Oriental). La lista oficial municipio → zona está en un PDF de
la Direcció General de Qualitat Ambiental (actualización 2026):
  https://mediambient.gencat.cat/.../ZQA/municipis-zqa.pdf
La geometría de cada zona es la unión de sus municipios, así que no hace falta descargar polígonos.

Escribe en data/processed/medi_ambient/:
  zqa_municipis.csv   ine (5 cifras), municipi, zqa (nombre oficial), para toda Cataluña
  zqa_pdf.txt         texto del PDF, para revisar el análisis si cambia el formato
"""
from __future__ import annotations

import io
import re

import pandas as pd

from .comun import PROC, carpeta, get, normaliza

URL = ("https://mediambient.gencat.cat/web/.content/home/ambits_dactuacio/atmosfera/qualitat_de_laire/"
       "avaluacio/xvpca/ZQA/municipis-zqa.pdf")
PAGINA = ("https://mediambient.gencat.cat/ca/05_ambits_dactuacio/atmosfera/qualitat_de_laire/avaluacio/"
          "xarxa_de_vigilancia_i_previsio_de_la_contaminacio_atmosferica_xvpca/zones_de_qualitat_de_laire_zqa/")

ZONES = ["Àrea de Barcelona", "Vallès - Baix Llobregat", "Penedès - Garraf", "Camp de Tarragona",
         "Catalunya Central", "Plana de Vic", "Maresme", "Comarques de Girona", "Empordà", "Pirineu Oriental",
         "Pirineu Occidental", "Prepirineu", "Terres de Ponent", "Terres de l'Ebre"]


def _clau(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normaliza(str(s)))


def _zona(txt: str) -> str | None:
    k = _clau(txt)
    # Número de zona (ZQA 1 … ZQA 15) o nombre
    for z in sorted(ZONES, key=len, reverse=True):
        if _clau(z) and _clau(z) in k:
            return z
    return None


def ejecutar() -> str:
    from pypdf import PdfReader

    d = carpeta("medi_ambient")
    pdf = PdfReader(io.BytesIO(get(URL, timeout=300).content))
    pags = [p.extract_text() or "" for p in pdf.pages]
    (d / "zqa_pdf.txt").write_text("\n\f\n".join(pags), encoding="utf-8")
    ter = pd.read_csv(PROC / "territorio" / "municipios.csv", dtype=str)
    # Todos los municipios de Cataluña con nombre normalizado → INE, si existe la tabla catalana
    cat = PROC / "territorio" / "municipis_cat.csv"
    noms = {}
    for t in ([ter] + ([pd.read_csv(cat, dtype=str)] if cat.exists() else [])):
        for ine, nom in zip(t["codi_ine"], t["nom"]):
            noms[_clau(nom)] = (ine, nom)
    files, zona_actual = [], None
    for linia in "\n".join(pags).splitlines():
        l = linia.strip()
        if not l:
            continue
        # Código INE (5 o 6 cifras) al principio o al final de la fila
        m = re.search(r"\b(\d{5,6})\b", l)
        z = _zona(l)
        if z and not m:
            zona_actual = z  # cabecera de bloque
            continue
        if m:
            codi = m.group(1)
            ine = codi[:5] if len(codi) == 6 else codi
            resta = (l[:m.start()] + " " + l[m.end():]).strip()
            zz = z or zona_actual
            nom = resta
            if z:
                # quitar el nombre de la zona del texto para quedarse con el municipio
                nom = re.sub(re.escape(z), "", resta, flags=re.I).strip(" ;,-\t")
            files.append({"ine": ine, "municipi": nom, "zqa": zz})
            continue
        # Fila sin código: nombre de municipio + zona
        if z:
            nom = re.sub(re.escape(z), "", l, flags=re.I).strip(" ;,-\t")
            if _clau(nom) in noms:
                ine, n = noms[_clau(nom)]
                files.append({"ine": ine, "municipi": n, "zqa": z})
    df = pd.DataFrame(files).dropna(subset=["zqa"]).drop_duplicates("ine")
    df.to_csv(d / "zqa_municipis.csv", index=False)
    gi = df[df["ine"].str.startswith("17")]
    falten = sorted(set(ter["codi_ine"]) - set(gi["ine"]))
    per = gi["zqa"].value_counts().to_dict()
    return (f"ZQA: {len(df)} municipios en {df['zqa'].nunique()} zonas; Girona {len(gi)} ({per}); "
            f"faltan {len(falten)} {falten[:10]}")
