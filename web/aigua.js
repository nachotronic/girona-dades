"use strict";
/* Aigua i escombraries: bloc de la fitxa municipal (m.aig, m.aig_i) i gràfics dins la secció Medi ambient
   (D.aig.prov, D.aig.x, D.aig.ref). Usa les globals d'app.js (D, LANG, fmt, pct, tile, grafLinia) i window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Aigua i escombraries",
      sub: (a) => `Què paga una llar de tres persones que gasta 12 m³ d'aigua al mes (144 m³ l'any), amb les tarifes de l'1 de gener del ${a}, sense IVA, i quant cobra l'ajuntament per la taxa d'escombraries.`,
      k_fact: "Factura de l'aigua", n_fact: (p, c, e) => `l'any; ${e} €/m³. Província: ${p} €; Catalunya: ${c} €`,
      k_esc: "Escombraries per habitatge", n_esc: (a, p, h) => `cobrat per l'ajuntament el ${a}, ${h} € per habitant. Província: ${p} €`,
      k_llar: "Aigua i escombraries", n_llar: (a, p) => `l'any (${a}). Província: ${p} €`,
      n_pes: (p, r, a) => `. És el ${p} de la renda neta d'una llar (${r} €, ${a})`,
      concepte: "Concepte", prov: "Província", cat: "Catalunya", m3: "€/m³", any: "€ l'any",
      c_subm: "Subministrament", c_clav: "Clavegueram", c_canon: "Cànon de l'aigua", c_total: "Total",
      g_fact: "Factura de l'aigua cada any", g_esc: "Taxa d'escombraries per habitatge", u_eur: "€ l'any",
      gestio: (g, s, c) => `Subministra l'aigua ${g}${s ? ` (gestió ${s.toLowerCase()})` : ""}${c ? `; clavegueram amb gestió ${c.toLowerCase()}` : ""}.`,
      soc_si: " L'empresa o l'ajuntament té tarifes socials, a més de les del cànon.", soc_no: " No consta cap tarifa social pròpia, a part de les del cànon.",
      sense_esc: "L'ajuntament no declara a Hisenda ingressos per la taxa d'escombraries (o menys de 20 € per habitatge): la paga amb altres impostos o la cobra el consell comarcal.",
      tit_esc: "Taxa d'escombraries", sub_esc: "Quant cobra l'ajuntament per la taxa d'escombraries, per habitatge i per habitant.",
      font_esc: "Fonts: Ministeri d'Hisenda, liquidació dels pressupostos (taxes 302 i 303); Cadastre (habitatges). La taxa d'escombraries és el que recapta l'ajuntament dividit entre tots els habitatges: inclou comerços i segones residències.",
      font: "Fonts: Agència Catalana de l'Aigua (preu de l'aigua); Ministeri d'Hisenda, liquidació dels pressupostos (taxes 302 i 303); Cadastre (habitatges). La taxa d'escombraries és el que recapta l'ajuntament dividit entre tots els habitatges: inclou comerços i segones residències.",
      s_tit: "El preu de l'aigua i de les escombraries",
      s_sub: "Què paga una llar per l'aigua a cada municipi (ACA, llar de tres persones, 144 m³ l'any, sense IVA) i quant cobren els ajuntaments per la taxa d'escombraries (Ministeri d'Hisenda). Al mapa, el tema «Aigua i escombraries» ho baixa a cada municipi i any.",
      x_fact: "Factura de l'aigua", xn_fact: (a, c, mx, vmx, mn, vmn) => `€ l'any d'una llar a la província (${a}); Catalunya ${c} €. ${mx}, ${vmx} €; ${mn}, ${vmn} €`,
      x_esc: "Escombraries per habitatge", xn_esc: (a, h, av) => `cobrats pels ajuntaments el ${a}${av ? " (avanç)" : ""}: ${h} € per habitant`,
      x_llar: "Aigua i escombraries", xn_llar: (a) => `€ l'any per llar a la província (${a})`,
      xn_puja: (p, a0) => `. Ha pujat un ${p} des del ${a0}`,
    },
    es: {
      tit: "Agua y basura",
      sub: (a) => `Lo que paga un hogar de tres personas que gasta 12 m³ de agua al mes (144 m³ al año), con las tarifas del 1 de enero de ${a}, sin IVA, y cuánto cobra el ayuntamiento por la tasa de basura.`,
      k_fact: "Factura del agua", n_fact: (p, c, e) => `al año; ${e} €/m³. Provincia: ${p} €; Cataluña: ${c} €`,
      k_esc: "Basura por vivienda", n_esc: (a, p, h) => `cobrado por el ayuntamiento en ${a}, ${h} € por habitante. Provincia: ${p} €`,
      k_llar: "Agua y basura", n_llar: (a, p) => `al año (${a}). Provincia: ${p} €`,
      n_pes: (p, r, a) => `. Es el ${p} de la renta neta de un hogar (${r} €, ${a})`,
      concepte: "Concepto", prov: "Provincia", cat: "Cataluña", m3: "€/m³", any: "€ al año",
      c_subm: "Suministro", c_clav: "Alcantarillado", c_canon: "Canon del agua", c_total: "Total",
      g_fact: "Factura del agua cada año", g_esc: "Tasa de basura por vivienda", u_eur: "€ al año",
      gestio: (g, s, c) => `Suministra el agua ${g}${s ? ` (gestión ${s.toLowerCase()})` : ""}${c ? `; alcantarillado con gestión ${c.toLowerCase()}` : ""}.`,
      soc_si: " La empresa o el ayuntamiento tiene tarifas sociales, además de las del canon.", soc_no: " No consta ninguna tarifa social propia, aparte de las del canon.",
      sense_esc: "El ayuntamiento no declara a Hacienda ingresos por la tasa de basura (o menos de 20 € por vivienda): la paga con otros impuestos o la cobra el consejo comarcal.",
      tit_esc: "Tasa de basura", sub_esc: "Cuánto cobra el ayuntamiento por la tasa de basura, por vivienda y por habitante.",
      font_esc: "Fuentes: Ministerio de Hacienda, liquidación de los presupuestos (tasas 302 y 303); Catastro (viviendas). La tasa de basura es lo que recauda el ayuntamiento dividido entre todas las viviendas: incluye comercios y segundas residencias.",
      font: "Fuentes: Agència Catalana de l'Aigua (precio del agua); Ministerio de Hacienda, liquidación de los presupuestos (tasas 302 y 303); Catastro (viviendas). La tasa de basura es lo que recauda el ayuntamiento dividido entre todas las viviendas: incluye comercios y segundas residencias.",
      s_tit: "El precio del agua y de la basura",
      s_sub: "Lo que paga un hogar por el agua en cada municipio (ACA, hogar de tres personas, 144 m³ al año, sin IVA) y cuánto cobran los ayuntamientos por la tasa de basura (Ministerio de Hacienda). En el mapa, el tema «Agua y basura» lo baja a cada municipio y año.",
      x_fact: "Factura del agua", xn_fact: (a, c, mx, vmx, mn, vmn) => `€ al año de un hogar en la provincia (${a}); Cataluña ${c} €. ${mx}, ${vmx} €; ${mn}, ${vmn} €`,
      x_esc: "Basura por vivienda", xn_esc: (a, h, av) => `cobrados por los ayuntamientos en ${a}${av ? " (avance)" : ""}: ${h} € por habitante`,
      x_llar: "Agua y basura", xn_llar: (a) => `€ al año por hogar en la provincia (${a})`,
      xn_puja: (p, a0) => `. Ha subido un ${p} desde ${a0}`,
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const R = (k, a, z) => { const r = D.aig && D.aig.ref && D.aig.ref[k] && D.aig.ref[k][a]; return r && r[z] != null ? r[z] : null; };
  const ult = (o) => { const ks = Object.keys(o || {}).sort(); return ks.length ? ks[ks.length - 1] : null; };
  const e2 = (v) => (v == null ? "–" : fmt(v, 2));
  const e0 = (v) => (v == null ? "–" : fmt(v));
  const serieRef = (k, z) => { const o = {}; Object.entries((D.aig && D.aig.ref && D.aig.ref[k]) || {}).forEach(([a, r]) => { if (r[z] != null) o[a] = r[z]; }); return o; };

  const css = document.createElement("style");
  css.textContent = `@media (min-width:561px){.fx-aig .aig-taula td,.fx-aig .aig-taula th{text-align:right}.fx-aig .aig-taula th:first-child{text-align:left}
.fx-aig .aig-taula tr.aig-tot th,.fx-aig .aig-taula tr.aig-tot td{font-weight:700;border-top:1px solid var(--text-1,#0f1113)}}
.fx-aig .aig-taula tr.aig-tot th{font-weight:700}
.fx-aig .aig-txt{margin:10px 0 0}`;
  document.head.appendChild(css);

  window.fitxaAigua = (cont, m) => {
    if (!cont) return;
    const o = m.aig;
    if (!o || (!o.fact && !o.esc_v)) { cont.innerHTML = ""; return; }
    const a = ult(o.fact), ae = ult(o.esc_v), al = ult(o.llar);
    const tiles = [];
    if (a) tiles.push(tile(tx("k_fact"), `${e0(o.fact[a])} <small>€</small>`, tx("n_fact", e0(R("fact", a, "gi")), e0(R("fact", a, "cat")), e2(o.preu && o.preu[a]))));
    if (ae) tiles.push(tile(tx("k_esc"), `${e0(o.esc_v[ae])} <small>€</small>`, tx("n_esc", ae, e0(R("esc_v", ae, "gi")), e0(o.esc_h && o.esc_h[ae]))));
    if (al) {
      // Pes sobre la renda neta mitjana per llar (INE, l'any més proper anterior)
      const rh = m.renta_hogar || {}, ar = Object.keys(rh).filter((y) => +y <= +al).sort().pop() || ult(rh);
      tiles.push(tile(tx("k_llar"), `${e0(o.llar[al])} <small>€</small>`, tx("n_llar", al, e0(R("llar", al, "gi"))) + (ar && rh[ar] ? tx("n_pes", pct((100 * o.llar[al]) / rh[ar], 1), e0(rh[ar]), ar) : "")));
    }
    let taula = "";
    if (a) {
      const fila = (k, nom, cls) => `<tr${cls ? ` class="${cls}"` : ""}><th scope="row">${nom}</th><td class="tb-v">${e2(o[k] && o[k][a])}</td><td class="tb-r" data-l="${tx("prov")}">${e2(R(k, a, "gi"))}</td><td class="tb-r" data-l="${tx("cat")}">${e2(R(k, a, "cat"))}</td></tr>`;
      taula = `<div class="tb-taula aig-taula"><table><thead><tr><th>${tx("concepte")} (${tx("m3")})</th><th class="tb-v">${m.nom}</th><th>${tx("prov")}</th><th>${tx("cat")}</th></tr></thead><tbody>
        ${fila("subm", tx("c_subm"))}${fila("clav", tx("c_clav"))}${fila("canon", tx("c_canon"))}${fila("preu", tx("c_total"), "aig-tot")}</tbody></table></div>`;
    }
    const i = m.aig_i || {};
    let txt = i.g ? tx("gestio", i.g, i.gs, i.gc) : "";
    if (i.ts === "Sí" || i.ts === "Si") txt += tx("soc_si"); else if (i.ts === "No") txt += tx("soc_no");
    if (!ae && D.anys && D.anys.esc) txt += " " + tx("sense_esc");
    // Sin precio del agua (la ACA solo cubre Cataluña): solo la basura, sin textos ni fuentes del agua
    const nomesEsc = !a;
    cont.innerHTML = `<section class="tb fx-aig"><h3 class="ajt-tit">${nomesEsc ? tx("tit_esc") : tx("tit")}</h3>
      <p class="tb-sub">${nomesEsc ? tx("sub_esc") : tx("sub", a || (D.anys && D.anys.aig) || "")}</p>
      <div class="xifres">${tiles.join("")}</div>
      ${taula}
      <div class="dos">
        ${nomesEsc ? "" : `<figure class="grafic"><figcaption><span>${tx("g_fact")}</span><span class="unitat">${tx("u_eur")}</span></figcaption><div class="g-aig"></div></figure>`}
        <figure class="grafic"><figcaption><span>${tx("g_esc")}</span><span class="unitat">${tx("u_eur")}</span></figcaption><div class="g-esc"></div></figure>
      </div>
      ${txt ? `<p class="fx-dada aig-txt">${txt}</p>` : ""}
      <p class="fb-font">${nomesEsc ? tx("font_esc") : tx("font")}</p></section>`;
    const f0 = (v) => (v == null ? "–" : `${fmt(v)} €`);
    if (window.grafLinia) {
      if (o.fact) grafLinia(cont.querySelector(".g-aig"), [
        { nom: m.nom, color: "var(--serie-1)", dades: o.fact },
        { nom: tx("prov"), color: "var(--serie-2)", dades: serieRef("fact", "gi") },
        { nom: tx("cat"), color: "var(--text-3)", dades: serieRef("fact", "cat") },
      ], f0);
      if (o.esc_v) grafLinia(cont.querySelector(".g-esc"), [
        { nom: m.nom, color: "var(--serie-1)", dades: o.esc_v },
        { nom: tx("prov"), color: "var(--serie-2)", dades: serieRef("esc_v", "gi") },
      ], f0);
      else cont.querySelector(".g-esc").closest("figure").remove();
    }
  };

  if (!window.PG) return;
  window.PG.grup((g, c) => (c && c.startsWith("aig:") ? TX[LANG]["c_" + c.slice(4)] || g : c && c.startsWith("gest:") ? (LANG === "es" ? { Directa: "Directa", Indirecta: "Indirecta", Mixta: "Mixta" }[g] || g : g) : null));
  const ca = {
    aig_evol: ["La factura de l'aigua", "Llar de 3 persones, 144 m³ l'any, sense IVA (€)"], aig_z_noms: { gi: "Província de Girona", cat: "Catalunya" },
    aig_conc: ["Què es paga per cada metre cúbic", "Preu per concepte (€/m³)"],
    aig_munis: ["On és més cara i més barata l'aigua", "Factura anual d'una llar de 3 persones (€)"], aig_m_noms: { gi: "€ l'any" },
    aig_gestio: ["Aigua pública o privada", "Factura mitjana segons qui gestiona el subministrament (€ l'any)"],
    esc_evol: ["La taxa d'escombraries", "Taxes de recollida i tractament de residus cobrades pels ajuntaments, per habitant (€)"], esc_z_noms: { gi: "Província de Girona", cat: "Catalunya", esp: "Espanya" },
    esc_munis: ["On es paga més i menys per les escombraries", "Taxa d'escombraries cobrada per l'ajuntament, per habitatge (€ l'any)"], esc_m_noms: { gi: "€ per habitatge" },
    esc_evol_nota: "Espanya sense el País Basc ni Navarra. Inclou el que paguen comerços, hotels i segones residències. A Catalunya i Espanya surt més baix perquè moltes ciutats grans no tenien taxa (Madrid, l'Hospitalet, Sant Cugat fins al 2025) o el tractament el cobra un ens supramunicipal (l'AMB a l'àrea de Barcelona).",
    esc_munis_nota: "Recaptació de l'ajuntament dividida entre tots els habitatges del Cadastre. Als municipis turístics i amb molta indústria o comerç la paguen també hotels, càmpings, empreses i segones residències. No hi surten els municipis on la cobra el consell comarcal (menys de 20 € per habitatge a l'ajuntament).",
    h_aig_evol: (v, a, c, d) => `Una llar paga <b>${v} €</b> l'any d'aigua a la província (${a}), ${c} € a tot Catalunya${d ? `; ${d} més que el primer any de la sèrie` : ""}.`,
    h_aig_conc: (p, c, cn) => `De cada metre cúbic, <b>${p} €</b> són del subministrament i ${cn} € del cànon de la Generalitat; el clavegueram, ${c} €.`,
    h_aig_munis: (mx, vmx, mn, vmn) => `<b>${mx}</b> té l'aigua més cara (${vmx} € l'any) i ${mn}, la més barata (${vmn} €).`,
    h_aig_gestio: (g, v, g2, v2) => `Amb gestió ${g.toLowerCase()} la factura mitjana és de <b>${v} €</b>; amb gestió ${g2.toLowerCase()}, de ${v2} €.`,
    h_esc_evol: (v, a, c, e) => `Els ajuntaments de la província cobren <b>${v} €</b> per habitant en taxes d'escombraries (${a}); a Catalunya, ${c} €, i a Espanya, ${e} €.`,
    h_esc_munis: (mx, vmx, mn, vmn) => `<b>${mx}</b> cobra ${vmx} € per habitatge; ${mn}, ${vmn} €.`,
    aig_mun: "municipis", aig_mun_1: "municipi",
    font_aig: "Font: Agència Catalana de l'Aigua", font_esc: "Font: Ministeri d'Hisenda (liquidació dels pressupostos) i Cadastre",
  };
  const es = {
    aig_evol: ["La factura del agua", "Hogar de 3 personas, 144 m³ al año, sin IVA (€)"], aig_z_noms: { gi: "Provincia de Girona", cat: "Cataluña" },
    aig_conc: ["Qué se paga por cada metro cúbico", "Precio por concepto (€/m³)"],
    aig_munis: ["Dónde es más cara y más barata el agua", "Factura anual de un hogar de 3 personas (€)"], aig_m_noms: { gi: "€ al año" },
    aig_gestio: ["Agua pública o privada", "Factura media según quién gestiona el suministro (€ al año)"],
    esc_evol: ["La tasa de basura", "Tasas de recogida y tratamiento de residuos cobradas por los ayuntamientos, por habitante (€)"], esc_z_noms: { gi: "Provincia de Girona", cat: "Cataluña", esp: "España" },
    esc_munis: ["Dónde se paga más y menos por la basura", "Tasa de basura cobrada por el ayuntamiento, por vivienda (€ al año)"], esc_m_noms: { gi: "€ por vivienda" },
    esc_evol_nota: "España sin el País Vasco ni Navarra. Incluye lo que pagan comercios, hoteles y segundas residencias. En Cataluña y España sale más bajo porque muchas ciudades grandes no tenían tasa (Madrid, L'Hospitalet, Sant Cugat hasta 2025) o el tratamiento lo cobra un ente supramunicipal (el AMB en el área de Barcelona).",
    esc_munis_nota: "Recaudación del ayuntamiento dividida entre todas las viviendas del Catastro. En los municipios turísticos y con mucha industria o comercio la pagan también hoteles, campings, empresas y segundas residencias. No salen los municipios donde la cobra el consejo comarcal (menos de 20 € por vivienda en el ayuntamiento).",
    h_aig_evol: (v, a, c, d) => `Un hogar paga <b>${v} €</b> al año de agua en la provincia (${a}), ${c} € en toda Cataluña${d ? `; ${d} más que el primer año de la serie` : ""}.`,
    h_aig_conc: (p, c, cn) => `De cada metro cúbico, <b>${p} €</b> son del suministro y ${cn} € del canon de la Generalitat; el alcantarillado, ${c} €.`,
    h_aig_munis: (mx, vmx, mn, vmn) => `<b>${mx}</b> tiene el agua más cara (${vmx} € al año) y ${mn}, la más barata (${vmn} €).`,
    h_aig_gestio: (g, v, g2, v2) => `Con gestión ${g.toLowerCase()} la factura media es de <b>${v} €</b>; con gestión ${g2.toLowerCase()}, de ${v2} €.`,
    h_esc_evol: (v, a, c, e) => `Los ayuntamientos de la provincia cobran <b>${v} €</b> por habitante en tasas de basura (${a}); en Cataluña, ${c} €, y en España, ${e} €.`,
    h_esc_munis: (mx, vmx, mn, vmn) => `<b>${mx}</b> cobra ${vmx} € por vivienda; ${mn}, ${vmn} €.`,
    aig_mun: "municipios", aig_mun_1: "municipio",
    font_aig: "Fuente: Agència Catalana de l'Aigua", font_esc: "Fuente: Ministerio de Hacienda (liquidación de los presupuestos) y Catastro",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  const last = (s) => (s && s.length ? s[s.length - 1] : null);
  window.PG.titular((id, sp) => {
    if (!/^(aig|esc)_/.test(id)) return null;
    const gs = sp.grups || [], S = sp.series || {};
    if (id === "aig_evol") { const g = last(S.gi), c = last(S.cat), g0 = S.gi && S.gi[0]; return g ? tp("h_aig_evol", fmt(g[2]), g[1], c ? fmt(c[2]) : "–", g0 && g0[2] ? pct((100 * g[2]) / g0[2] - 100, 0) : "") : ""; }
    if (id === "aig_conc") { const v = (k) => (gs.find((x) => x.g === k) || {}).gi; return tp("h_aig_conc", e2(v("subm")), e2(v("clav")), e2(v("canon"))); }
    if ((id === "aig_munis" || id === "esc_munis") && gs.length) { const a = gs[0], z = gs[gs.length - 1]; return tp("h_" + id, a.g, fmt(a.gi), z.g, fmt(z.gi)); }
    if (id === "aig_gestio" && gs.length >= 2) return tp("h_aig_gestio", gs[0].g, fmt(gs[0].gi), gs[gs.length - 1].g, fmt(gs[gs.length - 1].gi));
    if (id === "esc_evol") { const g = last(S.gi), c = last(S.cat), e = last(S.esp); return g ? tp("h_esc_evol", fmt(g[2]), g[1], c ? fmt(c[2]) : "–", e ? fmt(e[2]) : "–") : ""; }
    return "";
  });

  window.pintaSeccioAig = () => {
    const A = D.aig, cont = document.getElementById("amb-aig");
    if (!cont) return;
    if (!A || !A.prov || !Object.keys(A.prov).length) { cont.hidden = true; return; }
    const X = A.x || {};
    cont.hidden = false;
    const puja = X.prim && X.fact ? (100 * X.fact) / X.prim - 100 : null;
    cont.innerHTML = `<section class="al amb-aig">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub")}</p>
      <div class="xifres">
        ${X.fact != null ? tile(tx("x_fact"), `${fmt(X.fact)} <small>€</small>`, tx("xn_fact", X.any, fmt(X.fact_cat), X.max[0], fmt(X.max[1]), X.min[0], fmt(X.min[1])) + (puja != null ? tx("xn_puja", pct(puja, 0), X.any0) : "")) : ""}
        ${X.esc_v != null ? tile(tx("x_esc"), `${fmt(X.esc_v)} <small>€</small>`, tx("xn_esc", X.esc_any, fmt(X.esc_h), X.esc_avanc)) : ""}
        ${X.llar != null ? tile(tx("x_llar"), `${fmt(X.llar)} <small>€</small>`, tx("xn_llar", X.llar_any)) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-aig-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-aig-g"), A.prov, ["aig_evol", "aig_munis", "aig_conc", "aig_gestio", "esc_evol", "esc_munis"], (id) => (/^esc_/.test(id) ? "font_esc" : "font_aig"));
  };
})();
