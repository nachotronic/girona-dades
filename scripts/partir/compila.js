/* Parte los datos de la web en trozos que se cargan cuando hacen falta (webs de Girona y de España).
 *
 * Abre la web ya construida (web/datos con todos los municipios) en un navegador sin ventana,
 * evalúa cada indicador del mapa para todos los municipios y años, y escribe:
 *   datos/ind/<id>.json        {a: [años], v: [[valor de cada municipio, en el orden de D.municipios]]}
 *   datos/mun/<PP>/<ine>.json  el municipio entero (para la ficha), con sus series de conjuntura
 *   datos/municipios.json      lo mismo de antes, pero cada municipio solo con los campos pequeños
 *                              y D.lazy = {anys: {id: [años]}} para saber qué hay sin bajarlo
 *   datos/conjuntura.json      sin las series de cada municipio
 *   datos/sec/<PP>.geojson|json las secciones censales de cada provincia (con más de 8 provincias)
 *
 * Uso: node scripts/partir/compila.js <carpeta web> [puerto]
 * Necesita playwright (NODE_PATH) y maplibre: lo sirve de MAPLIBRE_DIST si está definido.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const http = require("http");
const { chromium } = require("playwright");

const WEB = path.resolve(process.argv[2] || "web");
const PORT = +(process.argv[3] || 8790);
const T0 = Date.now(), log = (s) => console.log(`[${((Date.now() - T0) / 1000).toFixed(0)} s] ${s}`);
const DATOS = path.join(WEB, "datos");
// Campos del municipio que se quedan en el índice: identidad, tabla de municipios y resumen
const CORE = new Set(["ine", "nom", "comarca", "poblacion", "poblacion_etca", "hut", "viviendas", "anyo_mediano", "viv_antes_1980", "edificis",
  "renta_persona", "renta_hogar", "alquiler", "compraventas", "pob_s", "ua", "ua_r"]);
// Y trozos de otros campos que usan las secciones de la portada (cabecera, medio ambiente, inundaciones)
const CORE_SUB = { x: ["nascuts_estr", "pj", "pj_nom", "aar", "reb", "nac_top_n", "nac_ex"], amb: ["seq_exc"], inu: ["p100"], ic: ["nxp_top"] };
// Series de coyuntura de cada municipio que se quedan (tabla de municipios: compraventas y alquiler)
const CJ_CORE = ["cvq", "llq"];

const TIPUS = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".geojson": "application/json", ".svg": "image/svg+xml", ".png": "image/png" };
function servidor() {
  return http.createServer((req, res) => {
    let f = path.join(WEB, decodeURIComponent(req.url.split("?")[0]));
    if (f.endsWith("/")) f += "index.html";
    fs.readFile(f, (e, b) => {
      if (e) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { "Content-Type": TIPUS[path.extname(f)] || "application/octet-stream" });
      res.end(b);
    });
  }).listen(PORT);
}

(async () => {
  const srv = servidor();
  const b = await chromium.launch();
  const p = await b.newPage();
  p.on("pageerror", (e) => console.log("ERROR de la página:", e.message.slice(0, 300)));
  const ML = process.env.MAPLIBRE_DIST;
  await p.route(/^https?:\/\/(?!localhost|unpkg\.com)/, (r) => r.abort());
  if (ML) await p.route(/unpkg\.com\/maplibre-gl@[^/]+\/dist\/(.*)/, (r) => r.fulfill({ path: path.join(ML, r.request().url().split("/dist/")[1]) }));
  await p.goto(`http://localhost:${PORT}/#mapa`, { waitUntil: "load", timeout: 600000 });
  await p.waitForFunction(() => window.mapaApi && typeof D !== "undefined" && D && D.municipios && document.querySelector("#mapa canvas"), null, { timeout: 600000 });
  log("web cargada; evaluando indicadores");
  const r = await p.evaluate(() => {
    const A = window.mapaApi, M = D.municipios, ind = {}, anys = {};
    const net = (v) => (typeof v === "string" ? v : typeof v === "boolean" ? v : v != null && isFinite(v) ? Number(v.toPrecision(8)) : null);
    const VIRT = window.preguntaDades && window.preguntaDades.virtuals ? window.preguntaDades.virtuals() : [];
    for (const i of [...A.IND, ...VIRT]) {
      if (i.el || (!i.t && !i.v)) continue;
      let as = [];
      try { as = i.t ? A.anysDe(i) : []; } catch (e) { continue; }
      const cols = [], fets = [];
      for (const a of as) {
        let n = 0;
        const col = M.map((m) => { let v = null; try { v = net(i.t(m, a)); } catch (e) {} if (v != null) n++; return v; });
        if (n) { cols.push(col); fets.push(a); }
      }
      // Valor sin año elegido: se guarda aparte solo si no es el del último año (p. ej. «última dada»)
      let u = null;
      if (i.v) {
        let n = 0;
        u = M.map((m) => { let v = null; try { v = net(i.v(m)); } catch (e) {} if (v != null) n++; return v; });
        const ult = cols[cols.length - 1];
        if (!n || (ult && u.every((v, k) => v === ult[k]))) u = null;
      }
      if (!fets.length && !u) continue;
      ind[i.id] = u ? { a: fets, v: cols, u } : { a: fets, v: cols };
      // Valores de texto (categorías) que cambian con el idioma: se guardan también en el otro idioma (l)
      if ([...cols, u || []].some((c) => c.some((x) => typeof x === "string"))) {
        const L0 = LANG;
        LANG = L0 === "ca" ? "es" : "ca";
        const ev = (f) => M.map((m) => { let v = null; try { v = net(f(m)); } catch (e) {} return v; });
        const alt = { v: fets.map((a) => ev((m) => i.t(m, a))), ...(u ? { u: ev((m) => i.v(m)) } : {}) };
        LANG = L0;
        if (JSON.stringify(alt.v) !== JSON.stringify(cols) || (u && JSON.stringify(alt.u) !== JSON.stringify(u))) ind[i.id].l = { [L0 === "ca" ? "es" : "ca"]: alt, [L0]: null };
      }
      anys[i.id] = fets;
    }
    // Lo que la web normal esconde (sin datos en alguna provincia, etc.), para esconder lo mismo
    const buit = A.IND.filter((i) => window.indBuit && window.indBuit(i)).map((i) => i.id);
    // Valor de la provincia (o del ámbito) de cada indicador, que la web normal calcula con todos los municipios
    const vp = {};
    for (const i of [...A.IND, ...VIRT]) { if (i.el) continue; try { const v = window.indMapa.valorProvincia(i); if (v != null && isFinite(v)) vp[i.id] = Number(v.toPrecision(8)); } catch (e) {} }
    return { ind, anys, buit, vp };
  });
  await b.close();
  srv.close();
  log(`${Object.keys(r.ind).length} indicadores evaluados`);

  const D = JSON.parse(fs.readFileSync(path.join(DATOS, "municipios.json"), "utf8"));
  const cjF = path.join(DATOS, "conjuntura.json");
  const cj = fs.existsSync(cjF) ? JSON.parse(fs.readFileSync(cjF, "utf8")) : null;
  fs.rmSync(path.join(DATOS, "ind"), { recursive: true, force: true });
  fs.rmSync(path.join(DATOS, "mun"), { recursive: true, force: true });
  fs.mkdirSync(path.join(DATOS, "ind"), { recursive: true });
  let mida = 0;
  for (const [id, o] of Object.entries(r.ind)) {
    const s = JSON.stringify(o);
    mida += s.length;
    fs.writeFileSync(path.join(DATOS, "ind", id.replace(/[^\w-]/g, "_") + ".json"), s);
  }
  // Posición de cada municipio en cada indicador (para el resumen de la ficha): [más alto, más bajo, total, iguales]
  const pos = D.municipios.map(() => ({}));
  const mm = {};
  for (const [id, o] of Object.entries(r.ind)) {
    const v = o.u || o.v[o.v.length - 1];
    if (!v) continue;
    const nums = v.filter((x) => typeof x === "number").sort((a, b) => a - b);
    if (!nums.length) continue;
    mm[id] = [nums[0], nums[nums.length - 1]];
    const menors = (x) => { let lo = 0, hi = nums.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (nums[mid] < x) lo = mid + 1; else hi = mid; } return lo; };
    const fins = (x) => { let lo = 0, hi = nums.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (nums[mid] <= x) lo = mid + 1; else hi = mid; } return lo; };
    v.forEach((x, k) => { if (typeof x !== "number") return; const b = menors(x), f = fins(x); pos[k][id] = [nums.length - f + 1, b + 1, nums.length, f - b]; });
  }
  for (const [k, m] of D.municipios.entries()) {
    const d = path.join(DATOS, "mun", m.ine.slice(0, 2));
    fs.mkdirSync(d, { recursive: true });
    const tot = { ...m, _pos: pos[k] };
    if (cj) { tot._cj = cj.mun ? cj.mun[m.ine] || null : null; tot._xt = cj.xt && cj.xt.mun ? cj.xt.mun[m.ine] || null : null; }
    fs.writeFileSync(path.join(d, m.ine + ".json"), JSON.stringify(tot));
  }
  const sub = (o, ks) => { const r = {}; ks.forEach((k) => { if (o[k] != null) r[k] = o[k]; }); return Object.keys(r).length ? r : null; };
  D.municipios = D.municipios.map((m) => {
    const r = Object.fromEntries(Object.entries(m).filter(([k]) => CORE.has(k)));
    for (const [k, ks] of Object.entries(CORE_SUB)) if (m[k]) { const x = sub(m[k], ks); if (x) r[k] = x; }
    return r;
  });
  // Secciones censales por provincia (solo con muchas provincias: en España son 49 + 25 MB): datos/sec/<PP>.geojson y .json
  let secp = null;
  const provs = new Set(D.municipios.map((m) => m.ine.slice(0, 2)));
  const gsF = path.join(DATOS, "seccions.geojson"), sjF = path.join(DATOS, "seccions.json"), secD = path.join(DATOS, "sec");
  if (provs.size > 8 && fs.existsSync(gsF) && fs.existsSync(sjF)) {
    const gs = JSON.parse(fs.readFileSync(gsF, "utf8")), sj = JSON.parse(fs.readFileSync(sjF, "utf8"));
    const g = {}, j = {};
    gs.features.forEach((f) => { const pp = f.properties.cusec.slice(0, 2); (g[pp] = g[pp] || []).push(f); });
    Object.entries(sj).forEach(([k, x]) => { const pp = k.slice(0, 2); (j[pp] = j[pp] || {})[k] = x; });
    fs.rmSync(secD, { recursive: true, force: true });
    fs.mkdirSync(secD, { recursive: true });
    secp = Object.keys(g).sort();
    secp.forEach((pp) => {
      fs.writeFileSync(path.join(secD, pp + ".geojson"), JSON.stringify({ ...gs, features: g[pp] }));
      fs.writeFileSync(path.join(secD, pp + ".json"), JSON.stringify(j[pp] || {}));
    });
    fs.rmSync(gsF); fs.rmSync(sjF);
    log(`secciones partidas en ${secp.length} provincias`);
  } else if (fs.existsSync(secD)) secp = fs.readdirSync(secD).filter((f) => f.endsWith(".geojson")).map((f) => f.slice(0, 2)).sort();
  D.lazy = { anys: r.anys, buit: r.buit, buit_tots: true, vp: r.vp, mm, fitxer: Object.fromEntries(Object.keys(r.ind).map((id) => [id, id.replace(/[^\w-]/g, "_")])), ...(secp ? { secp } : {}) };
  fs.writeFileSync(path.join(DATOS, "municipios.json"), JSON.stringify(D));
  if (cj) {
    cj.mun = Object.fromEntries(Object.entries(cj.mun || {}).map(([k, o]) => [k, sub(o, CJ_CORE)]).filter(([, o]) => o));
    if (cj.xt) cj.xt.mun = {};
    fs.writeFileSync(cjF, JSON.stringify(cj));
  }
  console.log(`${Object.keys(r.ind).length} indicadores (${(mida / 1e6).toFixed(1)} MB), ${D.municipios.length} municipios; índice ${(fs.statSync(path.join(DATOS, "municipios.json")).size / 1e6).toFixed(1)} MB`);
})().catch((e) => { console.error(e); process.exit(1); });
