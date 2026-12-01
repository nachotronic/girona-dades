| id | estado | tipo | bytes | url |
|---|---|---|---|---|
| eea_noise | ERR | SSLError: HTTPSConnectionPool(host='noise.discomap.eea.europa.eu', port=443): Max retries exceeded with url: /arcgis/rest/services | | https://noise.discomap.eea.europa.eu/arcgis/rest/services/Noise?f=pjson |
| eea_root | ERR | SSLError: HTTPSConnectionPool(host='noise.discomap.eea.europa.eu', port=443): Max retries exceeded with url: /arcgis/rest/services | | https://noise.discomap.eea.europa.eu/arcgis/rest/services?f=pjson |
| eea_trial | ERR | SSLError: HTTPSConnectionPool(host='trial.discomap.eea.europa.eu', port=443): Max retries exceeded with url: /arcgis/rest/services | | https://trial.discomap.eea.europa.eu/arcgis/rest/services/noise?f=pjson |
| eea_trial_rl | ERR | SSLError: HTTPSConnectionPool(host='trial.discomap.eea.europa.eu', port=443): Max retries exceeded with url: /arcgis/rest/services | | https://trial.discomap.eea.europa.eu/arcgis/rest/services/noise/Noise_Contours_Roads_Lden/MapServer/layers?f=pjson |
| disco_tabs | 503 | text/html | 187379 | https://discodata.eea.europa.eu/sql?query=SELECT%20TABLE_CATALOG%2CTABLE_SCHEMA%2CTABLE_NAME%20FROM%20%5BNoiseData%5D.INFORMATION_SCHEMA.TABLES&p=1&nrOfHits=500 |
| disco_dbs | 503 | text/html | 187379 | https://discodata.eea.europa.eu/sql?query=SELECT%20name%20FROM%20sys.databases&p=1&nrOfHits=500 |
| miteco_ws_wfs | 200 | application/xml | 339657 | https://gis.miteco.gob.es/geoserver/evaluacionambiental/wfs?service=WFS&request=GetCapabilities |
| miteco_lden_wfs | 200 | application/xml | 103444 | https://gis.miteco.gob.es/geoserver/evaluacionambiental/mer_carretera_lden/wfs?service=WFS&request=GetCapabilities |
| miteco_lden_wms | 200 | text/xml | 12281 | https://gis.miteco.gob.es/geoserver/evaluacionambiental/mer_carretera_lden/wms?request=getcapabilities&service=wms |
| miteco_ows | 200 | application/xml | 1229652 | https://gis.miteco.gob.es/geoserver/ows?service=WFS&request=GetCapabilities |
| miteco_info_lden | 200 | application/pdf | 447760 | https://gis.miteco.gob.es/descargas/info/Ruido_MER_Lden.pdf |
| miteco_dl | 200 | text/html; charset=utf-8 | 3403 | https://gis.miteco.gob.es/descargas/app/DescargaFichero?f=mer-carreteras_lden.zip |
| miteco_mer_page | 200 | text/html; charset=UTF-8 | 159329 | https://www.miteco.gob.es/es/cartografia-y-sig/ide/descargas/calidad-y-evaluacion-ambiental/mer.html |
| sica_home | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: / (Caused by SSLError(SSLCertVeri | | https://sicaweb.cedex.es/ |
| sica_mapas | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /mapas-fase4.php (Caused by SSLEr | | https://sicaweb.cedex.es/mapas-fase4.php |
| sica_docs4 | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /docs/mapas/fase4/ (Caused by SSL | | https://sicaweb.cedex.es/docs/mapas/fase4/ |
| sica_ag | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /docs/mapas/fase4/aglomeracion/Ag | | https://sicaweb.cedex.es/docs/mapas/fase4/aglomeracion/Aglomeraci%c3%b3%20del%20Giron%c3%a8s/ |
| sica_dgi | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /docs/mapas/fase4/carretera/Carre | | https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/ |
| sica_memo_dgi | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /docs/mapas/fase4/carretera/Carre | | https://sicaweb.cedex.es/docs/mapas/fase4/carretera/Carreteras%20Diputaci%c3%b3n%20de%20Girona/C_DGI_17_Memoria.pdf |
| sica_memo_age | ERR | SSLError: HTTPSConnectionPool(host='sicaweb.cedex.es', port=443): Max retries exceeded with url: /docs/mapas/fase4/carretera/RCE%2 | | https://sicaweb.cedex.es/docs/mapas/fase4/carretera/RCE%20sin%20peaje%20al%20usuario%20en%20Girona/C_AGE_17_Memoria.pdf |
| gc_soroll_wms | 404 | text/html;charset=utf-8 | 683 | https://sig.gencat.cat/ows/SOROLL/wms?service=WMS&request=GetCapabilities |
| gc_soroll_wfs | 404 | text/html;charset=utf-8 | 682 | https://sig.gencat.cat/ows/SOROLL/wfs?service=WFS&request=GetCapabilities |
| gc_cap_wms | 404 | text/html;charset=utf-8 | 682 | https://sig.gencat.cat/ows/CAPACITAT_ACUSTICA/wms?service=WMS&request=GetCapabilities |
| gc_acust_wfs | 404 | text/html;charset=utf-8 | 682 | https://sig.gencat.cat/ows/ACUSTICA/wfs?service=WFS&request=GetCapabilities |
| gc_atmos_wfs | 200 | application/xml | 199212 | https://sig.gencat.cat/ows/ATMOSFERA/wfs?service=WFS&request=GetCapabilities |
| gc_ows_root | 404 | text/html; charset=UTF-8 | 679 | https://sig.gencat.cat/geoserver7/index.html |
| gc_visors | 404 | text/html;charset=ISO-8859-1 | 425 | https://sig.gencat.cat/visors/ |
| gc_mediamb_soroll | 200 | text/html;charset=UTF-8 | 399809 | https://mediambient.gencat.cat/ca/05_ambits_dactuacio/atmosfera/contaminacio_acustica/ |
| gc_repo_318 | 200 | text/html; charset=utf-8 | 6920 | https://mediambient.repositori.gencat.cat/handle/20.500.14343/318 |
| gc_repo_287 | 200 | text/html; charset=utf-8 | 7011 | https://mediambient.repositori.gencat.cat/handle/20.500.14343/287 |
| gc_repo_273 | 200 | text/html; charset=utf-8 | 2014 | https://mediambient.repositori.gencat.cat/handle/20.500.14343/273 |
| girona_mes3 | 200 | application/pdf | 3415821 | https://web.girona.cat/documents/20147/280355/Memoria-mapa-estrategic-soroll-Fase+3.pdf |
| socrata_soroll | 200 | application/json;charset=utf-8 | 7614 | https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=soroll&limit=50 |
| socrata_acustica | 200 | application/json;charset=utf-8 | 57933 | https://analisi.transparenciacatalunya.cat/api/catalog/v1?q=acustica&limit=50 |
| dadesobertes_girona | 200 | text/html; charset=utf-8 | 6408 | https://www.girona.cat/opendata/?q=soroll |
| datosgob_ruido | 200 | application/json | 196867 | https://datos.gob.es/apidata/catalog/dataset/title/ruido?_pageSize=50 |
| datosgob_soroll | 200 | application/json | 238448 | https://datos.gob.es/apidata/catalog/dataset/title/soroll?_pageSize=50 |
