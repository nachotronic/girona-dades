"""Ejecuta las fuentes indicadas y lleva el registro del estado de cada una.

Uso: python scripts/actualizar.py [territorio generalitat ine ...]   (sin argumentos = todas)

Escribe:
  data/estado.json  estado acumulado por fuente: último intento, última descarga correcta,
                    resultado y resumen. Las ejecuciones parciales solo cambian sus fuentes.
  data/estado.md    el mismo estado en una tabla, más el detalle de esta ejecución.

Estados de cada fuente:
  ok     sin errores
  avís   la fuente terminó pero alguna parte falló (una línea con «ERROR» en su resumen) o
         un fichero se habría quedado a menos de la mitad y se ha restaurado
  error  la fuente lanzó una excepción (sus ficheros anteriores no se tocan)

Protección: si tras ejecutar una fuente un fichero de data/processed que ya estaba en git
desaparece o pierde más de la mitad de su tamaño, se restaura la versión de git (una
respuesta vacía o un cambio de formato en origen no machaca datos buenos). Con
PERMETRE_REDUCCIO=1 se acepta la reducción.

Si la variable PROBLEMES_MD apunta a un fichero, se escribe en él la lista de fuentes con
problemas para abrir una issue: error o avís repetido en llindar() ejecuciones seguidas (3 las diarias,
1 las mensuales, 2 el resto), o sin descarga correcta en DIES_CADUCAT días. Una fuente que aún no se ha
ejecutado nunca (nueva, esperando su turno del calendario) no avisa. Un dato que el organismo aún no ha
publicado no es un fallo: las fuentes no deben escribir «ERROR» por eso.

Tiempo: con LIMIT_TOTAL_MIN (el Action lo pone) la ejecución entera cabe en ese tiempo. Primero van
las fuentes normales y al final las que bajan series largas a trozos (LLARGUES), que reparten el
tiempo que queda (FONT_FI) y siguen en la ejecución siguiente. Ninguna otra fuente pasa de
LIMIT_FONT_MIN: si se cuelga, se corta con «error» y siguen las demás. Las que ya no caben se
saltan (se ejecutarán la vez siguiente). data/estado.json se guarda después de cada fuente, así
que un corte del Action no pierde el estado.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import os
import pathlib
import signal
import subprocess
import sys
import time
import traceback

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))
import novetats  # noqa: E402
PROC = RAIZ / "data" / "processed"
F_JSON = RAIZ / "data" / "estado.json"
F_MD = RAIZ / "data" / "estado.md"
# Fuentes que bajan a trozos con un límite de tiempo propio (comun.fi_font): van al final y se reparten lo que queda
LLARGUES = ["xifra_municipal", "subastes", "placsp", "xifra_treball"]
LIMIT_FONT_MIN = float(os.environ.get("LIMIT_FONT_MIN", "180"))
MARGE_S = 5 * 60  # lo que se deja al final de cada tramo para escribir ficheros
DIES_CADUCAT = 15  # fuentes que se ejecutan cada semana: dos semanas sin éxito es un problema
DIES_CADUCAT_MENSUAL = 40  # las del grupo mensual: un mes y pico sin éxito

TODAS = ["territorio", "generalitat", "ine", "mitma", "xifra", "catastro", "geometria", "salut", "policia", "referencies", "provincia", "emex", "educacio", "nacionalitat", "universitaris", "conjuntura", "emergencies", "afiliacio", "dgt", "transferencias", "aena", "eleccions", "mapaelectoral", "vehicles", "aeat", "anuari_aeat", "padro", "pressupostos", "tributs", "llistes_espera", "cgpj", "interior", "condemnats", "comerc", "turisme", "cadastre", "habitatge", "emq", "exportacions", "demografia", "transit", "cultura", "medi_ambient", "zqa", "energia", "carburants", "diners_publics", "culte", "social", "urbans", "notariado", "xifra_treball", "xifra_municipal", "insolacio", "inundacio", "risc_incendi", "soroll", "aigua_bany", "aigua", "liquidacions", "ine_cens", "gbif", "imv", "eurostat", "banca", "pensions", "hospitals", "sinistralitat", "comparativa", "subastes", "placsp", "antifrau", "aeat_vivienda", "afiliats_ss", "centres_es", "estudis_cens", "oficines_banc", "sidamun", "caixabank", "colegiats", "rcp"]

# Nombre de cada fuente (para estado.md, la issue y la web) y cada cuánto publica el organismo
FONTS = {
    "emq": ("ATM Girona, Enquesta de Mobilitat Quotidiana 2024-2025 (visor Power BI)", "per edició"),
    "territorio": ("Municipis i comarques (Idescat)", "fix"),
    "generalitat": ("Dades obertes de la Generalitat: lloguer, turisme, habitatges iniciats, ens locals…", "mensual/trimestral"),
    "ine": ("INE, Atlas de distribució de renda", "anual"),
    "mitma": ("Ministerio de Transportes y Vivienda, Boletín Online", "trimestral"),
    "xifra": ("Xifra, Diputació de Girona", "anual"),
    "catastro": ("Catastro INSPIRE, edificis", "semestral"),
    "geometria": ("INE, seccionat censal 2024", "fix"),
    "salut": ("CatSalut: àrees bàsiques de salut, receptes, infeccions i centres", "setmanal/mensual"),
    "llistes_espera": ("CatSalut, llistes d'espera per hospital", "mensual"),
    "vehicles": ("DGT, parc de vehicles per municipi", "anual"),
    "policia": ("Mossos d'Esquadra, fets penals i delictes d'odi", "mensual"),
    "referencies": ("Valors de referència de Catalunya i Espanya", "anual"),
    "provincia": ("INE, sèries de la província", "mensual"),
    "emex": ("Idescat, El municipi en xifres", "anual"),
    "educacio": ("Departament d'Educació i INE, cens 2021", "anual"),
    "nacionalitat": ("INE i Idescat, població per nacionalitat", "anual"),
    "universitaris": ("Idescat, mobilitat universitària", "anual"),
    "conjuntura": ("SEPE, atur i contractes", "mensual"),
    "emergencies": ("Bombers, Agents Rurals i incendis forestals", "mensual (Bombers) / anual"),
    "afiliacio": ("Idescat, afiliació a la Seguretat Social", "mensual"),
    "dgt": ("DGT, matriculacions", "mensual"),
    "transferencias": ("DGT, transferències de vehicles (segona mà)", "mensual"),
    "aena": ("Aena, passatgers de l'aeroport", "mensual"),
    "eleccions": ("Generalitat, processos electorals", "per elecció"),
    "mapaelectoral": ("Mapa Electoral, resultats històrics (1933-2009)", "per elecció"),
    "aeat": ("Agencia Tributaria, IRPF per municipis", "anual"),
    "anuari_aeat": ("Agencia Tributaria, anuari estadístic: IRPF, salaris i pensions", "anual"),
    "aeat_vivienda": ("Agencia Tributaria, habitatges declarats a l'IRPF: lloguer als municipis de més de 20.000 habitants", "anual"),
    "centres_es": ("Ministeri d'Educació, Registre estatal de centres docents no universitaris", "mensual"),
    "estudis_cens": ("INE, cens anual de població: nivell d'estudis per municipi i secció censal", "anual"),
    "afiliats_ss": ("Seguretat Social, afiliats a l'últim dia del mes per municipi, règim i sector", "mensual"),
    "padro": ("INE, padró i empreses (DIRCE)", "anual"),
    "pressupostos": ("Generalitat, liquidació dels pressupostos municipals", "anual"),
    "tributs": ("Ministerio de Hacienda, tipus impositius municipals", "anual"),
    "cgpj": ("CGPJ, estadística judicial per partit judicial", "trimestral"),
    "interior": ("Ministerio del Interior, Balance de Criminalidad", "trimestral"),
    "ine_cens": ("INE, cens anual, índex de preus del lloguer, habitatges buits (cens 2021), migracions, PIB provincial, divorcis, matrimonis, nacionalitzacions, Nomenclàtor (nuclis), projeccions de població i de llars, lloc de naixement per secció i tinença dels habitatges (cens 2021)", "anual"),
    "condemnats": ("INE, condemnats per nacionalitat, i Interior, detinguts i investigats estrangers", "anual"),
    "exportacions": ("Comerç exterior: AEAT (Duanes), fitxers territorials per província, país i producte", "mensual"),
    "demografia": ("Naixements, defuncions i causes de mort (INE), defuncions per ABS (CatSalut) i noms dels nadons (Idescat)", "setmanal/mensual"),
    "cultura": ("Cultura: biblioteques públiques (DadesBib), equipaments, entitats, arxius, llibreries, Programa.cat i agenda cultural", "anual"),
    "transit": ("Accidents de trànsit: Servei Català de Trànsit, DGT (vies urbanes) i Mossos", "anual/mensual"),
    "turisme": ("Turisme: INE (ocupació, rendibilitat, despesa, telefonia mòbil), Xifra i Generalitat", "mensual"),
    "comerc": ("Generalitat, cens d'establiments comercials i ocupació comercial", "anual"),
    "cadastre": ("Catastro, estadístiques per municipi i districte censal", "anual"),
    "medi_ambient": ("Medi ambient: qualitat de l'aire (XVPCA), clima (Meteocat), embassaments, sequera i consum d'aigua (ACA), platges, nitrats i espais protegits (MITECO)", "diari/anual"),
    "insolacio": ("Sol i potencial fotovoltaic: hores de sol, irradiació i producció d'una placa (PVGIS, Comissió Europea) i irradiació mesurada (Meteocat)", "fix (mitjanes climàtiques)"),
    "liquidacions": ("Liquidació dels pressupostos dels ajuntaments: taxes d'aigua, clavegueram i escombraries i despesa en seguretat i policia local (Ministerio de Hacienda, CONPREL)", "anual"),
    "aigua": ("Preu de l'aigua per municipi: subministrament, clavegueram i cànon (Agència Catalana de l'Aigua)", "anual"),
    "aigua_bany": ("Qualitat de les aigües de bany: classificació de cada platja i zona de bany interior des del 2008 i anàlisis de cada temporada (Agència Catalana de l'Aigua, PlatgesCat)", "anual (anàlisis quinzenals a l'estiu)"),
    "inundacio": ("Zones inundables (10, 100 i 500 anys), zona de flux preferent, àrees de risc i inundacions històriques (Agència Catalana de l'Aigua), creuades amb els habitatges del Cadastre", "anual"),
    "soroll": ("Mapes de soroll: mapa estratègic de l'aglomeració del Gironès i de les carreteres de la Generalitat (Direcció General de Qualitat Ambiental), carreteres de l'Estat (SICA, MITECO) i mapes de capacitat acústica", "per fase (cada 5 anys)"),
    "risc_incendi": ("Risc d'incendi forestal: perímetres cremats des del 1986, mapa de perill bàsic, municipis d'alt risc i perímetres de protecció prioritària (Departament d'Agricultura)", "anual"),
    "zqa": ("Zones de qualitat de l'aire (ZQA): municipis de cada zona (Direcció General de Qualitat Ambiental)", "anual"),
    "energia": ("Energia i connectivitat: certificats energètics (ICAEN), punts de recàrrega i cobertura de banda ampla (Ministeri per a la Transformació Digital)", "setmanal/anual"),
    "carburants": ("Preus dels carburants a cada gasolinera (Ministerio para la Transición Ecológica)", "diari"),
    "diners_publics": ("Diners públics: subvencions i ajuts (RAISC) i contractes públics (Registre públic de contractes i Plataforma de contractació pública)", "setmanal/anual"),
    "eurostat": ("Eurostat: PIB, valor afegit, ocupació, turisme i població de les regions europees (NUTS 3)", "anual"),
    "banca": ("Banco de España (crèdits i dipòsits per província) i Banc Central Europeu (Euríbor)", "trimestral/mensual"),
    "oficines_banc": ("Banco de España, registre d'oficines: oficines bancàries per municipi", "trimestral"),
    "sidamun": ("MITECO, Sistema Integrat de Dades Municipals (SIDAMUN): temps a l'hospital, l'autovia i la ciutat més propers, serveis i riscos climàtics", "anual"),
    "subastes": ("BOE, Portal de Subastas: subhastes judicials, de l'AEAT, de la Seguretat Social i notarials", "setmanal"),
    "antifrau": ("Oficina Antifrau de Catalunya, baròmetre de la corrupció (microdades del CEO)", "biennal"),
    "placsp": ("Plataforma de Contractació del Sector Públic: licitacions que s'executen a la província", "setmanal"),
    "pensions": ("Seguridad Social: pensions contributives en vigor per província, classe, sexe i import", "mensual"),
    "sinistralitat": ("Idescat (Departament d'Empresa i Treball): accidents de treball amb baixa per comarca i província", "anual"),
    "comparativa": ("Catalunya davant d'Espanya: pobresa i desigualtat (INE, ECV), salaris (EAES), cost laboral (ETCL), comerç al detall (ICM), població trimestral per província (ECP), deute de la Generalitat (Banco de España) i llistes d'espera per comunitat (Ministerio de Sanidad, SISLE)", "mensual/trimestral/semestral"),
    "colegiats": ("INE, professionals sanitaris col·legiats (metges, infermers, farmacèutics i dentistes) per província", "anual"),
    "rcp": ("Registre Central de Personal: empleats públics, Guardia Civil, Policia Nacional i militars per província", "semestral"),
    "hospitals": ("Ministerio de Sanidad, Catàleg Nacional d'Hospitals: llits, gestió i equips per hospital", "anual"),
    "imv": ("Seguridad Social (INSS), Ingrés Mínim Vital: dossier mensual per comunitat i província", "mensual"),
    "caixabank": ("CaixaBank Research, Economia en temps real: despesa amb targeta, habitatge, salaris i turisme", "mensual"),
    "social": ("Social: serveis socials bàsics, menjador social i dependència (Departament de Drets Socials), equipaments socials (RESES) i anuncis d'Airbnb (Inside Airbnb)", "setmanal/anual"),
    "culte": ("Centres de culte: llocs de culte per municipi i confessió (Afers Religiosos, Generalitat) i edificis religiosos per secció (OpenStreetMap)", "anual"),
    "notariado": ("Consell General del Notariat: herències, testaments, donacions, poders, hipoteques i societats per província", "mensual/trimestral"),
    "urbans": ("INE, Indicadors urbans (Urban Audit): ciutats de més de 20.000 habitants, àrea urbana funcional i conurbació de Girona", "anual"),
    "xifra_treball": ("Xifra, Diputació de Girona: mercat de treball per municipi (població activa i taxa d'atur registral, atur, contractes, llocs de treball i ocupats), trimestral", "mensual"),
    "xifra_municipal": ("Xifra, Diputació de Girona: policia local, lloc de naixement, cens d'habitatges 2021, romanent, resultat pressupostari, cost efectiu dels serveis i turisme per comarca", "mensual"),
    "gbif": ("GBIF: registres de plantes per municipi i secció censal (FloraCAT, iNaturalist, Pl@ntNet, Anthos i altres)", "mensual"),
    "habitatge": ("Generalitat: habitatges iniciats i acabats, HPO, cèdules, impost de pisos buits i mapa urbanístic", "anual/trimestral"),
}

# Calendario (datos.yml). Cada fuente va en un grupo según cada cuánto publica el organismo:
#   diari     cada día, 06:17 UTC
#   inici_mes días 2-8 de cada mes, 07:41 UTC: las mensuales ligeras que publican a primeros (paro, afiliación...),
#             para tener el dato del mes en cuanto sale (también van en el grupo setmanal)
#   setmanal  cada lunes, 03:23 UTC: todas las que publican cada semana, mes o trimestre (todo lo que no es
#             diari ni mensual; una fuente nueva cae aquí si no se pone en otro grupo)
#   mensual   día 15 de cada mes, 02:47 UTC: anuales, fijas y por edición (un año nuevo entra como mucho un mes tarde)
#             y el mercado de trabajo de Xifra (trimestral y muy lento)
# Los minutos no son en punto porque GitHub retrasa horas las ejecuciones programadas a las en punto.
DIARI = ["carburants"]
INICI_MES = ["conjuntura", "afiliacio", "dgt", "transferencias", "aena", "imv", "pensions", "banca", "llistes_espera",
             "policia", "emergencies", "interior", "cgpj", "demografia", "comparativa"]
MENSUAL = ["territorio", "geometria", "ine", "xifra", "catastro", "referencies", "emex", "educacio", "nacionalitat",
           "universitaris", "mapaelectoral", "vehicles", "aeat", "anuari_aeat", "padro", "pressupostos", "tributs",
           "condemnats", "comerc", "cadastre", "emq", "cultura", "zqa", "culte", "urbans", "insolacio", "inundacio",
           "risc_incendi", "soroll", "aigua", "liquidacions", "ine_cens", "gbif", "eurostat", "hospitals", "sinistralitat",
           "xifra_treball", "antifrau", "aeat_vivienda", "centres_es", "estudis_cens", "sidamun", "colegiats", "rcp"]  # trimestral, pero tarda de 30 min a 2 h: basta con mirar una vez al mes


def grup(g: str) -> list[str]:
    if g == "diari":
        return DIARI
    if g == "inici_mes":
        return INICI_MES
    if g == "mensual":
        return MENSUAL
    if g == "setmanal":
        return [n for n in TODAS if n not in MENSUAL and n not in DIARI]
    raise SystemExit(f"grupo desconocido: {g} (diari, inici_mes, setmanal, mensual)")


def ara() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mides() -> dict[str, int]:
    return {str(p.relative_to(RAIZ)): p.stat().st_size for p in PROC.rglob("*") if p.is_file()} if PROC.exists() else {}


def en_git(ruta: str) -> bool:
    r = subprocess.run(["git", "ls-files", "--error-unmatch", ruta], cwd=RAIZ, capture_output=True)
    return r.returncode == 0


def protegeix(abans: dict[str, int]) -> list[str]:
    """Restaura de git los ficheros que han desaparecido o se han quedado a menos de la mitad."""
    if os.environ.get("PERMETRE_REDUCCIO") == "1":
        return []
    despres, restaurats = mides(), []
    for ruta, mida in abans.items():
        nova = despres.get(ruta)
        if mida < 2048 or ruta.endswith(".txt") or (nova is not None and nova >= mida / 2):
            continue
        if not en_git(ruta):
            continue
        r = subprocess.run(["git", "checkout", "HEAD", "--", ruta], cwd=RAIZ, capture_output=True, text=True)
        if r.returncode == 0:
            restaurats.append(f"{ruta}: {mida // 1024} KB -> {'esborrat' if nova is None else f'{nova // 1024} KB'}, restaurat")
    return restaurats


def llegeix_estat() -> dict:
    try:
        return json.loads(F_JSON.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def llindar(n: str) -> int:
    """Ejecuciones seguidas con fallo antes de avisar: un corte de un día del organismo no es un problema."""
    if n in DIARI:
        return 3
    if n in MENSUAL:
        return 1  # solo se ejecutan una vez al mes
    return 2


def problemes(estat: dict) -> list[str]:
    """Una línea por fuente con problemas. El texto no cambia mientras dura el mismo problema (fecha de inicio,
    no del último intento), para que la issue no reciba un comentario nuevo en cada ejecución."""
    avui = dt.datetime.now(dt.timezone.utc)
    res = []
    for n in TODAS:
        e = estat.get(n)
        if not e:
            continue  # fuente nueva que aún no le ha tocado según el calendario (las que se quedan sin tiempo sí constan)
        nom = FONTS.get(n, (n,))[0]
        ok = e.get("ok")
        caduca = DIES_CADUCAT_MENSUAL if n in MENSUAL else DIES_CADUCAT
        vell = not ok or (avui - dt.datetime.fromisoformat(ok.replace("Z", "+00:00"))).days > caduca
        if e["estat"] in ("avís", "error") and e.get("falla", 1) >= llindar(n):
            res.append(f"- **{n}** ({nom}): falla des del {(e.get('falla_des') or e['intent'])[:10]}")
        elif vell:
            res.append(f"- **{n}** ({nom}): " + (f"última descàrrega correcta el {ok[:10]}" if ok else "cap descàrrega correcta registrada"))
    return res


def escriu_md(estat: dict, blocs: list[str]) -> None:
    files = ["| Font | Estat | Última descàrrega correcta | Últim intent | Publica |", "|---|---|---|---|---|"]
    for n in TODAS:
        e = estat.get(n, {})
        nom, freq = FONTS.get(n, (n, ""))
        files.append(f"| {n} — {nom} | {e.get('estat', '—')} | {(e.get('ok') or '—')[:16].replace('T', ' ')} | "
                     f"{(e.get('intent') or '—')[:16].replace('T', ' ')} | {freq} |")
    text = [f"# Estado de las fuentes\n\nÚltima ejecución: {ara()[:16].replace('T', ' ')} UTC\n", "\n".join(files) + "\n",
            "## Detalle de la última ejecución\n", *blocs]
    F_MD.write_text("\n".join(text), encoding="utf-8")


class TempsEsgotat(BaseException):  # no Exception: que los «except Exception» de las fuentes no lo traguen
    pass


def _alarma(signum, frame):  # noqa: ARG001
    raise TempsEsgotat("la fuente ha superado su tiempo máximo y se ha cortado")


def desa(estat: dict) -> None:
    F_JSON.parent.mkdir(exist_ok=True)
    F_JSON.write_text(json.dumps({k: estat[k] for k in sorted(estat)}, ensure_ascii=False, indent=1), encoding="utf-8")


def main(nombres: list[str]) -> int:
    nombres = nombres or TODAS
    # Las largas al final, en el orden de LLARGUES
    nombres = [n for n in nombres if n not in LLARGUES] + [n for n in LLARGUES if n in nombres]
    lim = os.environ.get("LIMIT_TOTAL_MIN")
    fi_total = time.time() + 60 * float(lim) if lim else None
    signal.signal(signal.SIGALRM, _alarma)
    estat = llegeix_estat()
    blocs, errors, saltades = [], 0, []
    # Lo que ha cambiado desde la última ejecución fuera de aquí (cargas manuales, PR con datos nuevos)
    try:
        fora = novetats.revisa_tot("manual")
        if fora:
            blocs.append("### Datos cambiados fuera del Action\n\n" + ", ".join(f["font"] for f in fora) + "\n")
    except Exception:  # noqa: BLE001 - el cintillo de novedades nunca debe parar la actualización
        traceback.print_exc()
    for i, n in enumerate(nombres):
        queda = (fi_total - time.time()) if fi_total else None
        if queda is not None and queda < 2 * MARGE_S:
            saltades = nombres[i:]
            break
        # Las largas paran solas (FONT_FI); las demás, como mucho LIMIT_FONT_MIN
        tope = None if queda is None else queda - MARGE_S
        if n not in LLARGUES:
            tope = 60 * LIMIT_FONT_MIN if tope is None else min(60 * LIMIT_FONT_MIN, tope)
        os.environ.pop("FONT_FI", None)
        if n in LLARGUES and queda is not None:
            # Reparte el tiempo que queda entre las largas que faltan; lo que no gaste una pasa a las siguientes
            pendents = len(nombres) - i
            os.environ["FONT_FI"] = str(time.time() + (queda - MARGE_S) / pendents - MARGE_S)
        t0, inici = time.time(), ara()
        abans = mides()
        marca = novetats.marca()
        if tope is not None:
            signal.alarm(max(60, int(tope)))
        try:
            res = str(importlib.import_module(f"fuentes.{n}").ejecutar())
            e = "avís" if "ERROR" in res else "ok"
        except BaseException as x:  # noqa: BLE001 - también TempsEsgotat
            if isinstance(x, KeyboardInterrupt):
                raise
            res, e = traceback.format_exc(limit=3), "error"
            errors += 1
        finally:
            signal.alarm(0)
        os.environ.pop("FONT_FI", None)
        restaurats = protegeix(abans)
        if restaurats:
            res += "\n\nFicheros restaurados (habrían perdido más de la mitad):\n" + "\n".join(restaurats)
            e = "error" if e == "error" else "avís"
        durada = round(time.time() - t0)
        try:
            nov = novetats.registra(n, marca)
            if nov:
                res += f"\n\nNovetat: {nov['tipus']}" + (f" ({nov.get('p_ant')} -> {nov['p']})" if nov.get("p_ant") else "")
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        prev = estat.get(n, {})
        # Fallos seguidos y desde cuándo (para avisar solo si se repite y con un texto estable)
        prev_falla = prev.get("falla", 1 if prev.get("estat") in ("avís", "error") else 0)
        falla = 0 if e == "ok" else prev_falla + 1
        falla_des = None if e == "ok" else ((prev.get("falla_des") or prev.get("intent")) if prev_falla else inici)
        estat[n] = {"estat": e, "intent": inici, "ok": inici if e == "ok" else prev.get("ok"),
                    "falla": falla, "falla_des": falla_des, "durada": durada, "resum": res[-1500:]}
        bloc = f"### {n}: {e} ({durada} s)\n\n```\n{res}\n```\n"
        print(bloc, flush=True)
        blocs.append(bloc)
        desa(estat)
    for n in saltades:
        # Que conste: una fuente nueva que se queda sin tiempo debe avisar (las que nunca constan no avisan)
        estat.setdefault(n, {"estat": "sense temps", "intent": ara(), "ok": None, "falla": 0, "falla_des": None,
                             "durada": 0, "resum": "sin tiempo en la ejecución"})
    if saltades:
        bloc = f"### Sin tiempo: no se han ejecutado {', '.join(saltades)} (irán en la próxima ejecución)\n"
        print(bloc, flush=True)
        blocs.append(bloc)
    desa(estat)
    escriu_md(estat, blocs)
    if os.environ.get("PROBLEMES_MD"):
        p = problemes(estat)
        pathlib.Path(os.environ["PROBLEMES_MD"]).write_text("\n".join(p), encoding="utf-8")
        print(f"{len(p)} problemas pendientes", flush=True)
    # Que falle una fuente ya se avisa en la issue; el Action solo falla si han fallado todas (red caída, etc.)
    ejecutadas = len(nombres) - len(saltades)
    return 1 if ejecutadas > 1 and errors == ejecutadas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--grup"]:
        args = grup(args[1]) + args[2:]
    sys.exit(main(args))
