"""Oficinas bancarias por municipio (Banco de España, Registro de oficinas de entidades supervisadas).

La aplicación pública del registro (app.bde.es/exbwciu) tiene el informe «Distribución geográfica de oficinas de
Entidades de crédito», que se descarga en CSV para una fecha de referencia trimestral (desde marzo de 2015). Para
toda España sale una fila por entidad y municipio (o localidad):
  Cód. Tipo Entidad;Tipo Entidad;Cód. Entidad;Entidad;Cód. País;País;Cód. Provincia;Provincia;Cód. Municipio;
  Municipio;Poblacion;Nº de oficinas;
Tipos de entidad: BP bancos, CC cooperativas de crédito, y otros (sucursales de entidades extranjeras, ICO…).
Solo oficinas operativas (TipoOficina=O), sin las de representación.

La aplicación es un flujo de Spring Web Flow: se abre la operación, se pide el informe (Solicitar) y se recoge el
fichero (muestraFicheroIAS). Se hace con requests, una fecha cada vez; solo se bajan las fechas que faltan.

Salida en data/processed/oficines_banc/:
  provincies.csv  data, prov, oficines, municipis (con oficina), entitats         (toda España, todas las fechas)
  municipis.csv   data, ine, oficines, entitats, bancs, coop, altres               (ámbito, municipios con oficina)
  entitats.csv    ine, entitat, oficines                                          (ámbito, última fecha)
"""
from __future__ import annotations

import io
import re
import time

import pandas as pd
import requests

from .ambito import es_del_ambito
from .comun import UA, carpeta, fi_font

APP = "https://app.bde.es/exbwciu/"
HOME = APP + "GestorDePeticiones?IdOperacion=beexbwciu_Home"
OPER = "beexbwciu_DistribucionGeograficaExcel"
FLUX = APP + "DistribucionGeograficaExcel/DistribucionGeograficaExcel/"
LIMIT_S = 50 * 60


class _App:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA
        self.s.get(HOME, timeout=60).raise_for_status()
        # Como el navegador: peticiones XHR que piden XML
        self.s.headers.update({"X-Requested-With": "XMLHttpRequest", "Accept": "application/xml",
                               "Referer": APP + "exbwciuias/xml/Arranque.html"})

    def _exec(self, r: requests.Response) -> str:
        m = re.search(r"execution=(e\d+s\d+)", r.url)
        if not m:
            raise RuntimeError(f"BdE: sin execution en {r.url}")
        return m.group(1)

    def obre(self) -> str:
        """Abre el informe (una sola conversación por sesión: el servidor guarda los ficheros con el IdUnico de la
        primera) y devuelve el XML de la pantalla, con las fechas de referencia."""
        r = self.s.post(APP + "DistribucionGeograficaExcel", timeout=60,
                        data={"IdOperacion": OPER, "_eventId": "OK", "IdUnico": "0", "idioma": "es", "paisIdioma": ""})
        r.raise_for_status()
        self.ex = self._exec(r)
        self.iu = re.search(r"<IdUnico>([^<]+)</IdUnico>", r.text).group(1)
        return r.text

    def dates(self) -> list[str]:
        xml = self.obre()
        ds = []
        for d in re.findall(r"\b(\d{2})/(\d{2})/(\d{4})\b", xml):
            iso = f"{d[2]}-{d[1]}-{d[0]}"
            # Solo cierres de trimestre (hay un 20/06/2018 suelto, sin fichero; y algún 30/03 o 30/12)
            if iso not in ds and "2014" < iso[:4] < "2100" and int(d[1]) in (3, 6, 9, 12) and int(d[0]) >= 28:
                ds.append(iso)
        if not ds:
            raise RuntimeError("BdE: la pantalla del informe no trae fechas de referencia")
        return sorted(ds)

    def csv(self, data: str) -> str:
        a, m, d = data.split("-")
        r = self.s.post(FLUX + f"distribucionExcel0/Solicitar?execution={self.ex}", timeout=300, data={
            "TipoOficina": "O", "Entidad": "", "ComunidadAutonoma": "", "Provincia": "", "Pais": "ES",
            "mostrarListaErrores": "false", "Municipio": "",
            "Nivel1CM": "Distribución geográfica de oficinas de Entidades de crédito",
            "FechaReferenciaString": f"{d}/{m}/{a}", "IdOperacion": OPER, "_eventId": "Solicitar",
            "IdUnico": self.iu, "idioma": "es", "paisIdioma": ""})
        r.raise_for_status()
        # La pantalla siguiente (mostrarFichero) da el nombre del fichero, que queda en gestiondeficheros/<IdUnico>/
        # hasta que se vuelve al formulario (muestraFicheroIAS); se pide como una navegación normal (como XHR da 404)
        nom = re.search(r'Nombre="Fichero">([^<]+)<', r.text)
        iu = re.search(r"<IdUnico>([^<]+)</IdUnico>", r.text)
        if not iu:
            raise RuntimeError(f"BdE {data}: la respuesta no trae IdUnico ({r.text[:300]!r})")
        ex2 = self._exec(r)
        f = self.s.get(APP + f"gestiondeficheros/{iu.group(1)}/{nom.group(1) if nom else 'listado_oficinas_Entidades_credito.csv'}",
                       timeout=300, headers={"X-Requested-With": None, "Accept": "text/html,*/*"})
        f.raise_for_status()
        # Volver al formulario: la siguiente fecha se pide en el paso nuevo de la misma conversación
        v = self.s.post(FLUX + f"mostrarFichero0/muestraFicheroIAS?execution={ex2}", timeout=60,
                        data={"IdOperacion": OPER, "_eventId": "muestraFicheroIAS", "IdUnico": self.iu, "idioma": "es", "paisIdioma": ""})
        v.raise_for_status()
        self.ex = self._exec(v)
        try:
            txt = f.content.decode("utf-8")
        except UnicodeDecodeError:
            txt = f.content.decode("latin-1")
        if "de oficinas" not in txt[:600]:
            raise RuntimeError(f"BdE {data}: respuesta inesperada ({f.headers.get('content-type')}, {txt[:200]!r})")
        return txt


def _llegeix(txt: str) -> pd.DataFrame:
    d = pd.read_csv(io.StringIO(txt), sep=";", dtype=str, skipinitialspace=True)
    d.columns = [c.strip() for c in d.columns]
    d = d.rename(columns={"Cód. Tipo Entidad": "tipus", "Cód. Entidad": "codi", "Entidad": "entitat",
                          "Cód. País": "pais", "Cód. Provincia": "prov", "Cód. Municipio": "mun", "Nº de oficinas": "n"})
    d = d[d["pais"].str.strip() == "ES"].copy()
    for c in ("tipus", "codi", "entitat", "prov", "mun"):
        d[c] = d[c].fillna("").str.strip()
    d["n"] = pd.to_numeric(d["n"], errors="coerce").fillna(0).astype(int)
    d = d[d["prov"].str.fullmatch(r"\d{1,2}") & d["mun"].str.fullmatch(r"\d{1,3}")]
    d["ine"] = d["prov"].str.zfill(2) + d["mun"].str.zfill(3)
    return d[["tipus", "codi", "entitat", "ine", "n"]]


def _agrega(d: pd.DataFrame, data: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = d.assign(prov=d["ine"].str[:2])
    pv = d.groupby("prov").agg(oficines=("n", "sum"), municipis=("ine", "nunique"), entitats=("codi", "nunique")).reset_index()
    a = d[d["ine"].map(es_del_ambito)]
    g = a.groupby("ine")
    mu = pd.DataFrame({"oficines": g["n"].sum(), "entitats": g["codi"].nunique(),
                       "bancs": a[a["tipus"] == "BP"].groupby("ine")["n"].sum(),
                       "coop": a[a["tipus"] == "CC"].groupby("ine")["n"].sum()}).fillna(0).astype(int)
    mu["altres"] = mu["oficines"] - mu["bancs"] - mu["coop"]
    return pv.assign(data=data), mu.reset_index().assign(data=data)


def ejecutar() -> str:
    dir_ = carpeta("oficines_banc")
    fp, fm = dir_ / "provincies.csv", dir_ / "municipis.csv"
    pv = pd.read_csv(fp, dtype={"prov": str, "data": str}) if fp.exists() else pd.DataFrame()
    mu = pd.read_csv(fm, dtype={"ine": str, "data": str}) if fm.exists() else pd.DataFrame()
    fetes = set(pv["data"]) if len(pv) else set()
    app = _App()
    dates = app.dates()
    falten = [x for x in dates if x not in fetes]
    # La última fecha siempre (para la lista de entidades) y después de la más reciente a la más antigua
    ultima = dates[-1]
    ordre = sorted(falten, reverse=True)
    fi = fi_font(LIMIT_S)
    noves, fallides, ultima_txt = [], [], None
    for x in ordre:
        if time.time() > fi:
            break
        try:
            txt = app.csv(x)
        except Exception as e:  # noqa: BLE001 - una fecha sin fichero (p. ej. 20/06/2018) no para las demás
            print(f"oficines_banc {x}: {e}; se salta y se reabre la sesión")
            fallides.append(x)
            time.sleep(10)
            app = _App()
            app.dates()
            continue
        d = _llegeix(txt)
        if d.empty:
            raise RuntimeError(f"BdE {x}: CSV sin filas de España")
        p, m = _agrega(d, x)
        pv = pd.concat([pv, p], ignore_index=True)
        mu = pd.concat([mu, m], ignore_index=True)
        noves.append(x)
        if x == ultima:
            ultima_txt = d
        time.sleep(2)
    if ultima_txt is None and not (dir_ / "entitats.csv").exists():
        ultima_txt = _llegeix(app.csv(ultima))
    if ultima_txt is not None:
        e = ultima_txt[ultima_txt["ine"].map(es_del_ambito)].groupby(["ine", "entitat"], as_index=False)["n"].sum()
        e.rename(columns={"n": "oficines"}).sort_values(["ine", "oficines"], ascending=[True, False]).to_csv(dir_ / "entitats.csv", index=False)
    if pv.empty:
        raise RuntimeError(f"BdE: ninguna fecha descargada (fallan {fallides[:5]})")
    pv = pv.drop_duplicates(["data", "prov"], keep="last").sort_values(["data", "prov"])
    mu = mu.drop_duplicates(["data", "ine"], keep="last").sort_values(["data", "ine"])
    pv[["data", "prov", "oficines", "municipis", "entitats"]].to_csv(fp, index=False)
    mu[["data", "ine", "oficines", "entitats", "bancs", "coop", "altres"]].to_csv(fm, index=False)
    falta = len(dates) - pv["data"].nunique()
    u = pv[pv["data"] == pv["data"].max()]
    return (f"Oficinas BdE: {pv['data'].nunique()} fechas ({pv['data'].min()}–{pv['data'].max()}), nuevas {len(noves)}"
            f"{f', faltan {falta}' if falta > 0 else ''}{f' (sin fichero: {fallides})' if fallides else ''}; última: {int(u['oficines'].sum())} oficinas en España, "
            f"{mu[mu['data'] == mu['data'].max()]['ine'].nunique()} municipios del ámbito con oficina")


if __name__ == "__main__":
    print(ejecutar())
