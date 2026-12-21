"""SIDAMUN, Sistema Integrado de Datos Municipales (MITECO, Observatorio de Equidad Territorial).

https://www.observatorioequidadterritorial.miteco.gob.es/es/datos-y-mapas/sidamun.html enlaza un libro de Tableau
Public (SistemaIntegradoDatosMunicipales) con ~130 indicadores por municipio de toda España, sin descarga. Se lee
como lo hace el navegador:

  POST /vizql/w/<libro>/v/<vista>/startSession/viewing   -> sesión (cabecera x-session-id)
  POST .../bootstrapSession/sessions/<id>                 -> modelo de la vista y datos iniciales
  POST .../sessions/<id>/commands/tabdoc/...              -> cambiar un parámetro o un filtro; devuelve los datos

Los datos vienen en el formato interno de Tableau (dataDictionary + vizData); los traduce tableauscraper.

Dos pasadas:
  1. Mapas (vistas *MAPAS): con «Ámbito geográfico» = Nacional el mapa trae los 8.132 municipios; se cambia el
     selector de indicador para cada indicador de INDICADORS. El mapa solo da nombre de municipio y provincia: el
     código INE sale del diccionario de municipios del INE (nombre normalizado dentro de la provincia).
  2. Detalle (vista SERVICIOS): al elegir un municipio en el filtro «Selecciona un municipio» (conjunto
     «Municipio (y código)», ordenado por código INE) salen el hospital, la autovía y los municipios de 5.000, 20.000
     y 50.000 habitantes más cercanos con el tiempo en coche, el grado de urbanización (DEGURBA), el área urbana
     funcional y los recuentos de servicios. Una petición por municipio (unos 4 s): solo con ámbitos de hasta
     MAX_DETALL municipios, con caché y límite de tiempo (SIDAMUN_LIMIT_MIN, 60 por defecto): en España (8.132
     municipios, unas 7 horas) se completa en varias ejecuciones. Cada municipio se rehace a los REFRESC_DIES días.

Salida en data/processed/sidamun/:
  valors.csv   ine, clau, valor                     (pasada 1, municipios del ámbito)
  detall.csv   ine, data, hosp, t_hosp, autov, t_autov, m5, t5, m20, t20, m50, t50, degurba, fua, ...  (pasada 2)
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import time

import pandas as pd
import requests

from .ambito import AMBITO, PROVINCIAS, es_del_ambito
from .comun import carpeta, fi_font, get, normaliza

H = "https://public.tableau.com"
LLIBRE = "SistemaIntegradoDatosMunicipales"
URL_INE = "https://www.ine.es/daco/daco42/codmun/diccionario{aa}.xlsx"
MAX_DETALL = 10000
REFRESC_DIES = 120
LIMIT_S = 60 * float(os.environ.get("SIDAMUN_LIMIT_MIN", "60"))

# Indicadores de los mapas que se guardan: (vista, etiqueta del selector) -> clave
INDICADORS = {
    ("SERVICIOSMAPAS", "Tiempo hospital más cercano (minutos)"): "t_hosp",
    ("SERVICIOSMAPAS", "Tiempo autopista/autovía más cercana (minutos)"): "t_autov",
    ("SERVICIOSMAPAS", "Tiempo municipio 5.000 hab. o más, más cercano (minutos)"): "t5",
    ("SERVICIOSMAPAS", "Tiempo municipio 20.000 hab. o más, más cercano (minutos)"): "t20",
    ("SERVICIOSMAPAS", "Tiempo municipio 50.000 hab. o más, más cercano (minutos)"): "t50",
    ("SERVICIOSMAPAS", "Centro óptico"): "optica",
    ("SERVICIOSMAPAS", "Clínica dental"): "dental",
    ("SERVICIOSMAPAS", "Oficina de correos"): "correus",
    ("SERVICIOSMAPAS", "Oficina de farmacia"): "farmacia",
    ("SERVICIOSMAPAS", "Centro de salud"): "csalut",
    ("SERVICIOSMAPAS", "Consultorio de atención primaria"): "consultori",
    ("SERVICIOSMAPAS", "Hospital"): "hospitals",
    ("MEDIOAMBIENTEMAPAS", "Adicional de días con riesgo de incendio alto-extremo por efecto del cambio climático (%)"): "inc_cc",
    ("MEDIOAMBIENTEMAPAS", "Frecuencia de sequías (%)"): "sequera",
    ("MEDIOAMBIENTEMAPAS", "Núcleo más poblado (%)"): "nucli",
    ("MEDIOAMBIENTEMAPAS", "Entidades singulares"): "entitats",
    ("DEMOGRAFIAMAPAS", "Población censo"): "pob",
}

# Hojas de la vista SERVICIOS (detalle de un municipio): hoja -> {columna: clave}
DETALL = {
    "B4 Hospital (2)": {"Nombre Hospital Más Cercano": "hosp"},
    "B4 Hospital (distancia)": {"Tiempo Hospital Más Cercano": "t_hosp"},
    "B4 Autovía/autopista (2)": {"Nombre Autopista/Autovía Más Cercana": "autov"},
    "B4 Autovía/autopista (distancia)": {"Tiempo Autopista/Autovía Más Cercana": "t_autov"},
    "B4 Municipio de 5mil (2)": {"Nombre Municipio 5.000": "m5"},
    "B4 Municipio de 5mil (distancia)": {"Tiempo Municipio 5.000": "t5"},
    "B4 Municipio de 20mil (2)": {"Nombre Municipio 20.000": "m20"},
    "B4 Municipio de 20mil (distancia)": {"Tiempo Municipio 20.000": "t20"},
    "B4 Municipio de 50mil (2)": {"Nombre Municipio 50.000": "m50"},
    "B4 Municipio de 50mil (distancia)": {"Tiempo Municipio 50.000": "t50"},
    "DEGURBA": {"Degurba": "degurba"},
    "Área urbana funcional": {"Área Funcional Urbana": "fua"},
    "Filtro municipio": {"Municipio (sin código)": "nom"},
}
COLS_DETALL = ["ine", "data", "nom", "hosp", "t_hosp", "autov", "t_autov", "m5", "t5", "m20", "t20", "m50", "t50", "degurba", "fua"]


class _Vista:
    """Una vista del libro de Tableau con su sesión."""

    def __init__(self, vista: str):
        from tableauscraper import TableauScraper, api, utils
        self.api, self.utils = api, utils
        ts = TableauScraper()
        api.setSession(ts)
        s = ts.session
        s.headers["User-Agent"] = "Mozilla/5.0"
        q = "?:embed=y&:showVizHome=no"
        s.get(f"{H}/views/{LLIBRE}/{vista}{q}", timeout=120)
        r = s.post(f"{H}/vizql/w/{LLIBRE}/v/{vista}/startSession/viewing{q}", timeout=120)
        r.raise_for_status()
        d = r.json()
        d["sessionid"] = r.headers["x-session-id"]
        s.headers.update({"global-session-header": r.headers.get("global-session-header", ""),
                          "X-Requested-With": "XMLHttpRequest", "Origin": H})
        dim = json.dumps({"w": 1450, "h": 1000})
        data = {"worksheetPortSize": dim, "dashboardPortSize": dim, "clientDimension": json.dumps({"w": 1920, "h": 1080}),
                "renderMapsClientSide": "true", "isBrowserRendering": "true", "browserRenderingThreshold": "1000000",
                "formatDataValueLocally": "false", "clientNum": "", "navType": "Nav", "navSrc": "Boot", "devicePixelRatio": "1",
                "clientRenderPixelLimit": "25000000", "allowAutogenWorksheetPhoneLayouts": "true", "sheet_id": d["sheetId"],
                "showParams": json.dumps({"checkpoint": False, "refresh": False, "refreshUnmodified": False}),
                "stickySessionKey": json.dumps({"dataserverPermissions": "", "featureFlags": "{}", "isAuthoring": False,
                                                "isOfflineMode": False, "lastUpdatedAt": 0, "workbookId": 0}),
                "filterTileSize": "200", "locale": "es_ES", "language": "es", "verboseMode": "false",
                ":session_feature_flags": "{}", "keychain_version": "1"}
        t = s.post(f"{H}{d['vizql_root']}/bootstrapSession/sessions/{d['sessionid']}", data=data, timeout=300).text
        m = re.search(r"\d+;({.*})\d+;({.*})", t, re.S)
        if not m:
            raise RuntimeError(f"SIDAMUN {vista}: arranque sin datos ({t[:200]!r})")
        ts.tableauData, ts.host = d, H
        ts.info, ts.data = json.loads(m.group(1)), json.loads(m.group(2))
        if ts.info.get("newSessionId"):
            d["sessionid"] = ts.info["newSessionId"]
        pm = ts.data.get("secondaryInfo", {}).get("presModelMap", {})
        dd = pm.get("dataDictionary") or ts.info["worldUpdate"]["applicationPresModel"].get("dataDictionary") or {}
        ts.dataSegments = dd.get("presModelHolder", {}).get("genDataDictionaryPresModel", {}).get("dataSegments", {})
        ts.parameters = utils.getParameterControlInput(ts.info)
        ts.dashboard = ts.info["sheetName"]
        ts.filters = {}
        self.ts, self.txt = ts, t
        self.wb = ts.getWorkbook()

    def parametre(self, nom: str):
        return next(p for p in self.ts.parameters if p["column"] == nom)

    def fixa(self, nom: str, valor: str) -> dict[str, pd.DataFrame]:
        """Cambia un parámetro y devuelve las hojas (nombre -> DataFrame)."""
        wb = self.wb.setParameter(nom, valor)
        return {w.name.strip(): w.data for w in wb.worksheets}

    def tria_conjunt(self, camp: str, fulla: str, index: int) -> dict[str, pd.DataFrame]:
        """Deja un solo elemento (por su posición) en un filtro de conjunto."""
        from tableauscraper import dashboard
        ts = self.ts
        vis = json.dumps({"worksheet": fulla, "dashboard": ts.dashboard})
        p = (("membershipTarget", (None, "set")), ("filterIndices", (None, json.dumps([index]))),
             ("visualIdPresModel", (None, vis)), ("globalFieldName", (None, camp)), ("filterUpdateType", (None, "filter-replace")))
        url = f'{H}{ts.tableauData["vizql_root"]}/sessions/{ts.tableauData["sessionid"]}/commands/tabdoc/categorical-filter-by-index'
        r = ts.session.post(url, files=p, timeout=300)
        r.raise_for_status()
        return self._fulles(dashboard, r.json())

    def _fulles(self, dashboard, r: dict) -> dict[str, pd.DataFrame]:
        self.wb.updateFullData(r)
        wb = dashboard.getWorksheetsCmdResponse(self.ts, r)
        return {w.name.strip(): w.data for w in wb.worksheets}


def _num(x) -> float | None:
    """«1.234,5» -> 1234.5; vacío, «S.E./Valor 0» o «%null%» -> None."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace("%", "").replace("€", "").replace(" ", "")
    if not s or not re.search(r"\d", s) or "null" in s:
        return None
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _diccionari() -> pd.DataFrame:
    """Diccionario de municipios del INE de toda España: codi, prov, nom, clau (nombre normalizado)."""
    hoy = dt.date.today().year
    for a in range(hoy, hoy - 4, -1):
        try:
            crudo = pd.read_excel(io.BytesIO(get(URL_INE.format(aa=str(a)[2:]), timeout=120).content), header=None, dtype=str)
            break
        except Exception:  # noqa: BLE001
            continue
    else:
        raise RuntimeError("SIDAMUN: sin diccionario de municipios del INE")
    fila = next(i for i in range(10) if "CPRO" in [str(x).strip() for x in crudo.iloc[i]])
    df = crudo.iloc[fila + 1:].copy()
    df.columns = [str(x).strip() for x in crudo.iloc[fila]]
    df = df.dropna(subset=["CPRO", "CMUN"])
    df["codi"] = df["CPRO"].str.zfill(2) + df["CMUN"].str.zfill(3)
    df["prov"] = df["CPRO"].str.zfill(2)
    df["nom"] = df["NOMBRE"].str.strip()
    df["clau"] = df["nom"].map(_clau)
    return df[["codi", "prov", "nom", "clau"]].sort_values("codi").reset_index(drop=True)


def _clau(n: str) -> str:
    n = str(n)
    if ", " in n:  # «Bisbal d'Empordà, La» -> «La Bisbal d'Empordà»
        a, b = n.rsplit(", ", 1)
        n = f"{b} {a}"
    return normaliza(n.replace("/", " ")) or n.lower()


def _provincies() -> dict[str, str]:
    o = {}
    for c, v in PROVINCIAS.items():
        for n in [v["nom"], *v.get("alt", [])]:
            o[normaliza(n)] = c
    return o


def _codis(df: pd.DataFrame, dic: pd.DataFrame) -> pd.Series:
    """Código INE de cada fila (Provincia, Municipio) del mapa."""
    import difflib
    pv = _provincies()
    idx = {(r.prov, r.clau): r.codi for r in dic.itertuples()}
    # Nombres bilingües del INE («Alicante/Alacant»): también cada parte
    for r in dic.itertuples():
        for part in r.nom.split("/"):
            idx.setdefault((r.prov, _clau(part.strip())), r.codi)
    per_prov: dict[str, dict[str, str]] = {}
    for (p, c), codi in idx.items():
        per_prov.setdefault(p, {})[c] = codi

    def u(prov, mun):
        p = pv.get(normaliza(prov))
        if not p:
            return None
        c = _clau(mun)
        if (p, c) in idx:
            return idx[(p, c)]
        for part in str(mun).split("/"):
            if (p, _clau(part.strip())) in idx:
                return idx[(p, _clau(part.strip()))]
        prox = difflib.get_close_matches(c, list(per_prov.get(p, {})), n=1, cutoff=0.85)
        return per_prov[p][prox[0]] if prox else None
    return pd.Series([u(a, b) for a, b in zip(df["prov"], df["mun"])], index=df.index)


def _mapes(dic: pd.DataFrame) -> pd.DataFrame:
    """Pasada 1: valor de cada indicador de INDICADORS para todos los municipios de España."""
    files = []
    for vista in sorted({v for v, _ in INDICADORS}):
        vi = _Vista(vista)
        sel = next(p for p in vi.ts.parameters if "Selector" in p["column"])
        vi.fixa("Ámbito geográfico", "Nacional")
        for (v, etiq), clau in INDICADORS.items():
            if v != vista:
                continue
            if etiq not in sel["values"]:
                print(f"SIDAMUN: «{etiq}» ya no está en {vista}")
                continue
            fulles = None
            for intent in range(3):
                try:
                    fulles = vi.fixa(sel["column"], etiq)
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"SIDAMUN {clau}: {e}; se reabre la sesión")
                    time.sleep(10 * (intent + 1))
                    vi = _Vista(vista)
                    vi.fixa("Ámbito geográfico", "Nacional")
            if fulles is None:
                continue
            m = next(d for n, d in fulles.items() if "Mapa" in n)
            cv = [c for c in m.columns if "formato" in c and not c.startswith("ATRIB") and "[" not in c]
            cv = [c for c in cv if c.endswith("-value")] or cv
            d = pd.DataFrame({"prov": m["Provincia-alias"], "mun": m["Municipio-alias"], "valor": m[cv[0]].map(_num)})
            d["clau"] = clau
            files.append(d)
            time.sleep(1)
    tot = pd.concat(files, ignore_index=True)
    tot["ine"] = _codis(tot, dic)
    sense = tot[tot["ine"].isna()][["prov", "mun"]].drop_duplicates()
    if len(sense):
        print(f"SIDAMUN: {len(sense)} municipios sin código INE: {sense.head(8).values.tolist()}")
    return tot.dropna(subset=["ine"])


def _llegeix(f: dict[str, pd.DataFrame]) -> dict:
    """Valores de las hojas de DETALL que vienen en la respuesta."""
    o = {}
    for fulla, cols in DETALL.items():
        d = f.get(fulla)
        if d is None or not len(d):
            continue
        for pref, k in cols.items():
            cc = [x for x in d.columns if pref in x and not x.startswith("ATRIB") and "[" not in x.split(")-")[-1]]
            if cc:
                v = d[cc[0]].iloc[0]
                o[k] = "" if str(v) in ("%null%", "nan", "None") else v
    return o


def _detall(dic: pd.DataFrame, fet: pd.DataFrame, fi: float) -> tuple[pd.DataFrame, int]:
    """Pasada 2: detalle de cada municipio del ámbito (vista SERVICIOS), los que faltan en «fet»."""
    codis = list(dic["codi"])
    falten = [c for c in codis if es_del_ambito(c) and c not in set(fet["ine"])]
    if not falten:
        return fet, 0
    camp = None
    vi = _Vista("SERVICIOS")
    m = re.search(r'"fn": "(\[[^"]+\]\.\[Municipio \(y c\\u00f3digo\) conjunto\])"', vi.txt) or \
        re.search(r'"fn": "(\[[^"]+\]\.\[Municipio \(y código\) conjunto\])"', vi.txt)
    if not m:
        raise RuntimeError("SIDAMUN: sin el filtro de municipio en SERVICIOS")
    camp = json.loads(f'"{m.group(1)}"')
    noms = dict(zip(dic["codi"], dic["nom"]))
    ant = _llegeix({w.name.strip(): w.data for w in vi.wb.worksheets})
    nous, n, dolents = [], 0, 0
    for c in falten:
        if time.time() > fi:
            break
        try:
            f = vi.tria_conjunt(camp, "Provincia", codis.index(c))
        except Exception as e:  # noqa: BLE001
            print(f"SIDAMUN detalle {c}: {e}; se reabre la sesión")
            time.sleep(10)
            vi = _Vista("SERVICIOS")
            ant = _llegeix({w.name.strip(): w.data for w in vi.wb.worksheets})
            continue
        # Tableau no reenvía las hojas que no cambian respecto al municipio anterior: se arrastra el valor anterior
        fila = {**ant, **_llegeix(f), "ine": c, "data": dt.date.today().isoformat()}
        ant = {k: v for k, v in fila.items() if k not in ("ine", "data")}
        # El índice del filtro va por el orden de códigos del INE: si el municipio elegido no es el esperado, se descarta
        if _clau(fila.get("nom", "")) != _clau(noms[c]) and not any(_clau(p) == _clau(fila.get("nom", "")) for p in noms[c].split("/")):
            dolents += 1
            print(f"SIDAMUN detalle {c}: sale «{fila.get('nom')}» en vez de «{noms[c]}»; se salta")
            if dolents >= 5:
                print("SIDAMUN detalle: cinco nombres seguidos que no cuadran; se para (el orden del filtro ha cambiado)")
                break
            continue
        dolents = 0
        for k in ["t_hosp", "t_autov", "t5", "t20", "t50"]:
            if k in fila:
                fila[k] = _num(fila[k])
        nous.append(fila)
        n += 1
        time.sleep(0.5)
    if nous:
        fet = pd.concat([fet, pd.DataFrame(nous)], ignore_index=True)
    return fet, n


def ejecutar() -> str:
    sal = carpeta("sidamun")
    fi = fi_font(LIMIT_S)
    dic = _diccionari()
    tot = _mapes(dic)
    v = tot[tot["ine"].map(es_del_ambito)][["ine", "clau", "valor"]].sort_values(["clau", "ine"])
    if v.empty:
        raise RuntimeError("SIDAMUN: ningún valor del ámbito")
    v.to_csv(sal / "valors.csv", index=False)
    # Referencias de cada provincia y de España («00»): suma, mediana de los municipios y media ponderada por población
    pob = tot[tot["clau"] == "pob"].drop_duplicates("ine").set_index("ine")["valor"]
    t = tot[["ine", "clau", "valor"]].dropna().copy()
    t["pob"] = t["ine"].map(pob)
    t["vp"] = t["valor"] * t["pob"]
    refs = []
    for prov, g in [*t.assign(prov=t["ine"].str[:2]).groupby("prov"), ("00", t)]:
        for clau, x in g.groupby("clau"):
            refs.append({"prov": prov, "clau": clau, "suma": round(x["valor"].sum(), 3), "mediana": round(x["valor"].median(), 3),
                         "mitjana_pob": round(x["vp"].sum() / x["pob"].sum(), 3) if x["pob"].sum() else None,
                         "pob": x["pob"].sum(), "n": len(x)})
    pd.DataFrame(refs).to_csv(sal / "provincies.csv", index=False)
    resum = f"SIDAMUN: {v['clau'].nunique()} indicadores, {v['ine'].nunique()} municipios del ámbito"
    n_amb = int(dic["codi"].map(es_del_ambito).sum())
    if n_amb <= MAX_DETALL:
        fd = sal / "detall.csv"
        fet = pd.read_csv(fd, dtype=str) if fd.exists() else pd.DataFrame(columns=COLS_DETALL)
        # Los municipios con más de REFRESC_DIES días se vuelven a pedir (poco a poco, si el ámbito es grande)
        fet = fet[fet["data"] >= (dt.date.today() - dt.timedelta(days=REFRESC_DIES)).isoformat()]
        fet, n = _detall(dic, fet, fi)
        fet = fet[[c for c in COLS_DETALL if c in fet.columns]].drop_duplicates("ine", keep="last").sort_values("ine")
        fet.to_csv(fd, index=False)
        falta = n_amb - len(fet)
        resum += f"; detalle de {len(fet)} municipios ({n} nuevos{f', faltan {falta}' if falta > 0 else ''})"
    return resum


if __name__ == "__main__":
    print(ejecutar())
