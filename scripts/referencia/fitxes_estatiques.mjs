// Páginas estáticas por municipio para buscadores (web de España, datos partidos con scripts/partir/compila.js).
//
// La capa de referencia de Girona (extreu.mjs + genera.py) escribe una página de 700 kB por municipio con todos los
// indicadores: para 8.132 municipios no cabría en GitHub Pages. Aquí cada municipio tiene una página corta (unos 10 kB)
// con los datos principales, la posición en su provincia y en España, y un enlace a la ficha interactiva. Así Google
// puede encontrar «renta en Getafe» o «paro en Écija» y llevar a la web.
//
// Escribe en <web>/:
//   es/municipios/index.html                        lista de provincias
//   es/municipios/<provincia>/index.html            municipios de cada provincia
//   es/municipios/<provincia>/<municipio>/index.html la página de cada municipio
//   sitemap.xml, robots.txt, llms.txt
// Los valores se calculan con el propio mapa (web/mapa.js) en un Chromium sin ventana, como extreu.mjs.
//
// Uso: node scripts/referencia/fitxes_estatiques.mjs <web> <url base> ["España en cifras"]
// Necesita playwright; MAPLIBRE_DIST (carpeta dist de maplibre-gl) evita bajarlo de unpkg.
import { createServer } from "node:http";
import { readFile, writeFile, mkdir, rm } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const [arrel = "web", base0 = "https://nachotronic.github.io/Espana-datos/", NOM = "España en cifras"] = process.argv.slice(2);
const BASE = base0.endsWith("/") ? base0 : base0 + "/";
const T0 = Date.now(), log = (s) => console.log(`[${((Date.now() - T0) / 1000).toFixed(0)} s] ${s}`);

// Indicadores de cada página (unos 25, para que cada una pese menos de 10 kB: 8.132 páginas caben en GitHub Pages).
// Se usan los que existan y tengan dato en al menos la mitad de los municipios; si faltan muchos, se completa con
// los primeros de cada tema.
const LLISTA = ["pob", "pob_var", "edat", "majors65", "estrangers", "renda", "renda_llar", "aeat_bruta", "pobresa", "gini",
  "cj_atur", "atur", "ss_h", "ss_aut", "compra", "av_alq", "lloguer", "cad_vm2", "segones", "tur_vte_pct", "est_sup",
  "sdm_farmacia", "sdm_ap", "ofb_n", "veh_tur_h"];
const PER_TEMA = 2, MIN = 15, MAX = 26, COBERTURA = 0.5;

const TIPUS = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".geojson": "application/json", ".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png" };
const servidor = createServer(async (req, res) => {
  const ruta = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)).replace(/^(\.\.[/\\])+/, "");
  const fitxer = join(arrel, ruta.endsWith("/") ? ruta + "index.html" : ruta);
  try { const b = await readFile(fitxer); res.writeHead(200, { "content-type": TIPUS[extname(fitxer)] || "application/octet-stream" }); res.end(b); }
  catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => servidor.listen(0, "127.0.0.1", r));
const port = servidor.address().port;

const nav = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
const pag = await nav.newPage();
const ML = process.env.MAPLIBRE_DIST;
await pag.route(/^https?:\/\/(?!127\.0\.0\.1|unpkg\.com)/, (r) => r.abort());
if (ML) await pag.route(/unpkg\.com\/maplibre-gl@[^/]+\/dist\/(.*)/, (r) => r.fulfill({ path: join(ML, r.request().url().split("/dist/")[1]) }));
pag.on("pageerror", (e) => console.error("Error de la página:", e.message.slice(0, 300)));
await pag.goto(`http://127.0.0.1:${port}/?lang=es#mapa`, { waitUntil: "load", timeout: 600000 });
await pag.waitForFunction(() => window.mapaApi && window.indBuit && typeof D !== "undefined" && D && D.municipios && document.querySelector("#mapa canvas"), null, { timeout: 600000 });
log("web cargada");

const R = await pag.evaluate(async ({ LLISTA, PER_TEMA, MIN, MAX, COBERTURA }) => {
  LANG = "es";
  const A = window.mapaApi, M = D.municipios, n = M.length;
  const candidat = (i) => i && i.v && !i.cat && !i.el && !window.indBuit(i) && D.lazy && D.lazy.fitxer[i.id] && typeof i.f === "function";
  const IND = A.IND.filter(candidat);
  // Cobertura: se baja cada indicador (están partidos) y se cuentan los municipios con dato
  const cob = {};
  const cobertura = async (i) => {
    if (!(i.id in cob)) { await A.carrega(i.id); let k = 0; for (const m of M) { const v = i.v(m); if (v != null && isFinite(v)) k++; } cob[i.id] = k / n; }
    return cob[i.id];
  };
  const tria = [];
  for (const id of LLISTA) { const i = IND.find((x) => x.id === id); if (i && tria.length < MAX && !tria.includes(i) && (await cobertura(i)) >= COBERTURA) tria.push(i); }
  // Paro: el mensual del SEPE (cj_atur) si está; «atur» solo si falta
  if (tria.some((i) => i.id === "cj_atur")) tria.splice(tria.findIndex((i) => i.id === "atur") >>> 0, tria.some((i) => i.id === "atur") ? 1 : 0);
  if (tria.length < MIN) for (const tm of A.TEMES) {
    let k = tria.filter((i) => i.tema === tm.id).length;
    for (const i of IND) { if (k >= PER_TEMA || tria.length >= MAX) break; if (i.tema === tm.id && !tria.includes(i) && (await cobertura(i)) >= COBERTURA) { tria.push(i); k++; } }
  }
  const nota = (x) => (!x ? null : typeof x === "string" ? x : x.es || null);
  const ind = tria.map((i) => {
    const vals = M.map((m) => { const v = i.v(m); return v != null && isFinite(v) ? v : null; });
    const vp = D.lazy.vp ? D.lazy.vp[i.id] : null;
    return {
      id: i.id, tema: i.tema, curt: i.es[0], llarg: A.nomInd(i), desc: i.es[1], nota: nota(i.nota),
      vals, fmt: vals.map((v) => (v == null ? null : i.f(v))), esp: vp != null && isFinite(vp) ? i.f(vp) : null,
    };
  });
  return {
    generat: D.generado,
    temes: A.TEMES.map((t) => ({ id: t.id, es: t.es })),
    municipis: M.map((m) => ({ ine: m.ine, nom: m.nom, prov: m.comarca, pob: m.poblacion })),
    ind,
  };
}, { LLISTA, PER_TEMA, MIN, MAX, COBERTURA });
await nav.close();
servidor.close();
log(`${R.ind.length} indicadores para ${R.municipis.length} municipios: ${R.ind.map((i) => i.id).join(" ")}`);

// ---------------------------------------------------------------------------
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const slug = (s) => s.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/['’·]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
// «Rozas de Madrid, Las» → «Las Rozas de Madrid»; «Palmas de Gran Canaria, Las» → «Las Palmas de Gran Canaria»
const natural = (n) => { const m = /^(.*), (El|La|Los|Las|L'|Els|Les|A|O|As|Os|Es|Sa|Ses|S'|Lo)$/i.exec(n); return m ? (m[2].endsWith("'") ? m[2] + m[1] : `${m[2]} ${m[1]}`) : n; };
const numES = (v) => (v == null ? "–" : String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, "."));
const avui = R.generat || new Date().toISOString().slice(0, 10);
const dataLlarga = (() => { const d = new Date(avui); return isNaN(d) ? avui : d.toLocaleDateString("es-ES", { day: "numeric", month: "long", year: "numeric" }); })();

const MUN = R.municipis.map((m, k) => ({ ...m, k, natural: natural(m.nom) }));
const PROVS = {};
for (const m of MUN) (PROVS[m.prov] = PROVS[m.prov] || { nom: m.prov, slug: slug(m.prov), muns: [] }).muns.push(m);
for (const p of Object.values(PROVS)) {
  const vist = {};
  p.muns.sort((a, b) => a.natural.localeCompare(b.natural, "es"));
  for (const m of p.muns) { let s = slug(m.natural) || m.ine; if (vist[s]) s += "-" + m.ine; vist[s] = 1; m.slug = s; m.p = p; }
}
const rutaMun = (m) => `es/municipios/${m.p.slug}/${m.slug}/`;
const rutaProv = (p) => `es/municipios/${p.slug}/`;

// Posición de cada municipio en su provincia y en España (de más a menos; empates con la misma posición)
const rang = (vals, ks) => {
  const l = ks.filter((k) => vals[k] != null).sort((a, b) => vals[b] - vals[a]);
  const pos = {}; let ant = null, p = 0;
  l.forEach((k, j) => { if (vals[k] !== ant) { p = j + 1; ant = vals[k]; } pos[k] = p; });
  return { pos, n: l.length };
};
const TOTS = MUN.map((m) => m.k);
for (const i of R.ind) {
  i.rEsp = rang(i.vals, TOTS);
  i.rProv = {};
  for (const p of Object.values(PROVS)) i.rProv[p.nom] = rang(i.vals, p.muns.map((m) => m.k));
}
const TEMA = Object.fromEntries(R.temes.map((t) => [t.id, t.es]));
const ordreTemes = R.temes.map((t) => t.id);

function cap(r, path, titol, desc, ld) {
  return `<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(titol)} · ${esc(NOM)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${BASE}${path}">
<meta property="og:type" content="website"><meta property="og:site_name" content="${esc(NOM)}">
<meta property="og:title" content="${esc(titol)}"><meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${BASE}${path}"><meta property="og:locale" content="es_ES">
<meta property="og:image" content="${BASE}og.png"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0f1113"><link rel="icon" href="${r}favicon.svg" type="image/svg+xml"><link rel="icon" href="${r}favicon.ico" sizes="any">
<link rel="stylesheet" href="${r}estilos.css"><link rel="stylesheet" href="${r}referencia.css">
${ld ? `<script type="application/ld+json">${JSON.stringify(ld)}</script>` : ""}
</head>
<body class="ref">
<header class="cap"><div class="amplada cap-dins">
<a class="marca" href="${r}?lang=es"><span class="marca-punt" aria-hidden="true"></span>${esc(NOM)}</a>
<nav class="menu" aria-label="Secciones"><a href="${r}?lang=es#s-mapa">Mapa</a><a href="${r}es/municipios/">Municipios</a><a href="${r}?lang=es#s-pregunta">Pregunta a los datos</a></nav>
</div></header>
<main class="amplada ref-main">
`;
}
const peu = (r) => `</main>
<footer class="peu"><div class="amplada"><p class="peu-meta">${esc(NOM)} · Datos oficiales (INE, Agencia Tributaria, SEPE, Catastro, ministerios y otros), actualizados el ${esc(dataLlarga)}. Licencia CC BY 4.0. <a href="${r}?lang=es">Web interactiva con mapas</a>.</p></div></footer>
</body>
</html>
`;

const ord = (p, n) => `${numES(p)}.º de ${numES(n)}`;
function paginaMun(m) {
  const r = "../../../../", path = rutaMun(m), p = m.p;
  const files = R.ind.filter((i) => i.vals[m.k] != null);
  // Una sola tabla, en el orden de LLISTA (población, renta, trabajo, vivienda, servicios)
  const taula = `<div class="ref-taula-cont"><table class="ref-taula ref-fitxes"><thead><tr><th scope="col">Indicador</th><th scope="col">${esc(m.natural)}</th><th scope="col">Posición en la provincia</th><th scope="col">Posición en España</th><th scope="col">España</th></tr></thead><tbody>`
    + files.map((i) => {
      const rp = i.rProv[p.nom], re = i.rEsp;
      return `<tr><th scope="row">${esc(i.llarg)}</th><td class="n v" data-l="${esc(m.natural)}">${esc(i.fmt[m.k])}</td><td class="n" data-l="En la provincia">${ord(rp.pos[m.k], rp.n)}</td><td class="n" data-l="En España">${ord(re.pos[m.k], re.n)}</td><td class="n" data-l="España">${esc(i.esp ?? "–")}</td></tr>`;
    }).join("") + `</tbody></table></div>`;
  const g = (id) => R.ind.find((i) => i.id === id);
  const frase = [];
  frase.push(`${esc(m.natural)} es un municipio de la provincia de ${esc(p.nom)}${m.pob ? ` con ${numES(m.pob)} habitantes` : ""}.`);
  const ren = g("renda") || g("renda_llar");
  if (ren && ren.vals[m.k] != null) frase.push(`${ren.id === "renda" ? "La renta neta por persona" : "La renta neta por hogar"} es de ${esc(ren.fmt[m.k])} (${ord(ren.rProv[p.nom].pos[m.k], ren.rProv[p.nom].n)} de la provincia; España: ${esc(ren.esp ?? "–")}).`);
  const at = g("cj_atur") || g("atur");
  if (at && at.vals[m.k] != null) frase.push(`${at.id === "cj_atur" ? "El paro registrado equivale al" : "Hay"} ${esc(at.fmt[m.k])} ${at.id === "cj_atur" ? "de la población de 15 a 64 años" : "parados por cada 100 habitantes"} (${ord(at.rProv[p.nom].pos[m.k], at.rProv[p.nom].n)} de la provincia, de más a menos).`);
  const titol = `${m.natural} en cifras: renta, vivienda, empleo y población`;
  const desc = `Datos oficiales de ${m.natural} (${p.nom}): ${files.slice(0, 6).map((i) => i.curt.toLowerCase()).join(", ")} y más, comparados con la provincia y con España.`;
  const ld = {
    "@context": "https://schema.org", "@type": "Dataset", name: titol, description: desc, url: BASE + path, inLanguage: "es", isAccessibleForFree: true,
    license: "https://creativecommons.org/licenses/by/4.0/", dateModified: avui,
    spatialCoverage: { "@type": ["Place", "AdministrativeArea"], name: m.natural, identifier: { "@type": "PropertyValue", propertyID: "INE", value: m.ine }, containedInPlace: { "@type": "AdministrativeArea", name: `Provincia de ${p.nom}, España` } },
    variableMeasured: files.slice(0, 6).map((i) => ({ "@type": "PropertyValue", name: i.desc, value: i.vals[m.k] })),
  };
  return cap(r, path, titol, desc, ld)
    + `<nav class="ref-molla" aria-label="Ruta"><a href="${r}?lang=es">${esc(NOM)}</a> › <a href="${r}es/municipios/">Municipios</a> › <a href="${r}${rutaProv(p)}">${esc(p.nom)}</a></nav>
<header class="ref-cap"><h1>${esc(m.natural)}</h1><p class="meta">Provincia de ${esc(p.nom)} · Código INE ${m.ine} · <a href="${r}?lang=es#${m.ine}">Ver la ficha completa con mapas y gráficos</a></p></header>
<div class="ref-resum">${frase.map((f) => `<p>${f}</p>`).join("")}</div>
${taula}
<p class="ref-nota">Posición: lugar del municipio de más a menos entre los que tienen dato. La ficha interactiva tiene más indicadores, series por año, secciones censales y comparación con otro municipio.</p>
` + peu(r);
}

function paginaProv(p) {
  const r = "../../../", path = rutaProv(p);
  const titol = `Municipios de la provincia de ${p.nom}`;
  const desc = `Los ${numES(p.muns.length)} municipios de la provincia de ${p.nom}: población, renta, vivienda y empleo de cada uno.`;
  const l = p.muns.map((m) => `<li><a href="${m.slug}/">${esc(m.natural)}</a> <span>${numES(m.pob)} hab.</span></li>`).join("");
  return cap(r, path, titol, desc) + `<nav class="ref-molla" aria-label="Ruta"><a href="${r}?lang=es">${esc(NOM)}</a> › <a href="../">Municipios</a></nav>
<header class="ref-cap"><h1>${esc(titol)}</h1><p class="meta">${numES(p.muns.length)} municipios · ${numES(p.muns.reduce((s, m) => s + (m.pob || 0), 0))} habitantes</p></header>
<ul class="ref-llista">${l}</ul>
` + peu(r);
}

function paginaProvs() {
  const r = "../../", path = "es/municipios/";
  const ps = Object.values(PROVS).sort((a, b) => a.nom.localeCompare(b.nom, "es"));
  return cap(r, path, "Municipios de España por provincia", `Datos oficiales de los ${numES(MUN.length)} municipios de España, provincia a provincia.`)
    + `<nav class="ref-molla" aria-label="Ruta"><a href="${r}?lang=es">${esc(NOM)}</a></nav>
<header class="ref-cap"><h1>Municipios de España</h1><p class="meta">${numES(MUN.length)} municipios en ${ps.length} provincias</p></header>
<ul class="ref-llista">${ps.map((p) => `<li><a href="${p.slug}/">${esc(p.nom)}</a> <span>${numES(p.muns.length)} municipios</span></li>`).join("")}</ul>
` + peu(r);
}

await rm(join(arrel, "es", "municipios"), { recursive: true, force: true });
let bytes = 0;
const escriu = async (rel, txt) => { const d = join(arrel, rel); await mkdir(d, { recursive: true }); await writeFile(join(d, "index.html"), txt); bytes += Buffer.byteLength(txt); };
await escriu("es/municipios/", paginaProvs());
for (const p of Object.values(PROVS)) {
  await escriu(rutaProv(p), paginaProv(p));
  for (const m of p.muns) await escriu(rutaMun(m), paginaMun(m));
}
const urls = [BASE, BASE + "es/municipios/", ...Object.values(PROVS).map((p) => BASE + rutaProv(p)), ...MUN.map((m) => BASE + rutaMun(m))];
await writeFile(join(arrel, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `<url><loc>${esc(u)}</loc><lastmod>${avui}</lastmod></url>`).join("\n")}\n</urlset>\n`);
await writeFile(join(arrel, "robots.txt"), `User-agent: *\nAllow: /\n\nSitemap: ${BASE}sitemap.xml\n`);
await writeFile(join(arrel, "llms.txt"), `# ${NOM}\n\n> Datos oficiales de los ${numES(MUN.length)} municipios de España (vivienda, renta, empleo, población, salud y más), en mapas interactivos y fichas comparadas con la provincia y con España. Se actualizan cada semana desde las fuentes originales (INE, Agencia Tributaria, SEPE, Catastro, ministerios). Actualizado el ${dataLlarga}.\n\n- [Web interactiva](${BASE}): mapa por municipio y sección censal, ficha de cada municipio y buscador «Pregunta a los datos».\n- [Municipios por provincia](${BASE}es/municipios/): una página por municipio con sus datos principales, legible sin JavaScript.\n- Ejemplo: [${MUN.find((m) => m.ine === "28079")?.natural || MUN[0].natural}](${BASE}${rutaMun(MUN.find((m) => m.ine === "28079") || MUN[0])})\n\nLicencia CC BY 4.0. Cita: «${NOM}», ${BASE}\n`);
log(`${MUN.length} municipios y ${Object.keys(PROVS).length} provincias: ${(bytes / 1e6).toFixed(1)} MB; sitemap con ${urls.length} direcciones`);
