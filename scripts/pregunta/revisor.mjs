// Revisor del buscador «Pregunta a los datos»: hace muchas preguntas como las de la gente y señala las
// respuestas que probablemente están mal (sin IA: reglas sobre lo que la web contesta de verdad).
//
//   node scripts/pregunta/revisor.mjs <web> [--preguntas fichero.tsv] [--max N] [--solo id1,id2] [--salida dir]
//
// <web> es una carpeta local (web/ tras construir_web.py) o una URL publicada
// (https://nachotronic.github.io/girona-dades/ o .../Espana-datos/).
// MapLibre: MAPLIBRE=/ruta/maplibre-gl.js si unpkg está bloqueado (npm pack maplibre-gl@4.7.1).
//
// Qué pregunta:
//   1. Por cada indicador del buscador, frases generadas: «<dato> en <municipio>», «¿cuántos/cuál es…?»,
//      «dónde es más alto/bajo <dato>», «evolución de <dato> en <municipio>» y la primera frase de sus sinónimos.
//   2. Las preguntas escritas a mano en --preguntas (formato de las baterías: pregunta, indicador, municipios, tipo;
//      las tres últimas columnas son opcionales).
// Qué revisa en cada respuesta (ver REGLAS abajo): errores de JavaScript, «undefined/NaN» en el texto, preguntas no
// entendidas, otro dato del pedido, «no hay dato» cuando sí lo hay, cifra distinta de la del mapa, porcentajes
// imposibles, rankings encabezados por pueblos diminutos, recuentos comparados con medias y la provincia sin cifra.
// Escribe informe.md (agrupado por regla, lo más grave primero) e informe.json en --salida.
import { createServer } from "node:http";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { readFileSync } from "node:fs";
import { extname, join, normalize, dirname, resolve } from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const aqui = dirname(fileURLToPath(import.meta.url));

const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf("--" + k); return i >= 0 ? argv[i + 1] : d; };
const posicionals = argv.filter((a, k) => !a.startsWith("--") && !(k > 0 && argv[k - 1].startsWith("--")));
const web = posicionals[0] || join(aqui, "../../web");
const MAX = opt("max", null) !== null ? +opt("max") : Infinity;
const SOLO = opt("solo", "") ? new Set(opt("solo").split(",")) : null;
const SALIDA = resolve(opt("salida", "revisor-salida"));
const fPreg = opt("preguntas", "");

// ---------------------------------------------------------------- Servidor (web local) o URL publicada
let base = web, srv = null;
if (!/^https?:/.test(web)) {
  const T = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".geojson": "application/json" };
  srv = createServer(async (req, res) => {
    const r = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname));
    const f = join(web, r.endsWith("/") ? r + "index.html" : r);
    try { const b = await readFile(f); res.writeHead(200, { "content-type": T[extname(f)] || "application/octet-stream" }); res.end(b); } catch { res.writeHead(404); res.end(); }
  });
  await new Promise((r) => srv.listen(0, "127.0.0.1", r));
  base = `http://127.0.0.1:${srv.address().port}/`;
}
if (!base.endsWith("/")) base += "/";

const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1280, height: 900 } });
if (process.env.MAPLIBRE) await p.route(/unpkg\.com\/maplibre-gl.*\.js$/, (r) => r.fulfill({ path: process.env.MAPLIBRE, contentType: "text/javascript" }));
const host = new URL(base).host;
await p.route(/^https?:\/\//, (r) => (new URL(r.request().url()).host === host || /unpkg\.com\/maplibre-gl.*\.js$/.test(r.request().url()) && process.env.MAPLIBRE ? r.fallback() : r.abort()));
// LOCAL_JS=carpeta: la web publicada con los .js del buscador de esa carpeta (para probar arreglos sin publicar)
if (process.env.LOCAL_JS) await p.route(/\/(pregunta|pregunta-dic)\.js(\?|$)/, (r) => r.fulfill({ path: join(process.env.LOCAL_JS, new URL(r.request().url()).pathname.split("/").pop()), contentType: "text/javascript" }));
let errorsJS = [];
p.on("pageerror", (e) => errorsJS.push(e.message));
p.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource|net::ERR/.test(m.text())) errorsJS.push(m.text()); });
await p.goto(base + "?lang=es");
await p.waitForFunction(() => window.preguntaDades && typeof D !== "undefined" && D && D.municipios && D.municipios.length, null, { timeout: 180000 });
await p.waitForLoadState("networkidle").catch(() => {});
await p.waitForFunction(() => { const n = document.querySelectorAll("section.sec figure[data-id]").length; const ok = n > 0 && n === window.__nFig; window.__nFig = n; return ok; }, null, { timeout: 60000, polling: 1000 }).catch(() => {});
errorsJS = [];

// ---------------------------------------------------------------- Preguntas
const info = await p.evaluate(() => {
  const ms = D.municipios.filter((m) => m.poblacion).sort((a, b) => b.poblacion - a.poblacion);
  const nom = (m) => { const a = /^(.*), (el|la|els|les|l'|los|las|les|o|a|os|as|es|sa|ses)$/i.exec(m.nom); return a ? (a[2].endsWith("'") ? a[2] + a[1] : `${a[2]} ${a[1]}`).replace(/^./, (c) => c.toUpperCase()) : m.nom; };
  const lazy = !!D.lazy;
  return {
    lazy, n: ms.length, espanya: lazy || ms.length > 2000,
    indicadors: window.preguntaDades.indicadors(),
    noms: Object.fromEntries(window.preguntaDades.indicadors().map((i) => [i.id, String(i.es || "").toLowerCase()])),
    sin: Object.fromEntries(Object.entries((window.PREGUNTA_DIC || {}).SIN || {}).map(([k, v]) => [k, String(Array.isArray(v) ? v.join(",") : v).split(",")[0].trim()])),
    grans: ms.slice(0, 8).map(nom),
    mitjans: ms.filter((m) => m.poblacion < 30000 && m.poblacion > 5000).filter((_, k) => k % 37 === 3).slice(0, 6).map(nom),
    petits: ms.filter((m) => m.poblacion < 1500 && m.poblacion > 150).filter((_, k) => k % 53 === 7).slice(0, 6).map(nom),
  };
});

const casos = [];
const afegeix = (c) => { if (!casos.some((x) => x.q === c.q)) casos.push(c); };
let k = 0;
for (const ind of info.indicadors) {
  if (SOLO && !SOLO.has(ind.id)) continue;
  if (k++ >= MAX) break;
  const nom = (ind.es || "").replace(/\s*\(.*\)$/, "");
  if (!nom) continue;
  // Municipios rotados para no preguntar siempre por el mismo (en España los datos se bajan al preguntar: no hay «mun»)
  const tots = [...info.grans, ...info.mitjans, ...info.petits];
  const altre = tots[k % tots.length];
  const mun = ind.zona ? info.grans[0] : ind.mun || info.grans[k % info.grans.length];
  if (mun) {
    afegeix({ q: `${nom} en ${mun}`, ind: ind.id, muns: mun, gen: "dato+municipio" });
    afegeix({ q: `¿Cuál es ${nom.toLowerCase()} en ${altre}?`, ind: ind.id, muns: altre, gen: "pregunta natural" });
  }
  afegeix({ q: `¿Dónde es más alto ${nom.toLowerCase()}?`, ind: ind.id, tipus: "rank", gen: "ranking" });
  afegeix({ q: `municipios con menos ${nom.toLowerCase()}`, ind: ind.id, tipus: "rank", gen: "ranking bajo" });
  if (mun && !ind.zona) afegeix({ q: `Evolución de ${nom.toLowerCase()} en ${mun}`, ind: ind.id, muns: mun, gen: "evolución" });
  if (info.sin[ind.id] && mun) afegeix({ q: `${info.sin[ind.id]} en ${altre}`, ind: ind.id, muns: altre, gen: "sinónimo" });
}
if (fPreg) for (const l of readFileSync(fPreg, "utf8").split("\n")) {
  if (!l.trim() || l.startsWith("#")) continue;
  const [q, ind, muns, tipus] = l.split("\t");
  afegeix({ q, ind: ind && ind !== "-" ? ind : "", muns: muns || "", tipus: tipus || "", gen: "a mano" });
}
console.error(`${casos.length} preguntas (${info.indicadors.length} indicadores; web ${info.espanya ? "España" : "Girona"})`);

// ---------------------------------------------------------------- Preguntar y mirar la respuesta
const resultats = [];
for (let n = 0; n < casos.length; n++) {
  const c = casos[n];
  errorsJS = [];
  let r;
  try {
    r = await p.evaluate(async (q) => {
      const out = document.getElementById("pregunta-resposta");
      const t0 = Date.now();
      await window.preguntaDades.respon(q);
      while (/class="pq-sub">…</.test(out.innerHTML) && Date.now() - t0 < 20000) await new Promise((s) => setTimeout(s, 200));
      const pla = await window.preguntaDades.pla(q);
      const norm = (s) => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      const text = out.innerText;
      const ids = (out.dataset.indicador || "").split("+").filter(Boolean);
      const I = window.mapaApi.IND.find((x) => x.id === ids[0]);
      const byNom = (s) => D.municipios.find((m) => norm(m.nom) === norm(s) || norm(m.nom.replace(/^(.*), (\S+)$/, "$2 $1").replace("' ", "'")) === norm(s));
      const muns = pla.muns.map(byNom).filter(Boolean);
      const v = (i, m) => { try { const x = i && i.v ? i.v(m) : null; return typeof x === "number" && isFinite(x) ? x : null; } catch (e) { return null; } };
      const fmt = (i, x) => { try { return i.f(x); } catch (e) { return String(x); } };
      // Recuento o tasa: los valores de un recuento son enteros y la provincia es la suma (mucho mayor que el máximo)
      let tipusDada = null, vals = [];
      if (I && I.v) {
        vals = D.municipios.map((m) => v(I, m)).filter((x) => x !== null);
        const enters = vals.length && vals.every((x) => Number.isInteger(x));
        const nomI = norm(`${(I.es || [])[0]} ${(I.es || [])[1]}`);
        const mesura = /horas|hores|kwh|dias|dies|db|m2|m²|litros|litres|grados|graus|°|km|minutos|minuts|anos|anys|hectareas|ha\b/.test(nomI);
        const taxa = /%|por (cada )?(100|1\.000|10\.000|100\.000|mil)|por habitante|media|medio|mediana|tasa|indice|ratio|precio|€|euros|porcentaje|proporcion|edad/.test(nomI);
        tipusDada = taxa ? "tasa" : enters && !mesura ? "recuento" : "otro";
      }
      // Datos que sí existen para el municipio y cuyo nombre aparece en la pregunta (para «no hay dato» falsos)
      const qn = " " + norm(q).replace(/[^a-z0-9 ]/g, " ").replace(/\s+/g, " ") + " ";
      const existents = muns.length ? window.mapaApi.IND.filter((i) => i.v && v(i, muns[0]) !== null).filter((i) => {
        const STOP = new Set("de del la el en los las les els per por y i a al con amb un una".split(" "));
        const w = norm((i.es || [])[0]).replace(/[^a-z0-9 ]/g, " ").split(/\s+/).filter((x) => x.length > 1 && !STOP.has(x));
        return w.length >= 2 && w.every((x) => qn.includes(" " + x + " ") || (x.length > 4 && qn.includes(" " + x.slice(0, -1))));
      }).map((i) => i.id).slice(0, 5) : [];
      const top = [...out.querySelectorAll(".pq-ranquing li")].slice(0, 3).map((li) => {
        const b = li.querySelector("[data-fitxa]"); const m = b && D.municipios.find((x) => x.ine === b.dataset.fitxa);
        return m ? { nom: m.nom, pob: m.poblacion } : null;
      }).filter(Boolean);
      return {
        tipus: out.dataset.tipus || pla.tipus, inds: ids.length ? ids : pla.inds, muns: pla.muns, text: text.slice(0, 1500),
        num: (out.querySelector(".pq-num") || {}).textContent || null,
        esperat: I && muns[0] && v(I, muns[0]) !== null ? fmt(I, v(I, muns[0])) : null,
        teDada: I && muns[0] ? v(I, muns[0]) !== null : null,
        tipusDada, nVals: vals.length, existents, top,
        vs: !!out.querySelector(".pq-vs"), refs: [...out.querySelectorAll(".pq-ref dt")].map((x) => x.textContent),
        pct: I && /%/.test(fmt(I, 1)),
      };
    }, c.q);
  } catch (e) { r = { tipus: "error", inds: [], muns: [], text: "", error: String(e.message || e).slice(0, 300) }; }
  r.errorsJS = errorsJS.slice(0, 3);
  resultats.push({ ...c, r });
  if ((n + 1) % 100 === 0) console.error(`  ${n + 1}/${casos.length}`);
}

// ---------------------------------------------------------------- Reglas
const PETIT = info.espanya ? 1000 : 300;
const REGLAS = [
  { id: "error", gravedad: 1, titulo: "Error de JavaScript o respuesta rota",
    f: (c, r) => r.error || r.errorsJS.length || /\bundefined\b|\bNaN\b|Infinity|\[object /.test(r.text) || (!r.text.trim() && r.tipus !== "elec") ? (r.error || r.errorsJS[0] || "texto con undefined/NaN o vacío") : null },
  { id: "no_dato_falso", gravedad: 1, titulo: "Dice que no hay dato, pero el municipio sí lo tiene",
    f: (c, r) => /No hay dato de|No hi ha dada de|no tengo datos de|no tinc dades de/.test(r.text.replace(/No hay dato de «[^»]*» para [^;]*; este es el más parecido|No hi ha dada de «[^»]*» per a [^;]*; aquesta és la més semblant/g, "")) && (r.teDada || r.existents.length) ? `el dato existe: ${r.teDada ? r.inds[0] : r.existents.join(", ")}` : null },
  { id: "cifra_distinta", gravedad: 1, titulo: "La cifra de la respuesta no es la del mapa",
    f: (c, r) => r.tipus === "mun" && !/\b(19|20)\d\d\b/.test(c.q) && r.num && r.esperat && r.num.trim() !== r.esperat.trim() ? `respuesta ${r.num} · mapa ${r.esperat}` : null },
  { id: "pct_imposible", gravedad: 1, titulo: "Porcentaje imposible (más de 100 % o negativo en un recuento)",
    f: (c, r) => { if (!r.num) return null; const x = parseFloat(r.num.replace(/\./g, "").replace(",", ".")); return r.pct && /%/.test(r.num) && x > 100 && !/respecto|respecte|por cada 100|per cada 100|variaci|creixement|crecimiento|cambio/.test(r.text.slice(0, 200).toLowerCase()) ? r.num : null; } },
  { id: "no_entendida", gravedad: 2, titulo: "No la entiende o da el resumen general en vez del dato",
    f: (c, r) => c.ind && ["no", "resum"].includes(r.tipus) ? `tipo ${r.tipus}` : null },
  { id: "otro_dato", gravedad: 2, titulo: "Contesta con otro dato distinto del pedido",
    f: (c, r) => c.ind && !["no", "resum", "error"].includes(r.tipus) && r.inds.length && !c.ind.split("|").some((x) => r.inds.includes(x)) && !r.inds.some((x) => x.startsWith("graf:")) && !c.ind.split("|").some((x) => info.noms[x] && info.noms[x] === info.noms[r.inds[0]]) ? `pedido ${c.ind} · contesta ${r.inds.join("+")}` : null },
  { id: "mismo_nombre", gravedad: 3, titulo: "Dos datos con el mismo nombre (el buscador elige uno)",
    f: (c, r) => c.ind && r.inds.length && !c.ind.split("|").some((x) => r.inds.includes(x)) && c.ind.split("|").some((x) => info.noms[x] && info.noms[x] === info.noms[r.inds[0]]) ? `${c.ind} y ${r.inds[0]} se llaman «${info.noms[r.inds[0]]}»` : null },
  { id: "municipio", gravedad: 2, titulo: "Se equivoca de municipio",
    f: (c, r) => c.muns && r.muns.join(";").toLowerCase() !== c.muns.toLowerCase() && !(r.muns.length === 1 && c.muns.toLowerCase().includes(r.muns[0].toLowerCase().replace(/, .*/, ""))) ? `pedido ${c.muns} · entiende ${r.muns.join(";") || "ninguno"}` : null },
  { id: "tipo", gravedad: 3, titulo: "Tipo de respuesta distinto del esperado",
    f: (c, r) => c.tipus && !c.tipus.split("|").includes(r.tipus) && !["no", "resum"].includes(r.tipus) ? `esperado ${c.tipus} · obtenido ${r.tipus}` : null },
  { id: "ranking_diminuto", gravedad: 2, titulo: "Ranking encabezado por pueblos diminutos",
    f: (c, r) => r.tipus === "rank" && r.top.length && r.tipusDada === "tasa" && !/RANKING · DE MENOS|RÀNQUING · DE MENYS/i.test(r.text) && r.top[0].pob && r.top[0].pob < PETIT ? `1.º ${r.top[0].nom} (${r.top[0].pob} hab.)` : null },
  { id: "recuento_vs_media", gravedad: 2, titulo: "Compara un recuento con la provincia o con España",
    f: (c, r) => r.vs && r.tipusDada === "recuento" ? `${r.inds[0]} es un recuento y se compara («por encima/por debajo»)` : null },
  { id: "sin_cifra", gravedad: 3, titulo: "Respuesta sin ninguna cifra",
    f: (c, r) => c.ind && ["mun", "prov", "evol", "comp"].includes(r.tipus) && !/No hay dato|No hi ha dada/.test(r.text) && !/\d/.test(r.text.replace(/Puesto|Posició|\b(19|20)\d\d\b/g, "")) ? "sin números" : null },
];

const troballes = [];
for (const c of resultats) for (const R of REGLAS) {
  let d = null;
  try { d = R.f(c, c.r); } catch (e) { d = null; }
  if (d) troballes.push({ regla: R.id, gravedad: R.gravedad, q: c.q, gen: c.gen, detalle: String(d), tipus: c.r.tipus, inds: c.r.inds, muns: c.r.muns, texto: c.r.text.replace(/\s+/g, " ").slice(0, 240) });
}

// ---------------------------------------------------------------- Informe
await mkdir(SALIDA, { recursive: true });
const n = resultats.length, malament = new Set(troballes.map((t) => t.q)).size;
const md = [`# Revisión del buscador · ${new Date().toISOString().slice(0, 10)}`, "", `Web: ${web} (${info.espanya ? "España" : "Girona"}). ${n} preguntas, ${malament} con algún aviso (${((100 * malament) / n).toFixed(1)} %).`, ""];
md.push("| Regla | Avisos |", "|---|---|");
for (const R of REGLAS) { const t = troballes.filter((x) => x.regla === R.id); if (t.length) md.push(`| ${R.titulo} | ${t.length} |`); }
for (const R of [...REGLAS].sort((a, b) => a.gravedad - b.gravedad)) {
  const t = troballes.filter((x) => x.regla === R.id);
  if (!t.length) continue;
  md.push("", `## ${R.titulo} (${t.length})`, "");
  // Agrupado: el mismo problema (regla + dato contestado + detalle sin municipio) sale una vez, con cuántas preguntas lo tienen
  const grups = new Map();
  for (const x of t) {
    const clau = x.regla === "municipio" ? x.detalle.replace(/^pedido [^·]+· /, "") : x.regla === "ranking_diminuto" || x.regla === "recuento_vs_media" || x.regla === "pct_imposible" || x.regla === "no_entendida" ? x.inds.join("+") + "|" + (x.regla === "no_entendida" ? x.q.replace(/ en .*$|^¿cuál es |^evolución de |^¿dónde es más alto |^municipios con menos /i, "").toLowerCase() : "") : x.detalle.replace(/ en [A-ZÀ-Ú].*$/, "");
    if (!grups.has(clau)) grups.set(clau, []);
    grups.get(clau).push(x);
  }
  const gs = [...grups.values()].sort((a, b) => b.length - a.length);
  for (const g of gs.slice(0, 50)) { const x = g[0]; md.push(`- **${x.q}** · ${x.detalle} · _${x.tipus} [${x.inds.join("+")}] ${x.muns.join(";")}_${g.length > 1 ? ` · ${g.length} preguntas parecidas` : ""}`); }
  if (gs.length > 50) md.push(`- … y ${gs.length - 50} casos más (ver informe.json)`);
  troballes.filter((x) => x.regla === R.id).forEach((x) => { x.grupos = gs.length; });
  md.splice(md.indexOf(`## ${R.titulo} (${t.length})`), 1, `## ${R.titulo} (${gs.length} casos, ${t.length} preguntas)`);
}
await writeFile(join(SALIDA, "informe.md"), md.join("\n") + "\n");
await writeFile(join(SALIDA, "informe.json"), JSON.stringify({ web, fecha: new Date().toISOString(), preguntas: n, troballes, resultats: resultats.map((c) => ({ q: c.q, gen: c.gen, ind: c.ind, tipus: c.r.tipus, inds: c.r.inds, muns: c.r.muns, num: c.r.num })) }, null, 1));
console.log(`${n} preguntas · ${malament} con aviso · ${troballes.length} avisos → ${join(SALIDA, "informe.md")}`);
await nav.close(); if (srv) srv.close();
