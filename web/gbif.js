"use strict";
/* Registros de plantas de GBIF: bloque de la ficha municipal (m.gb) y gráficos en la sección Medi ambient
   (D.gb.prov, D.gb.x, nombres de las especies en D.gb.noms). Usa las globales de app.js (D, LANG, fmt, pct,
   tile) y window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Plantes registrades",
      sub: (d) => `Observacions i plecs d'herbari de plantes amb coordenades precises a GBIF${d ? ` (descàrrega del ${d})` : ""}.`,
      k_esp: "Espècies de plantes", n_esp: (r, p) => `${r} registres precisos; ${p}`,
      k_dens: "Registres per km²", n_dens: (p) => `${p}`,
      k_intro: "Plantes introduïdes", n_intro: (i, p) => `${i ? `${i} invasores; ` : ""}el ${p} dels registres`,
      ref: (v) => `${window.TERR ? "Catalunya" : "província"}: ${v}`,
      top: "Les més anotades:",
      ti: "Introduïdes més anotades:",
      cap: "No hi ha cap registre de plantes amb coordenades precises.",
      font: "Font: GBIF.org (FloraCAT, iNaturalist, Pl@ntNet, Anthos i altres) i llista GRIIS de plantes introduïdes a Espanya. Al municipi només compten els registres amb una incertesa d'1 km o menys. Més registres vol dir que s'hi ha mirat més, no necessàriament que hi hagi més plantes.",
      s_tit: "Plantes: què s'ha vist i on",
      s_sub: (d) => `Registres de plantes de GBIF (Global Biodiversity Information Facility): llibres i articles de botànica, herbaris, inventaris de vegetació i fotos d'aplicacions com iNaturalist i Pl@ntNet${d ? `, descarregats el ${d}` : ""}. Al mapa, el tema «Medi ambient» ho baixa a cada municipi i secció censal amb els registres de coordenades precises.`,
      x_reg: "Registres de plantes", xn_reg: (e, p) => `de ${e} espècies; només el ${p} té coordenades precises`,
      x_cit: "Fotos d'aplicacions", xn_cit: (p) => `registres d'iNaturalist i Pl@ntNet, el ${p} del total`,
      x_max: "Municipi amb més espècies", xn_max: (n) => `${n} espècies amb registres precisos`,
      x_intro: "Plantes introduïdes", xn_intro: (i, p) => `espècies de la llista GRIIS, ${i} invasores; el ${p} dels registres`,
    },
    es: {
      tit: "Plantas registradas",
      sub: (d) => `Observaciones y pliegos de herbario de plantas con coordenadas precisas en GBIF${d ? ` (descarga del ${d})` : ""}.`,
      k_esp: "Especies de plantas", n_esp: (r, p) => `${r} registros precisos; ${p}`,
      k_dens: "Registros por km²", n_dens: (p) => `${p}`,
      k_intro: "Plantas introducidas", n_intro: (i, p) => `${i ? `${i} invasoras; ` : ""}el ${p} de los registros`,
      ref: (v) => `${window.TERR ? "Cataluña" : "provincia"}: ${v}`,
      top: "Las más anotadas:",
      ti: "Introducidas más anotadas:",
      cap: "No hay ningún registro de plantas con coordenadas precisas.",
      font: "Fuente: GBIF.org (FloraCAT, iNaturalist, Pl@ntNet, Anthos y otros) y lista GRIIS de plantas introducidas en España. En el municipio solo cuentan los registros con una incertidumbre de 1 km o menos. Más registros quiere decir que se ha mirado más, no necesariamente que haya más plantas.",
      s_tit: "Plantas: qué se ha visto y dónde",
      s_sub: (d) => `Registros de plantas de GBIF (Global Biodiversity Information Facility): libros y artículos de botánica, herbarios, inventarios de vegetación y fotos de aplicaciones como iNaturalist y Pl@ntNet${d ? `, descargados el ${d}` : ""}. En el mapa, el tema «Medio ambiente» lo baja a cada municipio y sección censal con los registros de coordenadas precisas.`,
      x_reg: "Registros de plantas", xn_reg: (e, p) => `de ${e} especies; solo el ${p} tiene coordenadas precisas`,
      x_cit: "Fotos de aplicaciones", xn_cit: (p) => `registros de iNaturalist y Pl@ntNet, el ${p} del total`,
      x_max: "Municipio con más especies", xn_max: (n) => `${n} especies con registros precisos`,
      x_intro: "Plantas introducidas", xn_intro: (i, p) => `especies de la lista GRIIS, ${i} invasoras; el ${p} de los registros`,
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k) => { const r = D.ref && D.ref["gb_" + k]; return r ? r.gi : null; };
  const data = (d) => { if (!d) return ""; const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d); return m ? `${+m[3]}/${+m[2]}/${m[1]}` : d; };
  // Nombre de una especie en el idioma de la página; si no tiene nombre común, el científico
  const nomEsp = (k, curt) => {
    const n = D.gb && D.gb.noms && D.gb.noms[k];
    if (!n) return String(k);
    const comu = n[LANG === "ca" ? 0 : 1] || n[LANG === "ca" ? 1 : 0];
    return comu ? (curt ? comu : `${comu} <i class="gb-sci">${n[2]}</i>`) : `<i>${n[2]}</i>`;
  };

  const css = document.createElement("style");
  css.textContent = `.fx-gb .gb-txt{margin:10px 0 0}
.gb-sci{font-style:italic;color:var(--text-2,#5b6169);font-size:.92em}`;
  document.head.appendChild(css);

  window.fitxaGbif = (cont, m) => {
    const s = m.gb;
    if (!cont) return;
    if (!s) { cont.innerHTML = ""; return; }
    const llista = (xs) => xs.map(([k, n]) => `${nomEsp(k)} (${fmt(n)})`).join(", ");
    let txt = s.reg ? `${tx("top")} ${llista(s.top || [])}.` : tx("cap");
    if (s.ti && s.ti.length) txt += `<br>${tx("ti")} ${llista(s.ti)}.`;
    const x = (D.gb && D.gb.x) || {};
    cont.innerHTML = `<section class="tb fx-gb"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub", data(x.data))}</p>
      <div class="xifres">
        ${tile(tx("k_esp"), fmt(s.esp), tx("n_esp", fmt(s.reg), tx("ref", fmt(ref("esp")))))}
        ${s.dens != null ? tile(tx("k_dens"), fmt(s.dens, s.dens < 10 ? 1 : 0), tx("n_dens", tx("ref", fmt(ref("dens"), 1)))) : ""}
        ${s.reg ? tile(tx("k_intro"), fmt(s.intro), tx("n_intro", s.inv, s.intro_p != null ? pct(s.intro_p, 1) : "–")) : ""}
      </div>
      <p class="fx-dada gb-txt">${txt}</p>
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const ca = {
    gb_anys: ["Registres de plantes cada any", "Registres de plantes a GBIF per any de l'observació"],
    gb_anys_noms: { gi: "Tots", cat: "Fotos d'iNaturalist i Pl@ntNet" },
    gb_fonts: ["D'on surten els registres", "Registres de plantes per font (conjunt de dades a GBIF)"],
    gb_top: ["Les plantes més anotades", "Registres de cada espècie"],
    gb_intro_top: ["Les plantes introduïdes més anotades", "Registres de cada espècie (llista GRIIS d'Espanya)"],
    gb_amen: ["Plantes amenaçades", "Registres d'espècies a la Llista Vermella de la UICN (vulnerable, en perill o en perill crític)"],
    gb_munis: ["On s'han anotat més espècies", "Espècies de plantes amb registres precisos, per municipi"],
    h_gb_anys: (t, a, n, c) => `Els registres es disparen a partir del 2019 amb les aplicacions del mòbil: el ${a} se'n van fer <b>${n}</b>, ${c} d'iNaturalist i Pl@ntNet.`,
    h_gb_fonts: (f, p) => `<b>${f}</b> aporta el ${p} dels registres.`,
    h_gb_top: (e, n) => `L'espècie més anotada és <b>${e}</b>, amb ${n} registres.`,
    h_gb_intro_top: (e, n) => `La planta introduïda més anotada és <b>${e}</b>, amb ${n} registres.`,
    h_gb_amen: (n) => `<b>${n} espècies</b> amenaçades segons la UICN tenen registres. La UICN només ha avaluat una part de les plantes.`,
    h_gb_munis: (m, n) => `${m} és el municipi amb més espècies anotades amb precisió: <b>${n}</b>.`,
    font_gb: "Font: GBIF.org i GRIIS (Global Register of Introduced and Invasive Species)",
  };
  const es = {
    gb_anys: ["Registros de plantas cada año", "Registros de plantas en GBIF por año de la observación"],
    gb_anys_noms: { gi: "Todos", cat: "Fotos de iNaturalist y Pl@ntNet" },
    gb_fonts: ["De dónde salen los registros", "Registros de plantas por fuente (conjunto de datos en GBIF)"],
    gb_top: ["Las plantas más anotadas", "Registros de cada especie"],
    gb_intro_top: ["Las plantas introducidas más anotadas", "Registros de cada especie (lista GRIIS de España)"],
    gb_amen: ["Plantas amenazadas", "Registros de especies en la Lista Roja de la UICN (vulnerable, en peligro o en peligro crítico)"],
    gb_munis: ["Dónde se han anotado más especies", "Especies de plantas con registros precisos, por municipio"],
    h_gb_anys: (t, a, n, c) => `Los registros se disparan desde 2019 con las aplicaciones del móvil: en ${a} se hicieron <b>${n}</b>, ${c} de iNaturalist y Pl@ntNet.`,
    h_gb_fonts: (f, p) => `<b>${f}</b> aporta el ${p} de los registros.`,
    h_gb_top: (e, n) => `La especie más anotada es <b>${e}</b>, con ${n} registros.`,
    h_gb_intro_top: (e, n) => `La planta introducida más anotada es <b>${e}</b>, con ${n} registros.`,
    h_gb_amen: (n) => `<b>${n} especies</b> amenazadas según la UICN tienen registros. La UICN solo ha evaluado una parte de las plantas.`,
    h_gb_munis: (m, n) => `${m} es el municipio con más especies anotadas con precisión: <b>${n}</b>.`,
    font_gb: "Fuente: GBIF.org y GRIIS (Global Register of Introduced and Invasive Species)",
  };
  window.PG.textos(ca, es);
  const FONTS_ES = { "FloraCAT (bibliografia botànica)": "FloraCAT (bibliografía botánica)", "SIVIM (inventaris de vegetació)": "SIVIM (inventarios de vegetación)", "Pl@ntNet (identificació automàtica)": "Pl@ntNet (identificación automática)", "Pl@ntNet (revisades)": "Pl@ntNet (revisadas)" };
  window.PG.grup((g, c) => (c && c.startsWith("gb:") ? nomEsp(c.slice(3)) : c && c.startsWith("gbf:") ? (LANG === "es" && FONTS_ES[g]) || g : null));
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^gb_(anys|fonts|top|intro_top|amen|munis)$/.test(id)) return null;
    const gs = sp.grups || [], g = gs[0];
    if (id === "gb_anys") {
      const s = sp.series.gi || [], c = sp.series.cat || [];
      const u = s[s.length - 1], uc = c.find((p) => u && p[0] === u[0]);
      return u ? tp("h_gb_anys", 0, u[0], fmt(u[2]), uc ? pct((100 * uc[2]) / (u[2] || 1), 0) : "–") : "";
    }
    if (id === "gb_fonts") { const tot = (D.gb && D.gb.x && D.gb.x.reg) || 0; return g && tot ? tp("h_gb_fonts", (LANG === "es" && FONTS_ES[g.g]) || g.g, pct((100 * g.gi) / tot, 0)) : ""; }
    if (id === "gb_top" || id === "gb_intro_top") return g ? tp("h_" + id, nomEsp(g.c.slice(3), true), fmt(g.gi)) : "";
    if (id === "gb_amen") return gs.length ? tp("h_gb_amen", gs.length) : "";
    if (id === "gb_munis") return g ? tp("h_gb_munis", g.g, fmt(g.gi)) : "";
    return "";
  });

  window.pintaSeccioGbif = () => {
    const R = D.gb, cont = document.getElementById("amb-gb");
    if (!cont) return;
    if (!R || !R.prov || !Object.keys(R.prov).length) { cont.hidden = true; return; }
    const X = R.x || {};
    cont.hidden = false;
    cont.innerHTML = `<section class="al amb-gb">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub", data(X.data))}</p>
      <div class="xifres">
        ${X.reg != null ? tile(tx("x_reg"), fmt(X.reg), tx("xn_reg", fmt(X.esp), pct(X.p_prec, 0))) : ""}
        ${X.cit ? tile(tx("x_cit"), fmt(X.cit), tx("xn_cit", pct((100 * X.cit) / X.reg, 0))) : ""}
        ${X.max ? tile(tx("x_max"), X.max[0], tx("xn_max", fmt(X.max[1]))) : ""}
        ${X.intro != null ? tile(tx("x_intro"), fmt(X.intro), tx("xn_intro", fmt(X.inv), pct(X.intro_p, 1))) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-gb-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-gb-g"), R.prov, ["gb_anys", "gb_fonts", "gb_top", "gb_munis", "gb_intro_top", "gb_amen"], () => "font_gb");
  };
})();
