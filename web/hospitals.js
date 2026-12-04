"use strict";
/* Hospitals a la secció Salut: Catàleg Nacional d'Hospitals (Ministeri de Sanitat). Gràfics a D.salut (hosp_*);
   textos, noms de grup i titulars per a provincia.js. */
(function () {
  if (!window.PG) return;
  const ca = {
    hosp_llits: ["Llits d'hospital", "Llits per cada 1.000 habitants, per tipus d'hospital"],
    h_hosp_llits: (n, h, v, c, e, a) => `La província té <b>${n} llits d'hospital</b> en ${h} centres: <b>${v} per cada 1.000 habitants</b>${c ? ` (Catalunya, ${c}` : " ("}${c ? "; " : ""}Espanya, ${e}). Dades del catàleg del ${a}.`,
    hosp_evol: ["Llits d'hospital, any a any", "Llits per cada 1.000 habitants"],
    hosp_dep: ["Qui gestiona els llits", "Llits segons la titularitat de l'hospital i el concert amb la sanitat pública (%)"],
    h_hosp_dep: (p, x, v, c, e) => `El <b>${p}</b> dels llits de la província són d'hospitals públics i el ${x}, de centres privats o d'entitats sense afany de lucre integrats a la xarxa pública. Només el <b>${v}</b> són de la privada sense concert${c ? ` (Catalunya, ${c}` : " ("}${c ? "; " : ""}Espanya, ${e}).`,
    hosp_equip: ["Aparells d'alta tecnologia", "Equips per cada 100.000 habitants"],
    h_hosp_equip: (t, r, tv, rv, te, re, d, dv, de) => `Els hospitals de la província tenen <b>${t} TAC</b> i <b>${r} ressonàncies magnètiques</b>: ${tv} i ${rv} per cada 100.000 habitants (Espanya, ${te} i ${re}). I ${d} llocs de diàlisi, ${dv} per cada 100.000 (Espanya, ${de}).`,
    hosp_llista: ["Hospital per hospital", "Llits de cada hospital"],
    h_hosp_llista: (h, n, h2, n2) => `El més gran és <b>${h}</b>, amb ${n} llits; el segueix ${h2}, amb ${n2}.`,
    h_hosp_evol: (v, a, v0, a0) => `La província tenia <b>${v} llits per cada 1.000 habitants</b> el ${a}, davant dels ${v0} del ${a0}.`,
    hs: { gen: "Generals", mle: "Mitja i llarga estada", sm: "Salut mental", alt: "Altres i especialitzats",
      pub: "Hospitals públics", xhup: "Privats a la xarxa pública", conc: "Privats amb concert parcial", priv: "Privats sense concert",
      tac: "TAC", rmn: "Ressonància magnètica", mamo: "Mamògraf", ali: "Accelerador lineal (radioteràpia)", hem: "Sala d'hemodinàmica", pet: "PET" },
    equips: "equips", equips_1: "equip",
    font_hosp: "Font: Ministeri de Sanitat, Catàleg Nacional d'Hospitals, i INE (població)",
  };
  const es = {
    hosp_llits: ["Camas de hospital", "Camas por cada 1.000 habitantes, por tipo de hospital"],
    h_hosp_llits: (n, h, v, c, e, a) => `La provincia tiene <b>${n} camas de hospital</b> en ${h} centros: <b>${v} por cada 1.000 habitantes</b>${c ? ` (Cataluña, ${c}` : " ("}${c ? "; " : ""}España, ${e}). Datos del catálogo de ${a}.`,
    hosp_evol: ["Camas de hospital, año a año", "Camas por cada 1.000 habitantes"],
    hosp_dep: ["Quién gestiona las camas", "Camas según la titularidad del hospital y el concierto con la sanidad pública (%)"],
    h_hosp_dep: (p, x, v, c, e) => `El <b>${p}</b> de las camas de la provincia son de hospitales públicos y el ${x}, de centros privados o de entidades sin ánimo de lucro integrados en la red pública. Solo el <b>${v}</b> son de la privada sin concierto${c ? ` (Cataluña, ${c}` : " ("}${c ? "; " : ""}España, ${e}).`,
    hosp_equip: ["Aparatos de alta tecnología", "Equipos por cada 100.000 habitantes"],
    h_hosp_equip: (t, r, tv, rv, te, re, d, dv, de) => `Los hospitales de la provincia tienen <b>${t} TAC</b> y <b>${r} resonancias magnéticas</b>: ${tv} y ${rv} por cada 100.000 habitantes (España, ${te} y ${re}). Y ${d} puestos de diálisis, ${dv} por cada 100.000 (España, ${de}).`,
    hosp_llista: ["Hospital por hospital", "Camas de cada hospital"],
    h_hosp_llista: (h, n, h2, n2) => `El más grande es <b>${h}</b>, con ${n} camas; le sigue ${h2}, con ${n2}.`,
    h_hosp_evol: (v, a, v0, a0) => `La provincia tenía <b>${v} camas por cada 1.000 habitantes</b> en ${a}, frente a las ${v0} de ${a0}.`,
    hs: { gen: "Generales", mle: "Media y larga estancia", sm: "Salud mental", alt: "Otros y especializados",
      pub: "Hospitales públicos", xhup: "Privados en la red pública", conc: "Privados con concierto parcial", priv: "Privados sin concierto",
      tac: "TAC", rmn: "Resonancia magnética", mamo: "Mamógrafo", ali: "Acelerador lineal (radioterapia)", hem: "Sala de hemodinámica", pet: "PET" },
    equips: "equipos", equips_1: "equipo",
    font_hosp: "Fuente: Ministerio de Sanidad, Catálogo Nacional de Hospitales, e INE (población)",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("hs:") ? T().hs[c.slice(3)] : null));
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  const f2 = (v) => (v == null ? "–" : fmt(v, 2));
  const p0 = (v) => (v == null ? null : pct(v, 0));
  window.PG.titular((id, sp) => {
    if (!/^hosp_/.test(id)) return null;
    const gs = sp.grups || [], a = sp.abs || {}, cat = !window.TERR;
    const gr = (k) => gs.find((x) => x.g === k) || {};
    if (id === "hosp_llits") return tt(tp("h_hosp_llits", fmt(a.llits), fmt(a.n), f2(a.gi), cat && a.cat != null ? f2(a.cat) : null, f2(a.esp), sp.any));
    if (id === "hosp_dep") { const p = gr("pub"), x = gr("xhup"), v = gr("priv"); return tt(tp("h_hosp_dep", p0(p.gi), p0(x.gi), p0(v.gi), cat ? p0(v.cat) : null, p0(v.esp))); }
    if (id === "hosp_equip") { const t = gr("tac"), r = gr("rmn"), d = a.dial || {}; return tt(tp("h_hosp_equip", fmt(t.n), fmt(r.n), f2(t.gi), f2(r.gi), f2(t.esp), f2(r.esp), fmt(a.n_dial), fmt(d.gi, 1), fmt(d.esp, 1))); }
    if (id === "hosp_llista") return gs.length > 1 ? tp("h_hosp_llista", gs[0].g, fmt(gs[0].gi), gs[1].g, fmt(gs[1].gi)) : "";
    if (id === "hosp_evol") { const s = (sp.series || {}).gi || []; return s.length > 1 ? tt(tp("h_hosp_evol", f2(s[s.length - 1][2]), s[s.length - 1][1], f2(s[0][2]), s[0][1])) : ""; }
    return "";
  });
})();
