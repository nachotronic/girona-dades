"use strict";
/* INE, operacions noves: índex de preus del lloguer (IPVA), cens anual (situació professional, estat civil,
   arribada, residència anterior, activitat), divorcis i nacionalitzacions.
   Bloc de la fitxa municipal (m.ic) i gràfics de «La província» (D.prov.ipva_*, div_evol, nac_evol, cens_*; D.ic.x).
   Usa les globals d'app.js (D, LANG, fmt, pct, tile, grafLinia) i window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Lloguer i feina segons l'INE",
      sub: "Índex de preus de l'habitatge en lloguer (a partir de les declaracions de la renda) i cens anual de població de l'INE.",
      k_ipva: "Pujada anual del lloguer", n_ipva: (a, p) => `${a}, contractes vigents (INE). Província: ${p}`,
      k_ipva15: "Pujada des del 2015", n_ipva15: (a, p) => `fins al ${a}. Província: ${p}`,
      k_temp: "Assalariats temporals", n_temp: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      k_aut: "Autònoms sense assalariats", n_aut: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      k_emp: "Empresaris amb assalariats", n_emp: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      g_ipva: "Variació anual del lloguer des del 2015", g_sp: "Com treballen els ocupats", u_pct: "%",
      prov: "Província", esp: "Espanya",
      font: "Fonts: INE, Índice de Precios de Vivienda en Alquiler (municipis de més de 10.000 habitants) i Censo de Población anual (municipis de 500 habitants o més).",
      sp_emp: "Empresaris amb assalariats", sp_aut: "Autònoms sense assalariats", sp_fix: "Assalariats fixos", sp_temp: "Assalariats temporals",
    },
    es: {
      tit: "Alquiler y trabajo según el INE",
      sub: "Índice de precios de la vivienda en alquiler (a partir de las declaraciones de la renta) y censo anual de población del INE.",
      k_ipva: "Subida anual del alquiler", n_ipva: (a, p) => `${a}, contratos vigentes (INE). Provincia: ${p}`,
      k_ipva15: "Subida desde 2015", n_ipva15: (a, p) => `hasta ${a}. Provincia: ${p}`,
      k_temp: "Asalariados temporales", n_temp: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      k_aut: "Autónomos sin asalariados", n_aut: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      k_emp: "Empresarios con asalariados", n_emp: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      g_ipva: "Variación anual del alquiler desde 2015", g_sp: "Cómo trabajan los ocupados", u_pct: "%",
      prov: "Provincia", esp: "España",
      font: "Fuentes: INE, Índice de Precios de Vivienda en Alquiler (municipios de más de 10.000 habitantes) y Censo de Población anual (municipios de 500 habitantes o más).",
      sp_emp: "Empresarios con asalariados", sp_aut: "Autónomos sin asalariados", sp_fix: "Asalariados fijos", sp_temp: "Asalariados temporales",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k, a, z) => { const r = D.ic && D.ic.ref && D.ic.ref[k] && D.ic.ref[k][a]; return r && r[z] != null ? r[z] : null; };
  const serieRef = (k, z) => { const o = {}; Object.entries((D.ic && D.ic.ref && D.ic.ref[k]) || {}).forEach(([a, r]) => { if (r[z] != null) o[a] = r[z]; }); return o; };
  const ult = (o) => { const ks = Object.keys(o || {}).sort(); return ks.length ? ks[ks.length - 1] : null; };
  // Des del 2015: abans hi ha variacions negatives que el gràfic de la fitxa no dibuixa sota zero
  const des15 = (o) => Object.fromEntries(Object.entries(o || {}).filter(([a]) => +a >= 2015));

  window.fitxaIneCens = (cont, m) => {
    if (!cont) return;
    const o = m.ic;
    if (!o) { cont.innerHTML = ""; return; }
    const tiles = [];
    const ai = ult(o.ipva_var), a15 = ult(o.ipva_15), ac = ult(o.sp_temp);
    if (ai) tiles.push(tile(tx("k_ipva"), pct(o.ipva_var[ai], 1, true), tx("n_ipva", ai, pct(ref("ipva_var", ai, "gi"), 1, true))));
    if (a15) tiles.push(tile(tx("k_ipva15"), pct(o.ipva_15[a15], 0, true), tx("n_ipva15", a15, pct(ref("ipva_15", a15, "gi"), 0, true))));
    if (ac) {
      tiles.push(tile(tx("k_temp"), pct(o.sp_temp[ac], 1), tx("n_temp", ac, pct(ref("sp_temp", ac, "gi"), 1))));
      if (o.sp_aut) tiles.push(tile(tx("k_aut"), pct(o.sp_aut[ac], 1), tx("n_aut", ac, pct(ref("sp_aut", ac, "gi"), 1))));
      if (o.sp_emp) tiles.push(tile(tx("k_emp"), pct(o.sp_emp[ac], 1), tx("n_emp", ac, pct(ref("sp_emp", ac, "gi"), 1))));
    }
    if (!tiles.length) { cont.innerHTML = ""; return; }
    cont.innerHTML = `<section class="tb fx-ic"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub")}</p>
      <div class="xifres">${tiles.join("")}</div>
      <div class="dos">
        ${ai ? `<figure class="grafic"><figcaption><span>${tx("g_ipva")}</span><span class="unitat">${tx("u_pct")}</span></figcaption><div class="g-ipva"></div></figure>` : ""}
        ${ac ? `<figure class="grafic"><figcaption><span>${tx("g_sp")}</span><span class="unitat">${tx("u_pct")}</span></figcaption><div class="g-sp"></div></figure>` : ""}
      </div>
      <p class="fb-font">${tx("font")}</p></section>`;
    if (!window.grafLinia) return;
    const fp = (v) => pct(v, 1);
    if (ai) grafLinia(cont.querySelector(".g-ipva"), [
      { nom: m.nom, color: "var(--serie-1)", dades: des15(o.ipva_var) },
      { nom: tx("prov"), color: "var(--serie-2)", dades: des15(serieRef("ipva_var", "gi")) },
      { nom: tx("esp"), color: "var(--text-3)", dades: des15(serieRef("ipva_var", "esp")) },
    ], (v) => pct(v, 1, true));
    if (ac) grafLinia(cont.querySelector(".g-sp"), [
      { nom: tx("sp_temp"), color: "var(--serie-1)", dades: o.sp_temp },
      { nom: tx("sp_aut"), color: "var(--serie-2)", dades: o.sp_aut || {} },
      { nom: tx("sp_emp"), color: "var(--text-3)", dades: o.sp_emp || {} },
    ], fp);
  };

  if (!window.PG) return;
  window.PG.grup((g, c) => (c && c.startsWith("cens:") ? TX[LANG][c.slice(5)] || g : null));
  const ca = {
    ipva_evol: ["El lloguer segons l'INE", "Variació anual de l'índex de preus de l'habitatge en lloguer (%)"],
    ipva_munis: ["On ha pujat més el lloguer", "Variació de l'índex de preus del lloguer des del 2015 (%), municipis de més de 10.000 habitants"], ipva_m_noms: { gi: "% des del 2015" },
    ipva_evol_nota: "L'INE el calcula amb les declaracions de l'IRPF dels propietaris: són tots els contractes vigents, no només els nous, i per això puja més a poc a poc que els preus dels anuncis o de les fiances noves.",
    div_evol: ["Divorcis", "Divorcis, separacions i nul·litats per 1.000 habitants"],
    nac_evol: ["Nous espanyols", "Estrangers residents que obtenen la nacionalitat espanyola, per 1.000 estrangers"], nac_z_noms: { cat: "Catalunya", esp: "Espanya" },
    nac_evol_nota: "L'INE només ho publica per comunitats autònomes: no hi ha la xifra de la província de Girona.",
    cens_sitprof: ["Com treballen els ocupats", "Ocupats segons la situació professional (%)"], cens_m_noms: { gi: "Municipis de 500 habitants o més" },
    h_ipva_evol: (v, a, e, p, pe) => `El lloguer dels contractes vigents va pujar un <b>${v}</b> el ${a} a la província (Espanya, ${e}). Des del 2015, un ${p} (Espanya, ${pe}).`,
    h_ipva_munis: (mx, vmx, mn, vmn) => `A <b>${mx}</b> el lloguer ha pujat un ${vmx} des del 2015; a ${mn}, un ${vmn}.`,
    h_div_evol: (n, a, t, te, mx, amx) => `<b>${n}</b> divorcis, separacions i nul·litats a la província el ${a}: ${t} per 1.000 habitants (Espanya, ${te}). El màxim de la sèrie, ${mx} el ${amx}.`,
    h_nac_evol: (n, a, t, te, r) => `<b>${n}</b> estrangers residents a Catalunya van obtenir la nacionalitat espanyola el ${a}: ${t} per cada 1.000 estrangers (Espanya, ${te}). ${r} per residència.`,
    h_cens_sitprof: (t, a, au, e, t0, a0) => `El ${a}, el <b>${t}</b> dels ocupats tenien un contracte temporal (el ${t0} el ${a0}, abans de la reforma laboral); el ${au} eren autònoms sense assalariats i el ${e}, empresaris amb assalariats.`,
    font_ipva: "Font: INE, Índice de Precios de Vivienda en Alquiler (IPVA)", font_div: "Font: INE, Estadística de nulidades, separaciones y divorcios; població, Estadística continua de población",
    font_anes: "Font: INE, Estadística de adquisiciones de nacionalidad española de residentes; estrangers, Estadística continua de población", font_cens: "Font: INE, Censo de Población anual",
  };
  const es = {
    ipva_evol: ["El alquiler según el INE", "Variación anual del índice de precios de la vivienda en alquiler (%)"],
    ipva_munis: ["Dónde ha subido más el alquiler", "Variación del índice de precios del alquiler desde 2015 (%), municipios de más de 10.000 habitantes"], ipva_m_noms: { gi: "% desde 2015" },
    ipva_evol_nota: "El INE lo calcula con las declaraciones del IRPF de los propietarios: son todos los contratos vigentes, no solo los nuevos, y por eso sube más despacio que los precios de los anuncios o de las fianzas nuevas.",
    div_evol: ["Divorcios", "Divorcios, separaciones y nulidades por 1.000 habitantes"],
    nac_evol: ["Nuevos españoles", "Extranjeros residentes que obtienen la nacionalidad española, por 1.000 extranjeros"], nac_z_noms: { cat: "Cataluña", esp: "España" },
    nac_evol_nota: "El INE solo lo publica por comunidades autónomas: no hay la cifra de la provincia de Girona.",
    cens_sitprof: ["Cómo trabajan los ocupados", "Ocupados según la situación profesional (%)"], cens_m_noms: { gi: "Municipios de 500 habitantes o más" },
    h_ipva_evol: (v, a, e, p, pe) => `El alquiler de los contratos vigentes subió un <b>${v}</b> en ${a} en la provincia (España, ${e}). Desde 2015, un ${p} (España, ${pe}).`,
    h_ipva_munis: (mx, vmx, mn, vmn) => `En <b>${mx}</b> el alquiler ha subido un ${vmx} desde 2015; en ${mn}, un ${vmn}.`,
    h_div_evol: (n, a, t, te, mx, amx) => `<b>${n}</b> divorcios, separaciones y nulidades en la provincia en ${a}: ${t} por 1.000 habitantes (España, ${te}). El máximo de la serie, ${mx} en ${amx}.`,
    h_nac_evol: (n, a, t, te, r) => `<b>${n}</b> extranjeros residentes en Cataluña obtuvieron la nacionalidad española en ${a}: ${t} por cada 1.000 extranjeros (España, ${te}). ${r} por residencia.`,
    h_cens_sitprof: (t, a, au, e, t0, a0) => `En ${a}, el <b>${t}</b> de los ocupados tenían un contrato temporal (el ${t0} en ${a0}, antes de la reforma laboral); el ${au} eran autónomos sin asalariados y el ${e}, empresarios con asalariados.`,
    font_ipva: "Fuente: INE, Índice de Precios de Vivienda en Alquiler (IPVA)", font_div: "Fuente: INE, Estadística de nulidades, separaciones y divorcios; población, Estadística continua de población",
    font_anes: "Fuente: INE, Estadística de adquisiciones de nacionalidad española de residentes; extranjeros, Estadística continua de población", font_cens: "Fuente: INE, Censo de Población anual",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id) => {
    const X = (D.ic && D.ic.x) || {};
    if (id === "ipva_evol" && X.ipva_var != null) return tp("h_ipva_evol", pct(X.ipva_var, 1, true), X.ipva_any, pct(X.ipva_var_esp, 1, true), pct(X.ipva_15, 0, true), pct(X.ipva_15_esp, 0, true));
    if (id === "ipva_munis" && X.ipva_max) return tp("h_ipva_munis", X.ipva_max[0], pct(X.ipva_max[1], 0), X.ipva_min[0], pct(X.ipva_min[1], 0));
    if (id === "div_evol" && X.div_n != null) return tp("h_div_evol", fmt(X.div_n), X.div_any, fmt(X.div_taxa, 2), fmt(X.div_taxa_esp, 2), fmt(X.div_max[1]), X.div_max[0]);
    if (id === "nac_evol" && X.nac_n != null) return tp("h_nac_evol", fmt(X.nac_n), X.nac_any, fmt(X.nac_taxa, 1), fmt(X.nac_taxa_esp, 1), (LANG === "es" ? "El " : "El ") + pct((100 * X.nac_res) / X.nac_n, 0));
    if (id === "cens_sitprof" && X.sp_temp != null) return tp("h_cens_sitprof", pct(X.sp_temp, 1), X.cens_any, pct(X.sp_aut, 1), pct(X.sp_emp, 1), pct(X.sp_temp0, 1), X.cens_any0);
    return null;
  });
})();
