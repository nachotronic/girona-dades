"""Zones de qualitat de l'aire (ZQA) de la Generalitat: a qué zona pertenece cada municipio.

Cataluña está dividida en 14 ZQA (15 hasta la revisión del 2021, cuando el Alt Llobregat se repartió
entre la Catalunya Central y el Pirineu Oriental). La lista oficial municipio → zona está en un PDF de
la Direcció General de Qualitat Ambiental (actualización 2026):
  https://mediambient.gencat.cat/.../ZQA/municipis-zqa.pdf
La geometría oficial está en el WFS público del SIG de la Generalitat (capa ATMOSFERA_ZONES_QUALITAT_AIRE,
revisión 2022). Solo trae el número de zona, así que el nombre se pone con un municipio conocido de cada una.

Escribe en data/processed/medi_ambient/:
  zqa_municipis.csv   ine (5 cifras, solo municipios del ámbito), municipi, zqa; el resto de Cataluña sin ine
                      (municipio y comarca en el mismo texto), para contar municipios por zona
  zqa_pdf.txt         texto del PDF, para revisar el análisis si cambia el formato
  zqa_zones.geojson   polígonos oficiales de las 14 zonas (WGS84, simplificados a ~10 m), con número y nombre
"""
from __future__ import annotations

import io
import re

import pandas as pd

from .ambito import en_ambito
from .comun import PROC, carpeta, get, normaliza

URL = ("https://mediambient.gencat.cat/web/.content/home/ambits_dactuacio/atmosfera/qualitat_de_laire/"
       "avaluacio/xvpca/ZQA/municipis-zqa.pdf")
PAGINA = ("https://mediambient.gencat.cat/ca/05_ambits_dactuacio/atmosfera/qualitat_de_laire/avaluacio/"
          "xarxa_de_vigilancia_i_previsio_de_la_contaminacio_atmosferica_xvpca/zones_de_qualitat_de_laire_zqa/")

WFS = ("https://sig.gencat.cat/ows/ATMOSFERA/wfs?service=WFS&version=2.0.0&request=GetFeature"
       "&typeNames=ATMOSFERA:ATMOSFERA_ZONES_QUALITAT_AIRE&outputFormat=application/json&srsName=EPSG:4326")
# Un municipio de cada zona (lon, lat) para poner nombre a los polígonos del WFS
PUNTS = {"Àrea de Barcelona": (2.170, 41.387), "Vallès - Baix Llobregat": (2.107, 41.548),
         "Penedès - Garraf": (1.698, 41.346), "Camp de Tarragona": (1.245, 41.119), "Catalunya Central": (1.824, 41.728),
         "Plana de Vic": (2.255, 41.930), "Maresme": (2.444, 41.540), "Comarques de Girona": (2.821, 41.979),
         "Empordà": (2.961, 42.267), "Pirineu Oriental": (1.928, 42.432), "Pirineu Occidental": (1.131, 42.413),
         "Prepirineu": (0.764, 42.002), "Terres de Ponent": (0.626, 41.614), "Terres de l'Ebre": (0.521, 40.812)}

ZONES = ["Àrea de Barcelona", "Vallès - Baix Llobregat", "Penedès - Garraf", "Camp de Tarragona",
         "Catalunya Central", "Plana de Vic", "Maresme", "Comarques de Girona", "Empordà", "Pirineu Oriental",
         "Pirineu Occidental", "Prepirineu", "Terres de Ponent", "Terres de l'Ebre"]


def _clau(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normaliza(str(s)))


def _zones(d) -> str:
    import geopandas as gpd
    from shapely.geometry import Point

    g = gpd.read_file(io.BytesIO(get(WFS, timeout=600).content))
    g = g.set_crs(4326, allow_override=True)
    noms = {}
    for nom, (x, y) in PUNTS.items():
        dins = g[g.contains(Point(x, y))]
        if len(dins):
            noms[int(dins.iloc[0]["ZQA"])] = nom
    g["zqa"] = g["ZQA"].astype(int)
    g["nom"] = g["zqa"].map(noms)
    g = g[["zqa", "nom", "geometry"]].sort_values("zqa")
    g["geometry"] = g.to_crs(25831).geometry.simplify(10).to_crs(4326)
    (d / "zqa_zones.geojson").write_text(g.to_json(drop_id=True, to_wgs84=True), encoding="utf-8")
    return f"WFS {len(g)} zonas, {g['nom'].notna().sum()} con nombre"


def ejecutar() -> str:
    from pypdf import PdfReader

    d = carpeta("medi_ambient")
    pdf = PdfReader(io.BytesIO(get(URL, timeout=300).content))
    pags = [p.extract_text() or "" for p in pdf.pages]
    (d / "zqa_pdf.txt").write_text("\n\f\n".join(pags), encoding="utf-8")
    ter = pd.read_csv(PROC / "territorio" / "municipios.csv", dtype=str)
    noms = {_clau(n): (i, n) for i, n in zip(ter["codi_ine"], ter["nom"])}
    # Filas «Municipi Comarca Zona»: la zona es el final de la fila; el municipio, el principio.
    # Solo se buscan los municipios de la provincia (su nombre y comarca están en municipios.csv);
    # del resto de Cataluña se guarda el texto tal cual (municipi + comarca juntos) para contar.
    comarques = {_clau(c): c for c in ter["nom_comarca"].unique()}
    def busca(nom):
        k = _clau(nom)
        if k in noms:
            return noms[k]
        # Nombre que ha cambiado (Palamós → Palamós i Sant Joan): un único municipio que contiene sus palabras
        w = set(normaliza(nom).split())
        c = [v for v in noms.values() if w and w <= set(normaliza(v[1]).split())]
        return c[0] if len(c) == 1 else None

    files, tros = [], ""
    for linia in "\n".join(pags).splitlines():
        l = re.sub(r"\s+", " ", linia).strip()
        z = next((z for z in sorted(ZONES, key=len, reverse=True) if l.endswith(z)), None)
        if not z:
            # Nombre largo partido en dos líneas («Cruïlles, Monells i Sant Sadurní de / l'Heura …»)
            tros = l if l and not l.startswith(("Generalitat", "Departament", "i ", "Direcció", "Municipi ")) else ""
            continue
        if l == z:
            continue
        l, tros = (tros + " " + l).strip(), ""
        resta = l[: -len(z)].strip()
        ine = nom = None
        for ck, c in comarques.items():
            if resta.endswith(" " + c) and busca(resta[: -len(c)]):
                ine, nom = busca(resta[: -len(c)])
                break
        files.append({"ine": ine or "", "municipi": nom or resta, "zqa": z})
    df = pd.DataFrame(files)
    df = pd.concat([df[df["ine"] != ""].drop_duplicates("ine"), df[df["ine"] == ""]])
    df.to_csv(d / "zqa_municipis.csv", index=False)
    gi = df[(df["ine"] != "") & en_ambito(df["ine"])]
    falten = sorted(set(ter["codi_ine"]) - set(gi["ine"]))
    per = gi["zqa"].value_counts().to_dict()
    try:
        zz = _zones(d)
    except Exception as e:  # noqa: BLE001 - la lista de municipios basta para la web
        zz = f"WFS ERROR {type(e).__name__}: {e}"
    return (f"{zz}; ZQA: {len(df)} municipios en {df['zqa'].nunique()} zonas; ámbito {len(gi)} ({per}); "
            f"faltan {len(falten)} {falten[:10]}")
