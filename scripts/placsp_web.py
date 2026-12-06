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

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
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


def construir() -> dict:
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
