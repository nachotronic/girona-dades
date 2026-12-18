"""Consumo de drogas entre los estudiantes de 14 a 18 años (ESTUDES) para la sección Salud.

Fuente: Ministerio de Sanidad, Delegación del Gobierno para el Plan Nacional sobre Drogas,
Encuesta sobre uso de drogas en Enseñanzas Secundarias en España (ESTUDES), cada dos años.
El dato más fino es la comunidad autónoma (Cataluña tiene muestra propia: 2.690 alumnos en 2025);
no hay provincias. El servidor del Plan Nacional sobre Drogas no deja descargar desde la Action,
así que las cifras se copian a mano del informe nacional de cada edición
(pnsd.sanidad.gob.es/profesionales/sistemasInformacion/sistemaInformacion/pdf/AAAA/ESTUDES_AAAA_Informe_nacional_df.pdf):
  CCAA      tablas 10 (edad de inicio), 11 (tabaco), 13 (alcohol), 15 (borracheras), 17 (cannabis)
            y 19 (cigarrillos electrónicos): prevalencia alguna vez, 12 meses y 30 días
  EVOL      tabla de evolución 1998-AAAA de España (prevalencia en los últimos 30 días)

construir() devuelve {"salut": {id: gráfico}, "resum": texto}; ids:
  est_sust     consumo en los últimos 30 días (e-cigarrillos: 12 meses), Cataluña frente a España
  est_ccaa_can cannabis en los últimos 30 días, comunidad por comunidad
  est_ccaa_alc alcohol en los últimos 30 días, comunidad por comunidad
  est_evol     España 1998-AAAA: alcohol, tabaco, cannabis e hipnosedantes en los últimos 30 días
  est_edat     edad media de inicio, Cataluña frente a España
En la web de España (que esconde Salud) los gráficos van a «La provincia» (clave "prov") y solo llevan España.
"""
from __future__ import annotations

import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

try:
    from fuentes.ambito import AMBITO  # noqa: E402
except ImportError:  # pragma: no cover
    AMBITO = ["17"]

ANY = 2025
MOSTRA = {"cat": 2690, "esp": 35256}

# Tablas 11, 13, 15, 17 y 19 del informe ESTUDES 2025: (alguna vez, 12 meses, 30 días) en %.
# Tabla 10: edad media de inicio (tabaco, tabaco diario, alcohol, cannabis).
CCAA = {
    # nombre: {indicador: (vida, 12m, 30d)}, edad
    "Andalucía": {"tab": (27.0, 20.3, 14.7), "alc": (75.8, 73.5, 56.0), "bor": (46.8, 40.9, 18.9), "can": (19.0, 13.8, 10.3), "ecig": (58.2, 50.0, None), "edat": (14.0, 14.2, 13.9, 14.7)},
    "Aragón": {"tab": (31.2, 25.5, 19.7), "alc": (76.2, 73.5, 57.7), "bor": (49.6, 44.7, 21.6), "can": (23.5, 18.3, 14.3), "ecig": (47.3, 38.7, None), "edat": (13.9, 14.3, 13.7, 14.9)},
    "Asturias": {"tab": (29.4, 23.9, 18.0), "alc": (72.8, 70.6, 54.2), "bor": (44.9, 40.2, 20.7), "can": (21.5, 15.0, 9.8), "ecig": (41.6, 34.1, None), "edat": (14.2, 14.6, 13.9, 14.8)},
    "Baleares": {"tab": (24.6, 17.9, 12.2), "alc": (69.6, 64.5, 43.5), "bor": (37.7, 32.6, 13.6), "can": (22.3, 15.1, 11.7), "ecig": (46.9, 37.8, None), "edat": (14.2, 14.3, 13.9, 14.7)},
    "Canarias": {"tab": (22.8, 15.6, 10.7), "alc": (67.8, 63.1, 43.3), "bor": (34.8, 27.4, 10.2), "can": (18.9, 14.1, 10.7), "ecig": (45.2, 35.9, None), "edat": (14.1, 14.4, 13.9, 14.9)},
    "Cantabria": {"tab": (30.3, 24.9, 19.5), "alc": (75.6, 72.8, 56.1), "bor": (44.6, 39.8, 22.7), "can": (24.1, 18.0, 14.0), "ecig": (45.4, 34.8, None), "edat": (13.9, 14.2, 13.7, 14.8)},
    "Castilla y León": {"tab": (27.7, 21.9, 17.9), "alc": (75.8, 73.7, 56.0), "bor": (47.9, 42.8, 20.0), "can": (19.4, 14.6, 10.8), "ecig": (43.4, 34.4, None), "edat": (13.9, 14.5, 13.9, 14.9)},
    "Castilla-La Mancha": {"tab": (27.8, 21.7, 15.9), "alc": (73.5, 70.2, 48.4), "bor": (43.1, 36.6, 14.2), "can": (20.7, 15.2, 10.9), "ecig": (48.9, 38.4, None), "edat": (13.9, 14.3, 13.8, 14.7)},
    "Cataluña": {"tab": (26.7, 21.1, 15.9), "alc": (73.1, 70.3, 51.3), "bor": (41.5, 36.9, 17.4), "can": (22.2, 16.2, 12.5), "ecig": (46.9, 38.0, None), "edat": (14.4, 14.8, 13.9, 15.0)},
    "C. Valenciana": {"tab": (29.9, 22.7, 16.4), "alc": (76.4, 74.0, 54.7), "bor": (48.0, 42.3, 18.0), "can": (24.4, 17.2, 12.3), "ecig": (54.4, 46.0, None), "edat": (14.1, 14.4, 13.8, 14.8)},
    "Extremadura": {"tab": (31.6, 24.0, 17.0), "alc": (83.8, 81.8, 60.0), "bor": (54.1, 47.3, 18.6), "can": (17.9, 12.6, 9.1), "ecig": (59.8, 49.9, None), "edat": (13.9, 14.1, 13.9, 14.9)},
    "Galicia": {"tab": (29.2, 24.7, 18.9), "alc": (72.9, 70.1, 51.3), "bor": (43.1, 38.6, 17.9), "can": (20.2, 16.4, 12.2), "ecig": (41.4, 33.0, None), "edat": (14.2, 14.4, 14.0, 14.9)},
    "Madrid": {"tab": (25.0, 19.1, 13.2), "alc": (70.6, 66.8, 43.2), "bor": (40.4, 34.8, 13.0), "can": (19.1, 14.1, 10.1), "ecig": (46.5, 38.2, None), "edat": (14.1, 14.4, 13.9, 14.8)},
    "Murcia": {"tab": (27.0, 19.9, 14.2), "alc": (71.4, 68.0, 49.9), "bor": (42.4, 36.6, 16.0), "can": (19.8, 15.0, 11.6), "ecig": (51.0, 42.9, None), "edat": (14.0, 14.3, 13.8, 14.9)},
    "Navarra": {"tab": (29.8, 25.7, 19.0), "alc": (77.8, 75.6, 58.7), "bor": (52.8, 48.3, 22.5), "can": (23.3, 18.3, 13.3), "ecig": (42.6, 33.6, None), "edat": (14.2, 14.6, 13.7, 14.9)},
    "País Vasco": {"tab": (30.2, 24.8, 18.5), "alc": (78.4, 76.1, 60.7), "bor": (48.1, 44.5, 23.1), "can": (27.1, 21.9, 16.7), "ecig": (43.7, 33.9, None), "edat": (14.2, 14.6, 13.7, 14.8)},
    "La Rioja": {"tab": (29.0, 23.7, 18.5), "alc": (75.8, 73.7, 58.7), "bor": (48.6, 42.4, 20.4), "can": (22.0, 15.9, 11.7), "ecig": (43.7, 33.6, None), "edat": (14.1, 14.4, 13.8, 14.9)},
    "Ceuta": {"tab": (14.1, 11.2, 9.4), "alc": (34.9, 33.8, 25.5), "bor": (15.5, 13.3, 5.6), "can": (13.4, 9.5, 8.5), "ecig": (34.1, 26.0, None), "edat": (13.3, 12.4, 13.9, 14.4)},
    "Melilla": {"tab": (6.9, 4.8, 4.0), "alc": (27.7, 26.2, 16.7), "bor": (10.7, 9.1, 4.5), "can": (8.5, 6.8, 6.3), "ecig": (23.9, 16.7, None), "edat": (14.1, 15.7, 14.6, 14.8)},
    "España": {"tab": (27.3, 21.2, 15.5), "alc": (73.9, 71.0, 51.8), "bor": (44.1, 38.7, 17.2), "can": (21.0, 15.5, 11.6), "ecig": (49.5, 40.8, None), "edat": (14.1, 14.4, 13.9, 14.8)},
}
# Evolución en España, prevalencia en los últimos 30 días (%), tabla de evolución del informe 2025
EVOL_ANYS = [1998, 2000, 2002, 2004, 2006, 2008, 2010, 2012, 2014, 2016, 2019, 2021, 2023, 2025]
EVOL = {
    "alc": [68.1, 60.2, 56.0, 65.6, 58.0, 58.5, 63.0, 74.0, 68.2, 67.0, 58.5, 53.6, 56.6, 51.8],
    "tab": [31.9, 32.1, 29.4, 28.7, 27.8, 32.4, 26.2, 29.7, 25.9, 27.3, 26.7, 23.9, 21.0, 15.5],
    "can": [17.2, 20.8, 22.5, 25.1, 20.1, 20.1, 17.2, 16.1, 18.6, 18.3, 19.3, 14.9, 15.6, 11.6],
    "hip": [None, None, None, None, 3.6, 5.1, 5.2, 6.6, 6.2, 5.9, 6.4, 7.5, 8.2, 7.8],
}
# Clave de la serie en la web (colores de provincia.js): alcohol rojo, tabaco negro, cannabis gris, hipnosedantes azul
SERIE = {"alc": "gi", "tab": "cat", "can": "esp", "hip": "lle"}


def _espanya() -> bool:
    return not set(AMBITO) <= {"08", "17", "25", "43"}  # España, o cualquier ámbito fuera de Cataluña


def _ranking(ind: str, esp: bool) -> dict:
    files = sorted(((n, v[ind][2]) for n, v in CCAA.items()), key=lambda x: -x[1])
    grups = []
    for n, v in files:
        k = ("gi" if n == "España" else "esp") if esp else ("gi" if n == "Cataluña" else "cat" if n == "España" else "esp")
        grups.append({"g": n, "c": f"estc:{n}", k: v})
    ccaa = [n for n, _ in files if n != "España"]
    return {"tipus": "barres", "u": "%", "dec": 1, "any": ANY, "noms": "estc_e" if esp else "estc",
            "claus": ["gi", "esp"] if esp else ["gi", "cat", "esp"], "grups": grups,
            "abs": {"pos": ccaa.index("Cataluña") + 1, "n": len(ccaa), "max": ccaa[0], "vmax": CCAA[ccaa[0]][ind][2],
                    "min": ccaa[-1], "vmin": CCAA[ccaa[-1]][ind][2]}}


def construir() -> dict:
    esp = _espanya()
    claus = ["esp"] if esp else ["cat", "esp"]
    zona = {"cat": "Cataluña", "esp": "España"}
    S = {}
    ind = [("alc", 2), ("bor", 2), ("tab", 2), ("can", 2), ("ecig", 1)]
    grups = []
    for k, i in ind:
        g = {"g": k, "c": f"est:{k}"}
        for z in claus:
            g[z] = CCAA[zona[z]][k][i]
        grups.append(g)
    S["est_sust"] = {"tipus": "barres", "u": "%", "dec": 1, "any": ANY, "noms": "est", "claus": claus, "grups": grups,
                     "abs": {z: MOSTRA[z] for z in claus}}
    S["est_ccaa_can"] = _ranking("can", esp)
    S["est_ccaa_alc"] = _ranking("alc", esp)
    series = {}
    for k, vals in EVOL.items():
        series[SERIE[k]] = [[str(a), str(a), v] for a, v in zip(EVOL_ANYS, vals) if v is not None]
    S["est_evol"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": True, "noms": "este", "series": series}
    grups = []
    for j, k in enumerate(("tab", "tabd", "alc", "can")):
        g = {"g": k, "c": f"est:{k}"}
        for z in claus:
            g[z] = CCAA[zona[z]]["edat"][j]
        grups.append(g)
    S["est_edat"] = {"tipus": "barres", "u": "", "dec": 1, "any": ANY, "noms": "est", "claus": claus, "grups": grups}
    c = CCAA["Cataluña"]
    return {"prov" if esp else "salut": S, "resum": f"ESTUDES {ANY}: Cataluña cannabis 30 días {c['can'][2]} %, alcohol {c['alc'][2]} % ({len(CCAA) - 1} comunidades)"}


if __name__ == "__main__":
    import json
    r = construir()
    print(r["resum"])
    for k, x in r["salut"].items():
        print(k, json.dumps(x, ensure_ascii=False)[:400])
