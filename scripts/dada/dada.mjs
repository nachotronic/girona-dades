// «Dato de la semana»: elige un dato de la provincia, dibuja la imagen para redes (castellano y catalán)
// y escribe el texto del post. No publica nada: el resultado es un borrador para revisar.
//
//   node scripts/dada/dada.mjs --dades <dir con conjuntura.json> --web web --sortida <dir> \
//        [--historial historial.json] [--data AAAA-MM-DD] [--id atur] [--url https://...] [--sense-imatges]
//
// Escribe en <sortida>/<data>/: es.png, ca.png, dada.json (dato elegido y ranking), post.md.
// El historial (qué se publicó cada semana y cuándo apareció cada periodo) evita repetir datos y temas.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { CANDIDATS } from "./candidats.mjs";

const arg = (k, d) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : d; };
const flag = (k) => process.argv.includes(`--${k}`);
const DADES = arg("dades", "web/datos");
const WEB = arg("web", "web");
const SORTIDA = arg("sortida", "build/dada");
const HIST = arg("historial", path.join(SORTIDA, "historial.json"));
const AVUI = arg("data", new Date().toISOString().slice(0, 10));
const URL_WEB = arg("url", "https://nachotronic.github.io/girona-dades/");
const FORCA = arg("id", null);

const cj = JSON.parse(fs.readFileSync(path.join(DADES, "conjuntura.json"), "utf8"));
const hist = fs.existsSync(HIST) ? JSON.parse(fs.readFileSync(HIST, "utf8")) : { setmanes: [], vist: {} };

// ---------- Formato ----------
const grup3 = (s) => s.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
const num = (v, dec = 0) => { const [e, d] = Math.abs(v).toFixed(dec).split("."); return (v < 0 ? "−" : "") + grup3(e) + (d ? "," + d : ""); };
const signe = (v, dec = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), dec);
const MESOS = {
  es: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
  ca: ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"],
};
const TRIM = { es: ["primer", "segundo", "tercer", "cuarto"], ca: ["primer", "segon", "tercer", "quart"] };
const vocal = (s) => /^[aeiouàèéíòóú]/i.test(s);
const deCa = (s) => (vocal(s) ? "d'" : "de ") + s;
const elCa = (s) => (vocal(s) ? "l'" : "el ") + s;
const anyCa = (a) => `del ${a}`;
const parsePer = (p) => (p.includes("T") ? { a: +p.slice(0, 4), t: +p.slice(5) } : { a: +p.slice(0, 4), m: +p.slice(5, 7) });
// Nombre del periodo sin año («noviembre», «tercer trimestre») y con año
const nomPer = (p, l) => { const x = parsePer(p); return x.m ? MESOS[l][x.m - 1] : `${TRIM[l][x.t - 1]} trimestre`; };
const ambAny = (p, l) => `${nomPer(p, l)} ${l === "es" ? "de " + parsePer(p).a : anyCa(parsePer(p).a)}`;
function omple(frase, p, l) {
  const x = parsePer(p);
  const fi = x.m ? p : `${x.a}-${String(x.t * 3).padStart(2, "0")}`;
  const r = {
    mes: ambAny(p, l),
    per: l === "es" ? `en ${x.m ? "" : "el "}${ambAny(p, l)}` : `${x.m ? "al" : "el"} ${ambAny(p, l)}`.replace(/^al ([aeiouàèéíòóú])/i, "a l'$1"),
    demes: deCa(ambAny(p, "ca")),
    fiper: ambAny(fi, "es"),
    alfiper: ("al " + ambAny(fi, "ca")).replace(/^al ([aeiouàèéíòóú])/i, "a l'$1"),
  };
  return frase.replace(/\{(\w+)\}/g, (_, k) => r[k]);
}
const T = {
  es: {
    titol: "Dato de la semana", vs: "en un año", punts: "puntos", cat: "Cataluña", esp: "España",
    font: "Fuente", mes: "más", menys: "menos",
    rec_max: (p, a) => `La cifra más alta de un ${p} desde que hay datos (${a})`,
    rec_min: (p, a) => `La cifra más baja de un ${p} desde que hay datos (${a})`,
    des_max: (p, a) => `La cifra más alta de un ${p} desde ${a}`,
    des_min: (p, a) => `La cifra más baja de un ${p} desde ${a}`,
    tot_max: (a) => `Máximo de toda la serie, que empieza en ${a}`,
    tot_min: (a) => `Mínimo de toda la serie, que empieza en ${a}`,
    var_post: (d, u, mes) => `${u === "pp" ? `${num(Math.abs(d), 1)} puntos` : `un ${num(Math.abs(d), 1)} %`} ${mes} que un año antes`,
    igual: "igual que un año antes",
    comp: (c) => `En ${c.map(([n, v]) => `${n}, ${v}`).join("; en ")}.`,
    mas: "Más datos, municipio a municipio",
    serie_lin: (a) => `Mes a mes desde ${a}`,
    serie_bar: (p) => `Cada ${p}, por años`,
  },
  ca: {
    titol: "Dada de la setmana", vs: "en un any", punts: "punts", cat: "Catalunya", esp: "Espanya",
    font: "Font", mes: "més", menys: "menys",
    rec_max: (p, a) => `La xifra més alta ${deCa(p)} des que hi ha dades (${a})`,
    rec_min: (p, a) => `La xifra més baixa ${deCa(p)} des que hi ha dades (${a})`,
    des_max: (p, a) => `La xifra més alta ${deCa(p)} des del ${a}`,
    des_min: (p, a) => `La xifra més baixa ${deCa(p)} des del ${a}`,
    tot_max: (a) => `Màxim de tota la sèrie, que comença el ${a}`,
    tot_min: (a) => `Mínim de tota la sèrie, que comença el ${a}`,
    var_post: (d, u, mes) => `${u === "pp" ? `${num(Math.abs(d), 1)} punts` : `un ${num(Math.abs(d), 1)} %`} ${mes} que un any abans`,
    igual: "igual que un any abans",
    comp: (c) => `A ${c.map(([n, v]) => `${n}, ${v}`).join("; a ")}.`,
    mas: "Més dades, municipi a municipi",
    serie_lin: (a) => `Mes a mes des del ${a}`,
    serie_bar: (p) => `Cada ${p}, per anys`,
  },
};

// ---------- Cálculo de cada candidato ----------
const ultIdx = (s) => { for (let i = s.length - 1; i >= 0; i--) if (s[i] != null) return i; return -1; };
const mediana = (xs) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null; };
const variacio = (c, v, ant) => (ant == null || v == null ? null : c.tipus === "taxa" ? v - ant : ant ? (v / ant - 1) * 100 : null);

function analitza(c) {
  const s = cj.prov[c.id];
  if (!s || !s.gi) return null;
  const pers = cj.per[c.per], salt = c.per === "m" ? 12 : 4;
  const gi = s.gi, i = ultIdx(gi);
  if (i < salt) return null;
  const p = pers[i], v = gi[i];
  const d = variacio(c, v, gi[i - salt]);
  if (d == null) return null;
  // Mismo mes (o trimestre) de los años anteriores
  const mateix = [];
  for (let j = i - salt; j >= 0; j -= salt) if (gi[j] != null) mateix.push({ a: parsePer(pers[j]).a, v: gi[j] });
  const a0 = mateix.length ? mateix[mateix.length - 1].a : parsePer(p).a;
  let rec = null;
  if (mateix.length >= 4) {
    if (mateix.every((x) => v > x.v)) rec = { k: "rec_max", a: a0 };
    else if (mateix.every((x) => v < x.v)) rec = { k: "rec_min", a: a0 };
    else {
      const sup = mateix.find((x) => x.v >= v), inf = mateix.find((x) => x.v <= v);
      const aAct = parsePer(p).a;
      if (inf && aAct - inf.a >= 3 && mateix.slice(0, mateix.indexOf(inf)).every((x) => v > x.v)) rec = { k: "des_max", a: inf.a };
      if (sup && aAct - sup.a >= 3 && mateix.slice(0, mateix.indexOf(sup)).every((x) => v < x.v)) rec = { k: "des_min", a: sup.a };
    }
  }
  // Récord de toda la serie (no tiene sentido en flujos mensuales, que son estacionales)
  let tot = null;
  if (c.tipus !== "flux") {
    const tots = gi.slice(0, i).filter((x) => x != null);
    if (tots.length >= 24 && tots.every((x) => v > x)) tot = { k: "tot_max", a: parsePer(pers[gi.findIndex((x) => x != null)]).a };
    if (tots.length >= 24 && tots.every((x) => v < x)) tot = { k: "tot_min", a: parsePer(pers[gi.findIndex((x) => x != null)]).a };
  }
  // Cuánto se sale de lo normal: variación frente a la mediana de las variaciones de la serie
  const vars = [];
  for (let j = salt; j < i; j++) { const x = variacio(c, gi[j], gi[j - salt]); if (x != null) vars.push(Math.abs(x)); }
  const med = mediana(vars) || 1;
  const z = Math.min(3, Math.abs(d) / med);
  // Comparación con Cataluña y España en el mismo periodo
  const comp = {};
  for (const k of ["cat", "esp"]) if (s[k] && s[k][i] != null && s[k][i - salt] != null) comp[k] = variacio(c, s[k][i], s[k][i - salt]);
  return { c, s, i, p, v, d, mateix, rec, tot, z, comp, pers, salt };
}

// Antigüedad del periodo (meses entre el final del periodo y hoy)
const edatMesos = (p) => { const x = parsePer(p), fi = x.m || x.t * 3; const [ay, am] = AVUI.split("-").map(Number); return (ay - x.a) * 12 + am - fi; };
const diesEntre = (a, b) => Math.round((new Date(b) - new Date(a)) / 864e5);

function puntua(r) {
  const vist = hist.vist[r.c.id];
  const primer = vist && vist.p === r.p ? vist.d : AVUI;
  const usat = hist.setmanes.some((w) => w.id === r.c.id && w.p === r.p);
  const motius = [];
  let sc = r.z; motius.push(`variación poco habitual ×${r.z.toFixed(1)}`);
  if (!r.c.creix) {
    if (r.tot) { sc += 3.5; motius.push(r.tot.k); }
    else if (r.rec) { sc += r.rec.k.startsWith("rec") ? 3 : 1.5; motius.push(r.rec.k); }
  }
  const nou = diesEntre(primer, AVUI);
  if (nou <= 8) { sc += 2; motius.push("dato nuevo esta semana"); } else if (nou <= 35) sc += 1;
  const edat = edatMesos(r.p);
  if (edat > (r.c.per === "m" ? 3 : 6)) { sc -= 3; motius.push(`dato antiguo (${edat} meses)`); }
  const recents = hist.setmanes.slice(-8);
  if (recents.some((w) => w.id === r.c.id)) { sc -= 2; motius.push("salió hace menos de 8 semanas"); }
  const ultima = hist.setmanes[hist.setmanes.length - 1];
  if (ultima && ultima.grup === r.c.grup) { sc -= 3; motius.push("mismo tema que la semana pasada"); }
  if (usat) { sc -= 100; motius.push("ya publicado"); }
  return { ...r, sc, motius, primer };
}

// Actualiza cuándo se vio por primera vez cada periodo
const resultats = CANDIDATS.map(analitza).filter(Boolean).map(puntua).sort((a, b) => b.sc - a.sc);
for (const r of resultats) hist.vist[r.c.id] = { p: r.p, d: r.primer };
const tria = FORCA ? resultats.find((r) => r.c.id === FORCA) : resultats[0];
if (!tria) { console.error("No hay ningún dato disponible"); process.exit(1); }

// ---------- Textos ----------
const fv = (r, v) => (r.c.tipus === "taxa" ? `${num(v, 1)} %` : num(v, 0) + (r.c.u ? ` ${r.c.u}` : ""));
const fd = (r, d) => (r.c.tipus === "taxa" ? `${signe(d, 1)} ${T.es.punts}` : `${signe(d, 1)} %`);
function textos(r, l) {
  const tx = T[l], c = r.c;
  const pNom = nomPer(r.p, l);
  const destacat = r.tot ? tx[r.tot.k](r.tot.a) : r.rec ? tx[r.rec.k](pNom, r.rec.a) : null;
  const dTxt = Math.abs(r.d) < 0.05 ? tx.igual : tx.var_post(r.d, c.tipus === "taxa" ? "pp" : "%", r.d > 0 ? tx.mes : tx.menys);
  const comp = Object.entries(r.comp).map(([k, d]) => [tx[k], c.tipus === "taxa" ? `${signe(d, 1)} ${tx.punts}` : `${signe(d, 1)} %`]);
  const frase = omple(c[l][1], r.p, l);
  const font = typeof c.font === "string" ? c.font : c.font[l];
  const url = `${URL_WEB}?lang=${l}#s-conj`;
  const post = [
    `${frase}: ${fv(r, r.v)}, ${dTxt}.${destacat ? ` ${destacat}.` : ""}`,
    comp.length ? tx.comp(comp) : "",
    "",
    `${tx.mas}: ${url}`,
    `${tx.font}: ${font}.`,
  ].filter((x, k) => x || k === 2).join("\n");
  return { titol: tx.titol, xifra: fv(r, r.v), unitat: c[l][0], frase, destacat, delta: `${c.tipus === "taxa" ? `${signe(r.d, 1)} ${tx.punts}` : `${signe(r.d, 1)} %`} ${tx.vs}`, comp, font, url, post, pNom, ambAny: ambAny(r.p, l) };
}

// ---------- Gráfico (SVG) ----------
function grafic(r, l) {
  const W = 952, H = 470, mL = 8, mR = 8, mT = 56, mB = 58;
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const tx = T[l];
  if (r.c.tipus === "taxa") {
    // Línea: Girona frente a España (o Cataluña), últimos 6 años
    let i0 = Math.max(0, r.i - r.salt * 6 + 1);
    while (i0 < r.i && ((parsePer(r.pers[i0]).m || parsePer(r.pers[i0]).t) !== 1)) i0++;
    const ref = r.s.esp ? "esp" : r.s.cat ? "cat" : null;
    const series = [["gi", "Girona", "#e3001b"], ...(ref ? [[ref, tx[ref], "#0f1113"]] : [])];
    const vals = series.flatMap(([k]) => r.s[k].slice(i0, r.i + 1)).filter((x) => x != null);
    let lo = Math.min(0, ...vals), hi = Math.max(...vals);
    const pas = [1, 2, 5, 10, 20, 25, 50].find((p) => (hi - lo) / p <= 5) || 100;
    lo = Math.floor(lo / pas) * pas; hi = Math.ceil(hi / pas) * pas;
    const dreta = series.length > 1 ? 250 : 130;
    const x = (j) => mL + ((j - i0) / (r.i - i0)) * (W - mL - mR - dreta);
    const y = (v) => mT + 20 + (1 - (v - lo) / (hi - lo)) * (H - mT - 20 - mB);
    let g = `<text x="0" y="22" class="sub">${esc(tx.serie_lin(parsePer(r.pers[i0]).a))}</text>`;
    let ticks = "";
    for (let v = lo; v <= hi + 1e-9; v += pas) { g += `<line x1="0" x2="${W - dreta + 20}" y1="${y(v)}" y2="${y(v)}" class="${v === lo ? "eix" : "gr"}"/>`; ticks += `<text x="0" y="${y(v) - 8}" class="tick">${num(v, 0)} %</text>`; }
    for (let j = i0; j <= r.i; j++) { const x_ = parsePer(r.pers[j]); if ((x_.m || x_.t) === 1) g += `<text x="${x(j)}" y="${H - 18}" class="tick" text-anchor="${j === i0 ? "start" : "middle"}">${x_.a}</text>`; }
    const etiq = [];
    for (const [k, nom, col] of series) {
      let d = "", ok = false;
      for (let j = i0; j <= r.i; j++) { const v = r.s[k][j]; if (v == null) { ok = false; continue; } d += `${ok ? "L" : "M"}${x(j).toFixed(1)},${y(v).toFixed(1)}`; ok = true; }
      g += `<path d="${d}" fill="none" stroke="${col}" stroke-width="${k === "gi" ? 5 : 3}" stroke-linejoin="round"/>`;
      const jl = ultIdx(r.s[k].slice(0, r.i + 1));
      etiq.push({ y: y(r.s[k][jl]), x: x(jl), nom, v: r.s[k][jl], col });
    }
    if (etiq.length === 2 && Math.abs(etiq[0].y - etiq[1].y) < 40) { const s_ = etiq[0].y < etiq[1].y ? -1 : 1; const m_ = (etiq[0].y + etiq[1].y) / 2; etiq[0].y = m_ + s_ * 20; etiq[1].y = m_ - s_ * 20; }
    g += ticks;
    for (const e of etiq) g += `<circle cx="${e.x}" cy="${y(e.v)}" r="7" fill="${e.col}"/>`;
    for (const e of etiq) g += `<text x="${W - dreta + 34}" y="${e.y + 8}" class="lab" fill="#0f1113">${series.length > 1 ? esc(e.nom) + " " : ""}${num(e.v, 1)} %</text>`;
    return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${g}</svg>`;
  }
  // Barras: el mismo mes (o trimestre) de cada año; el último, en rojo
  const punts = [...r.mateix].reverse().concat([{ a: parsePer(r.p).a, v: r.v }]).slice(-9);
  const hi = Math.max(...punts.map((p) => p.v)) * 1.12;
  const bw = (W - mL - mR) / punts.length, gap = Math.min(26, bw * 0.28);
  const y = (v) => mT + (1 - v / hi) * (H - mT - mB);
  let g = `<text x="0" y="22" class="sub">${esc(tx.serie_bar(nomPer(r.p, l)))}</text>`;
  g += `<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" class="eix"/>`;
  punts.forEach((p, k) => {
    const x = mL + k * bw + gap / 2, w = bw - gap, ult = k === punts.length - 1;
    g += `<rect x="${x}" y="${y(p.v)}" width="${w}" height="${y(0) - y(p.v)}" fill="${ult ? "#e3001b" : "#b9bdc3"}"/>`;
    g += `<text x="${x + w / 2}" y="${H - 18}" class="tick${ult ? " fort" : ""}" text-anchor="middle">${p.a}</text>`;
    if (ult || k === 0 || p.v === Math.max(...punts.map((q) => q.v)) || p.v === Math.min(...punts.map((q) => q.v)))
      g += `<text x="${x + w / 2}" y="${y(p.v) - 12}" class="val${ult ? " fort" : ""}" text-anchor="middle">${esc(compacte(p.v, r))}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${g}</svg>`;
}
const compacte = (v, r) => (v >= 1e6 ? `${num(v / 1e6, 2)} M` : v >= 1e5 && !r.c.u ? `${num(v / 1e3, 0)} mil` : num(v, 0));

// ---------- Página que se fotografía ----------
function pagina(r, l) {
  const t = textos(r, l);
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const fonts = path.resolve(WEB, "fonts");
  const logo = fs.readFileSync(path.join(WEB, "logo-blanc.svg"), "utf8");
  const mida = t.xifra.length <= 6 ? 250 : t.xifra.length <= 9 ? 210 : t.xifra.length <= 12 ? 170 : 140;
  const up = r.d > 0.05 ? "▲" : r.d < -0.05 ? "▼" : "■";
  const domini = URL_WEB.replace(/^https?:\/\//, "").replace(/\/$/, "");
  return `<!doctype html><html lang="${l}"><head><meta charset="utf-8"><style>
@font-face{font-family:Archivo;src:url("file://${fonts}/archivo-latin-wdth-normal.woff2") format("woff2-variations");font-weight:100 900;font-stretch:62% 125%}
@font-face{font-family:Plex;src:url("file://${fonts}/ibm-plex-mono-latin-400-normal.woff2")}
@font-face{font-family:Plex;font-weight:500;src:url("file://${fonts}/ibm-plex-mono-latin-500-normal.woff2")}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;background:#fff;color:#0f1113;font-family:Archivo,sans-serif;display:flex;flex-direction:column}
.cap{background:#0f1113;height:112px;display:flex;align-items:center;justify-content:space-between;padding:0 64px}
.cap svg{height:44px;width:auto}
.eti{font-family:Plex;font-weight:500;font-size:24px;letter-spacing:.12em;text-transform:uppercase;color:#fff;border-left:10px solid #e3001b;padding-left:16px}
main{flex:1;padding:52px 64px 0;display:flex;flex-direction:column}
.per{font-family:Plex;font-size:24px;letter-spacing:.1em;text-transform:uppercase;color:#464a50}
.xifra{font-stretch:72%;font-weight:800;font-size:${mida}px;line-height:.92;letter-spacing:-.01em;margin-top:18px}
.uni{font-stretch:72%;font-weight:700;font-size:58px;line-height:1.02;margin-top:8px}
.fila{display:flex;align-items:center;gap:22px;margin-top:28px;flex-wrap:wrap}
.delta{font-family:Plex;font-weight:500;font-size:30px;border:3px solid #0f1113;padding:8px 16px}
.dest{font-stretch:85%;font-weight:700;font-size:31px;color:#e3001b;line-height:1.15}
.frase{font-size:27px;line-height:1.3;color:#464a50;margin:22px 0 28px;max-width:930px}
.graf{margin-top:auto;padding-bottom:6px;border-bottom:2px solid #0f1113}
.graf .sub{font-family:Plex;font-size:21px;fill:#6f747b;letter-spacing:.04em}
.graf .tick{font-family:Plex;font-size:21px;fill:#6f747b;paint-order:stroke;stroke:#fff;stroke-width:8px;stroke-linejoin:round}
.graf .tick.fort,.graf .val.fort{fill:#0f1113;font-weight:500}
.graf .val{font-family:Plex;font-size:21px;fill:#464a50}
.graf .lab{font-family:Plex;font-weight:500;font-size:22px}
.graf .gr{stroke:#e6e8ea;stroke-width:2}
.graf .eix{stroke:#0f1113;stroke-width:2}
.comp{font-family:Plex;font-size:22px;color:#464a50;padding:14px 0 10px;border-top:2px solid #e6e8ea;margin-top:4px}
.peu{display:flex;justify-content:space-between;align-items:center;padding:20px 64px 34px;font-family:Plex;font-size:21px;color:#464a50}
.peu b{color:#0f1113;font-weight:500}
</style></head><body>
<div class="cap">${logo}<span class="eti">${esc(t.titol)}</span></div>
<main>
<div class="per">${esc(t.ambAny)}</div>
<div class="xifra">${esc(t.xifra)}</div>
<div class="uni">${esc(t.unitat)}</div>
<div class="fila"><span class="delta">${up} ${esc(t.delta)}</span>${t.destacat ? `<span class="dest">${esc(t.destacat)}</span>` : ""}</div>
<div class="frase">${esc(t.frase)}</div>
<div class="graf">${grafic(r, l)}
${t.comp.length ? `<div class="comp">` : ""}${t.comp.map(([n, v]) => `${esc(n)} <b style="color:#0f1113;font-weight:500">${esc(v)}</b>`).join("&nbsp;&nbsp;·&nbsp;&nbsp;")}${t.comp.length ? "</div>" : ""}</div>
</main>
<div class="peu"><span>${esc(T[l].font)}: ${esc(t.font)}</span><b>${esc(domini)}</b></div>
</body></html>`;
}

// ---------- Salida ----------
const dir = path.join(SORTIDA, AVUI);
fs.mkdirSync(dir, { recursive: true });
const txt = { es: textos(tria, "es"), ca: textos(tria, "ca") };
const resum = {
  data: AVUI, id: tria.c.id, p: tria.p, grup: tria.c.grup, valor: tria.v, variacio: Math.round(tria.d * 10) / 10,
  textos: { es: txt.es.post, ca: txt.ca.post },
  ranking: resultats.slice(0, 10).map((r) => ({ id: r.c.id, p: r.p, punts: Math.round(r.sc * 10) / 10, motius: r.motius })),
};
fs.writeFileSync(path.join(dir, "dada.json"), JSON.stringify(resum, null, 1));
const md = `# ${T.es.titol} · ${AVUI}

![es](es.png)

## Castellano

${txt.es.post}

## Català

${txt.ca.post}

---
Candidatos de esta semana (puntos):
${resum.ranking.map((r) => `- ${r.id} ${r.p}: ${r.punts} (${r.motius.join(", ")})`).join("\n")}
`;
fs.writeFileSync(path.join(dir, "post.md"), md);
for (const l of ["es", "ca"]) fs.writeFileSync(path.join(dir, `${l}.html`), pagina(tria, l));

if (!flag("sense-imatges")) {
  const { chromium } = createRequire(import.meta.url)("playwright");
  const nav = await chromium.launch();
  const pg = await nav.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
  for (const l of ["es", "ca"]) {
    await pg.goto("file://" + path.resolve(dir, `${l}.html`));
    await pg.evaluate(() => document.fonts.ready);
    await pg.screenshot({ path: path.join(dir, `${l}.png`) });
  }
  await nav.close();
}
for (const l of ["es", "ca"]) fs.rmSync(path.join(dir, `${l}.html`), { force: true });
if (!flag("prova")) {
  hist.setmanes = hist.setmanes.filter((w) => w.data !== AVUI).concat([{ data: AVUI, id: tria.c.id, p: tria.p, grup: tria.c.grup }]);
}
fs.writeFileSync(HIST, JSON.stringify(hist, null, 1));
console.log(`Dato elegido: ${tria.c.id} ${tria.p} (${tria.sc.toFixed(1)} puntos) -> ${dir}`);
console.log(txt.es.post);
