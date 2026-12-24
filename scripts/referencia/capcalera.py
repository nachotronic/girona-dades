"""Cabecera fija (lo que leen Google, WhatsApp y las redes sin ejecutar JavaScript) de otra web hecha con este código.

web/index.html está escrito para Girona y en catalán. La web de España (Espana-datos) lo copia tal cual, así que al
compartirla salían el título, la descripción y la imagen de Girona. Este script cambia el idioma de la página, el título,
la descripción, las etiquetas og:/twitter:, la imagen para compartir y los enlaces al mapa del sitio.

Uso: python scripts/referencia/capcalera.py web espana https://nachotronic.github.io/Espana-datos/
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

TERRITORIS = {
    "espana": {
        "lang": "es",
        "locale": "es_ES",
        "nom": "España en cifras",
        "titol": "España en cifras: cómo es cada pueblo de España",
        "desc": "Vivienda, renta, empleo, población y salud de los 8.132 municipios de España, en mapas y fichas comparadas "
                "con su provincia y con el conjunto del país. Datos oficiales que se actualizan cada semana.",
        "og_desc": "Vivienda, renta, empleo, población y salud de cada municipio de España, en mapas y fichas.",
        "og_alt": "España en cifras: cómo es cada pueblo de España",
        "og_img": "territoris/og-espana.png",
    },
}


def meta(html_txt: str, atribut: str, nom: str, valor: str) -> str:
    """Pone `valor` en <meta {atribut}="{nom}" content="…">, o la añade si no está."""
    v = html.escape(valor, quote=True)
    patro = re.compile(rf'<meta {atribut}="{re.escape(nom)}" content="[^"]*">')
    nova = f'<meta {atribut}="{nom}" content="{v}">'
    if patro.search(html_txt):
        return patro.sub(lambda _: nova, html_txt, count=1)
    return html_txt.replace("</head>", nova + "\n</head>", 1)


def main() -> None:
    web, ter, base = Path(sys.argv[1]), TERRITORIS[sys.argv[2]], sys.argv[3].rstrip("/") + "/"
    f = web / "index.html"
    h = f.read_text(encoding="utf-8")
    h = re.sub(r'<html lang="[a-z]+">', f'<html lang="{ter["lang"]}">', h, count=1)
    h = re.sub(r"<title>[^<]*</title>", f"<title>{html.escape(ter['titol'])}</title>", h, count=1)
    h = meta(h, "name", "description", ter["desc"])
    h = meta(h, "property", "og:site_name", ter["nom"])
    h = meta(h, "property", "og:title", ter["nom"])
    h = meta(h, "property", "og:description", ter["og_desc"])
    h = meta(h, "property", "og:locale", ter["locale"])
    h = meta(h, "property", "og:url", base)
    h = meta(h, "property", "og:image", base + "og.png")
    h = meta(h, "property", "og:image:alt", ter["og_alt"])
    h = meta(h, "name", "twitter:image", base + "og.png")
    # Enlace canónico y mapa del sitio (las páginas por municipio las escribe fitxes_estatiques.mjs)
    ref = (f'<link rel="canonical" href="{base}">\n'
           f'<link rel="alternate" type="text/plain" title="llms.txt" href="llms.txt">\n'
           f'<link rel="sitemap" type="application/xml" href="sitemap.xml">\n')
    h = re.sub(r"<!-- ref:inici -->.*?<!-- ref:fi -->", lambda _: f"<!-- ref:inici -->\n{ref}<!-- ref:fi -->", h, count=1, flags=re.S)
    f.write_text(h, encoding="utf-8")
    shutil.copyfile(web / ter["og_img"], web / "og.png")
    print(f"Cabecera de {ter['nom']}: {ter['titol']}")


if __name__ == "__main__":
    main()
