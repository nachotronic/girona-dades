"""Ámbito territorial de la ejecución: qué provincias se descargan y procesan.

Se elige con la variable de entorno AMBITO (códigos INE de provincia separados por comas).
Por defecto es Girona ("17"), así que sin la variable todo se comporta como hasta ahora.
  AMBITO=17               Girona
  AMBITO=08,17,25,43      Cataluña
  AMBITO=todas            España (las 52 provincias)

La clave "gi" de los ficheros de agregados sigue significando «el total del ámbito» para
no romper construir_web.py; se renombrará cuando la web sepa trabajar con varias provincias.
"""
from __future__ import annotations

import os

import pandas as pd

PROVINCIAS = {
    "01": {"nom": "Araba/Álava", "ccaa": "16", "dgt": "VI", "alt": ["Álava", "Araba", "Alava"]},
    "02": {"nom": "Albacete", "ccaa": "08", "dgt": "AB"},
    "03": {"nom": "Alicante/Alacant", "ccaa": "10", "dgt": "A", "alt": ["Alicante", "Alacant"]},
    "04": {"nom": "Almería", "ccaa": "01", "dgt": "AL", "alt": ["Almeria"]},
    "05": {"nom": "Ávila", "ccaa": "07", "dgt": "AV", "alt": ["Avila"]},
    "06": {"nom": "Badajoz", "ccaa": "11", "dgt": "BA"},
    "07": {"nom": "Balears, Illes", "ccaa": "04", "dgt": "IB", "alt": ["Illes Balears", "Islas Baleares", "Baleares", "Balears"], "dgt_alt": ["PM"]},
    "08": {"nom": "Barcelona", "ccaa": "09", "dgt": "B"},
    "09": {"nom": "Burgos", "ccaa": "07", "dgt": "BU"},
    "10": {"nom": "Cáceres", "ccaa": "11", "dgt": "CC", "alt": ["Caceres"]},
    "11": {"nom": "Cádiz", "ccaa": "01", "dgt": "CA", "alt": ["Cadiz"]},
    "12": {"nom": "Castellón/Castelló", "ccaa": "10", "dgt": "CS", "alt": ["Castellón", "Castelló", "Castellon"]},
    "13": {"nom": "Ciudad Real", "ccaa": "08", "dgt": "CR"},
    "14": {"nom": "Córdoba", "ccaa": "01", "dgt": "CO", "alt": ["Cordoba"]},
    "15": {"nom": "Coruña, A", "ccaa": "12", "dgt": "C", "alt": ["A Coruña", "La Coruña", "Coruña"]},
    "16": {"nom": "Cuenca", "ccaa": "08", "dgt": "CU"},
    "17": {"nom": "Girona", "ccaa": "09", "dgt": "GI", "alt": ["Gerona"]},
    "18": {"nom": "Granada", "ccaa": "01", "dgt": "GR"},
    "19": {"nom": "Guadalajara", "ccaa": "08", "dgt": "GU"},
    "20": {"nom": "Gipuzkoa", "ccaa": "16", "dgt": "SS", "alt": ["Guipúzcoa", "Guipuzcoa"]},
    "21": {"nom": "Huelva", "ccaa": "01", "dgt": "H"},
    "22": {"nom": "Huesca", "ccaa": "02", "dgt": "HU"},
    "23": {"nom": "Jaén", "ccaa": "01", "dgt": "J", "alt": ["Jaen"]},
    "24": {"nom": "León", "ccaa": "07", "dgt": "LE", "alt": ["Leon"]},
    "25": {"nom": "Lleida", "ccaa": "09", "dgt": "L", "alt": ["Lérida"]},
    "26": {"nom": "Rioja, La", "ccaa": "17", "dgt": "LO", "alt": ["La Rioja", "Rioja"]},
    "27": {"nom": "Lugo", "ccaa": "12", "dgt": "LU"},
    "28": {"nom": "Madrid", "ccaa": "13", "dgt": "M"},
    "29": {"nom": "Málaga", "ccaa": "01", "dgt": "MA", "alt": ["Malaga"]},
    "30": {"nom": "Murcia", "ccaa": "14", "dgt": "MU"},
    "31": {"nom": "Navarra", "ccaa": "15", "dgt": "NA", "alt": ["Nafarroa"]},
    "32": {"nom": "Ourense", "ccaa": "12", "dgt": "OU", "alt": ["Orense"], "dgt_alt": ["OR"]},
    "33": {"nom": "Asturias", "ccaa": "03", "dgt": "O"},
    "34": {"nom": "Palencia", "ccaa": "07", "dgt": "P"},
    "35": {"nom": "Palmas, Las", "ccaa": "05", "dgt": "GC", "alt": ["Las Palmas"]},
    "36": {"nom": "Pontevedra", "ccaa": "12", "dgt": "PO"},
    "37": {"nom": "Salamanca", "ccaa": "07", "dgt": "SA"},
    "38": {"nom": "Santa Cruz de Tenerife", "ccaa": "05", "dgt": "TF", "alt": ["S.C. Tenerife", "Tenerife"]},
    "39": {"nom": "Cantabria", "ccaa": "06", "dgt": "S"},
    "40": {"nom": "Segovia", "ccaa": "07", "dgt": "SG"},
    "41": {"nom": "Sevilla", "ccaa": "01", "dgt": "SE"},
    "42": {"nom": "Soria", "ccaa": "07", "dgt": "SO"},
    "43": {"nom": "Tarragona", "ccaa": "09", "dgt": "T"},
    "44": {"nom": "Teruel", "ccaa": "02", "dgt": "TE"},
    "45": {"nom": "Toledo", "ccaa": "08", "dgt": "TO"},
    "46": {"nom": "Valencia/València", "ccaa": "10", "dgt": "V", "alt": ["Valencia", "València"]},
    "47": {"nom": "Valladolid", "ccaa": "07", "dgt": "VA"},
    "48": {"nom": "Bizkaia", "ccaa": "16", "dgt": "BI", "alt": ["Vizcaya"]},
    "49": {"nom": "Zamora", "ccaa": "07", "dgt": "ZA"},
    "50": {"nom": "Zaragoza", "ccaa": "02", "dgt": "Z"},
    "51": {"nom": "Ceuta", "ccaa": "18", "dgt": "CE"},
    "52": {"nom": "Melilla", "ccaa": "19", "dgt": "ML"},
}

_amb = os.environ.get("AMBITO", "17").strip()
AMBITO: list[str] = sorted(PROVINCIAS) if _amb.lower() in ("todas", "es", "espana", "españa") else [p.strip().zfill(2) for p in _amb.split(",") if p.strip()]
desconocidas = [p for p in AMBITO if p not in PROVINCIAS]
if desconocidas:
    raise ValueError(f"AMBITO con provincias no configuradas: {desconocidas}")

CCAA = sorted({PROVINCIAS[p]["ccaa"] for p in AMBITO})
NOMBRE = ("Girona" if AMBITO == ["17"] else "Catalunya" if sorted(AMBITO) == ["08", "17", "25", "43"]
          else "España" if len(AMBITO) == len(PROVINCIAS) else ", ".join(PROVINCIAS[p]["nom"] for p in AMBITO))
# Web de toda España (AMBITO=todas): fuentes y textos estatales
ESPANA = len(AMBITO) == len(PROVINCIAS)


def nom_provincia(p: str) -> str:
    """Nombre de la provincia para mostrar: «Coruña, A» -> «A Coruña», «Balears, Illes» -> «Illes Balears»."""
    n = PROVINCIAS[str(p).zfill(2)]["nom"]
    if ", " in n:
        a, b = n.split(", ", 1)
        return f"{b} {a}"
    return n


def en_ambito(codigos: pd.Series) -> pd.Series:
    """Máscara de los códigos INE (municipio, sección o provincia) que caen en el ámbito."""
    return codigos.astype(str).str.zfill(2).str[:2].isin(AMBITO)


def es_del_ambito(codigo: str) -> bool:
    return str(codigo).zfill(2)[:2] in AMBITO


def nombres_provincia() -> list[str]:
    """Nombres con que el INE y otras fuentes llaman a las provincias del ámbito."""
    return [n for p in AMBITO for n in [PROVINCIAS[p]["nom"], *PROVINCIAS[p].get("alt", [])]]


def socrata_prefijos(columna: str) -> str:
    """Condición SoQL: la columna empieza por alguno de los códigos de provincia del ámbito.

    Algunos conjuntos guardan el código sin el cero inicial (Barcelona = 8xxx), así que para
    las provincias que empiezan por 0 se aceptan las dos formas. En Cataluña no hay ambigüedad:
    ningún otro código de provincia catalana empieza por 8.
    """
    pref = [x for p in AMBITO for x in ([p, p.lstrip("0")] if p.startswith("0") else [p])]
    return "(" + " OR ".join(f"starts_with({columna}, '{x}')" for x in pref) + ")"


# Nombres que la tabla municipal del Ministerio de Vivienda da con el nombre antiguo o cortado (normalizados)
ALIAS_MITMA = {"bara roda": "43131", "carles rapita sant": "43136", "corco maria santa": "08254",
               "bisbal falset": "43027", "cruilles he monells sadurni sant": "17901"}
# Fuera de Cataluña: nombres antiguos, castellanizados o cortados de la misma tabla (se normalizan al cargar)
_ALIAS_MITMA_ES = {
    "Arrazua-Ubarrundia": "01008", "Legutiano": "01058", "Ribera Baja/Erribera Beitia": "01047",
    "Adsubia": "03001", "Alcocer de Planes": "03007", "Facheca": "03067", "Guadiana del Caudillo": "06903",
    "Deyá": "07018", "Palma de Mallorca": "07040", "Santa Eulalia del Río": "07054",
    "Castrillo Matajudíos": "09090", "Santa María Rivarredonda": "09353",
    "Villarcayo de Merindad de Castilla la Vi": "09903",
    "Almazora/Almassora": "12009", "Benasal": "12026", "Benlloch": "12029",
    "Castellón de la Plana/Castelló de la Pla": "12040", "Chert/Xert": "12052", "Herbés": "12068",
    "Sarratella": "12103", "Vistabella del Maestrazgo": "12139",
    "Oza-Cesuras * Unión de municipios Oza y Cesuras": "15902",
    "Arcas del Villar": "16905", "Puebla de Don Francisco": "16173", "Bidegoian": "20024",
    "Veracruz": "22246", "Torre del Campo": "23086", "Candín": "24036", "Villadecanes": "24206",
    "Pradales": "40161", "Alfarp": "46026", "Benisanó": "46067", "Benisuera": "46069",
    "Guadasequies": "46138", "Masalavés": "46162", "Novelé/Novetlè": "46180",
    "Rafelbuñol/Rafelbunyol": "46207", "Sant Joan de l'Ènova": "46222", "Villanueva de Castellón": "46257",
    "Sopelana": "48085",
}


def filas_mitma(df: pd.DataFrame, noms: dict[str, dict[str, str]]):
    """Recorre la tabla municipal del Ministerio de Vivienda y da (ine, fila) de los municipios del ámbito.

    Las filas de cada provincia van tras su cabecera («Girona», fila casi vacía). Los nombres se buscan
    solo entre los municipios de esa provincia (`noms`: {provincia: {nombre normalizado: ine}}), para
    no confundir homónimos como Calonge (Girona) y Calonge de Segarra (Barcelona).
    """
    from .comun import normaliza
    alias = {**ALIAS_MITMA, **{normaliza(k): v for k, v in _ALIAS_MITMA_ES.items()}}
    # Cabeceras: «Coruña (A)», «Palmas (Las)», «BALEARS (ILLES)», «Araba/Alava»… se comparan normalizadas
    provs = {normaliza(n): p for p in AMBITO for n in [PROVINCIAS[p]["nom"], *PROVINCIAS[p].get("alt", [])]}
    # Nombres que solo existen en una provincia del ámbito: Madrid, Murcia, Navarra, Asturias, Ceuta y
    # Melilla no llevan cabecera y sus filas siguen a las de la provincia anterior (Lugo, Málaga, Ourense…)
    unicos: dict[str, str] = {}
    for p, ns in noms.items():
        for k in ns:
            unicos[k] = p if k not in unicos else ""

    def busca(p, n):
        nombres = noms.get(p, {})
        ine = nombres.get(n) or (alias.get(n) if alias.get(n, "")[:2] == p else None)
        if not ine and n:
            # Municipios renombrados tras fusiones ("Palamós" -> "Palamós i Sant Joan")
            cand = [k for k in nombres if set(n.split()) <= set(k.split())]
            ine = nombres[cand[0]] if len(cand) == 1 else None
        return ine

    vistos, prov = set(), None
    for i in range(df.shape[0]):
        f = df.iloc[i]
        if f.iloc[1:].notna().sum() <= 2:
            # Cabecera de provincia o de comunidad (a veces con una celda suelta)
            prov = provs.get(normaliza(str(f.iloc[0]).strip()))
            continue
        if prov is None:
            continue
        n = normaliza(f.iloc[0]) or str(f.iloc[0]).strip().lower()
        ine = busca(prov, n)
        if not ine and unicos.get(n):
            # Bloque de una provincia sin cabecera: se pasa a ella si la fila siguiente también es suya
            # (una fila suelta, o un homónimo que falta en `noms`, no cambia de provincia)
            q = unicos[n]
            sig = df.iloc[i + 1, 0] if i + 1 < df.shape[0] else None
            if n == normaliza(PROVINCIAS[q]["nom"]) or (  # Ceuta y Melilla, una fila cada una
                    sig is not None and not pd.isna(sig) and busca(q, normaliza(sig) or str(sig).strip().lower())):
                prov = q
                ine = busca(prov, n)
        if not ine and os.environ.get("DEBUG_MITMA"):
            print("MITMA sin municipio:", prov, f.iloc[0])
        # La tabla repite algunos bloques: vale la primera fila
        if ine and ine not in vistos:
            vistos.add(ine)
            yield ine, f
