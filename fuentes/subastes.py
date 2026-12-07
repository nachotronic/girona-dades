"""Subastas del Portal de Subastas del BOE (judiciales, de la AEAT, de la Seguridad Social, notariales...) en el ámbito.

https://subastas.boe.es/subastas_ava.php: búsqueda por provincia del bien, tipo de bien y fecha de conclusión. Si una
búsqueda da demasiados resultados («excesivo») se parte la ventana de fechas por la mitad. El portal funciona
desde octubre de 2015. Cada semana se vuelven a leer los últimos meses (las subastas en curso cambian de estado).

Solo inmuebles (BIEN.TIPO = I): vehículos y otros muebles harían la descarga tres veces más larga.

Salida en data/processed/subastes/subastes.csv (y fets.txt, meses ya leídos):
  id (SUB-JA-2026-...: JA judicial, AT Agencia Tributaria, SS Seguridad Social, NV/NE notarial, RC registral...), lots, prov,
  tipus_be (I inmueble, V vehículo, M otros muebles), autoritat, estat, data_fi (AAAA-MM-DD), descripcio, cp, localitat
"""
from __future__ import annotations

import datetime as dt
import html
import re
import time
import urllib.parse

import pandas as pd

from .ambito import AMBITO
from .comun import carpeta, fi_font, get

URL = "https://subastas.boe.es/subastas_ava.php"
CAMPS = ["SUBASTA.ORIGEN", "SUBASTA.AUTORIDAD", "SUBASTA.ESTADO.CODIGO", "BIEN.TIPO", None, "BIEN.DIRECCION", "BIEN.CODPOSTAL",
         "BIEN.LOCALIDAD", "BIEN.COD_PROVINCIA", "SUBASTA.POSTURA_MINIMA_MINIMA_LOTES", "SUBASTA.NUM_CUENTA_EXPEDIENTE_1",
         "SUBASTA.NUM_CUENTA_EXPEDIENTE_2", "SUBASTA.NUM_CUENTA_EXPEDIENTE_3", "SUBASTA.NUM_CUENTA_EXPEDIENTE_4",
         "SUBASTA.NUM_CUENTA_EXPEDIENTE_5", "SUBASTA.ID_SUBASTA_BUSCAR", "SUBASTA.ACREEDORES", "SUBASTA.FECHA_FIN", "SUBASTA.FECHA_INICIO"]
COLS = ["id", "lots", "prov", "tipus_be", "autoritat", "estat", "data_fi", "descripcio", "cp", "localitat"]
INICI = dt.date(2015, 10, 1)
LIMIT_S = 60 * 60  # por ejecución; los meses que falten se leen en las siguientes


def _url(prov: str, tipus: str, d0: dt.date, d1: dt.date) -> str:
    q = []
    for i, c in enumerate(CAMPS):
        if c:
            q.append((f"campo[{i}]", c))
        if i == 17:
            q += [("dato[17][0]", d0.isoformat()), ("dato[17][1]", d1.isoformat())]
        elif i == 18:
            q += [("dato[18][0]", ""), ("dato[18][1]", "")]
        else:
            q.append((f"dato[{i}]", prov if i == 8 else tipus if i == 3 else ""))
    q += [("page_hits", "500"), ("sort_field[0]", "SUBASTA.FECHA_FIN"), ("sort_order[0]", "desc"), ("accion", "Buscar")]
    return URL + "?" + urllib.parse.urlencode(q)


def _txt(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _llista(t: str, prov: str, tipus: str) -> list[tuple]:
    out = []
    for b in re.findall(r'<li class="resultado-busqueda">(.*?)</ul>\s*</li>', t, re.S):
        h3 = re.search(r"<h3>(.*?)</h3>", b, re.S)
        h4 = re.search(r"<h4>(.*?)</h4>", b, re.S)
        ps = [_txt(x) for x in re.findall(r"<p>(.*?)</p>", b, re.S)]
        ident = _txt(h3.group(1)).replace("SUBASTA", "").split()[0] if h3 else None
        lots = re.search(r"\((\d+) lotes\)", h3.group(1)) if h3 else None
        est = next((p for p in ps if p.startswith("Estado")), "")
        desc = next((p for p in ps if not p.startswith("Estado")), "")
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", est)
        cp = re.search(r"\b(\d{5}) - ([^(]+)", desc)
        out.append((ident, int(lots.group(1)) if lots else 1, prov, tipus, _txt(h4.group(1)) if h4 else None, re.sub(r"^Estado:\s*|\s*-\s*\[.*$", "", est),
                    f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None, desc[:300],
                    cp.group(1) if cp else None, cp.group(2).strip() if cp else None))
    return out


def _cerca(prov: str, tipus: str, d0: dt.date, d1: dt.date, errs: list) -> list[tuple]:
    t = get(_url(prov, tipus, d0, d1), timeout=120).text
    time.sleep(1)
    if "excesivo" in t:
        if (d1 - d0).days < 1:
            errs.append(f"excesivo {prov} {tipus} {d0}")
            return []
        mig = d0 + (d1 - d0) // 2
        return _cerca(prov, tipus, d0, mig, errs) + _cerca(prov, tipus, mig + dt.timedelta(days=1), d1, errs)
    m = re.search(r"Resultados \d+ a (\d+) de (\d+)", t)
    if m and int(m.group(1)) < int(m.group(2)):  # más de una página: partir la ventana
        if (d1 - d0).days < 1:
            errs.append(f"más de 500 {prov} {tipus} {d0}")
        else:
            mig = d0 + (d1 - d0) // 2
            return _cerca(prov, tipus, d0, mig, errs) + _cerca(prov, tipus, mig + dt.timedelta(days=1), d1, errs)
    return _llista(t, prov, tipus)


def _mesos(des: dt.date, fins: dt.date):
    d = des.replace(day=1)
    while d <= fins:
        nxt = (d + dt.timedelta(days=32)).replace(day=1)
        yield d, nxt - dt.timedelta(days=1)
        d = nxt


def ejecutar() -> str:
    d = carpeta("subastes")
    f, fets_f = d / "subastes.csv", d / "fets.txt"
    fets = set(fets_f.read_text().split()) if fets_f.exists() else set()
    avui = dt.date.today()
    recent = avui - dt.timedelta(days=120)  # los últimos meses se releen siempre: las subastas cambian de estado
    fins = avui + dt.timedelta(days=190)    # las que están en curso concluyen más adelante
    t0, llegits, errs = time.monotonic(), 0, []
    fi = fi_font(LIMIT_S)
    pend = [(prov, d0, d1) for prov in AMBITO for d0, d1 in _mesos(INICI, fins)
            if d1 >= recent or f"{prov}-{d0:%Y-%m}" not in fets]
    pend.sort(key=lambda x: x[1], reverse=True)  # lo más reciente primero
    for prov, d0, d1 in pend:
        if time.time() > fi:
            errs.append(f"tiempo agotado: quedan {len(pend) - pend.index((prov, d0, d1))} meses para la próxima vez")
            break
        try:
            files = _cerca(prov, "I", d0, d1, errs)
        except Exception as x:  # noqa: BLE001
            errs.append(f"{prov} {d0:%Y-%m}: {type(x).__name__}: {str(x)[:80]}")
            continue
        llegits += len(files)
        if files:
            ant = pd.read_csv(f, dtype=str) if f.exists() else pd.DataFrame(columns=COLS)
            nou = pd.DataFrame(files, columns=COLS).astype(str).replace("None", "")
            pd.concat([ant, nou], ignore_index=True).drop_duplicates("id", keep="last").to_csv(f, index=False)
        if d1 < recent:
            fets.add(f"{prov}-{d0:%Y-%m}")
            fets_f.write_text("\n".join(sorted(fets)) + "\n")
    tot = pd.read_csv(f, dtype=str) if f.exists() else pd.DataFrame(columns=COLS)
    if tot.empty:
        raise RuntimeError("ninguna subasta: " + "; ".join(errs[:5]))
    tot.sort_values(["data_fi", "id"]).to_csv(f, index=False)
    lin = [f"BOE subastas de inmuebles: {llegits} leídas en {time.monotonic() - t0:.0f} s; total {len(tot)} ({tot['data_fi'].min()} – {tot['data_fi'].max()})"]
    lin += [f"ERROR {e}" for e in errs[:20]]
    return "\n".join(lin)


if __name__ == "__main__":
    print(ejecutar())
