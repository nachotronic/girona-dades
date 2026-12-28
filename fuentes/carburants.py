"""Precios de los carburantes en las gasolineras de la provincia (Ministerio para la Transición Ecológica).

API REST de sedeaplicaciones.minetur.gob.es (la misma que el Geoportal de gasolineras). Se ejecuta cada día:

- gasolineres.csv          cada estación de la provincia con su precio de hoy (todos los carburantes), dirección,
                           horario, marca y tipo de venta (P = al público, R = restringida a socios o clientes)
- carburants_refs.csv      medianas de hoy de Cataluña y de España
- carburants_diari.csv     mediana diaria de la provincia (venta al público); la primera vez se rellenan los
                           últimos DIES_ENRERE días con el histórico del Ministerio
- carburants_mensual.csv   mediana de la provincia el primer día de cada mes desde 2010 (incremental)

Escribe en data/processed/energia/.
"""
from __future__ import annotations

import datetime as dt
import json
import ssl
import subprocess
import time

import requests

import pandas as pd

from .ambito import AMBITO, ESPANA
from .comun import carpeta, get

CARB = "https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/PreciosCarburantes"
# El mismo servicio en otro servidor del Ministerio: sedeaplicaciones da 503 a GitHub desde el 2-dic-2026
CARB_ALT = ["https://energia.serviciosmin.gob.es/ServiciosRESTCarburantes/PreciosCarburantes"]
# Carburantes que se guardan por estación (clave corta -> campo de la API)
PREUS = {
    "Precio Gasolina 95 E5": "g95",
    "Precio Gasoleo A": "diesel",
    "Precio Gasolina 98 E5": "g98",
    "Precio Gases licuados del petróleo": "glp",
    "Precio Gasoleo Premium": "diesel_p",
    "Precio Gasolina 95 E5 Premium": "g95_p",
    "Precio Gasoleo B": "diesel_b",
    "Precio Gas Natural Comprimido": "gnc",
    "Precio Adblue": "adblue",
}
# Los que entran en las series (mensual y diaria) y en las referencias
SERIE = ["g95", "diesel", "g98", "glp"]
DIES_ENRERE = 400
# España: una sola llamada por día (todas las estaciones, ~12.000) en vez de una por provincia
DIES_ENRERE_ES = 120


class _TLSLegacy(requests.adapters.HTTPAdapter):
    """TLS 1.2 con renegociación heredada: el servidor del Ministerio a veces corta las conexiones TLS 1.3 de OpenSSL 3."""

    def init_poolmanager(self, *a, **kw):
        ctx = ssl.create_default_context()
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        ctx.options |= getattr(ssl, "OP_LEGACY_SERVER_CONNECT", 0x4)
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
        kw["ssl_context"] = ctx
        return super().init_poolmanager(*a, **kw)


_legacy = requests.Session()
_legacy.mount("https://", _TLSLegacy())
_legacy.headers["User-Agent"] = "Mozilla/5.0 (X11; Linux x86_64) girona-dades"


def _curl(url: str) -> bytes:
    r = subprocess.run(["curl", "-sS", "--fail", "--retry", "3", "--max-time", "300", "-H", "Accept: application/json", "--tlsv1.2", "--tls-max", "1.2", url],
                       capture_output=True, timeout=1300)
    if r.returncode:
        raise RuntimeError(f"curl {r.returncode}: {r.stderr.decode(errors='replace')[:200]}")
    return r.stdout


def _json(url: str, intents: int = 4) -> list[dict]:
    """Primero el servidor alternativo (un intento rápido) y, si falla, sedeaplicaciones con reintentos."""
    for base in CARB_ALT:
        if url.startswith(CARB):
            try:
                return json.loads(get(base + url[len(CARB):], headers={"Accept": "application/json"}, timeout=300).content).get("ListaEESSPrecio") or []
            except Exception:  # noqa: BLE001
                pass
    return _json_sede(url, intents)


def _json_sede(url: str, intents: int = 4) -> list[dict]:
    # El servidor del Ministerio corta a ratos la conexión TLS (SSLEOFError): se prueba con requests, con TLS 1.2
    # heredado y con curl, y se reintenta con esperas largas
    errs = []
    for i in range(intents):
        for nom, f in (("requests", lambda: get(url, headers={"Accept": "application/json"}, timeout=300, reintentos=1).content),
                       ("tls12", lambda: _legacy.get(url, headers={"Accept": "application/json"}, timeout=300).content),
                       ("curl", lambda: _curl(url))):
            try:
                return json.loads(f()).get("ListaEESSPrecio") or []
            except Exception as e:  # noqa: BLE001
                errs.append(f"{nom}: {type(e).__name__} {str(e)[:120]}")
        if i < intents - 1:
            time.sleep(20 * (i + 1))
    raise RuntimeError("; ".join(errs[-3:]))


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False).str.strip().replace("", None), errors="coerce")


def _df(llista: list[dict], dia: str) -> pd.DataFrame:
    df = pd.DataFrame(llista)
    if not len(df):
        return df
    col = lambda k: df[k] if k in df.columns else pd.Series(None, index=df.index, dtype=object)  # noqa: E731
    out = pd.DataFrame({"dia": dia, "id": col("IDEESS"), "municipi": col("Municipio"), "localitat": col("Localidad"),
                        "rotul": col("Rótulo"), "adreca": col("Dirección"), "cp": col("C.P."), "horari": col("Horario"),
                        "venda": col("Tipo Venta"), "lat": _num(col("Latitud")), "lon": _num(col("Longitud (WGS84)"))})
    for k, v in PREUS.items():
        if k in df.columns:
            out[v] = _num(df[k])
            out.loc[out[v] <= 0, v] = None
    return out


def _medianes(x: pd.DataFrame) -> dict:
    """Medianas de las estaciones abiertas al público (las de venta restringida, cooperativas y flotas, no cuentan)."""
    if "venda" in x.columns and (x["venda"] == "P").any():
        x = x[x["venda"] == "P"]
    return {v: round(float(x[v].median()), 3) for v in SERIE if v in x.columns and x[v].notna().any()}


def _hist(dia: dt.date) -> pd.DataFrame:
    if ESPANA:
        return _df(_json(f"{CARB}/EstacionesTerrestresHist/{dia.strftime('%d-%m-%Y')}"), dia.isoformat())
    return pd.concat([_df(_json(f"{CARB}/EstacionesTerrestresHist/FiltroProvincia/{dia.strftime('%d-%m-%Y')}/{p}"), dia.isoformat())
                      for p in AMBITO], ignore_index=True)


def ejecutar() -> str:
    d = carpeta("energia")
    avui = dt.date.today()
    lineas = []
    if ESPANA:
        ara = _df(_json(f"{CARB}/EstacionesTerrestres/"), avui.isoformat())
    else:
        ara = pd.concat([_df(_json(f"{CARB}/EstacionesTerrestres/FiltroProvincia/{p}"), avui.isoformat()) for p in AMBITO], ignore_index=True)
    if not len(ara):
        raise RuntimeError("la API no ha devuelto ninguna gasolinera")
    ara.to_csv(d / "gasolineres.csv", index=False)
    lineas.append(f"gasolineras hoy: {len(ara)} ({int((ara['venda'] == 'P').sum())} al público)")

    # Referencias de hoy: Cataluña y España (medianas)
    refs = {"gi": _medianes(ara)}
    for clau, url in (() if ESPANA else (("cat", f"{CARB}/EstacionesTerrestres/FiltroCCAA/09"), ("esp", f"{CARB}/EstacionesTerrestres/"))):
        try:
            refs[clau] = _medianes(_df(_json(url), avui.isoformat()))
        except Exception as e:  # noqa: BLE001
            lineas.append(f"referencia {clau}: ERROR {type(e).__name__}: {str(e)[:150]}")
    pd.DataFrame([{"zona": z, **o} for z, o in refs.items() if z != "gi"]).to_csv(d / "carburants_refs.csv", index=False)

    # Serie diaria de la provincia (y de Cataluña y España desde que se descargan cada día)
    f = d / "carburants_diari.csv"
    diari = pd.read_csv(f, dtype={"dia": str}) if f.exists() else pd.DataFrame(columns=["dia", "zona"])
    diari = diari[~((diari["dia"] == avui.isoformat()))]
    noves = [{"dia": avui.isoformat(), "zona": z, **({"n": int(len(ara))} if z == "gi" else {}), **o} for z, o in refs.items() if o]
    fets = set(diari.loc[diari["zona"] == "gi", "dia"].astype(str))
    errors, n_hist = 0, 0
    # Con toda España cada día del histórico son ~10 MB: el relleno se reparte entre ejecuciones
    limit = time.time() + (45 * 60 if ESPANA else 10**9)
    for k in range(DIES_ENRERE_ES if ESPANA else DIES_ENRERE, 0, -1):
        dia = avui - dt.timedelta(days=k)
        if dia.isoformat() in fets or errors >= 5 or time.time() > limit:
            continue
        try:
            x = _hist(dia)
            if len(x):
                noves.append({"dia": dia.isoformat(), "zona": "gi", "n": int(len(x)), **_medianes(x)})
                n_hist += 1
        except Exception:  # noqa: BLE001
            errors += 1
    diari = pd.concat([diari, pd.DataFrame(noves)], ignore_index=True).sort_values(["dia", "zona"])
    diari.to_csv(f, index=False)
    lineas.append(f"serie diaria: {diari['dia'].nunique()} días ({n_hist} del histórico{', ERROR en ' + str(errors) + ' días' if errors >= 5 else ''})")

    # Serie mensual de la provincia (primer día de cada mes, desde 2010): solo los meses que faltan
    f = d / "carburants_mensual.csv"
    hist = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["mes"])
    fets = set(hist["mes"].astype(str))
    nous, errors = [], 0
    m = dt.date(2010, 1, 1)
    while m <= avui:
        mes = m.strftime("%Y-%m")
        if mes not in fets and errors < 5 and time.time() < limit + (45 * 60 if ESPANA else 0):
            try:
                x = _hist(m)
                if len(x):
                    nous.append({"mes": mes, "n": int(len(x)), **_medianes(x)})
            except Exception:  # noqa: BLE001
                errors += 1
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    if nous:
        hist = pd.concat([hist, pd.DataFrame(nous)], ignore_index=True).sort_values("mes")
        hist.to_csv(f, index=False)
    lineas.append(f"serie mensual: {len(hist)} meses ({len(nous)} nuevos)")
    lineas.append(f"medianas de hoy: {refs}")
    return "\n".join(lineas)
