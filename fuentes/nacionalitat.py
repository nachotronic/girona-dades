"""Población por nacionalidad (INE, Estadística del Padrón Continuo, operación 188).

El INE publica una tabla por provincia con el mismo nombre; la de Girona se localiza
mirando la primera serie de cada candidata. Se usan dos:
- "Población por sexo, municipios y nacionalidad (principales nacionalidades)"
- "Población por sexo, municipios, nacionalidad (español/extranjero) y edad (grandes grupos)"
Se descarga el CSV completo (todos los años) y se guarda en largo.
"""
from __future__ import annotations

import io
import json
import time

import pandas as pd

from .comun import carpeta, get
from .ambito import AMBITO, nombres_provincia

API = "https://servicios.ine.es/wstempus/js/ES"
CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{id}.csv"
TABLAS = {
    "nacionalitats": "municipios y nacionalidad (principales nacionalidades)",
    "edat_nacionalitat": "municipios, nacionalidad (español/extranjero) y edad",
}


def _busca(sal) -> dict[str, list[int]]:
    cache = sal / ("tablas_girona.json" if AMBITO == ["17"] else f"tablas_{'-'.join(AMBITO)}.json")
    if cache.exists():
        return {k: (v if isinstance(v, list) else [v]) for k, v in json.loads(cache.read_text()).items()}
    tablas = get(f"{API}/TABLAS_OPERACION/188", timeout=120).json()
    marcas = {f". {n}." for n in nombres_provincia()}
    res = {}
    for clave, texto in TABLAS.items():
        for t in tablas:
            if texto not in t["Nombre"] or "islas" in t["Nombre"]:
                continue
            s = get(f"{API}/SERIES_TABLA/{t['Id']}", params={"page": 1}, pausa=0.2).json()
            if isinstance(s, list) and s and any(m in s[0].get("Nombre", "") for m in marcas):
                res.setdefault(clave, []).append(t["Id"])
                if len(res[clave]) == len(AMBITO):
                    break
    cache.write_text(json.dumps(res, indent=1))
    return res


def _llegeix(ident: int) -> pd.DataFrame:
    r = _get_ine(CSV.format(id=ident), timeout=900)
    df = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    mun = next(c for c in df.columns if c.startswith("Municipios"))
    df = df[df[mun].notna() & df[mun].str.match(r"^(" + "|".join(AMBITO) + r")\d{3}")].copy()
    df["ine"] = df[mun].str[:5]
    df["valor"] = pd.to_numeric(df["Total"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
    df["any"] = df["Periodo"].str[-4:]
    sexe = next((c for c in df.columns if c.startswith("Sexo")), None)
    if sexe:
        df = df[df[sexe].str.strip() == "Total"]
    return df.drop(columns=[c for c in (mun, "Total", "Periodo", sexe, "Provincias", "Total Nacional") if c and c in df.columns])


IDC = "https://api.idescat.cat/taules/v2/censph"


def _jsonstat(d: dict) -> pd.DataFrame:
    """JSON-stat (dataset) a tabla larga con una columna por dimensión (código) y 'valor'."""
    ids, mida = d["id"], d["size"]
    cats = [list(d["dimension"][k]["category"]["index"]) for k in ids]
    if isinstance(d["dimension"][ids[0]]["category"]["index"], dict):
        cats = [sorted(d["dimension"][k]["category"]["index"], key=d["dimension"][k]["category"]["index"].get) for k in ids]
    vals = d["value"]
    if isinstance(vals, dict):
        vals = [vals.get(str(i)) for i in range(int(pd.Series(mida).prod()))]
    idx = pd.MultiIndex.from_product(cats, names=ids)
    return pd.DataFrame({"valor": vals}, index=idx).reset_index()


def _idescat(sal, mun: pd.DataFrame) -> str:
    """Censo anual (Idescat): extranjeros por país (6000) y población por nacionalidad y edad (16352), por municipio."""
    lineas = []
    for taula, nom, extra in (("6000", "paisos", "&SEX=TOTAL"), ("16352", "edat_nac", "&SEX=TOTAL")):
        node = get(f"{IDC}/{taula}?lang=ca").json()["link"]["item"][0]["href"].split("?")[0]
        parts, etiquetes = [], {}
        # Idescat solo publica este detalle para los municipios grandes: se piden los que lista el nodo
        disp = set(get(f"{node}/mun?lang=ca").json()["dimension"]["MUN"]["category"]["index"])
        pendents = [c for c in mun["codi6"] if c in disp]
        # Idescat corta a ratos cuando se le piden muchos municipios seguidos: los que fallan se reintentan
        # con más pausa, y si aun así faltan no se sobrescribe el fichero bueno
        for ronda, pausa in enumerate((0.15, 2, 10)):
            if ronda:
                time.sleep(30 * ronda)
            fallits = []
            for codi in pendents:
                try:
                    d = get(f"{node}/mun/data?lang=ca&MUN={codi}{extra}", pausa=pausa).json()
                except Exception:  # noqa: BLE001
                    fallits.append(codi)
                    continue
                parts.append(_jsonstat(d))
                if not etiquetes:
                    etiquetes = {k: v["category"].get("label", {}) for k, v in d["dimension"].items()}
                    try:
                        de = get(f"{node}/mun/data?lang=es&MUN={codi}{extra}").json()
                        etiquetes = {k: {c: [etiquetes[k].get(c, c), v["category"].get("label", {}).get(c, c)] for c in v["category"].get("label", {})}
                                     for k, v in de["dimension"].items()}
                    except Exception:  # noqa: BLE001
                        pass
            pendents = fallits
            if not pendents:
                break
        if pendents:
            lineas.append(f"idescat {taula}: ERROR faltan {len(pendents)} municipios tras 3 rondas ({', '.join(pendents[:10])}); se mantiene el fichero anterior")
            continue
        try:
            pv = _jsonstat(get(f"{node}/prov/data?lang=ca{extra}").json())
            pv = pv.rename(columns={"PROV": "MUN"})
            pv["MUN"] = "P" + pv["MUN"].astype(str)
            parts.append(pv)
            ct = _jsonstat(get(f"{node}/cat/data?lang=ca{extra}").json())
            ct = ct.rename(columns={"CAT": "MUN"})
            ct["MUN"] = "CAT"
            parts.append(ct)
        except Exception as e:  # noqa: BLE001
            lineas.append(f"idescat {taula} prov/cat: ERROR {type(e).__name__}: {str(e)[:200]}")
        df = pd.concat(parts)
        # Idescat ya solo da los últimos años (y no siempre los mismos municipios): se acumula con lo que ya
        # había, sustituyendo solo los pares año-municipio que llegan ahora
        fi = sal / f"idescat_{nom}.csv.gz"
        if fi.exists():
            vell = pd.read_csv(fi, dtype=str)
            if set(vell.columns) == set(df.columns):
                df = df.astype({"YEAR": str, "MUN": str})
                nous = set(zip(df["YEAR"], df["MUN"]))
                vell = vell[[k not in nous for k in zip(vell["YEAR"], vell["MUN"])]]
                df = pd.concat([vell, df[vell.columns]], ignore_index=True).sort_values(["YEAR", "MUN"], kind="stable")
        df.to_csv(fi, index=False)
        (sal / f"idescat_{nom}_etiquetes.json").write_text(json.dumps(etiquetes, ensure_ascii=False), encoding="utf-8")
        lineas.append(f"idescat {taula}: {len(df)} filas, {df['MUN'].nunique()} municipios, años {df['YEAR'].min()}-{df['YEAR'].max()}, columnas {list(df.columns)}")
    return "\n".join(lineas)


_CA_INE: str | None = None


def _ca_ine() -> str | bool:
    """www.ine.es no envía el certificado intermedio y la verificación TLS falla. Se descarga el intermedio
    de la URL «CA Issuers» (AIA) del propio certificado y se añade a los de certifi: se sigue verificando."""
    global _CA_INE
    if _CA_INE:
        return _CA_INE
    import pathlib, ssl, subprocess, tempfile, certifi, re
    pem = ssl.get_server_certificate(("www.ine.es", 443))
    txt = subprocess.run(["openssl", "x509", "-noout", "-text"], input=pem, capture_output=True, text=True).stdout
    url = re.search(r"CA Issuers - URI:(\S+)", txt).group(1)
    der = get(url, timeout=60).content
    inter = subprocess.run(["openssl", "x509", "-inform", "DER" if not der.startswith(b"-----") else "PEM"], input=der, capture_output=True).stdout.decode()
    f = pathlib.Path(tempfile.gettempdir()) / "ca_ine.pem"
    f.write_text(pathlib.Path(certifi.where()).read_text() + "\n" + inter)
    _CA_INE = str(f)
    return _CA_INE


def _get_ine(url: str, **kw):
    try:
        return get(url, **kw)
    except Exception:  # noqa: BLE001
        return get(url, verify=_ca_ine(), **kw)


CENS_NAC = "Población por sexo y país de nacionalidad (principales países)"


def _cens_taules(sal) -> dict[str, int]:
    """Id de la tabla del censo por nacionalidad de cada provincia del ámbito (con caché: no cambian al añadir años).
    Se localiza por el primer valor territorial de la tabla."""
    from .ambito import AMBITO as AMB
    cache = sal / "cens_taules.json"
    ids = json.loads(cache.read_text()) if cache.exists() else {}
    if all(p in ids for p in AMB):
        return {p: ids[p] for p in AMB}
    for t in get(f"{API}/TABLAS_OPERACION/463", timeout=120).json():
        if t["Nombre"].strip() != CENS_NAC or t["Id"] in ids.values():
            continue
        try:
            g = get(f"{API}/GRUPOS_TABLA/{t['Id']}", pausa=0.1).json()
            v = get(f"{API}/VALORES_GRUPOSTABLA/{t['Id']}/{g[0]['Id']}", pausa=0.1).json()
        except Exception:  # noqa: BLE001
            continue
        provs = [x["Codigo"] for x in v if x.get("FK_Variable") == 115]
        if len(provs) == 1:
            ids[provs[0]] = t["Id"]
        if all(p in ids for p in AMB):
            break
    cache.write_text(json.dumps(ids, indent=1, sort_keys=True))
    return {p: ids[p] for p in AMB if p in ids}


def _cens_seccio(sal) -> str:
    """Censo anual de población (INE, operación 463): población por país de nacionalidad (principales países y resto
    de cada continente) por municipio y sección censal. Una tabla por provincia; se baja el CSV completo (la API
    Tempus rechaza la de Barcelona «por restricciones de volumen»). Se guarda en largo: codi (2 cifras provincia,
    5 municipio, 10 sección), nac, any, valor. Con toda España solo se guarda el último año (es lo que usa la web).
    Una provincia que falla conserva lo que había."""
    from .ambito import AMBITO as AMB, ESPANA
    ids = _cens_taules(sal)
    parts, errs = [], []
    for prov, ident in ids.items():
        try:
            r = _get_ine(CSV.format(id=ident), params={"nocab": 1}, timeout=900)
            df = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig")
            df.columns = ["prov", "mun", "secc", "sexe", "nac", "any", "valor"]
            df = df[df["sexe"].str.strip() == "Total"]
            df["nac"] = df["nac"].str.strip().replace({"España": "Española"})  # el CSV dice «España»; la API, «Española»
            df["codi"] = df["secc"].fillna(df["mun"]).fillna(df["prov"]).str.split(" ").str[0]
            df["valor"] = pd.to_numeric(df["valor"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
            df["any"] = pd.to_numeric(df["any"].str[:4], errors="coerce")
            df = df.dropna(subset=["valor", "any"])
            if ESPANA:
                df = df[df["any"] == df["any"].max()]
            parts.append(df[["codi", "nac", "any", "valor"]].astype({"any": int}))
        except Exception as e:  # noqa: BLE001
            errs.append(f"{prov} ({ident}): {type(e).__name__}: {str(e)[:150]}")
    falten = [p for p in AMB if p not in ids]
    if not parts:
        raise ValueError(f"cens per secció: sense dades (taules {ids}; {errs or falten})")
    df = pd.concat(parts, ignore_index=True)
    ant = sal / "cens_seccio.csv.gz"
    if (errs or falten) and ant.exists():
        vell = pd.read_csv(ant, dtype={"codi": str})
        df = pd.concat([df, vell[~vell["codi"].str[:2].isin(set(df["codi"].str[:2]))]], ignore_index=True)
    df.to_csv(ant, index=False)
    txt = (f"cens anual per secció ({len(ids)} taules): {len(df)} files, anys {df['any'].min()}-{df['any'].max()}, "
           f"{df[df['codi'].str.len() == 10]['codi'].nunique()} seccions, {df[df['codi'].str.len() == 5]['codi'].nunique()} municipis")
    if falten:
        txt += f"; ERROR sense taula: {falten}"
    if errs:
        txt += "; ERROR " + "; ".join(errs)
    return txt


def ejecutar() -> str:
    from .territorio import municipios
    sal = carpeta("nacionalitat")
    lineas = []
    try:
        lineas.append(_cens_seccio(sal))
    except Exception as e:  # noqa: BLE001
        lineas.append(f"cens per secció: ERROR {type(e).__name__}: {str(e)[:300]}")
    try:
        m = municipios()
        col = next(c for c in m.columns if c in ("codi_idescat", "codi", "codi6", "codi_municipi"))
        m = m.assign(codi6=m[col].astype(str).str.zfill(6))
        lineas.append(_idescat(sal, m))
    except Exception as e:  # noqa: BLE001
        lineas.append(f"idescat: ERROR {type(e).__name__}: {str(e)[:300]}")
    ids = _busca(sal)
    lineas.append(f"tablas Girona: {ids}")
    for clave, idents in ids.items():
        if (sal / f"{clave}.csv.gz").exists():
            continue
        try:
            ident = idents
            df = pd.concat([_llegeix(i) for i in idents], ignore_index=True)
            df.to_csv(sal / f"{clave}.csv.gz", index=False)
            lineas.append(f"{clave} ({ident}): {len(df)} filas, años {df['any'].min()}-{df['any'].max()}, {df['ine'].nunique()} municipios; columnas {list(df.columns)}")
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{clave}: ERROR {type(e).__name__}: {str(e)[:300]}")
    return "\n".join(lineas)
