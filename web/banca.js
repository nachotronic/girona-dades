"use strict";
/* Banca i pensions a «La província»: crèdits i dipòsits (Banc d'Espanya), Euríbor (BCE) i pensions contributives
   (Seguretat Social). Gràfics a D.prov (bde_*, euribor, ss_*); textos, noms de grup i titulars per a provincia.js. */
(function () {
  if (!window.PG) return;
  const ca = {
    bde_cred: ["Crèdit a famílies i empreses", "Crèdit dels bancs a llars i empreses per habitant (€)"],
    h_bde_cred: (v, t, c, e, mx, tmx) => `Els bancs tenen prestats <b>${v} € per habitant</b> a les famílies i empreses de la província (${t})${c ? `; a Catalunya, ${c} €` : ""}; a Espanya, ${e} €. En total, ${mx}.`,
    bde_dep: ["Estalvi al banc", "Dipòsits de llars i empreses per habitant (€)"],
    h_bde_dep: (v, t, c, e) => `Les famílies i empreses de la província tenen <b>${v} € per habitant</b> en dipòsits bancaris (${t})${c ? `; a Catalunya, ${c} €` : ""}; a Espanya, ${e} €.`,
    bde_ratio: ["Crèdit sobre dipòsits", "Crèdit a llars i empreses per cada 100 € dipositats"],
    h_bde_ratio: (v, t, mx, tmx) => `Per cada 100 € dipositats, els bancs presten <b>${v} €</b> a la província (${t}). El màxim va ser de ${mx} € el ${tmx}, en plena bombolla.`,
    bde_total: (c, mx, tmx) => `${c} milers de milions de crèdit, davant dels ${mx} del màxim (${tmx})`,
    euribor: ["Euríbor", "Euríbor a un any, mitjana mensual (%)"],
    euribor_noms: { gi: "Euríbor a 1 any" },
    h_euribor: (v, m, v1, m1, mx, mmx) => `L'Euríbor a un any, la referència de la majoria d'hipoteques variables, era del <b>${v} %</b> ${m}. Un any abans, del ${v1} %. El màxim va ser del ${mx} % (${mmx}).`,
    ss_classe: ["Pensions de la Seguretat Social", "Pensió contributiva mitjana per classe (€ al mes)"],
    h_ss_classe: (n, v, m, c, e, j) => `<b>${n}</b> pensions contributives a la província (${m}), de ${v} € al mes de mitjana${c ? ` (Catalunya, ${c} €` : " ("}${c ? "; " : ""}Espanya, ${e} €). La de jubilació, ${j} €.`,
    ss_sexe: ["Pensió de jubilació d'homes i dones", "Pensió de jubilació mitjana (€ al mes)"],
    h_ss_sexe: (h, d, p, m) => `Una dona jubilada de la província cobra <b>${d} €</b> al mes de mitjana i un home, ${h} €: <b>un ${p} menys</b> (${m}).`,
    ss_trams: ["Quant cobren els pensionistes", "Pensions contributives per import mensual (% del total)"],
    h_ss_trams: (p, c, e, m) => `El <b>${p}</b> de les pensions de la província no arriben als 900 € al mes (${m})${c ? `; a Catalunya, el ${c}` : ""}; a Espanya, el ${e}.`,
    ss: { jub: "Jubilació", viud: "Viduïtat", incap: "Incapacitat permanent", orf: "Orfandat", h: "Homes", d: "Dones", t600: "Fins a 600 €", t900: "De 600 a 900 €", t1200: "De 900 a 1.200 €", t2000: "De 1.200 a 2.000 €", t3000: "De 2.000 a 3.000 €", t3000m: "Més de 3.000 €" },
    pens: "pensions", pens_1: "pensió",
    ofb_h: ["Oficines bancàries", "Oficines de bancs i caixes per 10.000 habitants"],
    h_ofb_h: (v, t, n, n0, t0, c, e) => `Queden <b>${n} oficines bancàries</b> a la província (${t}), ${v} per cada 10.000 habitants${c ? `; a Catalunya, ${c}` : ""}; a Espanya, ${e}. El ${t0} n'hi havia ${n0}.`,
    ofb_sense: ["Gent sense banc al poble", "Població que viu en un municipi sense cap oficina bancària (%)"],
    h_ofb_sense: (p, n, m, tot, t) => `<b>${n} persones</b> (el ${p} de la població) viuen en un dels <b>${m} municipis</b> de ${tot} que no tenen cap oficina bancària (${t}).`,
    font_ofb: "Font: Banc d'Espanya, Registre d'oficines d'entitats supervisades (oficines operatives d'entitats de crèdit), i INE (població)",
    font_bde: "Font: Banc d'Espanya, Butlletí estadístic (quadre 4.28), i INE (població). Llars i empreses: «altres sectors residents», sense administracions públiques",
    font_ecb: "Font: Banc Central Europeu",
    font_ss: "Font: Seguretat Social, pensions contributives en vigor per províncies",
  };
  const es = {
    bde_cred: ["Crédito a familias y empresas", "Crédito de los bancos a hogares y empresas por habitante (€)"],
    h_bde_cred: (v, t, c, e, mx, tmx) => `Los bancos tienen prestados <b>${v} € por habitante</b> a las familias y empresas de la provincia (${t})${c ? `; en Cataluña, ${c} €` : ""}; en España, ${e} €. En total, ${mx}.`,
    bde_dep: ["Ahorro en el banco", "Depósitos de hogares y empresas por habitante (€)"],
    h_bde_dep: (v, t, c, e) => `Las familias y empresas de la provincia tienen <b>${v} € por habitante</b> en depósitos bancarios (${t})${c ? `; en Cataluña, ${c} €` : ""}; en España, ${e} €.`,
    bde_ratio: ["Crédito sobre depósitos", "Crédito a hogares y empresas por cada 100 € depositados"],
    h_bde_ratio: (v, t, mx, tmx) => `Por cada 100 € depositados, los bancos prestan <b>${v} €</b> en la provincia (${t}). El máximo fue de ${mx} € en ${tmx}, en plena burbuja.`,
    bde_total: (c, mx, tmx) => `${c} miles de millones de crédito, frente a los ${mx} del máximo (${tmx})`,
    euribor: ["Euríbor", "Euríbor a un año, media mensual (%)"],
    euribor_noms: { gi: "Euríbor a 1 año" },
    h_euribor: (v, m, v1, m1, mx, mmx) => `El Euríbor a un año, la referencia de la mayoría de hipotecas variables, estaba en el <b>${v} %</b> en ${m}. Un año antes, en el ${v1} %. El máximo fue del ${mx} % (${mmx}).`,
    ss_classe: ["Pensiones de la Seguridad Social", "Pensión contributiva media por clase (€ al mes)"],
    h_ss_classe: (n, v, m, c, e, j) => `<b>${n}</b> pensiones contributivas en la provincia (${m}), de ${v} € al mes de media${c ? ` (Cataluña, ${c} €` : " ("}${c ? "; " : ""}España, ${e} €). La de jubilación, ${j} €.`,
    ss_sexe: ["Pensión de jubilación de hombres y mujeres", "Pensión de jubilación media (€ al mes)"],
    h_ss_sexe: (h, d, p, m) => `Una mujer jubilada de la provincia cobra <b>${d} €</b> al mes de media y un hombre, ${h} €: <b>un ${p} menos</b> (${m}).`,
    ss_trams: ["Cuánto cobran los pensionistas", "Pensiones contributivas por importe mensual (% del total)"],
    h_ss_trams: (p, c, e, m) => `El <b>${p}</b> de las pensiones de la provincia no llegan a 900 € al mes (${m})${c ? `; en Cataluña, el ${c}` : ""}; en España, el ${e}.`,
    ss: { jub: "Jubilación", viud: "Viudedad", incap: "Incapacidad permanente", orf: "Orfandad", h: "Hombres", d: "Mujeres", t600: "Hasta 600 €", t900: "De 600 a 900 €", t1200: "De 900 a 1.200 €", t2000: "De 1.200 a 2.000 €", t3000: "De 2.000 a 3.000 €", t3000m: "Más de 3.000 €" },
    pens: "pensiones", pens_1: "pensión",
    ofb_h: ["Oficinas bancarias", "Oficinas de bancos y cajas por 10.000 habitantes"],
    h_ofb_h: (v, t, n, n0, t0, c, e) => `Quedan <b>${n} oficinas bancarias</b> en la provincia (${t}), ${v} por cada 10.000 habitantes${c ? `; en Cataluña, ${c}` : ""}; en España, ${e}. En ${t0} había ${n0}.`,
    ofb_sense: ["Gente sin banco en el pueblo", "Población que vive en un municipio sin ninguna oficina bancaria (%)"],
    h_ofb_sense: (p, n, m, tot, t) => `<b>${n} personas</b> (el ${p} de la población) viven en uno de los <b>${m} municipios</b> de ${tot} que no tienen ninguna oficina bancaria (${t}).`,
    font_ofb: "Fuente: Banco de España, Registro de oficinas de entidades supervisadas (oficinas operativas de entidades de crédito), e INE (población)",
    font_bde: "Fuente: Banco de España, Boletín estadístico (cuadro 4.28), e INE (población). Hogares y empresas: «otros sectores residentes», sin administraciones públicas",
    font_ecb: "Fuente: Banco Central Europeo",
    font_ss: "Fuente: Seguridad Social, pensiones contributivas en vigor por provincias",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("ss:") ? T().ss[c.slice(3)] : null));
  const ul = (s) => (s && s.length ? s[s.length - 1] : null);
  const et = (e) => window.PG.etiqueta(e);
  const mesTxt = (m) => et(m).toLowerCase();
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  window.PG.titular((id, sp) => {
    if (!/^(bde_|ss_|ofb_|euribor$)/.test(id)) return null;
    const s = sp.series || {}, g = ul(s.gi), gs = sp.grups || [];
    const at = (k) => (g && s[k] ? s[k].find((q) => q[0] === g[0]) || null : null), c = window.TERR ? null : at("cat"), e = at("esp");
    if (id === "bde_cred" && g) { const a = sp.abs || {}; return tt(tp("h_bde_cred", fmt(g[2]), et(g[1]), c ? fmt(c[2]) : null, e ? fmt(e[2]) : "–", tp("bde_total", fmt(a.cred, 1), fmt(a.max, 1), et(a.tmax || "")))); }
    if (id === "bde_dep" && g) return tt(tp("h_bde_dep", fmt(g[2]), et(g[1]), c ? fmt(c[2]) : null, e ? fmt(e[2]) : "–"));
    if (id === "bde_ratio" && g) { const mx = s.gi.reduce((a, b) => (b[2] > a[2] ? b : a)); return tt(tp("h_bde_ratio", fmt(g[2]), et(g[1]), fmt(mx[2]), et(mx[1]))); }
    if (id === "ofb_h" && g) { const a = sp.abs || {}; return tt(tp("h_ofb_h", fmt(g[2], 1), et(g[1]), fmt(a.n), fmt(a.n0), et(a.t0 || ""), c ? fmt(c[2], 1) : null, e ? fmt(e[2], 1) : "–")); }
    if (id === "ofb_sense" && g) { const a = sp.abs || {}; return tt(tp("h_ofb_sense", pct(g[2], 1), fmt(a.pob), fmt(a.mun), fmt(a.tot), et(a.t || g[1]))); }
    if (id === "euribor" && g) {
      const a = s.gi.find((q) => q[1] === `${+g[1].slice(0, 4) - 1}${g[1].slice(4)}`), mx = s.gi.reduce((x, y) => (y[2] > x[2] ? y : x));
      return tp("h_euribor", fmt(g[2], 2), mesTxt(g[1]), a ? fmt(a[2], 2) : "–", a ? a[1] : "", fmt(mx[2], 2), mesTxt(mx[1]));
    }
    if (id === "ss_classe") { const a = sp.abs || {}, j = gs.find((x) => x.g === "jub"); return tt(tp("h_ss_classe", fmt(a.n), fmt(a.gi), mesTxt(sp.mes), window.TERR ? null : fmt(a.cat), fmt(a.esp), j ? fmt(j.gi) : "–")); }
    if (id === "ss_sexe") { const h = gs.find((x) => x.g === "h"), d = gs.find((x) => x.g === "d"); return h && d ? tt(tp("h_ss_sexe", fmt(h.gi), fmt(d.gi), pct((1 - d.gi / h.gi) * 100, 0), mesTxt(sp.mes))) : ""; }
    if (id === "ss_trams") { const sm = (k) => gs.filter((x) => x.g === "t600" || x.g === "t900").reduce((a, x) => a + (x[k] || 0), 0); return tt(tp("h_ss_trams", pct(sm("gi"), 0), window.TERR ? null : pct(sm("cat"), 0), pct(sm("esp"), 0), mesTxt(sp.mes))); }
    return "";
  });
})();
