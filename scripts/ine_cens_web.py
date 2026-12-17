"""INE, operacions noves (font ine_cens) per a la web: cens anual, índex del lloguer (IPVA), divorcis i nacionalitzacions.

construir(municipios) retorna:
  mun   {ine: {clau: {any: valor}}}   claus de MUN (ipva_*, sp_*, ec_*, ar_*, rs_*, ac_*)
  refs  {clau: {any: {gi, esp}}}      província (o total dels municipis del cens) i Espanya
  prov  gràfics de «La província»      ipva_evol, ipva_munis, div_evol, nac_evol, cens_sitprof
  xifres, anys, resum
"""
from __future__ import annotations

import math
import re
import pathlib
import sys

import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fuentes.ambito import AMBITO, CCAA, ESPANA, PROVINCIAS  # noqa: E402

P = RAIZ / "data" / "processed" / "ine_cens"
# Zones de la població (condemnats/poblacio.csv.gz) de cada província
ZONA_POB = {"08": "bcn", "17": "gi", "25": "lle", "43": "tar"}
POB = RAIZ / "data" / "processed" / "condemnats" / "poblacio.csv.gz"
POB_MUN = RAIZ / "data" / "processed" / "padro" / "poblacio_municipis.csv.gz"
# Comunitats d'una sola província: a les taules de la Contabilidad Regional surten només com a comunitat
UNIPROV = {}
for _p, _o in PROVINCIAS.items():
    UNIPROV.setdefault(_o["ccaa"], []).append(_p)
UNIPROV = {c: ps[0] for c, ps in UNIPROV.items() if len(ps) == 1}
# Branques de la Contabilidad Regional (VAB) -> clau curta
VAB = {
    "Agricultura, ganadería, silvicultura y pesca": "agr",
    "Industrias extractivas, industria manufacturera, suministro de energía eléctrica, gas, vapor y aire acondicionado, suministro de agua, actividades de saneamiento, gestión de residuos y descontaminación": "ind",
    "Construcción": "cons",
    "Comercio al por mayor y al por menor, reparación de vehículos de motor y motocicletas, transporte y almacenamiento, hostelería, información y comunicaciones": "com",
    "Actividades financieras y de seguros; actividades inmobiliarias; actividades profesionales, científicas y técnicas; actividades administrativas y servicios auxiliares": "fin",
    "Administración pública y defensa; seguridad social obligatoria; educación; actividades sanitarias y de servicios sociales; actividades artísticas, recreativas y de entretenimiento; reparación de artículos de uso doméstico y otros servicios": "pub",
}

# Censo anual: categories de cada taula -> clau (percentatge sobre el total de la taula)
SITPROF = {
    "Trabajador por cuenta propia que emplea personal": "sp_emp",
    "Trabajador por cuenta propia que no emplea personal": "sp_aut",
    "Trabajador por cuenta ajena fijo o indefinido, y otra situación": "sp_fix",
    "Trabajador por cuenta ajena temporal": "sp_temp",
}


def _nom(n: str) -> str:
    """«Escala, l'» -> «l'Escala»."""
    m = re.match(r"^(.*), (el|la|els|les|l')$", n)
    return (m.group(2) + ("" if m.group(2).endswith("'") else " ") + m.group(1)) if m else n


def _r(v, d=1):
    return None if v is None or (isinstance(v, float) and not math.isfinite(v)) or pd.isna(v) else round(float(v), d)


def _llegeix(nom: str) -> pd.DataFrame:
    f = P / f"{nom}.csv.gz"
    if not f.exists():
        return pd.DataFrame()
    df = pd.read_csv(f, dtype={"ambit": str})
    df["any"] = df["any"].astype(int)
    return df


def _poblacio() -> dict:
    """Població resident a 1 de juliol (o 1 de gener) per zona, any i nacionalitat: {(zona, any, nac): n}."""
    if not POB.exists():
        return {}
    p = pd.read_csv(POB)
    p = p[(p["edat"] == "Todas las edades") & (p["sexe"] == "Total") & p["nac"].isin(["Total", "Extranjera"])]
    p["any"] = p["data"].str[:4].astype(int)
    p["mes"] = p["data"].str[5:7]
    out = {}
    for (z, a, n), g in p.groupby(["zona", "any", "nac"]):
        g = g.sort_values("mes")
        x = g[g["mes"] == "07"]
        out[(z, a, n)] = float((x if len(x) else g)["n"].iloc[0])
    return out


PART = {"de", "del", "dels", "la", "las", "les", "los", "el", "els", "i", "y", "en", "a", "o", "d", "l", "da", "do", "das", "dos", "das", "e"}


def nom_nucli(n: str) -> str:
    """«FAR D'EMPORDÀ (EL)» -> «el Far d'Empordà»; «*DISEMINADO* X» -> «Disseminat»."""
    n = re.sub(r"\s+", " ", str(n)).strip()
    art = None
    m = re.match(r"^(.*) \((EL|LA|ELS|LES|L'|LOS|LAS|O|A|OS|AS|SA|ES|SES|S')\)$", n)
    if m:
        n, art = m.group(1), m.group(2)
    def cap(w, prim):
        if not w:
            return w
        lw = w.lower()
        # d'Empordà, l'Escala
        m_ = re.match(r"^([dl])'(.+)$", lw)
        if m_:
            return (m_.group(1).upper() if prim else m_.group(1)) + "'" + cap(m_.group(2), True)
        if not prim and lw in PART:
            return lw
        return "-".join(x[:1].upper() + x[1:] for x in lw.split("-"))
    ws = n.split(" ")
    out = " ".join(cap(w, i == 0) for i, w in enumerate(ws))
    if art:
        a = art.lower()
        out = (a + out) if a.endswith("'") else f"{a} {out}"
        out = out[:1].upper() + out[1:]
    return out


def _nomen(noms: dict, posa, res):
    """Nomenclátor: nombre d'entitats singulars, població disseminada i fora del nucli principal; llista d'entitats."""
    f = P / "nomen.csv.gz"
    if not f.exists():
        return {}
    df = pd.read_csv(f, dtype={"ine": str, "codi": str})
    df = df[df["ine"].isin(noms)]
    if not len(df):
        return {}
    anys = sorted(df["any"].unique().tolist())
    ua = max(anys)
    df["nv"] = df["codi"].str[4:]
    tot = df[df["codi"] == "000000"].set_index(["ine", "any"])["pob"]
    es_ = df[(df["nv"] == "00") & (df["codi"].str[2:4] != "00")]
    nuc = df[~df["nv"].isin(["00", "99"])]
    dis = df[df["nv"] == "99"].groupby(["ine", "any"])["pob"].sum()
    gran = nuc.groupby(["ine", "any"])["pob"].max()
    nent = es_[es_["pob"] > 0].groupby(["ine", "any"]).size()
    sumes = {}
    for (ine, a), t in tot.items():
        if not t or t <= 0:
            continue
        posa(ine, "nom_ent", a, int(nent.get((ine, a), 0)), 0)
        posa(ine, "nom_dis", a, dis.get((ine, a), 0) / t * 100)
        posa(ine, "nom_fora", a, (1 - gran.get((ine, a), 0) / t) * 100)
        s_ = sumes.setdefault(a, [0, 0, 0])
        s_[0] += t
        s_[1] += dis.get((ine, a), 0)
        s_[2] += t - gran.get((ine, a), 0)
    for a, (t, d, fo) in sumes.items():
        R = res["refs"]
        R.setdefault("nom_dis", {})[str(a)] = {"gi": round(d / t * 100, 1)}
        R.setdefault("nom_fora", {})[str(a)] = {"gi": round(fo / t * 100, 1)}
    res["anys"]["nom"] = int(ua)
    # Llista d'entitats singulars de cada municipi: [nom, població, població fa 10 anys, % 65+, % estrangers]
    a0 = ua - 10 if (ua - 10) in anys else None
    ant = es_[es_["any"] == a0].set_index(["ine", "codi"])["pob"] if a0 else pd.Series(dtype=float)
    llista = {}
    for _, r in es_[es_["any"] == ua].iterrows():
        p_ = int(r["pob"])
        pa = ant.get((r["ine"], r["codi"])) if a0 else None
        e65 = r.get("e65")
        ext = r.get("ext")
        llista.setdefault(r["ine"], []).append([nom_nucli(r["nom"]), p_, None if pa is None or pa != pa else int(pa),
                                               None if e65 != e65 or e65 is None or not p_ else round(e65 / p_ * 100),
                                               None if ext != ext or ext is None or not p_ else round(ext / p_ * 100)])
    for ine in llista:
        llista[ine].sort(key=lambda x: -x[1])
    n_ent = sum(len(v) for v in llista.values())
    res["xifres"].update({"nom_any": int(ua), "nom_any0": a0, "nom_n": n_ent,
                          "nom_dis": (res["refs"].get("nom_dis") or {}).get(str(ua), {}).get("gi"),
                          "nom_fora": (res["refs"].get("nom_fora") or {}).get(str(ua), {}).get("gi")})
    return {"any": int(ua), "any0": a0, "llista": llista}


def construir(municipios) -> dict:
    res = {"mun": {}, "refs": {}, "prov": {}, "xifres": {}, "anys": {}, "nuclis": {}, "resum": "sense dades"}
    noms = {m["ine"]: _nom(m["nom"]) for m in municipios}
    mun, R = res["mun"], res["refs"]

    def posa(ine, k, a, v, d=1):
        v = _r(v, d)
        if v is not None and ine in noms:
            mun.setdefault(ine, {}).setdefault(k, {})[str(a)] = v

    def ref(k, a, z, v, d=1):
        v = _r(v, d)
        if v is not None:
            R.setdefault(k, {}).setdefault(str(a), {})[z] = v

    def serie(k, z):
        o = R.get(k) or {}
        return [[int(a), a, o[a][z]] for a in sorted(o) if o[a].get(z) is not None]

    # ---------- Nomenclátor: nuclis i disseminats ----------
    res["nuclis"] = _nomen(noms, posa, res)

    # ---------- IPVA: índex de preus del lloguer (IRPF) ----------
    im, ip = _llegeix("ipva_mun"), _llegeix("ipva_prov")
    if len(im):
        im = im[im["Tamaño de la vivienda"] == "Total"]
        for (amb, tipus), g in im.groupby(["ambit", "Tipo de dato"]):
            for _, r in g.iterrows():
                if tipus == "Variación anual":
                    posa(amb, "ipva_var", r["any"], r["valor"])
                    if amb == "esp":
                        ref("ipva_var", r["any"], "esp", r["valor"])
            if tipus == "Índice":
                b = g.set_index("any")["valor"]
                if 2015 in b.index:
                    for a, v in b.items():
                        if a >= 2015:
                            posa(amb, "ipva_15", a, (v / b[2015] - 1) * 100)
                            if amb == "esp":
                                ref("ipva_15", a, "esp", (v / b[2015] - 1) * 100)
        res["anys"]["ipva"] = int(im["any"].max())
    if len(ip):
        ip = ip[(ip["Tamaño de la vivienda"] == "Total") & ip["Tipo de vivienda"].isna()] if "Tipo de vivienda" in ip else ip
        # Amb una sola província, la província; amb més, la comunitat autònoma (si la taula la té)
        pr = ip[ip["ambit"].str.startswith("p")] if len(AMBITO) == 1 else ip[ip["ambit"].str.startswith("c")]
        for _, r in pr[pr["Tipo de dato"] == "Variación anual"].iterrows():
            ref("ipva_var", r["any"], "gi", r["valor"])
        b = pr[pr["Tipo de dato"] == "Índice"].set_index("any")["valor"]
        if 2015 in b.index:
            for a, v in b.items():
                if a >= 2015:
                    ref("ipva_15", a, "gi", (v / b[2015] - 1) * 100)
    if R.get("ipva_var"):
        ua = res["anys"].get("ipva") or max(int(a) for a in R["ipva_var"])
        res["prov"]["ipva_evol"] = {"tipus": "linia", "u": "%", "dec": 1, "zero": True, "series": {z: serie("ipva_var", z) for z in ("gi", "esp")}}
        u = sorted([(i, noms[i], o["ipva_15"][str(ua)]) for i, o in mun.items() if (o.get("ipva_15") or {}).get(str(ua)) is not None], key=lambda x: -x[2])
        if u:
            res["prov"]["ipva_munis"] = {"tipus": "barres", "u": "%", "dec": 0, "claus": ["gi"], "noms": "ipva_m", "any": ua,
                                         "grups": [{"g": n, "c": "ine:" + i, "gi": _r(v, 1)} for i, n, v in u]}
        rv = (R.get("ipva_var") or {}).get(str(ua), {})
        r15 = (R.get("ipva_15") or {}).get(str(ua), {})
        res["xifres"].update({"ipva_any": ua, "ipva_var": rv.get("gi"), "ipva_var_esp": rv.get("esp"), "ipva_15": r15.get("gi"),
                              "ipva_15_esp": r15.get("esp"), "ipva_max": list(u[0][1:]) if u else None, "ipva_min": list(u[-1][1:]) if u else None, "ipva_n": len(u)})

    pob = _poblacio()
    zgi = "gi"

    # ---------- Divorcis, separacions i nul·litats (per província) ----------
    dv = _llegeix("divorcis")
    if len(dv):
        dv = dv[dv["Tipo de dato"] == "Dato base"]
        dv = dv.assign(z=dv["ambit"].map(lambda amb: "esp" if amb == "esp" else zgi if str(amb).startswith("p") else None)).dropna(subset=["z"])
        for (z, tipus, a), v in dv.groupby(["z", "Tipo de disolución matrimonial", "any"])["valor"].sum().items():
            k = {"Total": "div_tot", "Divorcios": "div_div", "Separaciones": "div_sep", "Nulidades": "div_nul"}.get(tipus)
            if not k:
                continue
            ref(k + "_n", a, z, v, 0)
            ns = [pob.get((q, int(a), "Total")) for q in ([ZONA_POB.get(x, x) for x in AMBITO] if z == zgi and not ESPANA else ["esp"])]
            n = sum(ns) if all(ns) else None
            if n:
                ref(k, a, z, v / n * 1000, 2)
        # Amb diverses províncies a l'àmbit es sumen abans de calcular la taxa
        if R.get("div_tot"):
            res["prov"]["div_evol"] = {"tipus": "linia", "u": "", "dec": 2, "zero": True, "series": {z: serie("div_tot", z) for z in ("gi", "esp")}}
            ua = max(int(a) for a in R["div_tot_n"])
            x = R["div_tot_n"][str(ua)]
            res["xifres"].update({"div_any": ua, "div_n": x.get("gi"), "div_taxa": R["div_tot"].get(str(ua), {}).get("gi"),
                                  "div_taxa_esp": R["div_tot"].get(str(ua), {}).get("esp"), "div_div": (R.get("div_div_n") or {}).get(str(ua), {}).get("gi"),
                                  "div_sep": (R.get("div_sep_n") or {}).get(str(ua), {}).get("gi"),
                                  "div_max": max(((int(a), o["gi"]) for a, o in R["div_tot_n"].items() if o.get("gi") is not None), key=lambda t: t[1])})
        res["anys"]["div"] = int(dv["any"].max())

    # ---------- Adquisicions de nacionalitat espanyola (per comunitat autònoma) ----------
    na = _llegeix("nacionalitat_esp")
    if len(na):
        na = na[(na["Sexo"] == "Total") & (na["Tipo de dato"] == "Dato base")]
        for (amb, mode, a), v in na.groupby(["ambit", "Modo de adquisición de la nacionalidad", "any"])["valor"].sum().items():
            z = "esp" if amb == "esp" else "cat" if amb.startswith("c") else None
            if z is None:
                continue
            k = {"Total": "nac_tot", "Residencia": "nac_res", "Otros": "nac_alt"}.get(mode)
            ref(k + "_n", a, z, v, 0)
            if k == "nac_tot":
                zz = ["bcn", "gi", "lle", "tar"] if z == "cat" else ["esp"]
                # Estrangers residents l'1 de gener de l'any (o el juliol de l'anterior)
                e = [pob.get((q, int(a), "Extranjera")) for q in zz]
                if all(e):
                    ref("nac_tot", a, z, v / sum(e) * 1000, 1)
        if R.get("nac_tot_n"):
            res["prov"]["nac_evol"] = {"tipus": "linia", "u": "", "dec": 1, "zero": True, "noms": "nac_z", "series": {z: serie("nac_tot", z) for z in ("cat", "esp")}}
            ua = max(int(a) for a in R["nac_tot_n"])
            x = R["nac_tot_n"][str(ua)]
            res["xifres"].update({"nac_any": ua, "nac_n": x.get("cat"), "nac_esp": x.get("esp"),
                                  "nac_taxa": (R.get("nac_tot") or {}).get(str(ua), {}).get("cat"),
                                  "nac_taxa_esp": (R.get("nac_tot") or {}).get(str(ua), {}).get("esp"),
                                  "nac_res": (R.get("nac_res_n") or {}).get(str(ua), {}).get("cat")})
        res["anys"]["nac"] = int(na["any"].max())

    # ---------- Cens anual: percentatges per municipi (municipis de 500 habitants o més) ----------
    def cens(nom, col, cats, filtre=None, claus_prov=None, id_prov=None):
        df = _llegeix(nom)
        if not len(df) or col not in df:
            return
        if "Sexo" in df:
            df = df[df["Sexo"] == "Total"]
        if filtre:
            for c, v in filtre.items():
                if c in df:
                    df = df[df[c] == v]
        tot = df[df[col] == "Total"].groupby(["ambit", "any"])["valor"].sum()
        sumes = {}
        for cat, k in cats.items():
            x = df[df[col] == cat].groupby(["ambit", "any"])["valor"].sum()
            for (amb, a), v in x.items():
                t = tot.get((amb, a))
                if t and t > 0:
                    posa(amb, k, a, v / t * 100)
                    if amb in noms:
                        s = sumes.setdefault((k, a), [0, 0])
                        s[0] += v
                        s[1] += t
        for (k, a), (v, t) in sumes.items():
            ref(k, a, "gi", v / t * 100)
        res["anys"]["cens"] = max(res["anys"].get("cens", 0), int(df["any"].max()))
        if id_prov:
            ua = int(df["any"].max())
            res["prov"][id_prov] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi"], "noms": "cens_m", "any": ua,
                                    "grups": [{"g": k, "c": "cens:" + k, "gi": (R.get(k) or {}).get(str(ua), {}).get("gi")} for k in cats.values()]}

    cens("cens_sitprof", "SITUACIÓN PROFESIONAL", SITPROF, {"Relación con la actividad": "Ocupado/a"}, id_prov="cens_sitprof")
    if R.get("sp_temp"):
        ua = max(int(a) for a in R["sp_temp"])
        t = sorted([(noms[i], o["sp_temp"][str(ua)]) for i, o in mun.items() if (o.get("sp_temp") or {}).get(str(ua)) is not None], key=lambda x: -x[1])
        res["xifres"].update({"cens_any": ua, "sp_temp": R["sp_temp"][str(ua)].get("gi"), "sp_aut": (R.get("sp_aut") or {}).get(str(ua), {}).get("gi"),
                              "sp_emp": (R.get("sp_emp") or {}).get(str(ua), {}).get("gi"),
                              "sp_temp0": R["sp_temp"][min(R["sp_temp"])].get("gi"), "cens_any0": int(min(R["sp_temp"])), "sp_temp_max": list(t[0]) if t else None, "sp_n": len(t)})

    # ---------- Cens 2021: habitatges principals, no principals, buits i d'ús esporàdic ----------
    def zona(amb):
        """«esp», «gi» (províncies de l'àmbit) o None. Amb tot Espanya, «gi» no es fa servir (és «esp»)."""
        if amb == "esp":
            return "esp"
        if str(amb).startswith("p") and amb[1:] in AMBITO and not ESPANA:
            return "gi"
        return None

    ct = _llegeix("cv_tipus")
    if len(ct):
        col = "Tipo de vivienda (principal o no)"
        pv = ct.pivot_table(index="ambit", columns=col, values="valor", aggfunc="sum")
        sg = [0, 0]
        for amb, r in pv.iterrows():
            t, np_ = r.get("Total"), r.get("Vivienda no principal")
            if t and t > 0 and np_ == np_:
                posa(amb, "cv_np", 2021, np_ / t * 100)
                if amb in noms:
                    sg[0] += np_
                    sg[1] += t
                if amb == "esp":
                    ref("cv_np", 2021, "esp", np_ / t * 100)
        if sg[1] and not ESPANA:
            ref("cv_np", 2021, "gi", sg[0] / sg[1] * 100)
        res["anys"]["cv"] = 2021
    cc = _llegeix("cv_consum")
    if len(cc):
        col = "Consumo eléctrico"
        pv = cc.pivot_table(index="ambit", columns=col, values="valor", aggfunc="sum")
        cats = {"Viviendas vacías": "cv_vac", "Viviendas de uso esporádico": "cv_esp"}
        sumes = {}
        for amb, r in pv.iterrows():
            t = r.get("Viviendas totales")
            if not t or t != t or t <= 0:
                continue
            for cat, k in cats.items():
                v = r.get(cat)
                if v == v and v is not None:
                    posa(amb, k, 2021, v / t * 100)
                    z = zona(amb)
                    if z:
                        s_ = sumes.setdefault((k, z), [0, 0])
                        s_[0] += v
                        s_[1] += t
            md = r.get("Mediana consumo anual")
            if md == md and md is not None:
                posa(amb, "cv_kwh", 2021, md, 0)
                z = zona(amb)
                if z and (z == "esp" or len(AMBITO) == 1):
                    ref("cv_kwh", 2021, z, md, 0)
        for (k, z), (v, t) in sumes.items():
            ref(k, 2021, z, v / t * 100)
        res["anys"]["cv"] = 2021
        g = [{"g": k, "c": "cv:" + k, **{z: (R.get(k) or {}).get("2021", {}).get(z) for z in ("gi", "esp")}} for k in ("cv_np", "cv_esp", "cv_vac")]
        g = [x for x in g if x.get("gi") is not None or x.get("esp") is not None]
        if g:
            res["prov"]["hab_cens"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi", "esp"], "any": 2021, "grups": g}
        u = sorted([(i, noms[i], o["cv_vac"]["2021"]) for i, o in mun.items() if (o.get("cv_vac") or {}).get("2021") is not None], key=lambda x: -x[2])
        x21 = lambda k, z: (R.get(k) or {}).get("2021", {}).get(z)
        res["xifres"].update({"cv_vac": x21("cv_vac", "gi"), "cv_vac_esp": x21("cv_vac", "esp"), "cv_esp": x21("cv_esp", "gi"),
                              "cv_esp_esp": x21("cv_esp", "esp"), "cv_np": x21("cv_np", "gi"), "cv_np_esp": x21("cv_np", "esp"),
                              "cv_vac_max": list(u[0][1:]) if u else None, "cv_vac_n": len(u)})

    # ---------- Migracions (EMCR): saldo per 1.000 habitants, per municipi ----------
    mg = _llegeix("mig_mun")
    pm = {}
    if POB_MUN.exists():
        x = pd.read_csv(POB_MUN, dtype={"ine": str})
        pm = {(i, int(a)): float(v) for i, a, v in zip(x["ine"], x["any"], x["valor"]) if v == v}
    if len(mg) and pm:
        mg = mg[mg["Sexo"] == "Ambos sexos"] if "Sexo" in mg else mg
        tip = {"Saldo total": "mig_t", "Saldo interior": "mig_i", "Saldo exterior": "mig_e"}
        sumes = {}
        for _, r in mg.iterrows():
            k = tip.get(r["Saldo migratorio"])
            a = int(r["any"])
            if not k:
                continue
            if r["ambit"] == "esp":
                n = pob.get(("esp", a, "Total"))
                if n:
                    ref(k, a, "esp", r["valor"] / n * 1000, 2)
                continue
            n = pm.get((r["ambit"], a)) or pm.get((r["ambit"], a + 1))
            if r["ambit"] in noms and n:
                posa(r["ambit"], k, a, r["valor"] / n * 1000, 1)
                s_ = sumes.setdefault((k, a), [0, 0])
                s_[0] += r["valor"]
                s_[1] += n
                if k == "mig_t":
                    posa(r["ambit"], "mig_n", a, r["valor"], 0)
        if not ESPANA:
            for (k, a), (v, n) in sumes.items():
                ref(k, a, "gi", v / n * 1000, 2)
        if R.get("mig_t"):
            ua = max(int(a) for a in R["mig_t"])
            res["anys"]["mig"] = ua
            res["prov"]["mig_evol"] = {"tipus": "linia", "u": "", "dec": 1, "zero": True, "series": {z: serie("mig_t", z) for z in ("gi", "esp")}}
            res["prov"]["mig_tipus"] = {"tipus": "barres", "u": "", "dec": 1, "claus": ["gi", "esp"], "any": ua,
                                        "grups": [{"g": k, "c": "mig:" + k, **{z: (R.get(k) or {}).get(str(ua), {}).get(z) for z in ("gi", "esp")}} for k in ("mig_i", "mig_e")]}
            xg = lambda k, z: (R.get(k) or {}).get(str(ua), {}).get(z)
            u = sorted([(noms[i], o["mig_t"][str(ua)]) for i, o in mun.items() if (o.get("mig_t") or {}).get(str(ua)) is not None and (o.get("mig_n") or {}).get(str(ua), 0) >= 0], key=lambda t: -t[1])
            res["xifres"].update({"mig_any": ua, "mig_t": xg("mig_t", "gi"), "mig_t_esp": xg("mig_t", "esp"), "mig_i": xg("mig_i", "gi"),
                                  "mig_e": xg("mig_e", "gi"), "mig_i_esp": xg("mig_i", "esp"), "mig_e_esp": xg("mig_e", "esp"),
                                  "mig_neg": sum(1 for i, o in mun.items() if (o.get("mig_t") or {}).get(str(ua), 0) < 0), "mig_nm": len(u)})

    # ---------- PIB per habitant i valor afegit per branques (Contabilidad Regional, totes les províncies) ----------
    pp = _llegeix("pib_pc")
    if len(pp):
        pp = pp[pp["Tipo de dato"] == "Dato base"]
        # Clau de província: «pNN»; les comunitats uniprovincials passen a la seva província
        def prov_de(amb):
            if amb.startswith("p"):
                return amb[1:]
            if amb.startswith("c") and amb[1:] in UNIPROV:
                return UNIPROV[amb[1:]]
            return None
        pp = pp.assign(prov=pp["ambit"].map(prov_de))
        zg = None if ESPANA else ("p" + AMBITO[0] if len(AMBITO) == 1 else ("c" + CCAA[0] if len(CCAA) == 1 else None))
        for _, r in pp.iterrows():
            a = int(r["any"])
            if r["ambit"] == "esp":
                ref("pib_pc", a, "esp", r["valor"], 0)
            if zg and (r["ambit"] == zg or (zg.startswith("p") and r["prov"] == zg[1:] and r["ambit"].startswith("c"))):
                ref("pib_pc", a, "gi", r["valor"], 0)
            if len(AMBITO) == 1 and not ESPANA and len(CCAA) == 1 and r["ambit"] == "c" + CCAA[0] and CCAA[0] not in UNIPROV:
                ref("pib_pc", a, "cat", r["valor"], 0)
        if R.get("pib_pc"):
            ua = max(int(a) for a in R["pib_pc"])
            res["anys"]["pib"] = ua
            res["prov"]["pib_evol"] = {"tipus": "linia", "u": "€", "dec": 0, "series": {z: serie("pib_pc", z) for z in ("gi", "cat", "esp") if serie("pib_pc", z)}}
            ul = pp[(pp["any"] == ua) & pp["prov"].notna()].drop_duplicates("prov").sort_values("valor", ascending=False)
            def nomp(n):
                m_ = re.match(r"^(.*), (La|Las|Los|El|Illes|A|O)$", n or "")
                return f"{m_.group(2)} {m_.group(1)}" if m_ else n
            rank = [(p_, nomp(PROVINCIAS.get(p_, {}).get("nom") or n), v) for p_, n, v in zip(ul["prov"], ul["nom"], ul["valor"])]
            grups = []
            for i, (p_, n, v) in enumerate(rank):
                gr = {"g": n, "c": "prov:" + p_, "gi": _r(v, 0)}
                if ESPANA:
                    gr["esp"] = gr["gi"]
                grups.append(gr)
            sp = {"tipus": "barres", "u": "€", "dec": 0, "claus": ["gi", "esp"] if ESPANA else ["gi"], "any": ua, "grups": grups}
            if not ESPANA:
                sp["noms"] = "pib_p"
            res["prov"]["pib_provs"] = sp
            pos = {p_: i + 1 for i, (p_, _, _) in enumerate(rank)}
            mine = [(n, pos[p_]) for p_, n, _ in rank if p_ in AMBITO and not ESPANA]
            xp = lambda z, a=ua: (R.get("pib_pc") or {}).get(str(a), {}).get(z)
            res["xifres"].update({"pib_any": ua, "pib_gi": xp("gi"), "pib_cat": xp("cat"), "pib_esp": xp("esp"), "pib_pos": mine, "pib_np": len(rank),
                                  "pib_max": list(rank[0][1:]) if rank else None, "pib_min": list(rank[-1][1:]) if rank else None,
                                  "pib_gi0": xp("gi", 2000), "pib_esp0": xp("esp", 2000)})
    pv_ = _llegeix("pib_vab")
    if len(pv_):
        col = "Valor Añadido Bruto de actividades"
        pv_ = pv_[pv_[col].isin(list(VAB) + ["Total CNAE"])] if col in pv_ else pv_.iloc[0:0]
        if len(pv_):
            ua = int(pv_["any"].max())
            u = pv_[pv_["any"] == ua]
            u = u.assign(prov=u["ambit"].str[1:])
            def quotes(df):
                t = df[df[col] == "Total CNAE"]["valor"].sum()
                return {VAB[c]: df[df[col] == c]["valor"].sum() / t * 100 for c in VAB} if t else {}
            qe = quotes(u)
            qg = quotes(u[u["prov"].isin(AMBITO)]) if not ESPANA else {}
            res["prov"]["pib_vab"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi", "esp"], "any": ua,
                                      "grups": [{"g": k, "c": "vab:" + k, "gi": _r(qg.get(k)), "esp": _r(qe.get(k))} for k in VAB.values()]}
            res["xifres"].update({"vab_any": ua, "vab_gi": {k: _r(v) for k, v in qg.items()}, "vab_esp": {k: _r(v) for k, v in qe.items()}})

    # ---------- Matrimonis (per província) ----------
    mats = {k: _llegeix(k) for k in ("mat_dif", "mat_h", "mat_m", "mat_ext")}
    if len(mats["mat_dif"]):
        tot = {}
        for k, df in mats.items():
            if not len(df):
                continue
            if "Tipo de dato" in df:
                df = df[df["Tipo de dato"] == "Dato base"]
            for _, r in df.iterrows():
                z = "esp" if r["ambit"] == "esp" else zgi if str(r["ambit"]).startswith("p") and not ESPANA else None
                if not z:
                    continue
                tot.setdefault((k, z, int(r["any"])), 0)
                tot[(k, z, int(r["any"]))] += r["valor"]
        for (k, z, a), v in tot.items():
            ref(k + "_n", a, z, v, 0)
        for z in ("gi", "esp"):
            for a in sorted({a for (k, zz, a) in tot if k == "mat_dif" and zz == z}):
                n = tot[("mat_dif", z, a)] + tot.get(("mat_h", z, a), 0) + tot.get(("mat_m", z, a), 0)
                ref("mat_tot_n", a, z, n, 0)
                ns = [pob.get((q, a, "Total")) for q in ([ZONA_POB.get(x, x) for x in AMBITO] if z == "gi" else ["esp"])]
                if all(ns):
                    ref("mat_tot", a, z, n / sum(ns) * 1000, 2)
                if ("mat_h", z, a) in tot:
                    ref("mat_ms", a, z, (tot[("mat_h", z, a)] + tot.get(("mat_m", z, a), 0)) / n * 100, 1)
                if ("mat_ext", z, a) in tot:
                    ref("mat_ex", a, z, tot[("mat_ext", z, a)] / n * 100, 1)
        if R.get("mat_tot") or R.get("mat_tot_n"):
            k_ = "mat_tot" if R.get("mat_tot") else "mat_tot_n"
            res["prov"]["mat_evol"] = {"tipus": "linia", "u": "", "dec": 2 if k_ == "mat_tot" else 0, "zero": True, "series": {z: serie(k_, z) for z in ("gi", "esp")}}
            ua = max(int(a) for a in R["mat_tot_n"])
            xm = lambda k, z, a=ua: (R.get(k) or {}).get(str(a), {}).get(z)
            res["prov"]["mat_tipus"] = {"tipus": "barres", "u": "%", "dec": 1, "claus": ["gi", "esp"], "any": ua,
                                        "grups": [{"g": k, "c": "mat:" + k, "gi": xm(k, "gi"), "esp": xm(k, "esp")} for k in ("mat_ms", "mat_ex")]}
            mx = max(((int(a), o["gi"]) for a, o in R["mat_tot_n"].items() if o.get("gi") is not None), key=lambda t: t[1], default=None)
            res["xifres"].update({"mat_any": ua, "mat_n": xm("mat_tot_n", "gi"), "mat_taxa": xm("mat_tot", "gi"), "mat_taxa_esp": xm("mat_tot", "esp"),
                                  "mat_ms": xm("mat_ms", "gi"), "mat_ms_esp": xm("mat_ms", "esp"), "mat_ex": xm("mat_ex", "gi"), "mat_ex_esp": xm("mat_ex", "esp"),
                                  "mat_max": list(mx) if mx else None, "mat_n_esp": xm("mat_tot_n", "esp"), "mat_a0": min((int(a) for a, o in (R.get("mat_tot") or {}).items() if o.get("gi" if not ESPANA else "esp") is not None), default=None)})
            if res["xifres"]["mat_a0"]:
                a0 = res["xifres"]["mat_a0"]
                res["xifres"].update({"mat_taxa0": xm("mat_tot", "gi", a0), "mat_taxa0_esp": xm("mat_tot", "esp", a0)})
        res["anys"]["mat"] = int(mats["mat_dif"]["any"].max())

    # A la web de tot Espanya, la xifra «de la província» dels titulars és la d'Espanya
    if ESPANA:
        X_ = res["xifres"]
        for k in list(X_):
            if k.endswith("_esp") and X_.get(k[:-4]) is None and k[:-4] not in ("nac", "ipva_var", "ipva_15", "div_taxa"):
                X_[k[:-4]] = X_[k]

    res["resum"] = (f"nomenclàtor {res['anys'].get('nom')}: {res['xifres'].get('nom_n')} entitats, disseminat {res['xifres'].get('nom_dis')} %; "
                    f"{len(mun)} municipis; habitatges buits 2021: {res['xifres'].get('cv_vac')} % ({res['xifres'].get('cv_vac_n')} municipis); "
                    f"saldo migratori {res['anys'].get('mig')}: {res['xifres'].get('mig_t')} ‰; PIB per habitant {res['anys'].get('pib')}: {res['xifres'].get('pib_gi')}; "
                    f"matrimonis {res['anys'].get('mat')}: {res['xifres'].get('mat_n')}; "
                    f"{len(mun)} municipis; IPVA {res['anys'].get('ipva')}: {res['xifres'].get('ipva_var')} % ({res['xifres'].get('ipva_n')} municipis); "
                    f"divorcis {res['anys'].get('div')}: {res['xifres'].get('div_n')}; nacionalitzacions {res['anys'].get('nac')}: {res['xifres'].get('nac_n')}; "
                    f"cens {res['anys'].get('cens')}: temporals {res['xifres'].get('sp_temp')} %")
    return res


if __name__ == "__main__":
    import json
    mun = json.loads((RAIZ / "web" / "datos" / "municipios.json").read_text(encoding="utf-8"))["municipios"]
    r = construir(mun)
    print(r["resum"])
    print(json.dumps(r["xifres"], ensure_ascii=False))
    print(json.dumps(r["mun"].get("17079"), ensure_ascii=False)[:1200])
    for k, v in r["prov"].items():
        print(k, json.dumps(v, ensure_ascii=False)[:600])
