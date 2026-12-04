"use strict";
/* Bloque «Todas las fuentes oficiales»: cuántos indicadores del mapa aporta cada organismo.
   Se calcula al cargar la página a partir de los indicadores de mapa.js (window.indMapa.IND) y de su nota de fuente,
   así que un indicador nuevo con su nota ya cuenta aquí sin tocar nada. Solo se cuentan los indicadores con datos
   (window.indBuit), por eso Girona y Catalunya dan cifras distintas con el mismo código.
   Cada indicador cuenta para el organismo que produce el dato: en «X, a partir de Y» cuenta Y; en «Y, vía X», también Y.
   Si una nota nueva no encaja en ninguna regla, el indicador cuenta en «otras» y sale un aviso en la consola. */
(function () {
  // Organismos: clave → [catalán, castellano]
  const ORG = {
    ine: ["INE", "INE"],
    idescat: ["Idescat", "Idescat"],
    catastro: ["Cadastre", "Catastro"],
    aeat: ["Agència Tributària", "Agencia Tributaria"],
    hacienda: ["Ministeri d'Hisenda", "Ministerio de Hacienda"],
    interior: ["Ministeri de l'Interior", "Ministerio del Interior"],
    cgpj: ["Consell General del Poder Judicial", "Consejo General del Poder Judicial"],
    sepe: ["SEPE", "SEPE"],
    ss: ["Seguretat Social", "Seguridad Social"],
    dgt: ["DGT", "DGT"],
    miteco: ["Transició Ecològica", "Transición Ecológica"],
    mtd: ["Transformació Digital", "Transformación Digital"],
    mivau: ["Ministeri d'Habitatge", "Ministerio de Vivienda"],
    bde: ["Banc d'Espanya", "Banco de España"],
    jrc: ["Comissió Europea (JRC)", "Comisión Europea (JRC)"],
    gen: ["Generalitat, altres departaments", "Generalitat, otros departamentos"],
    salut: ["Departament de Salut i CatSalut", "Departament de Salut i CatSalut"],
    educacio: ["Departament d'Educació", "Departament d'Educació"],
    cultura: ["Departament de Cultura", "Departament de Cultura"],
    drets: ["Departament de Drets Socials", "Departament de Drets Socials"],
    territori: ["Departament de Territori", "Departament de Territori"],
    habitatge: ["Secretaria d'Habitatge i Incasòl", "Secretaria d'Habitatge i Incasòl"],
    agricultura: ["Departament d'Agricultura", "Departament d'Agricultura"],
    empresa: ["Departament d'Empresa i Treball", "Departament d'Empresa i Treball"],
    mossos: ["Mossos d'Esquadra", "Mossos d'Esquadra"],
    bombers: ["Bombers de la Generalitat", "Bombers de la Generalitat"],
    sct: ["Servei Català de Trànsit", "Servei Català de Trànsit"],
    aca: ["Agència Catalana de l'Aigua", "Agència Catalana de l'Aigua"],
    meteocat: ["Meteocat", "Meteocat"],
    icaen: ["Institut Català d'Energia", "Institut Català d'Energia"],
    atc: ["Agència Tributària de Catalunya", "Agència Tributària de Catalunya"],
    arc: ["Agència de Residus de Catalunya", "Agència de Residus de Catalunya"],
    cpnl: ["Normalització Lingüística (CPNL)", "Normalització Lingüística (CPNL)"],
    xifra: ["Xifra, Diputació de Girona", "Xifra, Diputació de Girona"],
    atm: ["ATM Àrea de Girona", "ATM Àrea de Girona"],
    gbif: ["GBIF", "GBIF"],
    osm: ["OpenStreetMap", "OpenStreetMap"],
    airbnb: ["Inside Airbnb", "Inside Airbnb"],
    altres: ["Altres", "Otras"],
  };
  // Reglas sobre la nota en castellano: la que aparece antes en el texto gana
  const REGLES = [
    ["catastro", /Catastro/],
    ["aeat", /Agencia Tributaria|AEAT|comercio exterior/],
    ["atc", /Agència Tributària de Catalunya/],
    ["hacienda", /Ministerio de Hacienda|coste efectivo/],
    ["interior", /Ministerio del Interior/],
    ["cgpj", /CGPJ|Consejo General del Poder Judicial/],
    ["sepe", /SEPE/],
    ["ss", /Seguridad Social|INSS/],
    ["dgt", /\bDGT\b/],
    ["mtd", /Transformación Digital/],
    ["miteco", /MITECO|Transición Ecológica|carburantes/],
    ["mivau", /Ministerio de Vivienda|notarios/],
    ["bde", /Banco de España/],
    ["jrc", /PVGIS|JRC/],
    ["ine", /\bINE\b/],
    ["idescat", /Idescat/],
    ["mossos", /Mossos/],
    ["bombers", /Bombers/],
    ["sct", /Servei Català de Trànsit/],
    ["aca", /Agència Catalana de l'Aigua|PlatgesCat/],
    ["meteocat", /Meteocat|XEMA/],
    ["icaen", /ICAEN|Institut Català d'Energia/],
    ["arc", /Agència de Residus/],
    ["cpnl", /CPNL|Normalització Lingüística/],
    ["salut", /Departament de Salut|CatSalut|SIVIC|servicios funerarios|Equipaments de Catalunya/],
    ["educacio", /Departament d'Educació/],
    ["cultura", /Departament de Cultura|Programa\.cat|Agenda cultural/],
    ["drets", /Drets Socials|RESES/],
    ["habitatge", /Secretaria d'Habitatge|Agència de l'Habitatge|Incasòl|solicitantes de VPO|Plan territorial sectorial de vivienda/],
    ["agricultura", /Departament d'Agricultura|Agents Rurals|peligro de incendio/],
    ["empresa", /Empresa i Treball|Registre de Turisme|establecimientos comerciales|Mapa del Comerç|autoconsumo/],
    ["territori", /Departament de Territori|Mapa urbanístico|Red de Vigilancia|Canvi Climàtic|ruido|capacidad acústica|playas|puntos de recarga/],
    ["atm", /ATM Àrea de Girona|Movilidad Cotidiana/],
    ["gbif", /GBIF/],
    ["osm", /OpenStreetMap/],
    ["airbnb", /Inside Airbnb/],
    ["xifra", /Xifra/],
  ];
  // «Generalitat» a secas solo cuenta si no hay un departamento u organismo más concreto en la nota
  const GEN = /Generalitat|RAISC|Registre públic de contractes|contractació pública|Afers Religiosos|equipamientos deportivos/;
  // Indicadores sin nota (los de la ficha de siempre) o con una nota que no nombra la fuente
  const PER_ID = {
    lloguer: "habitatge", var5: "habitatge", esforc: "habitatge", nova: "territori", protegida: "territori", hut: "empresa",
    buits: "ine", visats: "habitatge", antics: "catastro", nous: "catastro", anyo: "catastro", viv_edif: "catastro",
    segones: "ine", lloguer_pct: "ine", petits: "ine", grans: "ine", tur_segones_c: "ine",
    renda: "ine", renda_llar: "ine", gini: "ine", p80p20: "ine", pobresa: "ine", pobresa_sev: "ine", alts: "ine",
    salari: "ine", pensio: "ine", prest_atur: "ine", rgc: "drets", irpf: "aeat", ist: "idescat", rfdb: "idescat", pensio_mitjana: "ss",
    pob: "ine", edat: "ine", majors65: "ine", menors18: "ine", estrangers: "ine", llar: "ine", unipersonals: "ine", monoparentals: "ine",
    estacional: "idescat", tur_estacional_c: "idescat", natalitat: "idescat", mortalitat: "idescat", catala: "idescat", enten_cat: "idescat",
    nascuts_estr: "idescat", immigracio: "idescat", creixement: "idescat", educ_sup: "idescat", educ_prim: "idescat",
    empreses: "ine", prest_atur_ben: "sepe", pib_hab: "idescat", places_tur: "idescat", tur_hut_c: "empresa",
    pensions: "ss", pnc: "drets", residencies: "drets", farmacies: "salut", sanitaris: "salut",
    deute: "hacienda", pmp: "hacienda", kwh: "icaen", selectiva: "arc", residus: "arc",
    alcalde: "gen", densitat: "idescat", esports: "gen", motos: "dgt", sau: "ine", agr_sau_c: "ine",
    edu_0_3: "educacio", hb_ptsh: "habitatge", inc_wui: "agricultura", inc_wui_n: "agricultura", inc_wui_alt: "agricultura", inc_unif: "agricultura", inc_v500: "agricultura",
    ins_prod: "empresa", iniciats: "territori", hb_aca: "territori", trib_ibi_coef: "hacienda", tur_pl_camp_h: "empresa", co2: "icaen", cj_cvq_var: "habitatge",
  };
  // Además: organismos de los gráficos y tablas de las secciones que no tienen indicador propio en el mapa
  const ADEMES = {
    gi: [["Aena", "Aena"], ["Col·legi de Registradors", "Colegio de Registradores"], ["Consell General del Notariat", "Consejo General del Notariado"],
      ["Ministeri de Transports", "Ministerio de Transportes"], ["Sistema d'Emergències Mèdiques", "Sistema de Emergencias Médicas"], ["Pimec", "Pimec"],
      ["Fundació Mapfre", "Fundación Mapfre"], ["Mapa Electoral", "Mapa Electoral"]],
    cat: [["Col·legi de Registradors", "Colegio de Registradores"], ["Ministeri de Transports", "Ministerio de Transportes"], ["Mapa Electoral", "Mapa Electoral"]],
  };

  // Desde dónde se lee el origen: «a partir de Y» y «fuente: Y» → Y; «Y, vía X» → Y
  function tros(n) {
    const ap = n.match(/(?:a partir del?|a partir de la|fuente:)\s+(.*)/);
    if (ap) return [ap[1], n];
    const via = n.match(/^(.*?),?\s+vía\s/);
    if (via) return [via[1], n];
    return [n];
  }
  function organisme(i) {
    if (PER_ID[i.id]) return PER_ID[i.id];
    if (i.el || i.tema === "ele") return "gen";
    const n = i.nota && (i.nota.es || i.nota.ca);
    if (!n) return "altres";
    for (const t of tros(n)) {
      let millor = null, pos = Infinity;
      for (const [k, re] of REGLES) { const m = t.match(re); if (m && m.index < pos) { pos = m.index; millor = k; } }
      if (!millor && GEN.test(t)) millor = "gen";
      if (millor) return millor;
    }
    return "altres";
  }

  function compta() {
    const IND = window.indMapa.IND, buit = window.indBuit || (() => false);
    const n = {}, altres = [];
    let total = 0;
    for (const i of IND) {
      if (buit(i)) continue;
      const k = organisme(i);
      n[k] = (n[k] || 0) + 1;
      total++;
      if (k === "altres") altres.push(i.id);
    }
    if (altres.length) console.warn("totes-fonts: indicadors sense organisme", altres);
    return { n, total };
  }

  const TXT = {
    ca: { h: "Totes les fonts oficials", sub: "Indicadors del mapa de cada una", total: (t, o) => `${t} indicadors de ${o} organismes`, ademes: "i a més",
      nota: "Cada indicador compta per a l'organisme que produeix la dada, encara que arribi a través d'un altre (Idescat, Xifra). Les fonts de cada gràfic i la data de descàrrega, al peu." },
    es: { h: "Todas las fuentes oficiales", sub: "Indicadores del mapa de cada una", total: (t, o) => `${t} indicadores de ${o} organismos`, ademes: "y además",
      nota: "Cada indicador cuenta para el organismo que produce el dato, aunque llegue a través de otro (Idescat, Xifra). Las fuentes de cada gráfico y la fecha de descarga, al pie." },
  };

  let cache = null;
  function pinta() {
    const el = document.getElementById("s-totes-fonts");
    if (!el || !window.indMapa || typeof D === "undefined" || !D) return;
    if (!cache) cache = compta();
    const L = LANG === "es" ? 1 : 0, T = TXT[L ? "es" : "ca"];
    const files = Object.entries(cache.n).filter(([k]) => k !== "altres").sort((a, b) => b[1] - a[1] || ORG[a[0]][L].localeCompare(ORG[b[0]][L]));
    if (cache.n.altres) files.push(["altres", cache.n.altres]);
    const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const ademes = ADEMES[window.TERR && window.TERR.id === "cat" ? "cat" : "gi"];
    el.innerHTML = `
      <header class="sec-cap tf-cap"><h2 id="h-tf">${T.h}</h2><p class="tf-sub">${T.sub}</p></header>
      <ol class="tf-llista">${files.map(([k, v]) => `<li><span class="tf-nom">${esc(ORG[k][L])}</span><span class="tf-n">${fmt(v)}</span></li>`).join("")}</ol>
      <p class="tf-ademes"><span class="tf-tag">${T.ademes}</span> <span>${ademes.map((a) => esc(a[L])).join(" · ")}</span></p>
      <p class="tf-nota"><b>${T.total(fmt(cache.total), files.filter(([k]) => k !== "altres").length)}.</b> ${T.nota}</p>`;
    el.hidden = false;
  }
  window.pintaTotesFonts = pinta;
  pinta();
  // Exportado para comprobaciones (scripts): organismo de cada indicador
  window.totesFonts = { organisme, compta, ORG };
})();
