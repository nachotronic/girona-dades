"use strict";
/* Subhastes d'immobles del Portal de Subastas del BOE a «La província» (D.prov: sub_evol, sub_origen). */
(function () {
  if (!window.PG) return;
  const ca = {
    sub_evol: ["Subhastes d'immobles", "Subhastes d'immobles publicades al BOE cada any"],
    h_sub_evol: (n, a, mx, amx, c) => `<b>${n} subhastes d'immobles</b> a la província el ${a}, davant de les ${mx} del ${amx}. El ${c} s'acaben cancel·lant (sovint perquè el deutor paga o arriba a un acord).`,
    sub_origen: ["Qui subhasta pisos i terrenys", "Subhastes d'immobles segons qui les convoca (% del total)"],
    h_sub_origen: (g, p, a0, a1, n) => `El <b>${p}</b> de les ${n} subhastes d'immobles del ${a0} al ${a1} les van convocar <b>${g}</b>.`,
    sub: { jud: "els jutjats", aeat: "l'Agència Tributària", ss: "la Seguretat Social", not: "els notaris", reg: "els registradors (venda extrajudicial)", conc: "els jutjats mercantils (concursos)", alt: "altres" },
    sub_g: { jud: "Jutjats", aeat: "Agència Tributària", ss: "Seguretat Social", not: "Notaris", reg: "Registradors (venda extrajudicial)", conc: "Jutjats mercantils (concursos)", alt: "Altres" },
    sub_noms: { gi: "Subhastes d'immobles" },
    subs: "subhastes", subs_1: "subhasta",
    font_sub: "Font: BOE, Portal de Subastas (immobles situats a la província). L'any és el de publicació; l'últim, provisional",
  };
  const es = {
    sub_evol: ["Subastas de inmuebles", "Subastas de inmuebles publicadas en el BOE cada año"],
    h_sub_evol: (n, a, mx, amx, c) => `<b>${n} subastas de inmuebles</b> en la provincia en ${a}, frente a las ${mx} de ${amx}. El ${c} acaban cancelándose (a menudo porque el deudor paga o llega a un acuerdo).`,
    sub_origen: ["Quién subasta pisos y terrenos", "Subastas de inmuebles según quién las convoca (% del total)"],
    h_sub_origen: (g, p, a0, a1, n) => `El <b>${p}</b> de las ${n} subastas de inmuebles de ${a0} a ${a1} las convocaron <b>${g}</b>.`,
    sub: { jud: "los juzgados", aeat: "la Agencia Tributaria", ss: "la Seguridad Social", not: "los notarios", reg: "los registradores (venta extrajudicial)", conc: "los juzgados mercantiles (concursos)", alt: "otros" },
    sub_g: { jud: "Juzgados", aeat: "Agencia Tributaria", ss: "Seguridad Social", not: "Notarios", reg: "Registradores (venta extrajudicial)", conc: "Juzgados mercantiles (concursos)", alt: "Otros" },
    sub_noms: { gi: "Subastas de inmuebles" },
    subs: "subastas", subs_1: "subasta",
    font_sub: "Fuente: BOE, Portal de Subastas (inmuebles situados en la provincia). El año es el de publicación; el último, provisional",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("sub:") ? T().sub_g[c.slice(4)] : null));
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  window.PG.titular((id, sp) => {
    if (!/^sub_/.test(id)) return null;
    const a = sp.abs || {};
    if (id === "sub_evol") {
      const s = ((sp.series || {}).gi || []).filter((x) => +x[0] < a.any_actual), g = s[s.length - 1];
      return g ? tt(tp("h_sub_evol", fmt(g[2]), g[0], fmt(a.max[1]), a.max[0], pct(a.canc, 0))) : "";
    }
    if (id === "sub_origen") { const g = (sp.grups || [])[0]; return g ? tt(tp("h_sub_origen", T().sub[g.g], pct(g.gi, 0), a.des, a.fins, fmt(a.n))) : ""; }
    return "";
  });
})();
