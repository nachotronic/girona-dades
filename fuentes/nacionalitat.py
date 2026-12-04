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
        for codi in [c for c in mun["codi6"] if c in disp]:
            try:
                d = get(f"{node}/mun/data?lang=ca&MUN={codi}{extra}", pausa=0.15).json()
            except Exception:  # noqa: BLE001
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
        df.to_csv(sal / f"idescat_{nom}.csv.gz", index=False)
        (sal / f"idescat_{nom}_etiquetes.json").write_text(json.dumps(etiquetes, ensure_ascii=False), encoding="utf-8")
        lineas.append(f"idescat {taula}: {len(df)} filas, {df['MUN'].nunique()} municipios, columnas {list(df.columns)}")
    return "\n".join(lineas)


INEBASE = "https://www.ine.es/dynt3/inebase/index.htm?padre={}"
CENS_ANUAL = 11555  # Censo anual de población 2021- (INEbase)
INEBASE_ALT = ["https://www.ine.es/dynt3/inebase/es/index.htm?padre=11555&capsel=11115", "https://www.ine.es/dynt3/inebase/index.htm?padre=10607&capsel=11128", "https://www.ine.es/dynt3/inebase/index.htm?padre=11555&capsel=11532"]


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


def _taules_seccio(sal) -> list[dict]:
    """Recorre el árbol INEbase del censo anual y apunta las tablas por sección censal (nacionalidad / país de nacimiento).
    Las tablas por sección son PC-Axis (jaxi, tpx) y no están en la API Tempus."""
    import re
    from bs4 import BeautifulSoup
    vistos, cua, trobades, traça = set(), [(CENS_ANUAL, 0, "")], [], []
    for k, u in enumerate(INEBASE_ALT):
        try:
            (sal / f"inebase_{k}.html").write_text(_get_ine(u).text, encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            (sal / f"inebase_{k}.html").write_text(f"ERROR {e}", encoding="utf-8")
    while cua and len(vistos) < 250:
        padre, nivell, cami = cua.pop(0)
        if padre in vistos:
            continue
        vistos.add(padre)
        try:
            html = _get_ine(INEBASE.format(padre), pausa=0.3).text
        except Exception:  # noqa: BLE001
            continue
        enllaços = BeautifulSoup(html, "html.parser").find_all("a", href=True)
        traça.append({"padre": padre, "cami": cami, "mida": len(html), "enllaços": [[a["href"][:200], " ".join(a.get_text(" ").split())[:120]] for a in enllaços if re.search(r"padre=|tpx=|[?&]t=|secci", a["href"] + a.get_text(), re.I)][:200]})
        for a in enllaços:
            h, txt = a["href"], " ".join(a.get_text(" ").split())
            m = re.search(r"padre=(\d+)", h)
            if m and nivell < 4 and int(m.group(1)) not in vistos:
                cua.append((int(m.group(1)), nivell + 1, f"{cami} / {txt}"[-300:]))
            t = re.search(r"[?&](tpx|t)=(\d+)", h)
            if t and re.search(r"secci", f"{cami} {txt}", re.I):
                trobades.append({"padre": padre, "cami": cami, "text": txt, "href": h, "tipus": t.group(1), "id": int(t.group(2))})
    (sal / "taules_seccio.json").write_text(json.dumps(trobades, ensure_ascii=False, indent=1), encoding="utf-8")
    (sal / "inebase_traça.json").write_text(json.dumps(traça, ensure_ascii=False, indent=1), encoding="utf-8")
    return trobades


def ejecutar() -> str:
    from .territorio import municipios
    sal = carpeta("nacionalitat")
    lineas = []
    try:
        ts = _taules_seccio(sal)
        lineas.append(f"taules per secció (INEbase cens anual): {len(ts)}")
    except Exception as e:  # noqa: BLE001
        lineas.append(f"taules per secció: ERROR {type(e).__name__}: {str(e)[:300]}")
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
