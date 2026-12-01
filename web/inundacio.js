"use strict";
/* Risc d'inundació (zones inundables de l'ACA × habitatges del Cadastre): bloc de la fitxa municipal (m.inu)
   i apartat de la secció Medi ambient (D.inu.prov, D.inu.x). Usa les globals d'app.js (D, LANG, fmt, pct, tile) i window.PG. */
(function () {
  const TX = {
    ca: {
      h: "Risc d'inundació",
      sub: "Habitatges dins les zones inundables dels rius i rieres que ha cartografiat l'Agència Catalana de l'Aigua, segons la freqüència amb què s'hi pot inundar.",
      t10: "Cada 10 anys (probabilitat alta)", t100: "Cada 100 anys (probabilitat mitjana)", t500: "Cada 500 anys (excepcional)", zfp: "On l'aigua corre més (flux preferent)",
      glo: "Inundats pel Gloria (2020)", cap: "cap", habs: (n, p) => `<b>${n}</b> habitatges${p != null ? ` (${p})` : ""}`,
      prov: (v) => `província: ${v}`,
      area: (a) => `El ${a} del terme municipal és zona inundable cada 100 anys.`,
      hist: (e1, e2, d1, d2) => `L'ACA el compta entre els municipis amb més danys per inundacions de Catalunya: ${e1} episodis del 2005 al 2017 (${d1}) i ${e2} del 2018 al 2023 (${d2}).`,
      res: "Cap habitatge dins les zones inundables cartografiades per l'ACA.",
      mapa: "Al mapa, el tema «Medi ambient» ho mostra per secció censal, amb les zones inundables dibuixades.",
      font: "Font: Agència Catalana de l'Aigua (zones inundables, flux preferent, temporal Gloria i inundacions històriques) i Cadastre (habitatges de cada edifici). Inclou habitatges secundaris; no inclou la inundació pel mar.",
      // Secció
      s_tit: "Risc d'inundació",
      s_sub: "Quants habitatges hi ha dins les zones inundables dels rius i rieres, segons la cartografia de l'Agència Catalana de l'Aigua creuada amb cada edifici del Cadastre. Al mapa, el tema «Medi ambient» ho baixa a cada municipi, secció censal i comarca, amb les zones dibuixades.",
      x_v100: "Habitatges en zona inundable", xn_v100: (p, n, z) => `cada 100 anys, el ${p} dels de la província, en ${n} municipis; ${z} són on l'aigua corre més`,
      x_v10: "En zona inundable cada 10 anys", xn_v10: (p) => `el ${p} dels de la província: s'hi pot inundar amb les crescudes que arriben cada pocs anys`,
      x_max: (m) => `${m}`, xn_max: (v, p) => `habitatges en zona inundable cada 100 anys, el ${p} dels del municipi`,
      x_glo: "Dins la zona inundada pel Gloria", xn_glo: "habitatges a les conques de la Tordera, el Fluvià i el baix Ter (gener del 2020)",
    },
    es: {
      h: "Riesgo de inundación",
      sub: "Viviendas dentro de las zonas inundables de los ríos y rieras que ha cartografiado la Agència Catalana de l'Aigua, según la frecuencia con que se pueden inundar.",
      t10: "Cada 10 años (probabilidad alta)", t100: "Cada 100 años (probabilidad media)", t500: "Cada 500 años (excepcional)", zfp: "Donde el agua corre más (flujo preferente)",
      glo: "Inundadas por el Gloria (2020)", cap: "ninguna", habs: (n, p) => `<b>${n}</b> viviendas${p != null ? ` (${p})` : ""}`,
      prov: (v) => `provincia: ${v}`,
      area: (a) => `El ${a} del término municipal es zona inundable cada 100 años.`,
      hist: (e1, e2, d1, d2) => `La ACA lo cuenta entre los municipios con más daños por inundaciones de Cataluña: ${e1} episodios de 2005 a 2017 (${d1}) y ${e2} de 2018 a 2023 (${d2}).`,
      res: "Ninguna vivienda dentro de las zonas inundables cartografiadas por la ACA.",
      mapa: "En el mapa, el tema «Medio ambiente» lo muestra por sección censal, con las zonas inundables dibujadas.",
      font: "Fuente: Agència Catalana de l'Aigua (zonas inundables, flujo preferente, temporal Gloria e inundaciones históricas) y Catastro (viviendas de cada edificio). Incluye viviendas secundarias; no incluye la inundación por el mar.",
      s_tit: "Riesgo de inundación",
      s_sub: "Cuántas viviendas hay dentro de las zonas inundables de los ríos y rieras, según la cartografía de la Agència Catalana de l'Aigua cruzada con cada edificio del Catastro. En el mapa, el tema «Medio ambiente» lo baja a cada municipio, sección censal y comarca, con las zonas dibujadas.",
      x_v100: "Viviendas en zona inundable", xn_v100: (p, n, z) => `cada 100 años, el ${p} de las de la provincia, en ${n} municipios; ${z} están donde el agua corre más`,
      x_v10: "En zona inundable cada 10 años", xn_v10: (p) => `el ${p} de las de la provincia: se pueden inundar con las crecidas que llegan cada pocos años`,
      x_max: (m) => `${m}`, xn_max: (v, p) => `viviendas en zona inundable cada 100 años, el ${p} de las del municipio`,
      x_glo: "Dentro de la zona inundada por el Gloria", xn_glo: "viviendas en las cuencas de la Tordera, el Fluvià y el bajo Ter (enero de 2020)",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k) => { const r = D.ref && D.ref["inu_" + k]; return r ? r.gi : null; };
  const euros = (v) => (v >= 1e6 ? `${fmt(v / 1e6, 1)} M€` : `${fmt(Math.round(v / 1000))} mil €`);

  // Bloc de la fitxa
  window.blocInundacio = (m) => {
    const s = m.inu;
    if (!s || !s.viv) return "";
    const fila = (nom, v, p, pr) => `<li><span>${nom}</span><span>${v ? `${tx("habs", fmt(v), p != null ? pct(p, p < 1 ? 1 : 0) : null)}${pr != null ? `<small class="inu-pr">${tx("prov", pct(pr, 1))}</small>` : ""}` : tx("cap")}</span></li>`;
    const cap = !s.v500 && !s.zfp && !s.glo;
    const h = s.hist ? `<p class="fx-dada">${tx("hist", fmt(s.hist[0]), fmt(s.hist[1]), euros(s.hist[2] || 0), euros(s.hist[3] || 0))}</p>` : "";
    return `<section class="fitxa-bloc fx-inu"><h3>${tx("h")}</h3><p class="fb-sub">${tx("sub")}</p>
      ${cap ? `<p class="fx-dada">${tx("res")}</p>` : `<ul class="cu-bib">${fila(tx("t10"), s.v10, s.p10, ref("p10"))}${fila(tx("t100"), s.v100, s.p100, ref("p100"))}${fila(tx("t500"), s.v500, s.p500, ref("p500"))}${fila(tx("zfp"), s.zfp, s.pzfp)}${s.glo ? fila(tx("glo"), s.glo, (100 * s.glo) / s.viv) : ""}</ul>
      ${s.a100 ? `<p class="fx-dada">${tx("area", pct(s.a100, s.a100 < 1 ? 1 : 0))} ${tx("mapa")}</p>` : `<p class="fx-dada">${tx("mapa")}</p>`}`}${h}
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const ca = {
    inu_munis: ["On hi ha més habitatges en zona inundable", "Habitatges dins la zona inundable de cada freqüència"],
    inu_t_noms: { gi: "Cada 10 anys", cat: "Cada 100 anys", esp: "Cada 500 anys" },
    inu_pct: ["Els municipis més exposats", "Habitatges en zona inundable cada 100 anys (% del municipi, municipis amb 200 habitatges o més)"],
    inu_p_noms: { gi: "% dels habitatges" },
    inu_conques: ["Habitatges en zona inundable per conca", "Àrees de risc potencial significatiu d'inundació de l'ACA (3r cicle)"],
    inu_danys: ["Danys per inundacions", "Municipis de la província entre els que més danys han tingut de Catalunya (milions d'euros)"],
    inu_d_noms: { gi: "2005-2017", cat: "2018-2023" },
    h_inu_munis: (m, v, p) => `<b>${m}</b> té ${v} habitatges en zona inundable cada 100 anys, el ${p} dels del municipi.`,
    h_inu_pct: (m, p) => `A <b>${m}</b>, el ${p} dels habitatges són en zona inundable cada 100 anys.`,
    h_inu_conques: (c, v) => `La conca amb més habitatges exposats és la de <b>${c}</b>: ${v} en zona inundable cada 500 anys.`,
    h_inu_danys: (m, v) => `<b>${m}</b> és el municipi de la província amb més danys: ${v} entre el 2005 i el 2023.`,
    font_inu: "Font: Agència Catalana de l'Aigua; Cadastre",
  };
  const es = {
    inu_munis: ["Dónde hay más viviendas en zona inundable", "Viviendas dentro de la zona inundable de cada frecuencia"],
    inu_t_noms: { gi: "Cada 10 años", cat: "Cada 100 años", esp: "Cada 500 años" },
    inu_pct: ["Los municipios más expuestos", "Viviendas en zona inundable cada 100 años (% del municipio, municipios con 200 viviendas o más)"],
    inu_p_noms: { gi: "% de las viviendas" },
    inu_conques: ["Viviendas en zona inundable por cuenca", "Áreas de riesgo potencial significativo de inundación de la ACA (3.er ciclo)"],
    inu_danys: ["Daños por inundaciones", "Municipios de la provincia entre los que más daños han tenido de Cataluña (millones de euros)"],
    inu_d_noms: { gi: "2005-2017", cat: "2018-2023" },
    h_inu_munis: (m, v, p) => `<b>${m}</b> tiene ${v} viviendas en zona inundable cada 100 años, el ${p} de las del municipio.`,
    h_inu_pct: (m, p) => `En <b>${m}</b>, el ${p} de las viviendas está en zona inundable cada 100 años.`,
    h_inu_conques: (c, v) => `La cuenca con más viviendas expuestas es la de <b>${c}</b>: ${v} en zona inundable cada 500 años.`,
    h_inu_danys: (m, v) => `<b>${m}</b> es el municipio de la provincia con más daños: ${v} entre 2005 y 2023.`,
    font_inu: "Fuente: Agència Catalana de l'Aigua; Catastro",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^inu_/.test(id)) return null;
    const gs = sp.grups || [];
    if (!gs.length) return "";
    const g = gs[0], mu = g.c && g.c.startsWith("ine:") ? D.municipios.find((x) => x.ine === g.c.slice(4)) : null;
    if (id === "inu_munis") return tp("h_inu_munis", g.g, fmt(g.cat), mu && mu.inu ? pct(mu.inu.p100, 0) : "–");
    if (id === "inu_pct") return tp("h_inu_pct", g.g, pct(g.gi, 0));
    if (id === "inu_conques") return tp("h_inu_conques", g.g, fmt(g.esp));
    if (id === "inu_danys") return tp("h_inu_danys", g.g, `${fmt((g.gi || 0) + (g.cat || 0), 1)} M€`);
    return "";
  });

  window.pintaSeccioInu = () => {
    const I = D.inu, cont = document.getElementById("amb-inu");
    if (!cont) return;
    if (!I || !I.prov || !Object.keys(I.prov).length) { cont.hidden = true; return; }
    const X = I.x || {};
    cont.hidden = false;
    cont.innerHTML = `<section class="al amb-inu">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub")}</p>
      <div class="xifres">
        ${X.v100 != null ? tile(tx("x_v100"), fmt(X.v100), tx("xn_v100", pct(X.p100, 1), fmt(X.n_mun), fmt(X.zfp))) : ""}
        ${X.v10 != null ? tile(tx("x_v10"), fmt(X.v10), tx("xn_v10", pct(X.p10, 1))) : ""}
        ${X.max ? tile(tx("x_max", X.max[0]), fmt(X.max[1]), tx("xn_max", fmt(X.max[1]), pct(X.max[2], 0))) : ""}
        ${X.glo ? tile(tx("x_glo"), fmt(X.glo), tx("xn_glo")) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-inu-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-inu-g"), I.prov, ["inu_munis", "inu_pct", "inu_conques", "inu_danys"], () => "font_inu");
  };
})();
