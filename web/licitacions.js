"use strict";
/* Licitacions de la Plataforma de Contractació del Sector Públic a «Diners públics» (D.dp.prov: lic_*), pintades per diners.js. */
(function () {
  if (!window.PG) return;
  const ca = {
    lic_evol: ["Contractes de l'Estat a la província", "Import adjudicat cada any (milions d'euros, sense IVA)"],
    h_lic_evol: (v, a, n) => `L'Estat i les seves empreses van adjudicar <b>${v} milions d'euros</b> en ${n} contractes per fer a la província el ${a}.`,
    lic_qui: ["Qui contracta", "Import adjudicat per organisme (milions d'euros)"],
    h_lic_qui: (q, v, t, a0, a1) => `<b>${q}</b> és qui més contracta a la província: ${v} dels ${t} milions adjudicats del ${a0} al ${a1}.`,
    lic_empreses: ["Qui s'emporta els contractes", "Empreses amb més import adjudicat (milions d'euros)"],
    h_lic_empreses: (e, v, p, a0, a1) => `<b>${e}</b> és l'empresa que més ha guanyat (${v} milions del ${a0} al ${a1}). Les deu primeres s'emporten el ${p} de l'import.`,
    lic_oferta: ["Contractes amb una sola oferta", "Contractes de l'Estat a la província amb una sola empresa presentada (%)"],
    h_lic_oferta: (p, m, a0, a1) => `En el <b>${p}</b> dels contractes de l'Estat a la província del ${a0} al ${a1} només s'hi va presentar una empresa. De mitjana, ${m} ofertes per contracte.`,
    lic: { obres: "Obres", serv: "Serveis", sum: "Subministraments", tot: "Tots els contractes" },
    lic_noms: { gi: "Import adjudicat" }, lic_evol_noms: { gi: "Import adjudicat" },
    contr: "contractes", contr_1: "contracte",
    font_lic: "Font: Plataforma de Contractació del Sector Públic (Ministeri d'Hisenda): licitacions adjudicades que s'executen a la província, sobretot de l'Estat. La Generalitat i els ajuntaments publiquen a la plataforma catalana. L'últim any, provisional",
  };
  const es = {
    lic_evol: ["Contratos del Estado en la provincia", "Importe adjudicado cada año (millones de euros, sin IVA)"],
    h_lic_evol: (v, a, n) => `El Estado y sus empresas adjudicaron <b>${v} millones de euros</b> en ${n} contratos para hacer en la provincia en ${a}.`,
    lic_qui: ["Quién contrata", "Importe adjudicado por organismo (millones de euros)"],
    h_lic_qui: (q, v, t, a0, a1) => `<b>${q}</b> es quien más contrata en la provincia: ${v} de los ${t} millones adjudicados de ${a0} a ${a1}.`,
    lic_empreses: ["Quién se lleva los contratos", "Empresas con más importe adjudicado (millones de euros)"],
    h_lic_empreses: (e, v, p, a0, a1) => `<b>${e}</b> es la empresa que más ha ganado (${v} millones de ${a0} a ${a1}). Las diez primeras se llevan el ${p} del importe.`,
    lic_oferta: ["Contratos con una sola oferta", "Contratos del Estado en la provincia con una sola empresa presentada (%)"],
    h_lic_oferta: (p, m, a0, a1) => `En el <b>${p}</b> de los contratos del Estado en la provincia de ${a0} a ${a1} solo se presentó una empresa. De media, ${m} ofertas por contrato.`,
    lic: { obres: "Obras", serv: "Servicios", sum: "Suministros", tot: "Todos los contratos" },
    lic_noms: { gi: "Importe adjudicado" }, lic_evol_noms: { gi: "Importe adjudicado" },
    contr: "contratos", contr_1: "contrato",
    font_lic: "Fuente: Plataforma de Contratación del Sector Público (Ministerio de Hacienda): licitaciones adjudicadas que se ejecutan en la provincia, sobre todo del Estado. La Generalitat y los ayuntamientos publican en la plataforma catalana. El último año, provisional",
  };
  // Web de España: todas las administraciones, en todo el país
  if (window.TERR && TERR.id === "esp") {
    Object.assign(ca, {
      lic_evol: ["Licitacions adjudicades a Espanya", "Import adjudicat cada any per totes les administracions (milions d'euros, sense IVA)"],
      h_lic_evol: (v, a, n) => `L'Estat, les comunitats, els ajuntaments i les seves empreses van adjudicar <b>${v} milions d'euros</b> en ${n} licitacions el ${a}.`,
      lic_qui: ["Qui contracta", "Import adjudicat per tipus d'administració (milions d'euros)"],
      h_lic_qui: (q, v, t, a0, a1) => `<b>${q}</b>: ${v} dels ${t} milions adjudicats del ${a0} al ${a1}.`,
      lic_oferta: ["Licitacions amb una sola oferta", "Licitacions de totes les administracions amb una sola empresa presentada (%)"],
      h_lic_oferta: (p, m, a0, a1) => `En el <b>${p}</b> de les licitacions del ${a0} al ${a1} només s'hi va presentar una empresa. De mitjana, ${m} ofertes per contracte.`,
      font_lic: "Font: Plataforma de Contractació del Sector Públic (Ministeri d'Hisenda) i plataformes autonòmiques agregades. Sense contractes menors; els acords marc no sumen. L'últim any, provisional",
    });
    Object.assign(ca.lic, { n_est: "Estat (ministeris i organismes)", n_ccaa: "Comunitats autònomes", n_ajt: "Ajuntaments i els seus organismes", n_loc: "Diputacions i altres ens locals",
      n_emp: "Empreses i fundacions públiques", n_uni: "Universitats", n_mut: "Mútues", n_alt: "Altres" });
    Object.assign(es, {
      lic_evol: ["Licitaciones adjudicadas en España", "Importe adjudicado cada año por todas las administraciones (millones de euros, sin IVA)"],
      h_lic_evol: (v, a, n) => `El Estado, las comunidades, los ayuntamientos y sus empresas adjudicaron <b>${v} millones de euros</b> en ${n} licitaciones en ${a}.`,
      lic_qui: ["Quién contrata", "Importe adjudicado por tipo de administración (millones de euros)"],
      h_lic_qui: (q, v, t, a0, a1) => `<b>${q}</b>: ${v} de los ${t} millones adjudicados de ${a0} a ${a1}.`,
      lic_oferta: ["Licitaciones con una sola oferta", "Licitaciones de todas las administraciones con una sola empresa presentada (%)"],
      h_lic_oferta: (p, m, a0, a1) => `En el <b>${p}</b> de las licitaciones de ${a0} a ${a1} solo se presentó una empresa. De media, ${m} ofertas por contrato.`,
      font_lic: "Fuente: Plataforma de Contratación del Sector Público (Ministerio de Hacienda) y plataformas autonómicas agregadas. Sin contratos menores; los acuerdos marco no suman. El último año, provisional",
    });
    Object.assign(es.lic, { n_est: "Estado (ministerios y organismos)", n_ccaa: "Comunidades autónomas", n_ajt: "Ayuntamientos y sus organismos", n_loc: "Diputaciones y otros entes locales",
      n_emp: "Empresas y fundaciones públicas", n_uni: "Universidades", n_mut: "Mutuas", n_alt: "Otros" });
  }
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("lic:") ? T().lic[c.slice(4)] : null));
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  window.PG.titular((id, sp) => {
    if (!/^lic_/.test(id)) return null;
    const a = sp.abs || {}, gs = sp.grups || [];
    if (id === "lic_evol") {
      const s = ((sp.series || {}).gi || []).filter((x) => +x[0] < a.any_actual), g = s[s.length - 1];
      return g ? tt(tp("h_lic_evol", fmt(g[2], 1), g[0], fmt((a.n || {})[g[0]]))) : "";
    }
    if (id === "lic_qui" && gs[0]) return tt(tp("h_lic_qui", gs[0].g, fmt(gs[0].gi, 1), fmt(a.tot, 1), a.des, a.fins));
    if (id === "lic_empreses" && gs[0]) return tp("h_lic_empreses", gs[0].g, fmt(gs[0].gi, 1), pct(a.top, 0), a.des, a.fins);
    if (id === "lic_oferta") { const t = gs.find((x) => x.g === "tot"); return t ? tt(tp("h_lic_oferta", pct(t.gi, 0), fmt(a.mitjana, 1), a.des, a.fins)) : ""; }
    return "";
  });
})();
