"use strict";
/* Diners públics: sección con cifras y gráficos (D.dp.prov, D.dp.x) y bloque de la ficha municipal (m.dp, m.dp_f).
   Usa las globales de app.js (D, LANG, fmt, pct, tile) y window.PG (provincia.js). */
(function () {
  const TX = {
    ca: {
      h: "Diners públics",
      sub: "Com contracta l'ajuntament i quines subvencions dona, segons els registres públics de la Generalitat.",
      contr: "Contractes de l'ajuntament",
      contr_txt: (a, imp, hab, n, nm, pm) => `El ${a}, l'ajuntament va adjudicar <b>${imp}</b> (${hab} per habitant) en ${n} contractes. ${nm} van ser contractes menors, que no necessiten concurs: el <b>${pm}</b> de l'import.`,
      of_txt: (n, u) => `Dels ${n} contractes no menors amb ofertes publicades des del 2023, <b>${u}</b> només en van rebre una.`,
      grans: "Els contractes més grans", ofertes: (n) => (n === 1 ? "1 oferta" : `${n} ofertes`),
      subv: "Subvencions que dona l'ajuntament",
      subv_txt: (a, imp, n) => `El ${a} en va registrar <b>${imp}</b> en ${n} ajuts.`, subv_fin: "Sobretot per a",
      subv_no: "L'ajuntament no registra les seves subvencions al RAISC.",
      font: "Fonts: Registre públic de contractes, Plataforma de serveis de contractació pública i RAISC (Generalitat).",
      x_subv: (a) => `Subvencions rebudes a la província, ${a}`, xn_subv: (h, c, g) => `${h} per habitant (Catalunya, ${c}); el ${g} les dona la Generalitat`,
      x_menor: (a) => `Contractes menors dels ajuntaments, ${a}`, xn_menor: (c, imp) => `de l'import adjudicat (Catalunya, ${c}); ${imp} adjudicats en total`,
      x_1of: "Concursos amb una sola oferta", xn_1of: (n, a, b) => `de ${n} contractes dels ens locals amb ofertes publicades, ${a}-${b}`,
    },
    es: {
      h: "Dinero público",
      sub: "Cómo contrata el ayuntamiento y qué subvenciones da, según los registros públicos de la Generalitat.",
      contr: "Contratos del ayuntamiento",
      contr_txt: (a, imp, hab, n, nm, pm) => `En ${a}, el ayuntamiento adjudicó <b>${imp}</b> (${hab} por habitante) en ${n} contratos. ${nm} fueron contratos menores, que no necesitan concurso: el <b>${pm}</b> del importe.`,
      of_txt: (n, u) => `De los ${n} contratos no menores con ofertas publicadas desde 2023, <b>${u}</b> solo recibieron una.`,
      grans: "Los contratos más grandes", ofertes: (n) => (n === 1 ? "1 oferta" : `${n} ofertas`),
      subv: "Subvenciones que da el ayuntamiento",
      subv_txt: (a, imp, n) => `En ${a} registró <b>${imp}</b> en ${n} ayudas.`, subv_fin: "Sobre todo para",
      subv_no: "El ayuntamiento no registra sus subvenciones en el RAISC.",
      font: "Fuentes: Registre públic de contractes, Plataforma de serveis de contractació pública y RAISC (Generalitat).",
      x_subv: (a) => `Subvenciones recibidas en la provincia, ${a}`, xn_subv: (h, c, g) => `${h} por habitante (Cataluña, ${c}); el ${g} las da la Generalitat`,
      x_menor: (a) => `Contratos menores de los ayuntamientos, ${a}`, xn_menor: (c, imp) => `del importe adjudicado (Cataluña, ${c}); ${imp} adjudicados en total`,
      x_1of: "Concursos con una sola oferta", xn_1of: (n, a, b) => `de ${n} contratos de los entes locales con ofertas publicadas, ${a}-${b}`,
    },
  };
  // Web de España: solo licitaciones (Plataforma de Contratación del Sector Público y plataformas autonómicas)
  const ESP = !!(window.TERR && TERR.id === "esp");
  if (ESP) {
    Object.assign(TX.ca, {
      h: "Licitacions de l'ajuntament",
      sub: "Quant adjudica l'ajuntament (i els seus organismes) en licitacions i quanta competència hi ha, segons la Plataforma de Contractació del Sector Públic i les plataformes autonòmiques. Sense contractes menors.",
      contr_txt: (a, imp, hab, n, nd) => `El ${a}, l'ajuntament va adjudicar <b>${imp}</b> (${hab} per habitant) en ${n} licitacions${nd ? `; ${nd} per procediment negociat sense publicitat o per emergència` : ""}.`,
      of_txt: (n, u) => `De les ${n} licitacions adjudicades des del 2023 amb les ofertes publicades, <b>${u}</b> només en van rebre una.`,
      grans: "Les licitacions més grans dels dos últims anys",
      font: "Fonts: Plataforma de Contractació del Sector Públic (Ministeri d'Hisenda) i plataformes autonòmiques agregades.",
      x_lic: (a) => `Licitacions adjudicades a Espanya, ${a}`, xn_lic: (n, h) => `en ${n} contractes de totes les administracions${h ? `, ${h} per habitant` : ""}`,
      x_aj: (a) => `Licitacions dels ajuntaments, ${a}`, xn_aj: (n) => `adjudicades per ${n} ajuntaments i els seus organismes`,
      xn_1of: (n, a, b) => `de ${n} licitacions dels ajuntaments amb ofertes publicades, ${a}-${b}`,
    });
    Object.assign(TX.es, {
      h: "Licitaciones del ayuntamiento",
      sub: "Cuánto adjudica el ayuntamiento (y sus organismos) en licitaciones y cuánta competencia hay, según la Plataforma de Contratación del Sector Público y las plataformas autonómicas. Sin contratos menores.",
      contr_txt: (a, imp, hab, n, nd) => `En ${a}, el ayuntamiento adjudicó <b>${imp}</b> (${hab} por habitante) en ${n} licitaciones${nd ? `; ${nd} por procedimiento negociado sin publicidad o por emergencia` : ""}.`,
      of_txt: (n, u) => `De las ${n} licitaciones adjudicadas desde 2023 con las ofertas publicadas, <b>${u}</b> solo recibieron una.`,
      grans: "Las licitaciones más grandes de los dos últimos años",
      font: "Fuentes: Plataforma de Contratación del Sector Público (Ministerio de Hacienda) y plataformas autonómicas agregadas.",
      x_lic: (a) => `Licitaciones adjudicadas en España, ${a}`, xn_lic: (n, h) => `en ${n} contratos de todas las administraciones${h ? `, ${h} por habitante` : ""}`,
      x_aj: (a) => `Licitaciones de los ayuntamientos, ${a}`, xn_aj: (n) => `adjudicadas por ${n} ayuntamientos y sus organismos`,
      xn_1of: (n, a, b) => `de ${n} licitaciones de los ayuntamientos con ofertas publicadas, ${a}-${b}`,
    });
  }
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const eur = (v) => {
    if (v == null) return "–";
    if (Math.abs(v) >= 1e6) return `${fmt(v / 1e6, 1)} M€`;
    return `${fmt(v)} €`;
  };
  const fin = (s) => { const t = String(s); return t.charAt(0).toLowerCase() + t.slice(1); };

  window.blocDiners = (m) => {
    const f = m.dp_f;
    if (!f) return "";
    const c = f.contr, p = f.plat, s = f.subv, a = D.anys && D.anys.dp_contr, as = D.anys && D.anys.dp_subv;
    const hab = m.dp && m.dp.dp_contr_hab && m.dp.dp_contr_hab[a], pm = m.dp && m.dp.dp_menor && m.dp.dp_menor[a];
    let ctr = "";
    if (c && ESP) ctr += `<p class="fx-dada">${tx("contr_txt", a, eur(c.imp), hab != null ? `${fmt(hab)} €` : "–", fmt(c.n), c.n_dir ? fmt(c.n_dir) : "")}</p>`;
    else if (c) ctr += `<p class="fx-dada">${tx("contr_txt", a, eur(c.imp), hab != null ? `${fmt(hab)} €` : "–", fmt(c.n), fmt(c.n_menor), pm != null ? pct(pm, 0) : "–")}</p>`;
    if (p && p.n_of >= 5) ctr += `<p class="fx-dada">${tx("of_txt", fmt(p.n_of), fmt(p.u))}</p>`;
    if (p && p.grans && p.grans.length) ctr += `<p class="fx-sub2">${tx("grans")}</p><ul class="cu-bib dp-grans">${p.grans.map((g) => `<li><span>${esc(g.t)} <small>(${g.a}${g.of ? ", " + tx("ofertes", g.of) : ""})</small></span><span>${eur(g.imp)}</span></li>`).join("")}</ul>`;
    const sub = s ? `<p class="fx-dada">${tx("subv_txt", as, eur(s.imp), fmt(s.n))}</p>${s.fin && s.fin.length ? `<ul class="cu-bib">${s.fin.map(([k, v]) => `<li><span>${esc(k)}</span><span>${eur(v)}</span></li>`).join("")}</ul>` : ""}` : `<p class="fx-dada">${tx("subv_no")}</p>`;
    if (!ctr && !s) return "";
    if (ESP) return `<section class="fitxa-bloc fx-dp"><h3>${tx("h")}</h3><p class="fb-sub">${tx("sub")}</p>${ctr}<p class="fb-font">${tx("font")}</p></section>`;
    return `<section class="fitxa-bloc fx-dp"><h3>${tx("h")}</h3><p class="fb-sub">${tx("sub")}</p>
      <div class="fx-dues"><div><p class="fx-sub2">${tx("contr")}</p>${ctr || "–"}</div><div><p class="fx-sub2">${tx("subv")}</p>${sub}</div></div>
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const ult = (s) => (s && s.length ? s[s.length - 1] : null);
  const ca = {
    dp_subv: ["Subvencions per habitant", "Subvencions i ajuts de les administracions catalanes rebuts per habitant (€)"],
    dp_subv_noms: { gi: "Província de Girona", cat: "Catalunya" },
    h_dp_subv: (v, a, c, v0, a0) => `El ${a}, els beneficiaris de la província van rebre <b>${v} per habitant</b> en subvencions de la Generalitat, la Diputació, els consells comarcals i els ajuntaments (Catalunya, ${c}). El ${a0}, ${v0}.`,
    dp_menor: ["Contractes menors", "Import adjudicat pels ajuntaments en contractes menors (% del total)"],
    dp_menor_noms: { gi: "Ajuntaments de Girona", cat: "Ajuntaments de Catalunya" },
    h_dp_menor: (v, a, c) => `Els ajuntaments gironins van adjudicar el <b>${v}</b> dels diners del ${a} en contractes menors, sense concurs. A Catalunya, el ${c}.`,
    dp_1of: ["Una sola oferta", "Contractes no menors dels ens locals adjudicats amb una sola oferta (%)"],
    dp_1of_noms: { gi: "Ens locals de Girona" },
    h_dp_1of: (v, a) => `El ${a}, el <b>${v}</b> dels concursos dels ajuntaments gironins i les seves empreses van tenir una sola oferta.`,
    font_dp_raisc: "Font: RAISC (Generalitat)", font_dp_reg: "Font: Registre públic de contractes", font_dp_plat: "Font: Plataforma de serveis de contractació pública",
  };
  const es = {
    dp_subv: ["Subvenciones por habitante", "Subvenciones y ayudas de las administraciones catalanas recibidas por habitante (€)"],
    dp_subv_noms: { gi: "Provincia de Girona", cat: "Cataluña" },
    h_dp_subv: (v, a, c, v0, a0) => `En ${a}, los beneficiarios de la provincia recibieron <b>${v} por habitante</b> en subvenciones de la Generalitat, la Diputación, los consejos comarcales y los ayuntamientos (Cataluña, ${c}). En ${a0}, ${v0}.`,
    dp_menor: ["Contratos menores", "Importe adjudicado por los ayuntamientos en contratos menores (% del total)"],
    dp_menor_noms: { gi: "Ayuntamientos de Girona", cat: "Ayuntamientos de Cataluña" },
    h_dp_menor: (v, a, c) => `Los ayuntamientos gerundenses adjudicaron el <b>${v}</b> del dinero de ${a} en contratos menores, sin concurso. En Cataluña, el ${c}.`,
    dp_1of: ["Una sola oferta", "Contratos no menores de los entes locales adjudicados con una sola oferta (%)"],
    dp_1of_noms: { gi: "Entes locales de Girona" },
    h_dp_1of: (v, a) => `En ${a}, el <b>${v}</b> de los concursos de los ayuntamientos gerundenses y sus empresas tuvieron una sola oferta.`,
    font_dp_raisc: "Fuente: RAISC (Generalitat)", font_dp_reg: "Fuente: Registre públic de contractes", font_dp_plat: "Fuente: Plataforma de serveis de contractació pública",
  };
  // Al web de Catalunya l'àmbit ja és Catalunya: sense «gironins» ni la mateixa xifra repetida
  if (window.TERR) {
    Object.assign(ca, {
      dp_subv_noms: { gi: "Catalunya" }, dp_menor_noms: { gi: "Ajuntaments de Catalunya" }, dp_1of_noms: { gi: "Ens locals de Catalunya" },
      h_dp_subv: (v, a, c, v0, a0) => `El ${a}, els beneficiaris de Catalunya van rebre <b>${v} per habitant</b> en subvencions de la Generalitat, les diputacions, els consells comarcals i els ajuntaments. El ${a0}, ${v0}.`,
      h_dp_menor: (v, a) => `Els ajuntaments de Catalunya van adjudicar el <b>${v}</b> dels diners del ${a} en contractes menors, sense concurs.`,
      h_dp_1of: (v, a) => `El ${a}, el <b>${v}</b> dels concursos dels ajuntaments de Catalunya i les seves empreses van tenir una sola oferta.`,
    });
    Object.assign(es, {
      dp_subv_noms: { gi: "Cataluña" }, dp_menor_noms: { gi: "Ayuntamientos de Cataluña" }, dp_1of_noms: { gi: "Entes locales de Cataluña" },
      h_dp_subv: (v, a, c, v0, a0) => `En ${a}, los beneficiarios de Cataluña recibieron <b>${v} por habitante</b> en subvenciones de la Generalitat, las diputaciones, los consejos comarcales y los ayuntamientos. En ${a0}, ${v0}.`,
      h_dp_menor: (v, a) => `Los ayuntamientos de Cataluña adjudicaron el <b>${v}</b> del dinero de ${a} en contratos menores, sin concurso.`,
      h_dp_1of: (v, a) => `En ${a}, el <b>${v}</b> de los concursos de los ayuntamientos de Cataluña y sus empresas tuvieron una sola oferta.`,
    });
    Object.assign(TX.ca, {
      x_subv: (a) => `Subvencions rebudes a Catalunya, ${a}`, xn_subv: (h, c, g) => `${h} per habitant; el ${g} les dona la Generalitat`,
      xn_menor: (c, imp) => `de l'import adjudicat; ${imp} adjudicats en total`,
    });
    Object.assign(TX.es, {
      x_subv: (a) => `Subvenciones recibidas en Cataluña, ${a}`, xn_subv: (h, c, g) => `${h} por habitante; el ${g} las da la Generalitat`,
      xn_menor: (c, imp) => `del importe adjudicado; ${imp} adjudicados en total`,
    });
  }
  if (ESP) {
    Object.assign(ca, {
      dp_1of: ["Una sola oferta als ajuntaments", "Licitacions dels ajuntaments adjudicades amb una sola oferta (%)"], dp_1of_noms: { gi: "Ajuntaments d'Espanya" },
      h_dp_1of: (v, a) => `El ${a}, el <b>${v}</b> de les licitacions dels ajuntaments d'Espanya i els seus organismes van tenir una sola oferta.`,
      font_dp_plat: "Font: Plataforma de Contractació del Sector Públic i plataformes autonòmiques agregades",
    });
    Object.assign(es, {
      dp_1of: ["Una sola oferta en los ayuntamientos", "Licitaciones de los ayuntamientos adjudicadas con una sola oferta (%)"], dp_1of_noms: { gi: "Ayuntamientos de España" },
      h_dp_1of: (v, a) => `En ${a}, el <b>${v}</b> de las licitaciones de los ayuntamientos de España y sus organismos tuvieron una sola oferta.`,
      font_dp_plat: "Fuente: Plataforma de Contratación del Sector Público y plataformas autonómicas agregadas",
    });
  }
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^dp_/.test(id)) return null;
    const s = sp.series || {}, g = ult(s.gi), c = ult(s.cat);
    if (id === "dp_subv" && g) { const g0 = s.gi[0]; return tp("h_dp_subv", `${fmt(g[2])} €`, g[1], c ? `${fmt(c[2])} €` : "–", `${fmt(g0[2])} €`, g0[1]); }
    if (id === "dp_menor" && g) return tp("h_dp_menor", pct(g[2], 0), g[1], c ? pct(c[2], 0) : "–");
    if (id === "dp_1of" && g) { const x = s.gi.length > 1 && String(g[1]) === String(new Date().getFullYear()) ? s.gi[s.gi.length - 2] : g; return tp("h_dp_1of", pct(x[2], 0), x[1]); }
    return "";
  });

  window.pintaSeccioDp = () => {
    const A = D.dp && D.dp.prov, sec = document.getElementById("s-dp");
    if (!A || !Object.keys(A).length) { if (sec) sec.hidden = true; return; }
    // Antifrau (ac_*) porta els seus noms («ac»): només els altres gràfics prenen el nom propi del gràfic
    if (window.TERR) Object.entries(A).forEach(([k, x]) => { if (x && x.series) { delete x.series.cat; if (!/^ac_/.test(k)) x.noms = k; } });
    const ids = ["dp_subv", "dp_menor", "dp_1of", "lic_evol", "lic_qui", "lic_empreses", "lic_oferta", "ac_quanta", "ac_s_quanta", "ac_evol", "ac_s_augment", "ac_inst", "ac_tramits", "ac_ambits", "ac_just", "ac_conf", "ac_actituds", "ac_s_vota"].filter((k) => A[k]);
    const font = (id) => (/^ac_/.test(id) ? "font_ac" : /^lic_/.test(id) ? "font_lic" : id === "dp_subv" ? "font_dp_raisc" : id === "dp_menor" ? "font_dp_reg" : "font_dp_plat");
    window.PG.pintaGrafics(document.getElementById("dp-grafics"), A, ids, font);
    const x = document.getElementById("dp-xifres"), X = D.dp.x || {};
    if (!x) return;
    const s = X.subv, c = X.contr, p = X.plat, l = X.lic;
    if (ESP) {
      x.innerHTML = [
        l ? tile(tx("x_lic", l.any), `${fmt(l.imp)} <small>M€</small>`, tx("xn_lic", fmt(l.n), l.hab != null ? `${fmt(l.hab)} €` : "")) : "",
        l && l.aj ? tile(tx("x_aj", l.any), `${fmt(l.aj)} <small>M€</small>`, tx("xn_aj", fmt(l.n_aj))) : "",
        p && p.u != null ? tile(tx("x_1of"), pct(p.u, 0), tx("xn_1of", fmt(p.n), p.des, p.fins)) : "",
      ].join("");
      return;
    }
    x.innerHTML = [
      s ? tile(tx("x_subv", s.any), `${fmt(s.imp)} <small>M€</small>`, tx("xn_subv", `${fmt(s.hab)} €`, `${fmt(s.cat)} €`, pct(s.gen, 0))) : "",
      c ? tile(tx("x_menor", c.any), pct(c.menor, 0), tx("xn_menor", pct(c.menor_cat, 0), `${fmt(c.imp, 0)} M€`)) : "",
      p ? tile(tx("x_1of"), pct(p.u, 0), tx("xn_1of", fmt(p.n), p.des, p.fins)) : "",
    ].join("");
  };
})();
