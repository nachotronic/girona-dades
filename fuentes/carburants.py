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
import time

import pandas as pd

from .comun import carpeta, get

CARB = "https://sedeaplicaciones.minetur.gob.es/ServiciosRESTCarburantes/PreciosCarburantes"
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


def _json(url: str, intents: int = 6) -> list[dict]:
    # El servidor del Ministerio corta a ratos la conexión TLS (SSLEOFError): se reintenta con esperas largas
    for i in range(intents):
        try:
            r = get(url, headers={"Accept": "application/json"}, timeout=300, reintentos=2)
            return r.json().get("ListaEESSPrecio") or []
        except Exception:  # noqa: BLE001
            if i == intents - 1:
                raise
            time.sleep(15 * (i + 1))
    return []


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
    return _df(_json(f"{CARB}/EstacionesTerrestresHist/FiltroProvincia/{dia.strftime('%d-%m-%Y')}/17"), dia.isoformat())


def ejecutar() -> str:
    d = carpeta("energia")
    avui = dt.date.today()
    lineas = []
    ara = _df(_json(f"{CARB}/EstacionesTerrestres/FiltroProvincia/17"), avui.isoformat())
    if not len(ara):
        raise RuntimeError("la API no ha devuelto ninguna gasolinera")
    ara.to_csv(d / "gasolineres.csv", index=False)
    lineas.append(f"gasolineras hoy: {len(ara)} ({int((ara['venda'] == 'P').sum())} al público)")

    # Referencias de hoy: Cataluña y España (medianas)
    refs = {"gi": _medianes(ara)}
    for clau, url in (("cat", f"{CARB}/EstacionesTerrestres/FiltroCCAA/09"), ("esp", f"{CARB}/EstacionesTerrestres/")):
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
    for k in range(DIES_ENRERE, 0, -1):
        dia = avui - dt.timedelta(days=k)
        if dia.isoformat() in fets or errors >= 5:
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
        if mes not in fets and errors < 5:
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
