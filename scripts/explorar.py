"""Prueba las URLs candidatas de cada fuente y guarda una muestra de la respuesta.

Se ejecuta en GitHub Actions (workflow explorar.yml). Escribe:
  exploracion/informe.md        tabla con estado HTTP, tipo y tamaño
  exploracion/muestras/<id>.*   primeros 150 KB de cada respuesta
"""
import os
import pathlib
import re
import time
import urllib.parse

import requests

SALIDA = pathlib.Path("exploracion")
MUESTRAS = SALIDA / "muestras"
LIMITE = 150_000
UA = {"User-Agent": "girona-dades/0.1 (+https://github.com/nachotronic/girona-dades)"}

SOCRATA = "https://analisi.transparenciacatalunya.cat/api/catalog/v1"
TERMINOS_SOCRATA = [
    "lloguer", "fiances", "compravendes habitatges", "habitatges d'ús turístic",
    "sol·licitants habitatge protecció oficial", "atur registrat municipis",
    "llistes d'espera", "estacions meteorològiques", "qualitat de l'aire",
    "residus municipals", "consum elèctric municipis", "centres educatius",
    "fets penals", "renda garantida", "establiments turístics",
]

CANDIDATAS = {}
# Coyuntura, segunda ronda (3)
IDC = "https://api.idescat.cat/taules/v2"
CANDIDATAS["idescat_afi_8703"] = f"{IDC}/afi/8603/8703?lang=ca"
CANDIDATAS["idescat_afi_8703_mun"] = f"{IDC}/afi/8603/8703/mun?lang=ca"
CANDIDATAS["idescat_afi_8703_data"] = f"{IDC}/afi/8603/8703/mun/data?lang=ca&MUN=170792"
CANDIDATAS["idescat_afi_8702_data"] = f"{IDC}/afi/8602/8702/mun/data?lang=ca&MUN=170792"
CANDIDATAS["idescat_afic_14995"] = f"{IDC}/afic/14995?lang=ca"
INE = "https://servicios.ine.es/wstempus/js/ES"
CANDIDATAS["ine_6295"] = f"{INE}/DATOS_TABLA/6295?nult=3"
CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
for t in ("52048", "53463", "53464", "52047", "59060"):
    CANDIDATAS[f"inecsv_{t}"] = CSV.format(t)
CANDIDATAS["aena_2026"] = "https://www.aena.es/es/estadisticas/informes-mensuales.html?anio=2026"

# Eleccions: resultats per mesa (Interior) i Parlament (Generalitat)
INTERIOR = "https://infoelectoral.interior.gob.es/estaticos/docxl/apliextr/"
ZIPS = {f"int_{t}{f}": f"{INTERIOR}{t}{f}_MESA.zip" for t, f in (
    ("02", "202307"), ("02", "201911"), ("04", "202305"), ("07", "202406"))}
CANDIDATAS_E = {}
SOC = "https://analisi.transparenciacatalunya.cat"
for d in ("ntc4-rnwr", "irrv-2mfc", "tgns-3xuy"):
    CANDIDATAS_E[f"pe_{d}_meta"] = f"{SOC}/api/views/{d}.json"
    CANDIDATAS_E[f"pe_{d}_mostra"] = f"{SOC}/resource/{d}.json?$limit=30"
CANDIDATAS_E["pe_tgns_tot"] = f"{SOC}/resource/tgns-3xuy.json?$limit=5000"

# Parque de vehículos por municipio (DGT): explora_parque() recorre las categorías de
# «DGT en cifras», entra en las fichas de parque/municipios y prueba sus descargas
DGT = "https://www.dgt.es"
DGTR = DGT + "/menusecundario/dgt-en-cifras/dgt-en-cifras-resultados/"
CANDIDATAS_E = {}
INICI_DGT = [DGTR + f"?categorias=/Tema/{t}/" + (f"&pagina={n}" if n > 1 else "") for t in ("Informacion-municipal", "Vehiculos") for n in (1, 2, 3)]

# Mapa urbanístic de Catalunya: serveis web i descàrrega
CANDIDATAS_E["muc_meta"] = f"{SOC}/api/views/magm-wuv7.json"
CANDIDATAS_E["muc_sect_meta"] = f"{SOC}/api/views/7u3t-vi7t.json"
CANDIDATAS_E["muc_qgtr_meta"] = f"{SOC}/api/views/qgtr-hfva.json"
for k, u in {"sig_wfs": "https://sig.gencat.cat/ows/PLANEJAMENT/wfs?service=WFS&request=GetCapabilities",
             "sig_wms": "https://sig.gencat.cat/ows/PLANEJAMENT/wms?service=WMS&request=GetCapabilities",
             "sig_wfs2": "https://sig.gencat.cat/ows/URBANISME/wfs?service=WFS&request=GetCapabilities",
             "ptop_wfs": "https://ptop.gencat.cat/geoserver/ows?service=WFS&request=GetCapabilities",
             "muc_robots": "https://territori.gencat.cat/robots.txt",
             "sig_robots": "https://sig.gencat.cat/robots.txt"}.items():
    CANDIDATAS_E[k] = u

# Población por provincia actual (INE)
CANDIDATAS_E = {}
for k in ("TABLAS_OPERACION/ECP", "TABLAS_OPERACION/22", "DATOS_TABLA/2852?nult=1", "DATOS_TABLA/56934?nult=1"):
    CANDIDATAS_E["ine_" + re.sub(r"\W", "_", k)] = "https://servicios.ine.es/wstempus/js/ES/" + k
STF = "https://sede.agenciatributaria.gob.es/static_files/Sede/Tema/Aduanas/Comercio_exterior/"


# Fuentes oficiales de datosclaros.es que faltan (2026-12-04)
CANDIDATAS_E = {}
EST = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
for k, q in {"nama_10r_3gdp": "geo=ES512&geo=ES51&geo=ES&geo=EU27_2020",
             "nama_10r_3gva": "geo=ES512", "nama_10r_3empers": "geo=ES512",
             "demo_r_pjanaggr3": "geo=ES512&sex=T", "demo_r_gind3": "geo=ES512",
             "demo_r_mwk3_t": "geo=ES512", "nama_10r_2hhinc": "geo=ES51",
             "tour_occ_nin3": "geo=ES512", "nama_10r_3gdp_all": "unit=PPS_EU27_2020_HAB&time=2022"}.items():
    CANDIDATAS_E["eurostat_" + k] = EST + k.replace("_all", "") + "?" + q
BDE = "https://www.bde.es/webbe/es/estadisticas/"
CANDIDATAS_E["bde_cap4"] = BDE + "otras-clasificaciones/publicaciones/boletin-estadistico/capitulo-4.html"
for t in ("be0428", "be0429", "be0430", "be0455", "be0449b"):
    CANDIDATAS_E["bde_" + t] = BDE + f"compartido/datos/csv/{t}.csv"
CANDIDATAS_E["ecb_euribor"] = "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.RT.MM.EURIBOR1YD_.HSTA?format=csvdata"
CANDIDATAS_E["igae_inversion"] = "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Paginas/isdistribucioninversion.aspx"
CANDIDATAS_E["datosgob_inversion"] = "https://datos.gob.es/apidata/catalog/dataset/e05250001-distribucion-territorial-de-la-inversion-del-estado-y-sus-organismos.json"
CANDIDATAS_E["mites_eat"] = "https://www.mites.gob.es/es/estadisticas/condiciones_trabajo_relac_laborales/EAT/welcome.htm"
CANDIDATAS_E["mites_anuario24"] = "https://www.mites.gob.es/es/estadisticas/anuarios/2024/index.htm"
CANDIDATAS_E["mites_series"] = "https://expinterweb.mites.gob.es/series/"
CANDIDATAS_E["segsocial_pensiones"] = "https://www.seg-social.es/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST23"
CANDIDATAS_E["opi_residentes"] = "https://www.inclusion.gob.es/web/opi/estadisticas/catalogo/residentes"
CANDIDATAS_E["sanidad_hospitales"] = "https://www.sanidad.gob.es/ciudadanos/prestaciones/centrosServiciosSNS/hospitales/home.htm"
CANDIDATAS_E["ree_cat"] = ("https://apidatos.ree.es/es/datos/generacion/estructura-generacion?start_date=2024-01-01T00:00"
                           "&end_date=2024-12-31T23:59&time_trunc=year&geo_trunc=electric_system&geo_limit=ccaa&geo_ids=9")
CANDIDATAS_E["kohesio_nuts"] = "https://kohesio.ec.europa.eu/en/data/nuts/latest"
CANDIDATAS_E["kohesio_api"] = "https://kohesio.ec.europa.eu/api/facet/eu/search/project?language=es&country=Q2&limit=5"
CANDIDATAS_E["serpavi"] = "https://www.mivau.gob.es/vivienda/alquila-bien-es-tu-derecho/serpavi"
CANDIDATAS_E["placsp_datos"] = "https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesContratante.aspx"
CANDIDATAS_E["boe_subastas"] = "https://subastas.boe.es/subastas_ava.php?campo%5B4%5D=SUBASTA.PROVINCIA&dato%5B4%5D=17&accion=Buscar"
CANDIDATAS_E["oecd_tl3"] = "https://sdmx.oecd.org/public/rest/data/OECD.CFE.EDS,DSD_REG_ECO@DF_GDP,/A.TL3.ES512...?format=csvfile"


# Segunda ronda (2026-12-04): inversión del Estado, SERPAVI, hospitales, pensiones, accidentes
CANDIDATAS_E = {}
IG = "https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/"
for a in (2021, 2022, 2023, 2024, 2025):
    CANDIDATAS_E[f"igae_{a}"] = IG + f"Paginas/isdistribucioninversion{a}.aspx"
CANDIDATAS_E["igae_xlsx_2022s1"] = IG + "Documents/DISTRIBUCI%c3%93N%20TERRITORIAL%20DE%20LA%20INVERSI%c3%93N%20PRIMER%20SEMESTRE%202022%20%28EXCEL%29.xlsx"
CANDIDATAS_E["serpavi_cat"] = "https://datos.gob.es/apidata/catalog/dataset/e05233601-referencia-del-precio-del-alquiler-de-vivienda.json"
CANDIDATAS_E["cnh_home"] = "https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/home.htm"
CANDIDATAS_E["ss_est24"] = "https://www.seg-social.es/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST23/EST24"
CANDIDATAS_E["mites_http"] = "http://www.mites.gob.es/es/estadisticas/condiciones_trabajo_relac_laborales/EAT/welcome.htm"
CANDIDATAS_E["socrata_accidents"] = "https://api.us.socrata.com/api/catalog/v1?domains=analisi.transparenciacatalunya.cat&q=accidents%20de%20treball&limit=20"
CANDIDATAS_E["bde_be0428_full"] = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/be0428.csv"

# Tercera ronda: pensiones por provincia (Seguridad Social) y Catálogo Nacional de Hospitales
CANDIDATAS_E = {}
SSW = "https://www.seg-social.es/wps/wcm/connect/wss/"
for k, u in {"ss_edpr": "88c183bb-80a1-420a-add2-093c06cc65a5/EDPR202611.xlsx", "ss_trpr": "7c80b6ff-9a04-439b-af3a-8ae5858456d3/TRPR202611.xlsx",
             "ss_s": "85c56f05-1d11-4a4b-974f-14c4e5386427/S202611.xlsx", "ss_reg": "d6861a1d-a8ae-4791-b054-59a84eb6d250/REG202611.xlsx"}.items():
    CANDIDATAS_E[k + ".zip"] = None
    CANDIDATAS_E.pop(k + ".zip")
    CANDIDATAS_E[k] = SSW + u + "?MOD=AJPERES"
CANDIDATAS_E["cnh_xlsx"] = "https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/docs/CNH_2025.xlsx"

# Cuarta ronda: hospitales años anteriores y accidentes de trabajo
CANDIDATAS_E = {}
CNH = "https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/ofertaRecursos/hospitales/"
CANDIDATAS_E["cnh_anteriores"] = CNH + "aniosAnteriores.htm"
for a in (2015, 2020, 2024):
    CANDIDATAS_E[f"cnh_{a}"] = CNH + f"docs/CNH_{a}.xlsx"
for k, u in {"eat_c_https": "https://www.mites.gob.es/estadisticas/eat/eat24/TABLAS%20ESTADISTICAS/ATR_2024_C.pdf",
             "eat_c_http": "http://www.mites.gob.es/estadisticas/eat/eat24/TABLAS%20ESTADISTICAS/ATR_2024_C.pdf",
             "eat_anuario_http": "http://www.mites.gob.es/ficheros/ministerio/estadisticas/anuarios/2024/ATR/ATR.pdf",
             "eat_xlsx_http": "http://www.mites.gob.es/ficheros/ministerio/estadisticas/anuarios/2024/ATR/ATR.xlsx",
             "socrata_sinistralitat": "https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=accidents%20treball&limit=30",
             "socrata_sinistralitat2": "https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=sinistralitat&limit=30",
             "gencat_sinistralitat": "https://treball.gencat.cat/ca/ambits/seguretat_salut_laboral/estadistiques/",
             "idescat_sinistralitat": "https://www.idescat.cat/indicadors/?id=aec&n=15420"}.items():
    CANDIDATAS_E[k] = u

# Quinta ronda: accidentes de trabajo en el Anuario de Idescat
CANDIDATAS_E = {}
for n in (14931, 15240, 15905, 15881):
    CANDIDATAS_E[f"idescat_aec_{n}"] = f"https://www.idescat.cat/indicadors/?id=aec&m=i&n={n}"
CANDIDATAS_E["idescat_taules"] = "https://api.idescat.cat/taules/v2?lang=ca"
CANDIDATAS_E["idescat_paae_sinistralitat"] = "https://idescat.cat/paae/2024/040308"


# Cómo va España (2026-12-04): deuda de las CCAA (Banco de España, capítulo 13) y listas de espera SISLE (Sanidad)
CANDIDATAS_E = {}
BE = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/"
for n in range(1301, 1321):
    CANDIDATAS_E[f"be{n}"] = f"{BE}be{n}.csv"
CANDIDATAS_E["bde_cap13"] = "https://www.bde.es/webbe/es/estadisticas/otras-clasificaciones/publicaciones/boletin-estadistico/capitulo-13.html"
CANDIDATAS_E["sisle_web"] = "https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/listaEspera.htm"
CANDIDATAS_E = {}
SAN = "https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/"
CANDIDATAS_E["sisle_ccaa_pdf"] = SAN + "docs/Datos_ccaa_jun2026_.pdf"
CANDIDATAS_E["sisle_inf_ccaa"] = SAN + "listaEsperaInfCCAA.htm"
CANDIDATAS_E["sisle_ant_ccaa"] = SAN + "ListaEsperaInfAntCCAA.htm"
CANDIDATAS_E["sisle_listas"] = "https://listas.msssi.es"

# Ronda: formulario de subastas del BOE y PLACSP
CANDIDATAS_E = {}
CANDIDATAS_E["boe_form"] = "https://subastas.boe.es/subastas_ava.php"
CANDIDATAS_E["boe_reg"] = "https://subastas.boe.es/reg/subastas_ava.php"
CANDIDATAS_E["placsp_sindicacion"] = "https://contrataciondelsectorpublico.gob.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom"
CANDIDATAS_E["placsp_datosabiertos"] = "https://www.hacienda.gob.es/es-ES/GobiernoAbierto/Datos%20Abiertos/Paginas/LicitacionesContratante.aspx"

# Ronda: búsqueda de subastas del BOE en Girona (GET con todos los campos del formulario)
CANDIDATAS_E = {}
CANDIDATAS_E["boe_gi_todas"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=&dato%5B17%5D%5B1%5D=&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["boe_gi_fs"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=FS&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=&dato%5B17%5D%5B1%5D=&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["boe_gi_ej"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=EJ&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=&dato%5B17%5D%5B1%5D=&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'

# Ronda: subastas de Girona por mes (fechas recientes y vehículos)
CANDIDATAS_E = {}
CANDIDATAS_E["sub_i_202611"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=I&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=2026-11-01&dato%5B17%5D%5B1%5D=2026-11-30&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["sub_i_202512"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=I&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=2025-12-01&dato%5B17%5D%5B1%5D=2025-12-31&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["sub_i_202510"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=I&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=2025-10-01&dato%5B17%5D%5B1%5D=2025-10-31&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["sub_v_202401"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=V&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=2024-01-01&dato%5B17%5D%5B1%5D=2024-01-31&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'
CANDIDATAS_E["sub_i_202412"] = 'https://subastas.boe.es/subastas_ava.php?campo%5B0%5D=SUBASTA.ORIGEN&dato%5B0%5D=&campo%5B1%5D=SUBASTA.AUTORIDAD&dato%5B1%5D=&campo%5B2%5D=SUBASTA.ESTADO.CODIGO&dato%5B2%5D=&campo%5B3%5D=BIEN.TIPO&dato%5B3%5D=I&dato%5B4%5D=&campo%5B5%5D=BIEN.DIRECCION&dato%5B5%5D=&campo%5B6%5D=BIEN.CODPOSTAL&dato%5B6%5D=&campo%5B7%5D=BIEN.LOCALIDAD&dato%5B7%5D=&campo%5B8%5D=BIEN.COD_PROVINCIA&dato%5B8%5D=17&campo%5B9%5D=SUBASTA.POSTURA_MINIMA_MINIMA_LOTES&dato%5B9%5D=&campo%5B10%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_1&dato%5B10%5D=&campo%5B11%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_2&dato%5B11%5D=&campo%5B12%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_3&dato%5B12%5D=&campo%5B13%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_4&dato%5B13%5D=&campo%5B14%5D=SUBASTA.NUM_CUENTA_EXPEDIENTE_5&dato%5B14%5D=&campo%5B15%5D=SUBASTA.ID_SUBASTA_BUSCAR&dato%5B15%5D=&campo%5B16%5D=SUBASTA.ACREEDORES&dato%5B16%5D=&campo%5B17%5D=SUBASTA.FECHA_FIN&dato%5B17%5D%5B0%5D=2024-12-01&dato%5B17%5D%5B1%5D=2024-12-31&campo%5B18%5D=SUBASTA.FECHA_INICIO&dato%5B18%5D%5B0%5D=&dato%5B18%5D%5B1%5D=&page_hits=500&sort_field%5B0%5D=SUBASTA.FECHA_FIN&sort_order%5B0%5D=desc&accion=Buscar'

def explora_territoriales(filas: list) -> None:
    import io, zipfile, collections
    from pypdf import PdfReader
    for k in ("pdf_mens", "pdf_anual"):
        f = MUESTRAS / f"{k}.txt"
        try:
            r = requests.get(CANDIDATAS_E[k], headers=UA, timeout=120)
            f.write_text("\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r.content)).pages), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            filas.append(f"| {k} pdf | error | {e} | | |")
    out = []
    for rango in ("24", "38", "43", "49", "67", "71", "83", "85", "92", "99"):
        url = STF + f"historicas_anuales/territoriales_anuales/tr24an{rango}.zip"
        try:
            z = zipfile.ZipFile(io.BytesIO(requests.get(url, headers=UA, timeout=300).content))
        except Exception as e:  # noqa: BLE001
            filas.append(f"| tr24an{rango} | error | {e} | | |"); continue
        for n in z.namelist():
            lineas = z.read(n).decode("latin-1").splitlines()
            cab = lineas[0]
            cnt = collections.Counter(); val = collections.Counter(); g = []
            for l in lineas[1:]:
                try:
                    v = int(l[-16:-3])
                except ValueError:
                    v = -1
                clave = (l[3:4], l[5:7].strip() and "AD", l[8:10] if l[8:10].strip() else "--", l[-2:] == "17")
                cnt[clave] += 1; val[clave] += v
                if (l[8:10] == "17") and len(g) < 40:
                    g.append(l)
            muestra = [lineas[i] for i in range(1, len(lineas), max(1, len(lineas) // 40))]
            gi = collections.Counter(); gv = collections.Counter()
            for c, v in val.items():
                if c[2] == "17":
                    gi[("PR17", c[0])] += v
                if c[3]:
                    gv[("DF17", c[0])] += v
            out.append(f"== {n} lineas={len(lineas)} cab={cab!r}")
            out.append("ejemplo largo: " + repr(lineas[1]) + f" len={len(lineas[1])}")
            out += ["muestra:"] + muestra
            out.append(f"girona PR: {dict(gi)} DF: {dict(gv)}")
            prov = collections.Counter()
            for c, v in val.items():
                prov[(c[0], c[2])] += v
            out.append("por PR: " + str(sorted(prov.items(), key=lambda x: -x[1])[:25]))
            out.append("-- con 17 --"); out += g
    (MUESTRAS / "TERRITORIALES.txt").write_text("\n".join(out), encoding="utf-8")

PAT_ENLACES = re.compile(r'href="([^"]+)"', re.I)
CLAVES_ENLACE = re.compile(r"export|exterior|comex|cex|provinc|descarga|\.zip|\.xls|\.csv", re.I)


def explora_zipsae(filas: list) -> None:
    out = []
    for f in sorted(MUESTRAS.glob("ae_*.html")):
        t = f.read_text("utf-8", "ignore")
        enl = sorted(set(e for e in PAT_ENLACES.findall(t) if ".zip" in e or "comercio-exterior/" in e))
        out.append(f"== {f.name}\n" + "\n".join(enl))
    (MUESTRAS / "ZIPS_AE.txt").write_text("\n".join(out), encoding="utf-8")

def explora_enlaces(filas: list) -> None:
    """Saca de cada página guardada los enlaces que parecen de comercio exterior."""
    out = []
    for f in sorted(MUESTRAS.glob("*")):
        if f.suffix not in (".html", ".txt", ".json"):
            continue
        t = f.read_text("utf-8", "ignore")
        enl = sorted({e for e in PAT_ENLACES.findall(t) if CLAVES_ENLACE.search(e)})
        out.append(f"== {f.name}\n" + "\n".join(enl[:200]))
    (MUESTRAS / "ENLACES.txt").write_text("\n".join(out), encoding="utf-8")


def explora_ficheros(filas: list) -> None:
    """Baja el primer fichero (zip/xlsx/csv) enlazado en cada página de la AEAT y guarda su cabecera."""
    import io, zipfile
    for f in sorted(MUESTRAS.glob("aeat_*.html")):
        t = f.read_text("utf-8", "ignore")
        enl = [e for e in PAT_ENLACES.findall(t) if re.search(r"\.(zip|xlsx?|csv|txt|gz)$", e, re.I)]
        (MUESTRAS / f"{f.stem}_FICHEROS.txt").write_text("\n".join(enl), encoding="utf-8")
        for e in enl[:2]:
            url = urllib.parse.urljoin("https://sede.agenciatributaria.gob.es/", e)
            try:
                r = requests.get(url, headers=UA, timeout=300)
                filas.append(f"| fich {f.stem} | {r.status_code} | {r.headers.get('content-type','')} | {len(r.content)} | {url} |")
                nom = MUESTRAS / f"{f.stem}__{pathlib.Path(e).name}.txt"
                if url.lower().endswith(".zip"):
                    z = zipfile.ZipFile(io.BytesIO(r.content)); txt = []
                    for n in z.namelist()[:6]:
                        with z.open(n) as fz:
                            txt.append(f"== {n} ({z.getinfo(n).file_size} bytes)")
                            datos = fz.read(3_000_000).decode("latin-1").splitlines()
                            txt += datos[:30] + ["--- 17/Girona ---"] + [l for l in datos if "Girona" in l or ";17;" in l or "|17|" in l][:60]
                    nom.write_text("\n".join(txt), encoding="utf-8")
                elif url.lower().endswith((".xlsx", ".xls")):
                    (MUESTRAS / f"{f.stem}__{pathlib.Path(e).name}").write_bytes(r.content[:8_000_000])
                else:
                    nom.write_text(r.content[:200_000].decode("latin-1"), encoding="utf-8")
            except Exception as ex:  # noqa: BLE001
                filas.append(f"| fich {f.stem} | error | {str(ex)[:80]} | | {url} |")

def explora_idescat(filas: list) -> None:
    """Recorre el catálogo de tablas de Idescat buscando comercio exterior."""
    import json
    try:
        cat = requests.get(f"{IDC}?lang=ca", headers=UA, timeout=60).json()
    except Exception as e:  # noqa: BLE001
        filas.append(f"| idescat_walk | error | {e} | | |"); return
    txt = json.dumps(cat, ensure_ascii=False)
    ids = sorted(set(re.findall(r'taules/v2/([a-z0-9]+)\?', txt)))
    lines = [f"stats: {ids}"]
    for st in ids:
        try:
            r = requests.get(f"{IDC}/{st}?lang=ca", headers=UA, timeout=60)
            t = r.text
        except Exception:  # noqa: BLE001
            continue
        if re.search(r"xport|xterior|comer", t, re.I):
            lines.append(f"=== {st}\n{t[:20000]}")
            for nodo in sorted(set(re.findall(rf'taules/v2/{st}/(\d+)\?', t)))[:20]:
                try:
                    t2 = requests.get(f"{IDC}/{st}/{nodo}?lang=ca", headers=UA, timeout=60).text
                    lines.append(f"--- {st}/{nodo}\n{t2[:6000]}")
                except Exception:  # noqa: BLE001
                    pass
        time.sleep(0.3)
    (MUESTRAS / "IDESCAT_WALK.txt").write_text("\n".join(lines), encoding="utf-8")


def explora_parque(filas: list) -> None:
    import re
    vistos, fitxers = set(), []
    pendientes = [(f"dgt_cat{k}", u) for k, u in enumerate(INICI_DGT)]
    n = 0
    while pendientes and n < 60:
        clave, url = pendientes.pop(0)
        if url in vistos:
            continue
        vistos.add(url)
        try:
            r = requests.get(url, headers=UA, timeout=180)
            n += 1
        except Exception as e:  # noqa: BLE001
            filas.append(f"| {clave} | error | {type(e).__name__} | | {url} |")
            continue
        tipo = r.headers.get("content-type", "")
        filas.append(f"| {clave} | {r.status_code} | {tipo.split(';')[0]} | {len(r.content)} | {r.url} |")
        if "html" not in tipo:
            ext = url.rsplit(".", 1)[-1][:5].lower()
            (MUESTRAS / f"{clave}.{ext}").write_bytes(r.content[:8_000_000])
            continue
        (MUESTRAS / f"{clave}.html").write_bytes(r.content[:400_000])
        for href in sorted(set(re.findall(r'href="([^"#]+)"', r.text))):
            absu = urllib.parse.urljoin(r.url, href.replace("&amp;", "&"))
            low = absu.lower()
            if "dgt.es" not in low or absu in vistos:
                continue
            clau = ("parque", "municip", "censo", "matraba", "microdato")
            if "dgt-en-cifras-detalle" in low and any(k in low for k in clau):
                pendientes.insert(0, (f"dgt_d{len(vistos):02d}", absu))
            elif low.endswith((".xlsx", ".xls", ".zip", ".csv")) and any(k in low for k in clau + ("parq", "vehic")):
                fitxers.append(absu)
                if sum(1 for f in fitxers if f.rsplit(".", 1)[-1] == absu.rsplit(".", 1)[-1]) <= 6:
                    pendientes.append((f"dgt_f{len(fitxers):02d}", absu))
        time.sleep(1)
    (MUESTRAS / "dgt_enllacos.txt").write_text("\n".join(sorted(vistos)) + "\n\n--- fitxers ---\n" + "\n".join(fitxers), encoding="utf-8")


def explora_zips(filas: list) -> None:
    import io, zipfile
    for clave, url in ZIPS.items():
        try:
            r = requests.get(url, headers=UA, timeout=300)
            filas.append(f"| {clave} | {r.status_code} | {r.headers.get('content-type','')} | {len(r.content)} | {r.url} |")
            if r.status_code != 200:
                continue
            z = zipfile.ZipFile(io.BytesIO(r.content))
            info = []
            for n in z.namelist():
                datos = z.read(n)
                info.append(f"{n}\t{len(datos)}")
                lineas = datos.decode("latin-1").splitlines()
                gir = [l for l in lineas if "17" in l[9:20]][:300]
                (MUESTRAS / f"{clave}_{n}.txt").write_text("\n".join(lineas[:40] + ["--- 17 ---"] + gir), encoding="utf-8")
            (MUESTRAS / f"{clave}_LISTA.txt").write_text("\n".join(info), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            filas.append(f"| {clave} | error | {type(e).__name__}: {str(e)[:80]} | | {url} |")


def extension(tipo: str) -> str:
    tipo = tipo.lower()
    for clave, ext in (("excel", "xls"), ("json", "json"), ("xml", "xml"), ("html", "html"), ("csv", "csv")):
        if clave in tipo:
            return ext
    return "txt"


def prova_comparativa() -> None:
    """Ejecuta la parte de fuentes/comparativa.py que no llega desde fuera de GitHub (BdE y Sanidad)."""
    import csv, sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    from fuentes import comparativa
    d = SALIDA / "comparativa"
    d.mkdir(parents=True, exist_ok=True)
    try:
        b = comparativa._bde()
        with open(d / "bde.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["serie", "zona", "trimestre", "valor"]); w.writerows(b)
    except Exception as e:  # noqa: BLE001
        (d / "bde_error.txt").write_text(repr(e))
    s, err = comparativa._sisle()
    with open(d / "sisle.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["serie", "zona", "periodo", "valor"]); w.writerows(s)
    (d / "sisle_log.txt").write_text("\n".join(err) + f"\n{len(s)} filas, {len({x[2] for x in s})} semestres\n")


def main() -> None:
    MUESTRAS.mkdir(parents=True, exist_ok=True)
    if os.environ.get("NOMES_COMPARATIVA"):
        prova_comparativa()
        return
    filas = ["| id | estado | tipo | tamaño | url final |", "| --- | --- | --- | --- | --- |"]
    for clave, url in CANDIDATAS_E.items():
        try:
            if url.endswith(".zip"):
                import io, zipfile
                r = requests.get(url, headers=UA, timeout=300)
                z = zipfile.ZipFile(io.BytesIO(r.content))
                txt = []
                for n in z.namelist():
                    with z.open(n) as fz:
                        txt.append(f"== {n} ({z.getinfo(n).file_size} bytes)")
                        for _ in range(25):
                            txt.append(fz.readline().decode("latin-1").rstrip("\r\n"))
                (MUESTRAS / f"{clave}.txt").write_text("\n".join(txt), encoding="utf-8")
                filas.append(f"| {clave} | {r.status_code} | zip | {len(r.content)} | {url} |")
                continue
            r = requests.get(url, headers=UA, timeout=120, stream=True)
            contenido = r.raw.read(LIMITE * 20 if clave.startswith(("ine_", "idescat_", "socrata_", "aena_", "dgt_", "ss_", "cnh_", "sisle_")) else LIMITE, decode_content=True)
            tipo = r.headers.get("content-type", "")
            (MUESTRAS / f"{clave}.{extension(tipo)}").write_bytes(contenido)
            filas.append(f"| {clave} | {r.status_code} | {tipo.split(';')[0]} | {r.headers.get('content-length', len(contenido))} | {r.url} |")
        except Exception as e:  # noqa: BLE001 - queremos registrar cualquier fallo
            filas.append(f"| {clave} | error | {type(e).__name__}: {str(e)[:80]} | | {url} |")
        time.sleep(1)
    (SALIDA / "informe.md").write_text("# Exploración de fuentes\n\n" + "\n".join(filas) + "\n", encoding="utf-8")
    print("\n".join(filas))


if __name__ == "__main__":
    main()
