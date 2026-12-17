"""INE: cens anual de població, índex de preus del lloguer, divorcis i nacionalitzacions.

Operacions de l'INE que encara no es feien servir (vistes al catàleg del servidor MCP oficial de l'INE,
github.com/es-ine/mcp, que fa servir la mateixa API Tempus):
- Censo de Población anual (CENSOP, 463), municipis de 500 habitants o més, 2021-:
    69993  ocupats per situació professional (empresaris, autònoms, assalariats fixos i temporals)
    (les altres taules municipals del cens, com estat civil o any d'arribada, l'API no les serveix senceres
    i municipi a municipi és massa lent: es podran afegir pel CSV quan www.ine.es torni a passar el certificat)
- Índice de Precios de Vivienda en Alquiler (IPVA, 432), a partir de les declaracions de l'IRPF, 2015-:
    59060  índex i variació anual per municipi (municipis de més de 10.000 habitants)
    59058  índex i variació anual per província
- Nulidades, separaciones y divorcios (ENSD, 66), 20173: per província des del 2013
- Adquisiciones de nacionalidad española de residentes (ANES, 336), 70011: només per comunitat autònoma
- Censo de Población y Viviendas 2021 (CENSOPV): habitatges principals i no principals de tots els municipis (59525) i
    habitatges buits i d'ús esporàdic segons el consum elèctric (59531, municipis grans i mitjans)
- Estadística de Migraciones y Cambios de Residencia (EMCR, 455), 69767: saldo migratori total, interior i exterior
    de tots els municipis, 2021- (només «Ambos sexos», filtre tv=18:451)
- Contabilidad Regional de España (CRE, 257): PIB per habitant (82285) i valor afegit per branques (80151) de totes les
    províncies, 2000-
- Matrimonis (MNP, 305): de diferent sexe (6528), entre homes (9107), entre dones (9108) i amb algun cònjuge estranger
    (53572), per província
- Nomenclátor (NOM, 189): població de cada entitat singular, nucli i disseminat de cada municipi (fitxer nacional ZIP
    de www.ine.es/nomen2, sense taules a Tempus), l'últim any i deu anys abans -> nomen.csv.gz
- Proyecciones de Población (PROP, 326), projecció a curt termini 2026-2041 per província: població per lloc de naixement
    (36725), proporció de gent gran (36752), taxa de dependència (36754) de totes les províncies -> proj_*.csv.gz;
    i per edat i sexe (36726) de les províncies de l'àmbit i d'Espanya -> proj_edat.csv.gz
- Proyección de Hogares (PROH, 70), 54562: llars per mida (1, 2, 3, 4 i més persones) i mida mitjana de totes les
    províncies, 2026-2041 -> proj_llars.csv.gz
- Censo de Población y Viviendas 2021: règim de tinença (59523) i superfície útil (59522) de les 52 províncies i per mida
    de municipi; i dels 151 municipis grans (59529, 59528). Per secció ja no es publiquen.
- Censo de Población anual (463), taules per província amb municipis i seccions, 2021-: població per lloc de naixement
    (Espanya/estranger), per país de naixement (principals països) i per relació entre el lloc de naixement i el de
    residència (CSV jaxiT3) -> naix.csv.gz i naix_paisos.csv.gz

Es baixa cada taula sencera (API Tempus amb metadades) i es guarden, en llarg, només les files del municipi, la província,
Catalunya i el total nacional, amb totes les dimensions de la taula. La forma final la fa scripts/ine_cens_web.py.
Escriu data/processed/ine_cens/<clau>.csv.gz
"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import date

import pandas as pd

from .ambito import AMBITO, CCAA, ESPANA
from .comun import carpeta, get

_MOSTRA: list = []
API = "https://servicios.ine.es/wstempus/js/ES"
TAULES = {
    "cens_sitprof": 69993,
    "ipva_mun": 59060,
    "ipva_prov": 59058,
    "divorcis": 20173,
    "nacionalitat_esp": 70011,
    "cv_tipus": 59525,
    "cv_consum": 59531,
    "mig_mun": 69767,
    "pib_pc": 82285,
    "pib_vab": 80151,
    "mat_dif": 6528,
    "mat_h": 9107,
    "mat_m": 9108,
    "mat_ext": 53572,
    "proj_naix": 36725,
    "proj_grans": 36752,
    "proj_dep": 36754,
    "proj_llars": 54562,
    "cv_tinenca_prov": 59523,
    "cv_superf_prov": 59522,
    "cv_tinenca_mun": 59529,
    "cv_superf_mun": 59528,
}
# Quants anys es baixen de cada taula (per defecte, 30) i filtres de l'API (tv)
NULT = {"proj_llars": 20, "cv_tinenca_prov": 1, "cv_superf_prov": 1, "cv_tinenca_mun": 1, "cv_superf_mun": 1, "proj_naix": 20, "proj_grans": 20, "proj_dep": 20, "cv_tipus": 1, "cv_consum": 1, "mig_mun": 10, "mat_dif": 50, "mat_h": 50, "mat_m": 50, "mat_ext": 50}
FILTRE = {"mig_mun": "18:451"}
# Taules de les quals es guarden totes les províncies (per comparar-les), no només les de l'àmbit
TOTES_PROV = {"pib_pc", "pib_vab", "proj_naix", "proj_grans", "proj_dep", "proj_llars", "cv_tinenca_prov", "cv_superf_prov"}
# Taules del cens 2021 sense any a les dades
ANY_FIX = {"cv_tipus": 2021, "cv_consum": 2021, "cv_tinenca_prov": 2021, "cv_superf_prov": 2021, "cv_tinenca_mun": 2021, "cv_superf_mun": 2021}


def _dades(ident: int, nult: int, tv: str | None = None) -> list:
    params = {"tip": "AM", "nult": nult}
    if tv:
        params["tv"] = tv
    d = get(f"{API}/DATOS_TABLA/{ident}", params=params, timeout=900).json()
    if not isinstance(d, list):
        raise ValueError(f"taula {ident}: resposta inesperada {str(d)[:200]}")
    return d


def _llegeix(ident: int, nult: int = 30, tv: str | None = None, totes_prov: bool = False, any_fix: int | None = None) -> pd.DataFrame:
    """Taula sencera per l'API Tempus amb metadades (tip=AM): el codi de cada municipi i província ve a MetaData.
    (El CSV de www.ine.es falla des dels runners de GitHub per la cadena del certificat.)"""
    d = _dades(ident, nult, tv)
    files = []
    for s in d:
        terr, dims, nom = None, {}, None
        for md in s.get("MetaData") or []:
            var = md.get("Variable") or {}
            fk = int(md.get("FK_Variable") or var.get("Id") or 0)
            nv = str(md.get("T3_Variable") or var.get("Nombre") or "")
            cv = {19: "MUN", 115: "PROV", 70: "CCAA", 349: "NAC"}.get(fk) or next(
                (k for k, pre in (("MUN", "Municipio"), ("PROV", "Provincia"), ("CCAA", "Comunidad"), ("NAC", "Total Nacional"), ("NAC", "Totales Territoriales")) if nv.startswith(pre)), nv)
            if cv in ("MUN", "PROV", "CCAA", "NAC") and terr is None:
                c = str(md.get("Codigo") or "")
                if c in ("", "00") or cv == "NAC":
                    terr = "esp"
                elif cv == "MUN" and c[:2] in AMBITO:
                    terr = c[:5]
                elif cv == "PROV" and (c.zfill(2) in AMBITO or totes_prov):
                    terr = "p" + c.zfill(2)
                    nom = md.get("Nombre")
                elif cv == "CCAA" and (c.zfill(2) in CCAA or totes_prov):
                    terr = "c" + c.zfill(2)
                    nom = md.get("Nombre")
                else:
                    terr = ""
            elif cv not in ("MUN", "PROV", "CCAA", "NAC"):
                dims[nv or f"v{fk}"] = md.get("Nombre")
        if not terr:
            continue
        for o in s.get("Data") or []:
            if o.get("Valor") is None or o.get("Secreto"):
                continue
            fila = {"ambit": terr, **dims, "any": o.get("Anyo") or any_fix, "fk_periode": o.get("FK_Periodo") or o.get("T3_Periodo"), "valor": o["Valor"]}
            if totes_prov:
                fila["nom"] = nom
            files.append(fila)
    global _MOSTRA
    _MOSTRA = (d[0].get("MetaData") or [])[:6] if d else []
    if not files:
        raise ValueError(f"taula {ident}: cap sèrie de l'àmbit ({len(d)} sèries)")
    return pd.DataFrame(files)


NOMEN = "https://www.ine.es/nomen_files/nacional/es/Nacional_{}.zip"


def _nomen_any(a: int) -> pd.DataFrame:
    """Fitxer nacional del Nomenclátor d'un any: una fila per unitat poblacional (codi de 11 xifres, nom, població).
    Codi: municipi (5) + entitat col·lectiva (2) + entitat singular (2) + nucli (2; 99 = disseminat)."""
    r = get(NOMEN.format(a), timeout=300)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    # Fitxer de text del total (el 2025 n'hi ha tres: per sexe, edat i nacionalitat)
    txt = sorted([n for n in z.namelist() if n.lower().endswith(".txt")], key=lambda n: (0 if "sex" in n.lower() else 1 if "edad" not in n.lower() and "naci" not in n.lower() else 2))
    files, extra = [], {}
    def llegeix(nom):
        b = z.read(nom)
        try:
            return b.decode("utf-8")
        except UnicodeDecodeError:
            return b.decode("latin-1")
    for l in llegeix(txt[0]).splitlines():
        if len(l) < 20 or not l[:11].isdigit():
            continue
        cod, resta = l[:11], l[11:]
        m = re.match(r"^(.*?)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s*$", resta)
        if not m:
            continue
        files.append({"ine": cod[:5], "codi": cod[5:], "nom": m.group(1).strip(), "pob": int(m.group(2)), "homes": int(m.group(3)), "dones": int(m.group(4))})
    df = pd.DataFrame(files)
    # Edat (0-15, 16-64, 65+) i nacionalitat, quan l'any les porta
    for nom in txt[1:]:
        cols = ("e0_15", "e16_64", "e65") if "edad" in nom.lower() else ("esp", "ext") if "naci" in nom.lower() else None
        if not cols:
            continue
        for l in llegeix(nom).splitlines():
            if len(l) < 20 or not l[:11].isdigit():
                continue
            nums = re.findall(r"-?\d+", l[11:])[-len(cols):]
            extra.setdefault(l[:11], {}).update(dict(zip(cols, map(int, nums))))
    if extra:
        x = pd.DataFrame.from_dict(extra, orient="index")
        df = df.merge(x, left_on=df["ine"] + df["codi"], right_index=True, how="left").drop(columns="key_0", errors="ignore")
    df["any"] = a
    return df


def _nomenclator() -> str:
    """Últim any publicat (es prova l'any en curs i els anteriors) i el de deu anys abans. Només l'àmbit."""
    ult = None
    for a in range(date.today().year, date.today().year - 4, -1):
        try:
            d = _nomen_any(a)
            if len(d) > 1000:
                ult = d
                break
        except Exception:  # noqa: BLE001
            continue
    if ult is None:
        raise ValueError("cap fitxer del Nomenclátor")
    a = int(ult["any"].iloc[0])
    parts = [ult]
    try:
        parts.append(_nomen_any(a - 10))
    except Exception:  # noqa: BLE001
        pass
    df = pd.concat(parts, ignore_index=True)
    if not ESPANA:
        df = df[df["ine"].str[:2].isin(AMBITO)]
    for c in df.columns:
        if c not in ("ine", "codi", "nom") and df[c].dtype == float:
            df[c] = df[c].astype("Int64")
    df.to_csv(carpeta("ine_cens") / "nomen.csv.gz", index=False)
    n = df[df["any"] == a]
    return (f"nomen: {len(df)} files, anys {sorted(df['any'].unique().tolist())}; {a}: {n['ine'].nunique()} municipis, "
            f"{int((n['codi'].str[4:] == '00').sum() - (n['codi'] == '000000').sum())} entitats singulars i col·lectives")


def _proj_edat() -> str:
    """Projecció per edat simple i sexe (36726) de les províncies de l'àmbit (o d'Espanya sencera), en grups de 5 anys."""
    vals = {v.get("Codigo"): v["Id"] for v in get(f"{API}/VALORES_VARIABLE/115", timeout=60).json()}
    filtres = [("esp", "349:16473")] + ([] if ESPANA else [("p" + p, f"115:{vals[p]}") for p in AMBITO if p in vals])
    files = []
    for amb, tv in filtres:
        for s in _dades(36726, 20, tv):
            md = {m.get("T3_Variable"): m.get("Nombre") for m in s.get("MetaData") or []}
            if md.get("Conceptos demógraficos") != "Población":
                continue
            ed = md.get("Valores simples de edad") or md.get("Semiintervalos de edad") or md.get("Totales de edad")
            if md.get("Semiintervalos de edad"):
                continue
            if ed == "Todas las edades":
                e = "tot"
            else:
                m_ = re.match(r"(\d+)", ed or "")
                if not m_:
                    continue
                e = min(int(m_.group(1)) // 5 * 5, 100)
            for o in s.get("Data") or []:
                if o.get("Valor") is not None:
                    files.append({"ambit": amb, "sexe": md.get("Sexo"), "edat": e, "any": o["Anyo"], "valor": o["Valor"]})
    df = pd.DataFrame(files)
    df = df.groupby(["ambit", "sexe", "edat", "any"], as_index=False)["valor"].sum()
    df["valor"] = df["valor"].round(0).astype(int)
    df.to_csv(carpeta("ine_cens") / "proj_edat.csv.gz", index=False)
    return f"proj_edat (36726): {len(df)} files, {df['ambit'].nunique()} àmbits, anys {df['any'].min()}-{df['any'].max()}"


CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
NAIX = {
    "naix": "Población por sexo y país de nacimiento (España/extranjero)",
    "rel": "Población por sexo y relación entre lugar de nacimiento y lugar de residencia",
    "pais": "Población por sexo y país de nacimiento (principales países)",
}
NAIX_COL = {
    "Total": "tot", "España": "esp", "Extranjero": "ext",
    "Mismo municipio al de residencia": "r_mun", "Distinto municipio de la misma provincia": "r_prov",
    "Distinta provincia de la misma comunidad": "r_ccaa", "Distinta comunidad": "r_esp",
    "Nacido en el extranjero o en antiguos territorios españoles": "r_ext",
}


def _taules_naix(sal) -> dict:
    """Id de la taula de cada província per a cada clau de NAIX (amb memòria cau: els ids no canvien)."""
    import json
    from .ambito import PROVINCIAS
    cache = sal / "taules_naix.json"
    ids = json.loads(cache.read_text()) if cache.exists() else {}
    if all(all(p in ids.get(k, {}) for p in PROVINCIAS) for k in NAIX):
        return ids
    noms = {v: k for k, v in NAIX.items()}
    for t in get(f"{API}/TABLAS_OPERACION/463", timeout=120).json():
        k = noms.get(t["Nombre"].strip())
        if not k or t["Id"] in ids.get(k, {}).values():
            continue
        try:
            g = get(f"{API}/GRUPOS_TABLA/{t['Id']}", pausa=0.1).json()
            v = get(f"{API}/VALORES_GRUPOSTABLA/{t['Id']}/{g[0]['Id']}", pausa=0.1).json()
        except Exception:  # noqa: BLE001
            continue
        provs = [x["Codigo"] for x in v if x.get("FK_Variable") == 115]
        if len(provs) == 1:
            ids.setdefault(k, {})[provs[0]] = t["Id"]
    cache.write_text(json.dumps(ids, indent=1, sort_keys=True))
    return ids


def _csv_naix(ident: int) -> pd.DataFrame:
    r = get(CSV.format(ident), params={"nocab": 1}, timeout=600)
    df = pd.read_csv(io.BytesIO(r.content), sep=";", dtype=str, encoding="utf-8-sig")
    df.columns = ["prov", "mun", "secc", "sexe", "cat", "any", "valor"]
    df = df[df["sexe"] == "Total"]
    df["codi"] = df["secc"].fillna(df["mun"]).fillna(df["prov"]).str.split(" ").str[0]
    df["valor"] = pd.to_numeric(df["valor"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce")
    df["any"] = df["any"].astype(int)
    df = df.dropna(subset=["valor"])
    # Fora de l'àmbit només la fila de la província (referències)
    if not ESPANA:
        df = df[(df["codi"].str.len() == 2) | df["codi"].str[:2].isin(AMBITO)]
    return df[["codi", "any", "cat", "valor"]]


def _naix() -> str:
    """Lloc de naixement per província, municipi i secció (cens anual). Es baixen les 52 províncies per tenir-ne les
    referències; els municipis i seccions, només els de l'àmbit."""
    from .ambito import PROVINCIAS
    sal = carpeta("ine_cens")
    ids = _taules_naix(sal)
    parts, paisos, errs = [], [], []
    for p in PROVINCIAS:
        ample = []
        for k in ("naix", "rel"):
            ident = ids.get(k, {}).get(p)
            if not ident:
                errs.append(f"{k} {p}: sense taula")
                continue
            try:
                d = _csv_naix(ident)
                d = d[d["cat"].isin(NAIX_COL) & ~((k == "rel") & (d["cat"] == "Total"))]
                ample.append(d)
            except Exception as e:  # noqa: BLE001
                errs.append(f"{k} {p} ({ident}): {type(e).__name__}: {str(e)[:120]}")
        if ample:
            d = pd.concat(ample)
            d["cat"] = d["cat"].map(NAIX_COL)
            parts.append(d.pivot_table(index=["codi", "any"], columns="cat", values="valor", aggfunc="first").reset_index())
        ident = ids.get("pais", {}).get(p)
        if ident and (ESPANA or p in AMBITO):
            try:
                d = _csv_naix(ident)
                d = d[~d["cat"].isin(["Total", "España"])]
                # Seccions: només l'últim any (si no, a Espanya són milions de files)
                d = d[(d["codi"].str.len() < 10) | (d["any"] == d["any"].max())]
                paisos.append(d.rename(columns={"cat": "pais"}))
            except Exception as e:  # noqa: BLE001
                errs.append(f"pais {p} ({ident}): {type(e).__name__}: {str(e)[:120]}")
    if not parts:
        raise ValueError(f"naix: sense dades {errs[:5]}")
    df = pd.concat(parts, ignore_index=True)
    cols = ["tot", "esp", "ext", "r_mun", "r_prov", "r_ccaa", "r_esp", "r_ext"]
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA
        df[c] = df[c].round(0).astype("Int64")
    df = df[["codi", "any", *cols]].drop_duplicates(["codi", "any"])
    df.to_csv(sal / "naix.csv.gz", index=False)
    txt = (f"naix: {len(df)} files, anys {df['any'].min()}-{df['any'].max()}, {df.loc[df['codi'].str.len() == 2, 'codi'].nunique()} províncies, "
           f"{df.loc[df['codi'].str.len() == 5, 'codi'].nunique()} municipis, {df.loc[df['codi'].str.len() == 10, 'codi'].nunique()} seccions")
    if paisos:
        dp = pd.concat(paisos, ignore_index=True)
        dp["valor"] = dp["valor"].round(0).astype(int)
        dp.to_csv(sal / "naix_paisos.csv.gz", index=False)
        txt += f"; països: {len(dp)} files, {dp['pais'].nunique()} categories"
    if errs:
        txt += "; ERROR " + "; ".join(errs[:6])
    return txt


def ejecutar() -> str:
    sal = carpeta("ine_cens")
    lineas = []
    for clau, ident in TAULES.items():
        try:
            df = _llegeix(ident, 4 if clau.startswith("cens_") else NULT.get(clau, 30), FILTRE.get(clau), clau in TOTES_PROV, ANY_FIX.get(clau))
            df.to_csv(sal / f"{clau}.csv.gz", index=False)
            dims = [c for c in df.columns if c not in ("ambit", "valor", "any", "fk_periode", "nom")]
            mostra = {c: sorted(df[c].dropna().astype(str).unique())[:14] for c in dims}
            lineas.append(f"{clau} ({ident}): {len(df)} files, anys {df['any'].min()}-{df['any'].max()}, "
                          f"{df['ambit'].nunique()} àmbits; dimensions {mostra}")
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{clau} ({ident}): ERROR {type(e).__name__}: {str(e)[:300]}")
            lineas.append(f"  metadades de la primera sèrie: {str(_MOSTRA)[:400]}")
    for f in (_nomenclator, _proj_edat, _naix):
        try:
            lineas.append(f())
        except Exception as e:  # noqa: BLE001
            lineas.append(f"{f.__name__}: ERROR {type(e).__name__}: {str(e)[:300]}")
    return "\n".join(lineas)
