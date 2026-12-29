"""Licitaciones de la Plataforma de Contratación del Sector Público para la web: sección Dinero público.

Lee data/processed/placsp/contractes.csv (fuentes/placsp.py): licitaciones que se ejecutan en el ámbito. Casi todas
son del Estado (ministerios, ADIF, Aena, Tragsa, mutuas...): la Generalitat y los ayuntamientos catalanes publican en
su propia plataforma, que ya está en «Dinero público» (contratos de Catalunya).
Solo cuentan las adjudicadas o formalizadas, por año de adjudicación e importe sin IVA.
construir() devuelve {"dp": {id: gráfico}, "resum": texto}; ids:
  lic_evol      millones adjudicados cada año
  lic_qui       quién contrata (últimos cinco años), millones
  lic_empreses  empresas que más se han llevado (últimos cinco años), millones
  lic_oferta    % de contratos con una sola oferta, por tipo de contrato
"""
from __future__ import annotations

import datetime as dt
import math
import pathlib
import re

import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
F = RAIZ / "data" / "processed" / "placsp" / "contractes.csv"
ADJ = {"8", "9"}  # adjudicado, formalizado (CODICE TenderResultCode)
TIPUS = {"1": "sum", "2": "serv", "3": "obres"}
EMPRESES = [(r"\baena\b", "Aena"), (r"\badif\b", "ADIF"), (r"tragsa", "Tragsa"), (r"correos", "Correos"), (r"renfe", "Renfe"),
            (r"paradores", "Paradores"), (r"puertos", "Puertos del Estado"), (r"enaire", "Enaire"), (r"sepes", "Sepes"),
            (r"loterías|loterias", "Loterías"), (r"acuamed|acuaes|aguas de las cuencas", "Acuaes")]


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), d)


ORGANS = [(r"\bTGSS\b|\bINSS\b|seguridad social|\bIMSERSO\b|mayores y servicios sociales", "Seguridad Social (TGSS, INSS...)"),
          (r"carreteras", "Min. Transportes (Carreteras)"), (r"intendencia|defensa|ej[eé]rcito|armada", "Min. Defensa"),
          (r"econom[ií]a y hacienda|agencia tributaria|catastro", "Min. Hacienda"), (r"subdelegaci[oó]n del gobierno", "Subdelegación del Gobierno"),
          (r"servicio p[uú]blico de empleo", "SEPE"), (r"\bCSIC\b|investigaciones cient", "CSIC"), (r"universidad", "Universidades")]


def _qui_organ(organ: str) -> str:
    o = str(organ)
    for pat, nom in EMPRESES:
        if re.search(pat, o, re.I):
            return nom
    for pat, nom in ORGANS:
        if re.search(pat, o, re.I):
            return nom
    return o


def _qui(pare: str, organ: str = "") -> str:
    if not isinstance(pare, str) or not pare.strip():
        return _qui_organ(organ)
    p = [x.strip() for x in str(pare).split("|")]
    tot = " ".join(p).lower()
    if "mutuas" in tot:
        return "Mutuas de la Seguridad Social"
    if "SOCIEDADES, FUNDACIONES y CONSORCIOS ESTATALES" in p or "sociedades, fundaciones y consorcios estatales" in tot:
        for pat, nom in EMPRESES:
            if re.search(pat, tot):
                return nom
        return p[4] if len(p) > 4 else p[-1]
    if "inclusión, seguridad social" in tot or "inclusion, seguridad social" in tot:
        return "Seguridad Social (TGSS, INSS...)"
    if "carreteras" in tot or "carreteras" in str(organ).lower():
        return "Min. Transportes (Carreteras)"
    if len(p) > 2 and p[2].lower().startswith("ministerio"):
        return re.sub(r",.*$| y (Movilidad|Agenda).*$| y el Reto.*$", "", re.sub(r"^Ministerio (de la |de los |del |de |para la |para el )", "Min. ", p[2]))
    if "universidades" in tot:
        return "Universidades"
    if "entidades locales" in tot or "comunidades" in tot or "cataluña" in tot:
        return "Generalitat y entes locales"
    return p[-1] if p else "Otros"


def _empresa(n: str) -> str:
    n = re.sub(r"\s+", " ", str(n)).strip()
    n = re.sub(r",?\s*(S\.?A\.?U?\.?|S\.?L\.?U?\.?|SOCIEDAD ANONIMA|SOCIEDAD LIMITADA)\s*$", "", n, flags=re.I).strip(" ,.")
    return n.title() if n.isupper() else n


# --- Web de toda España: todas las administraciones (fuentes/placsp.py, ficheros es_AAAA.csv.gz) ---
DIR = F.parent
TER = RAIZ / "data" / "processed" / "territorio" / "municipios.csv"
NUTS3 = {"ES111": "15", "ES112": "27", "ES113": "32", "ES114": "36", "ES120": "33", "ES130": "39", "ES211": "01", "ES212": "20",
         "ES213": "48", "ES220": "31", "ES230": "26", "ES241": "22", "ES242": "44", "ES243": "50", "ES300": "28", "ES411": "05",
         "ES412": "09", "ES413": "24", "ES414": "34", "ES415": "37", "ES416": "40", "ES417": "42", "ES418": "47", "ES419": "49",
         "ES421": "02", "ES422": "13", "ES423": "16", "ES424": "19", "ES425": "45", "ES431": "06", "ES432": "10", "ES511": "08",
         "ES512": "17", "ES513": "25", "ES514": "43", "ES521": "03", "ES522": "12", "ES523": "46", "ES530": "07", "ES531": "07",
         "ES532": "07", "ES533": "07", "ES611": "04", "ES612": "11", "ES613": "14", "ES614": "18", "ES615": "21", "ES616": "23",
         "ES617": "29", "ES618": "41", "ES620": "30", "ES630": "51", "ES640": "52", "ES701": "35", "ES702": "38", "ES703": "38",
         "ES704": "35", "ES705": "35", "ES706": "38", "ES707": "38", "ES708": "35", "ES709": "38"}
# Regiones NUTS 2 (y NUTS 1) que son una sola provincia
NUTS_UNI = {"ES12": "33", "ES13": "39", "ES22": "31", "ES23": "26", "ES30": "28", "ES53": "07", "ES62": "30", "ES63": "51", "ES64": "52", "ES3": "28"}
RE_AJ = re.compile(r"(?:^|\b)(?:ajuntament|ayuntamiento|concello|udala|ajuntamentu)\s+(?:de\s+l'|de\s+la\s+|de\s+las\s+|de\s+los\s+|de\s+|d'|d’|dels\s+|del\s+|da\s+|do\s+|dos\s+|das\s+)?(.+)$", re.I)
# Tratamientos que algunos ayuntamientos ponen delante del nombre
RE_TRACT = re.compile(r"^(?:(?:muy\s+)?(?:noble|leal|ilustre|hist[oó]rica|antigua|real|excm[oa]\.?|il[·.]?lm[oa]\.?)\s+(?:y\s+)?)*(?:villa|ciudad|anteiglesia|vila|ciutat)\s+(?:de\s+|del\s+|d')?", re.I)
ARTS = {"la", "las", "los", "el", "a", "o", "os", "as", "les", "els", "lo"}
ALIAS = {"Palma de Mallorca": "07040", "Castell-Platja d'Aro": "17048", "Las Rozas": "28127"}
DIRECTE_PROC = {"3"}      # negociado sin publicidad
EMERGENCIA = {"3"}        # UrgencyCode 3: emergencia
NIVELLS = [("est", "Estado"), ("ccaa", "Comunidades autónomas"), ("ajt", "Ayuntamientos"), ("loc", "Diputaciones y otros entes locales"),
           ("emp", "Empresas y fundaciones públicas"), ("uni", "Universidades"), ("mut", "Mutuas"), ("alt", "Otros")]


def provincia_nuts(n) -> str | None:
    n = str(n or "").strip().upper()
    return NUTS3.get(n[:5]) or NUTS_UNI.get(n[:4]) or NUTS_UNI.get(n[:3])


def _index_noms():
    from fuentes.comun import normaliza
    t = pd.read_csv(TER, dtype=str)
    idx, tot, paraules = {}, {}, {}
    for ine, nom in zip(t["codi_ine"].str.zfill(5), t["nom"]):
        vs = {nom, *nom.split("/")} | {re.sub(r"\s*\(.*?\)", "", nom)}
        for v in vs:
            k = normaliza(v)
            if k:
                for kk in {k, _solta(k)}:
                    idx.setdefault((ine[:2], kk), ine)
                    tot.setdefault(kk, set()).add(ine)
                paraules.setdefault(ine[:2], []).append(({w for w in k.split() if w not in ARTS}, ine))
    idx["_par"] = paraules
    return idx, tot, normaliza


def _solta(k: str) -> str:
    """Clave sin artículos ni espacios: «gabias las» y «gabias», «torre pacheco» y «torrepacheco»."""
    return "".join(w for w in k.split() if w not in ARTS)


def _cand(nom: str) -> list[str]:
    """Variantes de un nombre de órgano local: sin paréntesis ni tratamientos («Villa de La Orotava»), cada nombre de
    los bilingües y quitando lo que va tras un guion («Bilbao-Pleno»)."""
    n = re.sub(r"\s*\(.*?\)\s*", " ", str(nom)).strip(" .,")
    out = [n, *[x for x in n.split("/") if "/" in n]]
    t = RE_TRACT.sub("", n).strip()
    if t and t != n:
        out.append(t)
    parts = re.split(r"\s*[-–]\s*", n)
    for i in range(len(parts) - 1, 0, -1):
        out.append("-".join(parts[:i]))
    return out


def _busca(c, provs, idx, tot, normaliza, nuts_buit):
    k = normaliza(c)
    if not k:
        return None
    al = {normaliza(a): v for a, v in ALIAS.items()}
    if k in al:
        return al[k]
    for kk in (k, _solta(k)):
        for p in provs:
            if (p, kk) in idx:
                return idx[(p, kk)]
        s = tot.get(kk) or set()
        if len(s) == 1 and (not provs or next(iter(s))[:2] in provs or nuts_buit):
            return next(iter(s))
    # Nombre más corto o más largo que el oficial («Las Rozas» / «Rozas de Madrid, Las»), único en la provincia
    w = {x for x in k.split() if x not in ARTS}
    if any(len(x) >= 4 for x in w):
        for p in provs[:1]:
            hits = {ine for ws, ine in idx["_par"].get(p, []) if ws and (w <= ws or ws <= w)}
            if len(hits) == 1:
                return next(iter(hits))
    return None


def _ajuntament(r, idx, tot, normaliza) -> str | None:
    """Código INE del ayuntamiento que contrata (o del que depende el organismo), o None."""
    provs = []
    cp = str(r.cp or "")
    if re.fullmatch(r"\d{5}", cp) and "01" <= cp[:2] <= "52":
        provs.append(cp[:2])
    pn = provincia_nuts(r.nuts)
    if pn and pn not in provs:
        provs.append(pn)
    noms = []
    pare = [x.strip() for x in str(r.pare or "").split("|")]
    if "Ayuntamientos" in pare:  # Plataforma del Estado: «ENTIDADES LOCALES | Andalucía | Málaga | Ayuntamientos | Alameda»
        i = pare.index("Ayuntamientos")
        if i + 1 < len(pare) and not re.search(r"entidad local|junta vecinal|concejo abierto", pare[i + 1], re.I):
            noms.append(pare[i + 1])
            m = RE_AJ.search(str(r.organ or ""))
            if m:
                noms.append(m.group(1))
            if r.ciutat:
                noms.append(str(r.ciutat))
    elif "ENTIDADES LOCALES" not in pare and "OTRAS ENTIDADES DEL SECTOR PÚBLICO" not in pare:
        # Plataformas autonómicas: el ayuntamiento (o el organismo que depende de él) por el nombre
        for x in [str(r.organ or "")] + pare[::-1]:
            m = RE_AJ.search(x.strip())
            if m:
                noms.append(m.group(1))
                break
    for nom in noms:
        for c in _cand(nom):
            ine = _busca(c, provs, idx, tot, normaliza, str(r.nuts or "")[:4] == "")
            if ine:
                return ine
    return None


def _nivell(font, pare, organ, aj) -> str:
    if isinstance(aj, str):
        return "ajt"
    t = f"{pare} | {organ}".lower()
    if "mutua" in t:
        return "mut"
    if "universi" in t:
        return "uni"
    if re.search(r"sociedades, fundaciones|sociedad|fundaci|consorci|s\.a\.|, sa\b|entidad pública empresarial|empresa", t):
        return "emp"
    if "entidades locales" in t or "administració local" in t or "diputaci" in t or "cabildo" in t or "consell insular" in t or "mancomun" in t or "comarca" in t:
        return "loc"
    if font == "1044" or "comunidades y ciudades autónomas" in t:
        return "ccaa"
    if "administración general del estado" in t or "ministerio" in t or "seguridad social" in t:
        return "est"
    return "alt"


_CACHE = {}


def carrega_es() -> pd.DataFrame | None:
    """Una sola lectura por construcción de la web (la usan diners_web y la sección)."""
    if "d" not in _CACHE:
        _CACHE["d"] = _carrega_es()
    return _CACHE["d"]


def _carrega_es() -> pd.DataFrame | None:
    """Licitaciones adjudicadas de toda España con año, importe, ayuntamiento (ine), provincia de ejecución y nivel."""
    fs = sorted(DIR.glob("es_*.csv.gz"))
    if not fs:
        return None
    d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in fs], ignore_index=True)
    d = d[d["resultat"].isin(ADJ)].copy()
    d["imp"] = pd.to_numeric(d["import_adjudicacio"], errors="coerce")
    # Las plataformas agregadas a veces no dan fecha: el año de la última actualización
    data = d["data_adjudicacio"].where(d["data_adjudicacio"].str.match(r"\d{4}"), d["actualitzat"])
    d["any"] = pd.to_numeric(data.str[:4], errors="coerce")
    d = d[d["imp"].notna() & d["any"].notna() & (d["imp"] >= 0)]
    # Un importe adjudicado de más de vez y media el presupuesto es casi siempre un error de carga: el presupuesto
    pre = pd.to_numeric(d["pressupost"], errors="coerce")
    d.loc[(pre > 0) & (d["imp"] > 1.5 * pre), "imp"] = pre
    # Los acuerdos marco y sistemas dinámicos (sistema 1 y 2) fijan un techo, no un gasto: cuentan sus contratos
    # derivados (3 y 4), que se publican aparte. Valen para las ofertas, no para los importes
    if "sistema" in d:
        d.loc[d["sistema"].isin({"1", "2"}), "imp"] = 0.0
    d["any"] = d["any"].astype(int)
    d["of"] = pd.to_numeric(d["ofertes"], errors="coerce")
    idx, tot, normaliza = _index_noms() if TER.exists() else ({}, {}, None)
    if normaliza:
        cache = {}
        ines = []
        for r in d[["cp", "nuts", "pare", "organ", "ciutat"]].itertuples(index=False):
            k = tuple(r)
            if k not in cache:
                cache[k] = _ajuntament(r, idx, tot, normaliza)
            ines.append(cache[k])
        d["ine"] = ines
        # Ayuntamientos de la Plataforma que no se encuentran por el nombre («Alfarp»): por su código postal, si los
        # demás órganos con ese código postal son todos del mismo municipio
        cpm = d[d["ine"].notna() & d["cp"].str.fullmatch(r"\d{5}")].groupby("cp")["ine"].agg(lambda s: s.iloc[0] if s.nunique() == 1 else None)
        falta = d["ine"].isna() & d["pare"].str.contains(r"\| Ayuntamientos \|", regex=True) & ~d["pare"].str.contains(r"(?i)entidad local|junta vecinal", regex=True)
        d.loc[falta, "ine"] = d.loc[falta, "cp"].map(cpm)
    else:
        d["ine"] = None
    d["prov"] = d["nuts"].map(provincia_nuts)
    d["nivell"] = [_nivell(f, p, o, a) for f, p, o, a in zip(d["font"], d["pare"], d["organ"], d["ine"])]
    d["directe"] = d["procediment"].isin(DIRECTE_PROC) | d["urgencia"].isin(EMERGENCIA)
    return d


def _anys_complets(d) -> list[int]:
    anys = sorted(int(a) for a in d["any"].unique() if a >= 2018)
    if not anys:
        return []
    n_any = d.groupby("any").size()
    med = n_any[n_any.index.isin(anys)].median()
    return [a for a in anys if a <= dt.date.today().year and n_any.get(a, 0) >= med / 3]


def construir_es(d: pd.DataFrame) -> dict:
    """Gráficos de la sección «Dinero público» de la web de España."""
    res = {"dp": {}, "resum": "sin datos"}
    avui = dt.date.today()
    anys = _anys_complets(d)
    if not anys:
        return res
    serie = [[str(a), str(a) + ("*" if a == avui.year else ""), _r(d[d["any"] == a]["imp"].sum() / 1e6, 0)] for a in anys]
    nser = {str(a): int((d["any"] == a).sum()) for a in anys}
    res["dp"]["lic_evol"] = {"tipus": "linia", "u": "M", "dec": 0, "zero": True, "noms": "lic", "series": {"gi": serie},
                             "abs": {"n": nser, "any_actual": avui.year}}
    ult = [a for a in anys if a < avui.year][-5:] or anys[-1:]
    r = d[d["any"].isin(ult)]
    noms = dict(NIVELLS)
    q = r.groupby("nivell").agg(imp=("imp", "sum"), n=("imp", "size")).sort_values("imp", ascending=False)
    res["dp"]["lic_qui"] = {"tipus": "barres", "u": "M", "dec": 0, "claus": ["gi"], "nu": "contr",
                            "grups": [{"g": noms.get(k, k), "c": f"lic:n_{k}", "gi": _r(v.imp / 1e6, 0), "n": int(v.n)} for k, v in q.iterrows()],
                            "abs": {"des": ult[0], "fins": ult[-1], "tot": _r(r["imp"].sum() / 1e6, 0), "n": len(r)}}
    r = r.assign(emp=r["adjudicatari"].map(_empresa))
    e = r[r["adjudicatari"] != ""].groupby("emp").agg(imp=("imp", "sum"), n=("imp", "size")).sort_values("imp", ascending=False)
    res["dp"]["lic_empreses"] = {"tipus": "barres", "u": "M", "dec": 0, "claus": ["gi"], "nu": "contr",
                                 "grups": [{"g": k, "gi": _r(v.imp / 1e6, 0), "n": int(v.n)} for k, v in e.head(10).iterrows()],
                                 "abs": {"des": ult[0], "fins": ult[-1], "top": _r(100 * e.head(10)["imp"].sum() / e["imp"].sum(), 0) if e["imp"].sum() else None}}
    o = r[r["of"].notna() & (r["of"] > 0)]
    grups = []
    for k, nom in (("obres", "3"), ("serv", "2"), ("sum", "1"), ("tot", None)):
        s = o if nom is None else o[o["tipus"] == nom]
        if len(s):
            grups.append({"g": k, "c": f"lic:{k}", "gi": _r(100 * (s["of"] == 1).mean(), 1), "n": len(s)})
    res["dp"]["lic_oferta"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "nu": "contr", "grups": grups,
                               "abs": {"des": ult[0], "fins": ult[-1], "mitjana": _r(o["of"].mean(), 1)}}
    res["resum"] = (f"licitaciones España: {len(d)} adjudicadas, años {anys[0]}–{anys[-1]}; {serie[-1]}; "
                    f"{d['ine'].notna().mean() * 100:.0f} % de un ayuntamiento ({d['ine'].nunique()} municipios); "
                    f"{d['prov'].notna().mean() * 100:.0f} % con provincia")
    return res


def municipal_es(d: pd.DataFrame, pobs: dict, ult: int) -> dict:
    """Tema «dp» del mapa, ficha y provincias en la web de España.
    mun {ine: {dp_contr_hab, dp_directe: {año: v}, dp_1of, dp_of: {ult: v}}}, fitxa, com {provincia: {"lic": {año: €/hab}}}."""
    from fuentes.ambito import PROVINCIAS
    out = {"mun": {}, "fitxa": {}, "com": {}, "prov": {}, "x": {}, "anys": {}}
    if d is None or not len(d):
        return out
    anys = [a for a in _anys_complets(d) if a <= ult]
    if not anys:
        return out
    aj = d[d["ine"].notna() & d["any"].isin(anys)]
    mun = {}
    for (ine, a), g in aj.groupby(["ine", "any"]):
        tot = g["imp"].sum()
        p = _pob_ine(pobs, ine, a)
        o = mun.setdefault(ine, {})
        if p:
            o.setdefault("dp_contr_hab", {})[int(a)] = _r(tot / p, 0)
        if tot > 0:
            o.setdefault("dp_directe", {})[int(a)] = _r(100 * g.loc[g["directe"], "imp"].sum() / tot)
    # Ofertas: contratos adjudicados desde 2023 (como en Cataluña)
    des = 2023
    amb = d[d["ine"].notna() & (d["any"] >= des) & d["of"].notna() & (d["of"] > 0)]
    fitxa = {}
    for ine, g in amb.groupby("ine"):
        if len(g) >= 10:
            mun.setdefault(ine, {})["dp_1of"] = {ult: _r(100 * (g["of"] == 1).mean())}
            mun[ine]["dp_of"] = {ult: _r(g["of"].mean())}
        fitxa.setdefault(ine, {})["plat"] = {"n_of": len(g), "u": int((g["of"] == 1).sum())}
    u = aj[aj["any"] == ult]
    for ine, g in u.groupby("ine"):
        fitxa.setdefault(ine, {})["contr"] = {"imp": _r(g["imp"].sum(), 0), "n": len(g), "n_dir": int(g["directe"].sum())}
    gr = d[d["ine"].notna() & (d["any"] >= ult - 1)].sort_values("imp", ascending=False)
    for ine, g in gr.groupby("ine", sort=False):
        fitxa.setdefault(ine, {}).setdefault("plat", {})["grans"] = [
            {"t": (x.objecte or str(x.organ))[:160], "imp": _r(x.imp, 0), "of": None if pd.isna(x.of) else int(x.of), "a": int(x.any)}
            for x in g.head(3).itertuples()]
    out["mun"], out["fitxa"] = mun, fitxa
    # Provincias: importe de los contratos que se ejecutan en cada una, de todas las administraciones, por habitante
    pp = {}
    for ine, s in pobs.items():
        for y, v in s.items():
            pp.setdefault(ine[:2], {}).setdefault(y, 0)
            pp[ine[:2]][y] += v
    nom = {p: PROVINCIAS[p]["nom"] for p in PROVINCIAS}
    try:
        t = pd.read_csv(TER, dtype=str)
        nom.update(dict(zip(t["codi_comarca"].str.zfill(2), t["nom_comarca"])))
    except Exception:  # noqa: BLE001
        pass
    dp = d[d["prov"].notna() & d["any"].isin(anys)]
    for (p, a), g in dp.groupby(["prov", "any"]):
        pob = (pp.get(p) or {}).get(int(a)) or _near(pp.get(p), int(a))
        if pob:
            out["com"].setdefault(nom.get(p, p), {}).setdefault("lic", {})[int(a)] = _r(g["imp"].sum() / pob, 0)
    # Gráfico: ayuntamientos con una sola oferta, año a año
    a1 = d[d["ine"].notna() & d["of"].notna() & (d["of"] > 0) & d["any"].isin(anys)]
    ser = [[int(a), str(a), _r(100 * (g["of"] == 1).mean())] for a, g in a1.groupby("any") if len(g) >= 100]
    if ser:
        out["prov"]["dp_1of"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": True, "series": {"gi": ser}}
    tot_es = sum((pp.get(p) or {}).get(ult) or 0 for p in pp)
    out["x"] = {"plat": {"u": _r(100 * (amb["of"] == 1).mean()) if len(amb) else None, "n": int(len(amb)), "des": des, "fins": ult},
                "lic": {"any": ult, "imp": _r(d.loc[d["any"] == ult, "imp"].sum() / 1e6, 0), "n": int((d["any"] == ult).sum()),
                        "hab": _r(d.loc[d["any"] == ult, "imp"].sum() / tot_es, 0) if tot_es else None,
                        "aj": _r(aj.loc[aj["any"] == ult, "imp"].sum() / 1e6, 0), "n_aj": int(aj.loc[aj["any"] == ult, "ine"].nunique())}}
    out["anys"] = {"dp_contr": ult, "dp_plat": ult}
    return out


def _near(s, y):
    if not s:
        return None
    return s.get(y) or s[min(s, key=lambda k: abs(k - y))]


def _pob_ine(pobs, ine, y):
    return _near(pobs.get(ine), y)


def construir() -> dict:
    try:
        from fuentes.ambito import ESPANA
    except Exception:  # noqa: BLE001
        ESPANA = False
    if ESPANA:
        d = carrega_es()
        return construir_es(d) if d is not None else {"dp": {}, "resum": "sin datos"}
    res = {"dp": {}, "resum": "sin datos"}
    if not F.exists():
        return res
    d = pd.read_csv(F, dtype=str)
    d = d[d["resultat"].isin(ADJ)].copy()
    d["imp"] = pd.to_numeric(d["import_adjudicacio"], errors="coerce")
    d["any"] = pd.to_numeric(d["data_adjudicacio"].str[:4], errors="coerce")
    d = d[d["imp"].notna() & d["any"].notna()]
    d["any"] = d["any"].astype(int)
    d["qui"] = [_qui(p, o) for p, o in zip(d["pare"], d["organ"])]
    d["of"] = pd.to_numeric(d["ofertes"], errors="coerce")
    avui = dt.date.today()
    anys = sorted(int(a) for a in d["any"].unique() if a >= 2018)
    # años con datos completos: los que tienen al menos un tercio de los contratos del año mediano
    if not anys:
        return res
    n_any = d.groupby("any").size()
    med = n_any[n_any.index.isin(anys)].median()
    anys = [a for a in anys if n_any.get(a, 0) >= med / 3]
    serie = [[str(a), str(a) + ("*" if a == avui.year else ""), _r(d[d["any"] == a]["imp"].sum() / 1e6, 1)] for a in anys]
    nser = {str(a): int((d["any"] == a).sum()) for a in anys}
    ult = [a for a in anys if a < avui.year][-5:] or anys[-1:]
    r = d[d["any"].isin(ult)]
    res["dp"]["lic_evol"] = {"tipus": "linia", "u": "M", "dec": 1, "zero": True, "noms": "lic", "series": {"gi": serie},
                             "abs": {"n": nser, "any_actual": avui.year}}
    q = r.groupby("qui").agg(imp=("imp", "sum"), n=("imp", "size")).sort_values("imp", ascending=False)
    res["dp"]["lic_qui"] = {"tipus": "barres", "u": "M", "dec": 1, "claus": ["gi"], "nu": "contr",
                            "grups": [{"g": k, "gi": _r(v.imp / 1e6, 1), "n": int(v.n)} for k, v in q.head(10).iterrows()],
                            "abs": {"des": ult[0], "fins": ult[-1], "tot": _r(r["imp"].sum() / 1e6, 1), "n": len(r)}}
    r = r.assign(emp=r["adjudicatari"].map(_empresa))
    e = r[r["adjudicatari"].notna()].groupby("emp").agg(imp=("imp", "sum"), n=("imp", "size")).sort_values("imp", ascending=False)
    res["dp"]["lic_empreses"] = {"tipus": "barres", "u": "M", "dec": 1, "claus": ["gi"], "nu": "contr",
                                 "grups": [{"g": k, "gi": _r(v.imp / 1e6, 2), "n": int(v.n)} for k, v in e.head(10).iterrows()],
                                 "abs": {"des": ult[0], "fins": ult[-1], "top": _r(100 * e.head(10)["imp"].sum() / e["imp"].sum(), 0) if e["imp"].sum() else None}}
    o = r[r["of"].notna()]
    grups = []
    for k, nom in (("obres", "3"), ("serv", "2"), ("sum", "1"), ("tot", None)):
        s = o if nom is None else o[o["tipus"] == nom]
        if len(s):
            grups.append({"g": k, "c": f"lic:{k}", "gi": _r(100 * (s["of"] == 1).mean(), 1), "n": len(s)})
    res["dp"]["lic_oferta"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "nu": "contr", "grups": grups,
                               "abs": {"des": ult[0], "fins": ult[-1], "mitjana": _r(o["of"].mean(), 1)}}
    res["resum"] = f"licitaciones PLACSP: {len(d)} adjudicadas, años {anys[0]}–{anys[-1]}; {serie[-1]}"
    return res


if __name__ == "__main__":
    import json
    x = construir()
    print(x["resum"])
    for k, v in x["dp"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:900])
