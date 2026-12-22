"""Utilidades comunes: sesión HTTP, rutas y normalización de nombres."""
from __future__ import annotations

import os
import pathlib
import re
import time
import unicodedata

import requests

RAIZ = pathlib.Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
PROC = RAIZ / "data" / "processed"
UA = "girona-dades/0.1 (+https://github.com/nachotronic/girona-dades)"

_sesion = requests.Session()
_sesion.headers["User-Agent"] = UA


_CA_AIA: dict[str, str] = {}


def ca_aia(host: str) -> str:
    """Algunos servidores (www.ine.es) no envían el certificado intermedio y la verificación TLS falla.
    Se descarga el intermedio de la URL «CA Issuers» (AIA) del propio certificado y se añade a los de
    certifi: se sigue verificando."""
    if host in _CA_AIA:
        return _CA_AIA[host]
    import pathlib, re, ssl, subprocess, tempfile, certifi
    pem = ssl.get_server_certificate((host, 443))
    txt = subprocess.run(["openssl", "x509", "-noout", "-text"], input=pem, capture_output=True, text=True).stdout
    url = re.search(r"CA Issuers - URI:(\S+)", txt).group(1)
    der = requests.get(url, timeout=60).content
    inter = subprocess.run(["openssl", "x509", "-inform", "PEM" if der.startswith(b"-----") else "DER"], input=der, capture_output=True).stdout.decode()
    f = pathlib.Path(tempfile.gettempdir()) / f"ca_{host}.pem"
    f.write_text(pathlib.Path(certifi.where()).read_text() + "\n" + inter)
    _CA_AIA[host] = str(f)
    return _CA_AIA[host]


def get(url: str, *, reintentos: int = 3, pausa: float = 0.0, **kw) -> requests.Response:
    """GET con reintentos y espera exponencial. Si falla el certificado por falta del intermedio, se completa (ca_aia).
    El INE (servicios.ine.es) responde 503 cuando se le piden muchas tablas seguidas: entonces se espera más y se
    insiste hasta 6 veces."""
    kw.setdefault("timeout", 120)
    intento = 0
    while True:
        try:
            try:
                r = _sesion.get(url, **kw)
            except requests.exceptions.SSLError:
                if "verify" in kw:
                    raise
                from urllib.parse import urlparse
                kw["verify"] = ca_aia(urlparse(url).hostname)
                r = _sesion.get(url, **kw)
            r.raise_for_status()
            if pausa:
                time.sleep(pausa)
            return r
        except requests.RequestException as e:
            satur = getattr(getattr(e, "response", None), "status_code", None) in (429, 503)
            intento += 1
            if intento >= (max(reintentos, 6) if satur else reintentos):
                raise
            time.sleep(30 * intento if satur else 2 ** intento)


def fi_font(segons: float) -> float:
    """Hora (time.time()) a la que debe parar una fuente con límite de tiempo: su propio límite o el
    que le da scripts/actualizar.py en FONT_FI para que la ejecución completa quepa en el tiempo del Action."""
    fi = time.time() + segons
    try:
        return min(fi, float(os.environ["FONT_FI"]))
    except (KeyError, ValueError):
        return fi


SOCRATA = "https://analisi.transparenciacatalunya.cat"


def socrata_csv(ident: str, *, timeout: int = 900, pagina: int = 200_000, dominio: str = SOCRATA) -> bytes:
    """CSV completo de un conjunto del portal de datos abiertos (Socrata), con los nombres de columna «humanos».

    La descarga «rows.csv?accessType=DOWNLOAD» dejó de funcionar el 22-12-2026 (410 «feature_deprecated»): se baja
    por páginas de la API (/resource/ID.csv) y se renombran las columnas (fieldName → name) con los metadatos del
    conjunto, para que el resultado tenga las mismas cabeceras que la descarga antigua. Las fechas llegan en ISO."""
    import csv
    import io
    import sys

    csv.field_size_limit(sys.maxsize)  # hay columnas de geometría (polígonos) muy largas
    cols = get(f"{dominio}/api/views/{ident}.json", timeout=120).json().get("columns", [])
    noms = {c["fieldName"]: c["name"] for c in cols if not c["fieldName"].startswith(":")}
    dates = {c["fieldName"] for c in cols if c.get("dataTypeName") == "calendar_date"}
    files, cap, offset = [], None, 0
    while True:
        r = get(f"{dominio}/resource/{ident}.csv", params={"$limit": pagina, "$offset": offset, "$order": ":id"},
                timeout=timeout)
        rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
        if not rows:
            break
        cap = cap or rows[0]
        files += rows[1:]
        if len(rows) - 1 < pagina:
            break
        offset += pagina
    if cap is None:
        return b""
    # Fechas como en la descarga antigua: «2001-05-10T00:00:00.000» → «10/05/2001» (con la hora si no es 00:00)
    idx = [i for i, c in enumerate(cap) if c in dates]
    for f in files:
        for i in idx:
            v = f[i] if i < len(f) else ""
            m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}:\d{2}:\d{2}))?", v)
            if m:
                f[i] = f"{m.group(3)}/{m.group(2)}/{m.group(1)}" + (f" {m.group(4)}" if m.group(4) and m.group(4) != "00:00:00" else "")
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow([noms.get(c, c) for c in cap])
    w.writerows(files)
    return out.getvalue().encode("utf-8")


def post(url: str, data: dict, **kw) -> requests.Response:
    kw.setdefault("timeout", 120)
    r = _sesion.post(url, data=data, **kw)
    r.raise_for_status()
    return r


def descargar(url: str, destino: pathlib.Path, **kw) -> pathlib.Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    timeout = kw.pop("timeout", 300)
    try:
        r = _sesion.get(url, stream=True, timeout=timeout, **kw)
    except requests.exceptions.SSLError:
        if "verify" in kw:
            raise
        from urllib.parse import urlparse
        r = _sesion.get(url, stream=True, timeout=timeout, verify=ca_aia(urlparse(url).hostname), **kw)
    with r:
        r.raise_for_status()
        with open(destino, "wb") as f:
            for trozo in r.iter_content(1 << 20):
                f.write(trozo)
    return destino


def carpeta(*partes: str) -> pathlib.Path:
    p = PROC.joinpath(*partes)
    p.mkdir(parents=True, exist_ok=True)
    return p


def normaliza(nombre: str) -> str:
    """'Bisbal d'Empordà, la' y 'LA BISBAL D'EMPORDA' -> 'bisbal emporda la'."""
    s = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    palabras = [p for p in s.split() if p not in {"d", "l", "de", "del", "i", "la", "el", "les", "els", "s"}]
    return " ".join(sorted(palabras))


def slug(texto: str, largo: int = 60) -> str:
    s = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:largo]


def retalla_ambit(g, crs: int = 25831):
    """Áreas (GeoDataFrame) que caen en el ámbito, recortadas por su contorno y solo con polígonos.

    El contorno es la unión de los municipios (geo/municipis.geojson) arreglada con make_valid:
    con toda Cataluña la unión sale inválida y la intersección falla («side location conflict»).
    """
    import geopandas as gpd
    from shapely import make_valid
    from shapely.geometry import MultiPolygon, Polygon

    def poligons(x):
        if x is None or x.is_empty or isinstance(x, (Polygon, MultiPolygon)):
            return x
        ps = [p for q in getattr(x, "geoms", []) for p in ([q] if isinstance(q, Polygon) else getattr(q, "geoms", []) if isinstance(q, MultiPolygon) else [])]
        return MultiPolygon(ps) if ps else None

    mun = gpd.read_file(PROC / "geo" / "municipis.geojson").to_crs(crs)
    limit = make_valid(mun.union_all() if hasattr(mun, "union_all") else mun.unary_union)
    g = g.to_crs(crs).copy()
    g["geometry"] = g.geometry.map(make_valid)
    tall = g.intersection(limit)
    dins = g[tall.area > 0.05 * g.area].copy()
    dins["geometry"] = tall[dins.index].simplify(40, preserve_topology=True).map(poligons)
    return dins[dins.geometry.notna()]


_MILERS_ES = re.compile(r"\d\.\d{3}(?:[.,]|$)")  # 1.234 / 1.234,5
_DEC_ES = re.compile(r",\d{1,2}$")  # 12,5
_MILERS_EN = re.compile(r"\d,\d{3}(?:[.,]|$)")  # 21,023 / 1,234.5
_DEC_EN = re.compile(r"\.\d{1,2}$")  # 12.5


def num_ine(s):
    """Columna de texto de un CSV del INE (jaxiT3 csv_bdsc) a números. Casi todas las tablas vienen en formato
    español (1.234,5), pero alguna sale en formato inglés (cabecera «Period», 21,023 = 21.023 personas; p. ej. la
    tabla 66475 del censo anual de Almería). Se decide por el conjunto de valores de la columna: si solo hay
    indicios del formato inglés, la coma es separador de miles."""
    import pandas as pd

    t = s.astype(str).str.strip()
    es = t.str.contains(_MILERS_ES).any() or t.str.contains(_DEC_ES).any()
    en = t.str.contains(_MILERS_EN).any() or t.str.contains(_DEC_EN).any()
    if en and not es:
        t = t.str.replace(",", "", regex=False)
    else:
        t = t.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(t, errors="coerce")
