# Girona en xifres

Web de datos abiertos sobre la provincia de Girona: vivienda, renta, población, empleo, salud y finanzas municipales, por municipio y sección censal. Inspirada en [datosclaros.es](https://www.datosclaros.es/vivienda-en-espana/).

Web de dades obertes sobre la província de Girona: habitatge, renda, població, ocupació, salut i finances municipals, per municipi i secció censal.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `docs/` | Catálogo de fuentes e indicadores |
| `fuentes.yml` | Registro de fuentes que usarán los scripts |
| `fuentes/` | Un módulo por fuente: descarga, limpieza y filtrado a la provincia |
| `scripts/actualizar.py` | Ejecuta las fuentes y escribe `data/estado.md` |
| `data/raw/` | Descargas originales (no se suben al repositorio) |
| `data/processed/` | Datos limpios, con código INE de municipio y sección censal |
| `web/` | Web estática bilingüe (ca/es). `scripts/construir_web.py` genera `web/datos/municipios.json` y la Action **Publicar web** la sube a GitHub Pages |

## Plan

1. Catálogo de fuentes e indicadores (`docs/fuentes.md`).
2. Scripts de descarga y GitHub Action de actualización periódica.
3. Web bilingüe en GitHub Pages: primero vivienda y renta.
4. Dominio propio y nuevas secciones.

## Actualizar los datos

La Action **Actualizar datos** se ejecuta sola por grupos de fuentes (listas en `scripts/actualizar.py`):

| Grupo | Cuándo (UTC) | Qué |
|---|---|---|
| `diari` | cada día, 06:17 | precios de las gasolineras |
| `inici_mes` | días 2-8, 07:41 | mensuales ligeras que salen a primeros (paro, afiliación, matriculaciones…) |
| `setmanal` | lunes, 03:23 | todo lo semanal, mensual y trimestral (una fuente nueva va aquí por defecto) |
| `mensual` | día 15, 02:47 | anuales, fijas y por edición, y el mercado de trabajo de Xifra |

También se lanza a mano desde la pestaña Actions (con fuentes concretas o un grupo). En local:

```
pip install -r requirements.txt
python scripts/actualizar.py            # todas las fuentes
python scripts/actualizar.py xifra ine  # solo algunas
python scripts/actualizar.py --grup inici_mes
```

Fuentes disponibles: `territorio`, `generalitat`, `ine`, `mitma`, `xifra`, `catastro`, `conjuntura` y el resto de módulos de `fuentes/`.

### Coyuntura

La sección **Conjuntura** y el tema del mismo nombre del mapa usan series mensuales y trimestrales:

- Por municipio: paro registrado y contratos (SEPE, `fuentes/conjuntura.py`), afiliados a la Seguridad
  Social y autónomos por residencia (Idescat, `fuentes/afiliacio.py`), turismos nuevos matriculados
  (microdatos DGT, `fuentes/dgt.py`), alquiler trimestral (Incasòl), compraventas trimestrales
  (Ministerio), viviendas iniciadas (Secretaria d'Habitatge) y valor tasado en los municipios de más
  de 25.000 habitantes (Ministerio, tabla 35103500).
- Para la provincia: además, compraventas, hipotecas, IPC, sociedades mercantiles y pernoctaciones
  hoteleras y extrahoteleras del INE, pasajeros del aeropuerto de Girona (Aena, `fuentes/aena.py`) y
  valor tasado trimestral (Ministerio, tabla 35101000).

En el tema **Energia**, las placas solares salen del Registre d'autoconsum de Catalunya (Generalitat,
conjunto `2b4s-skfm`): instalaciones fotovoltaicas, potencia, por habitante y por vivienda, y altas de cada
año, acumuladas por fecha de puesta en servicio desde 2018, con Catalunya de referencia
(`data/processed/generalitat/autoconsum_agregats.csv`). El registro no tiene dirección: solo municipio.

El tema **Vehicles** del mapa usa el parque de vehículos anual de la DGT por municipio (tipo, carburante,
etiqueta ambiental, antigüedad y conductores, desde 2020; `fuentes/vehicles.py`), con Catalunya y España
de referencia, y las matriculaciones mensuales.

`scripts/conjuntura_web.py` genera `web/datos/conjuntura.json`. Además del lunes, la Action se ejecuta
los días 2 a 8 de cada mes solo con `conjuntura afiliacio dgt aena provincia mitma`, para recoger el
dato del mes en cuanto se publica. DGT y Aena no vuelven a descargar los meses ya guardados.

## Ver la web en local

```
python scripts/construir_web.py
cd web && python -m http.server 8000   # http://localhost:8000
```

## Referencia para buscadores e IAs

En cada publicación (`.github/workflows/web.yml`), `scripts/referencia/extreu.mjs` calcula todos los indicadores con el propio mapa (Chromium sin pantalla) y `scripts/referencia/genera.py` escribe en `web/`:

- páginas estáticas sin JavaScript en catalán (`ca/`) y castellano (`es/`): inicio, provincia, lista de municipios, una por municipio, por tema y por indicador, con valor, periodo, posición, provincia, Cataluña, España y fuente;
- descargas en `dades/` (CSV ancho y largo, diccionario JSON, un JSON y un CSV por municipio, secciones censales y `datapackage.json`);
- `llms.txt`, `llms-full.txt` (castellano) y `llms-full.ca.txt`, `sitemap.xml`, `robots.txt` (permite buscadores y bots de IA) y JSON-LD schema.org (Dataset, Place, WebSite).

La URL base está en `lloc.yml`. Para pasar a un dominio propio se cambia `url` ahí (se genera `CNAME`) y se pone el mismo dominio en Settings → Pages.
