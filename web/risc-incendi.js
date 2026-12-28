"use strict";
/* Riesgo de incendio forestal (Departament d'Agricultura): bloque de la ficha municipal (m.ri), gráficos en la
   sección Medi ambient (D.ri.prov, D.ri.x) y perímetros de los incendios sobre el mapa cuando se elige un
   indicador de superficie quemada. Usa las globales de app.js (D, LANG, fmt, pct, tile) y window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Risc d'incendi forestal",
      sub: (p) => `Què s'ha cremat des del ${p.split("-")[0]}, quin perill d'incendi té el bosc i quantes cases hi toquen.`,
      k_crem: "Terme cremat des del 1986", n_crem: (ha, p) => `${ha} ha; província: ${p}`,
      k_wui: "Habitatges tocant al bosc", n_wui: (n, p) => `${n} habitatges a 100 m o menys; província: ${p}`,
      k_perill: "Perill del bosc", n_perill: (b, p) => `de l'1 al 10; ${b} del terme és bosc; província: ${p}`,
      gran: (a, h) => `L'incendi que més ha cremat al municipi va ser el del ${a}: <b>${h} hectàrees</b> dins del terme.`,
      cap: "No hi consta cap incendi forestal des del 1986.",
      anys: (l) => `Anys amb incendis: ${l}.`,
      alt: "És un <b>municipi d'alt risc d'incendi forestal</b> (Decret 64/1995): ha de tenir un pla de prevenció i les urbanitzacions aïllades, una franja de protecció de 25 metres.",
      noalt: "No és municipi d'alt risc d'incendi forestal segons el Decret 64/1995.",
      ppp: (v, n) => ` El ${v} del terme és dins d'un perímetre de protecció prioritària (${n}), on es poden produir grans incendis.`,
      unif: (n, a) => ` ${n} cases unifamiliars toquen al bosc${a ? `, i ${a} habitatges tenen a tocar bosc de les classes de més perill` : ""}.`,
      font: "Font: Departament d'Agricultura (perímetres dels incendis, Agents Rurals; mapa de perill bàsic 2024; Decret 64/1995) i Cadastre (edificis). Interfície: habitatges a 100 m o menys del terreny forestal, en cel·les de 100 m.",
      s_tit: "Incendis forestals: què s'ha cremat i qui viu a tocar del bosc",
      s_sub: (p) => `Perímetres dels incendis del ${p.replace("-", " al ")} (Agents Rurals), mapa de perill bàsic d'incendi del 2024 i edificis del Cadastre. Al mapa, el tema «Emergències» ho baixa a cada municipi i secció censal, i amb la superfície cremada hi dibuixa els perímetres.`,
      x_crem: "Superfície cremada des del 1986", xn_crem: (p, a, h) => `de la província ha cremat almenys un cop; el pitjor any, el ${a}, amb ${h} ha`,
      x_wui: "Habitatges tocant al bosc", xn_wui: (p, u, m, mp) => `el ${p} dels habitatges, a 100 m o menys; ${u} cases unifamiliars. A ${m}, el ${mp}`,
      x_alt: "Bosc de més perill", xn_alt: (p, b) => `del terreny forestal (classes 7 a 10); el bosc és el ${b} de la província`,
      x_mun: "Municipis d'alt risc", xn_mun: (n, ppp) => `dels 221 (Decret 64/1995); ${ppp} perímetres de protecció prioritària`,
      llegenda: (a0, a1) => `Perímetres cremats ${a0}-${a1}`,
      tip: (a, m, h) => `<b>${m}</b> · ${a}<br>${h} ha cremades`,
    },
    es: {
      tit: "Riesgo de incendio forestal",
      sub: (p) => `Qué ha ardido desde ${p.split("-")[0]}, qué peligro de incendio tiene el bosque y cuántas casas lo tocan.`,
      k_crem: "Término quemado desde 1986", n_crem: (ha, p) => `${ha} ha; provincia: ${p}`,
      k_wui: "Viviendas junto al bosque", n_wui: (n, p) => `${n} viviendas a 100 m o menos; provincia: ${p}`,
      k_perill: "Peligro del bosque", n_perill: (b, p) => `del 1 al 10; el ${b} del término es bosque; provincia: ${p}`,
      gran: (a, h) => `El incendio que más ha quemado en el municipio fue el de ${a}: <b>${h} hectáreas</b> dentro del término.`,
      cap: "No consta ningún incendio forestal desde 1986.",
      anys: (l) => `Años con incendios: ${l}.`,
      alt: "Es un <b>municipio de alto riesgo de incendio forestal</b> (Decret 64/1995): debe tener un plan de prevención, y las urbanizaciones aisladas, una franja de protección de 25 metros.",
      noalt: "No es municipio de alto riesgo de incendio forestal según el Decret 64/1995.",
      ppp: (v, n) => ` El ${v} del término está dentro de un perímetro de protección prioritaria (${n}), donde se pueden producir grandes incendios.`,
      unif: (n, a) => ` ${n} casas unifamiliares tocan el bosque${a ? `, y ${a} viviendas tienen al lado bosque de las clases de más peligro` : ""}.`,
      font: "Fuente: Departament d'Agricultura (perímetros de los incendios, Agents Rurals; mapa de peligro básico 2024; Decret 64/1995) y Catastro (edificios). Interfaz: viviendas a 100 m o menos del terreno forestal, en celdas de 100 m.",
      s_tit: "Incendios forestales: qué ha ardido y quién vive junto al bosque",
      s_sub: (p) => `Perímetros de los incendios de ${p.replace("-", " a ")} (Agents Rurals), mapa de peligro básico de incendio de 2024 y edificios del Catastro. En el mapa, el tema «Emergencias» lo baja a cada municipio y sección censal, y con la superficie quemada dibuja los perímetros.`,
      x_crem: "Superficie quemada desde 1986", xn_crem: (p, a, h) => `de la provincia ha ardido al menos una vez; el peor año, ${a}, con ${h} ha`,
      x_wui: "Viviendas junto al bosque", xn_wui: (p, u, m, mp) => `el ${p} de las viviendas, a 100 m o menos; ${u} casas unifamiliares. En ${m}, el ${mp}`,
      x_alt: "Bosque de más peligro", xn_alt: (p, b) => `del terreno forestal (clases 7 a 10); el bosque es el ${b} de la provincia`,
      x_mun: "Municipios de alto riesgo", xn_mun: (n, ppp) => `de los 221 (Decret 64/1995); ${ppp} perímetros de protección prioritaria`,
      llegenda: (a0, a1) => `Perímetros quemados ${a0}-${a1}`,
      tip: (a, m, h) => `<b>${m}</b> · ${a}<br>${h} ha quemadas`,
    },
  };
  // España: perímetros del EFFIS (satélite) desde 2016, sin mapa de peligro ni edificios
  const ESP_RI = window.TERR && TERR.id === "esp";
  if (ESP_RI) {
    Object.assign(TX.ca, {
      s_tit: "Incendis forestals: què ha cremat",
      s_sub: (p) => `Zones cremades del ${p.replace("-", " al ")} vistes pel satèl·lit (EFFIS, Copernicus), sobretot incendis d'unes 30 hectàrees o més. Al mapa, el tema «Emergències» ho baixa a cada municipi i secció censal, i amb la superfície cremada dibuixa els perímetres.`,
      x_crem: "Superfície cremada des del 2016", xn_crem: (p, a, h) => `d'Espanya ha cremat almenys un cop; el pitjor any, el ${a}, amb ${h} ha`,
      k_crem: "Terme cremat des del 2016", cap: "No hi consta cap incendi gran des del 2016.",
      sub: (p) => `Què ha cremat des del ${p.split("-")[0]} (incendis d'unes 30 hectàrees o més vistos pel satèl·lit).`,
      font: "Font: EFFIS (Copernicus, Comissió Europea), zones cremades vistes pel satèl·lit MODIS des del 2016.",
    });
    Object.assign(TX.es, {
      s_tit: "Incendios forestales: qué ha ardido",
      s_sub: (p) => `Zonas quemadas de ${p.replace("-", " a ")} vistas por satélite (EFFIS, Copernicus), sobre todo incendios de unas 30 hectáreas o más. En el mapa, el tema «Emergencias» lo baja a cada municipio y sección censal, y con la superficie quemada dibuja los perímetros.`,
      x_crem: "Superficie quemada desde 2016", xn_crem: (p, a, h) => `de España ha ardido al menos una vez; el peor año, ${a}, con ${h} ha`,
      k_crem: "Término quemado desde 2016", cap: "No consta ningún incendio grande desde 2016.",
      sub: (p) => `Qué ha ardido desde ${p.split("-")[0]} (incendios de unas 30 hectáreas o más vistos por satélite).`,
      font: "Fuente: EFFIS (Copernicus, Comisión Europea), zonas quemadas vistas por el satélite MODIS desde 2016.",
    });
  }
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k) => { const r = D.ref && D.ref["inc_" + k]; return r ? r.gi : null; };
  const pc = (v) => (v == null ? "–" : pct(v, v < 1 && v > 0 ? 2 : v < 10 ? 1 : 0));

  const css = document.createElement("style");
  css.textContent = `.fx-inc .inc-txt{margin:10px 0 0}
.inc-lleg{position:absolute;left:10px;bottom:10px;z-index:2;background:var(--paper,#fffefb);border:1px solid var(--text-1,#0f1113);padding:4px 8px;font:11px/1.4 "IBM Plex Mono",monospace;pointer-events:none}
.inc-lleg i{display:inline-block;width:12px;height:10px;margin-right:6px;vertical-align:-1px;background:rgba(200,85,61,.35);border:1.5px solid #8e2a17}`;
  document.head.appendChild(css);

  window.fitxaRiscIncendi = (cont, m) => {
    const s = m.ri;
    if (!cont) return;
    if (!s || (s.crem == null && s.wui == null)) { cont.innerHTML = ""; return; }
    const anys = Object.entries(s.anys || {}).filter(([, h]) => h >= 1).map(([a]) => a);
    let txt = s.gran && s.gran[1] >= 1 ? tx("gran", s.gran[0], fmt(s.gran[1])) : tx("cap");
    if (anys.length > 1) txt += " " + tx("anys", anys.join(", "));
    let txt2 = s.alt_risc === 1 ? tx("alt") : s.alt_risc === 0 ? tx("noalt") : "";
    if (s.ppp > 0 && s.ppp_nom) txt2 += tx("ppp", pct(s.ppp, 0), s.ppp_nom.join(", "));
    if (s.unif != null && s.wui_n) txt2 += tx("unif", fmt(s.unif), s.wui_alt ? fmt(s.wui_alt) : "");
    cont.innerHTML = `<section class="tb fx-inc"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub", (D.anys && D.anys.ri) || "1986-2024")}</p>
      <div class="xifres">
        ${s.crem != null ? tile(tx("k_crem"), pc(s.crem), tx("n_crem", fmt(s.crem_ha), pc(ref("crem")))) : ""}
        ${s.wui != null ? tile(tx("k_wui"), pc(s.wui), tx("n_wui", fmt(s.wui_n), pc(ref("wui")))) : ""}
        ${s.perill != null ? tile(tx("k_perill"), fmt(s.perill, 1), tx("n_perill", pc(s.bosc), fmt(ref("perill"), 1))) : ""}
      </div>
      <p class="fx-dada inc-txt">${txt}</p>${txt2 ? `<p class="fx-dada inc-txt">${txt2}</p>` : ""}
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  // Perímetros sobre el mapa: solo con los indicadores de superficie quemada
  let geo = null, carregant = false;
  const MOSTRA = /^inc_crem/;
  function capa() {
    const api = window.mapaApi, mapa = api && api.mapa;
    if (!mapa || !mapa.isStyleLoaded || !mapa.getSource("zones")) return;
    const vol = api.ind && MOSTRA.test(api.ind.id);
    let ll = document.querySelector(".inc-lleg");
    if (!vol) {
      if (mapa.getLayer("inc-fill")) { mapa.setLayoutProperty("inc-fill", "visibility", "none"); mapa.setLayoutProperty("inc-line", "visibility", "none"); }
      if (ll) ll.hidden = true;
      return;
    }
    if (!geo) {
      if (carregant) return;
      carregant = true;
      fetch("datos/incendis.geojson").then((r) => (r.ok ? r.json() : null)).then((g) => { geo = g; carregant = false; if (g) capa(); }).catch(() => { carregant = false; });
      return;
    }
    if (!mapa.getSource("incendis")) {
      mapa.addSource("incendis", { type: "geojson", data: geo });
      const abans = mapa.getLayer("hover") ? "hover" : undefined;
      mapa.addLayer({ id: "inc-fill", type: "fill", source: "incendis", paint: { "fill-color": "#c8553d", "fill-opacity": 0.28 } }, abans);
      mapa.addLayer({ id: "inc-line", type: "line", source: "incendis", paint: { "line-color": "#8e2a17", "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.5, 12, 1.4] } }, abans);
    }
    mapa.setLayoutProperty("inc-fill", "visibility", "visible");
    mapa.setLayoutProperty("inc-line", "visibility", "visible");
    if (!ll) {
      ll = document.createElement("div"); ll.className = "inc-lleg";
      const c = mapa.getContainer(); c.appendChild(ll);
    }
    const as = geo.features.map((f) => f.properties.any);
    ll.innerHTML = `<i></i>${tx("llegenda", Math.min(...as), Math.max(...as))}`;
    ll.hidden = false;
  }
  document.addEventListener("mapa:pinta", capa);

  if (!window.PG) return;
  const ca = {
    inc_anys: ["Hectàrees cremades cada any", "Superfície cremada en incendis forestals dins de la província (ha)"],
    inc_anys_noms: { gi: "Província de Girona" },
    inc_grans: ["Els incendis més grans", "Hectàrees cremades dins de la província (municipi d'inici i any)"],
    inc_g_noms: { gi: "Hectàrees" },
    inc_wui_mun: ["On hi ha més cases tocant al bosc", "Habitatges a 100 m o menys del terreny forestal"],
    inc_wm_noms: { gi: "Tocant al bosc", cat: "Tocant a bosc de més perill (classes 7 a 10)" },
    inc_perill_cl: ["Perill d'incendi del bosc", "Terreny forestal de la província per classe de perill (de 10, molt alt, a 1, baix; %)"],
    inc_cl_noms: { gi: "% del terreny forestal" },
    h_inc_anys: (t, a0, a, h, m) => `Des del ${a0} s'han cremat <b>${t} hectàrees</b> a la província. El pitjor any va ser el ${a}, amb ${h}; la mitjana dels últims deu anys és de ${m} hectàrees l'any.`,
    h_inc_grans: (m, a, h) => `L'incendi més gran va ser el de ${m}, el ${a}: <b>${h} hectàrees</b> cremades a la província.`,
    h_inc_wui_mun: (m, n, p) => `${m} és el municipi amb més habitatges tocant al bosc: <b>${n}</b>, el ${p} de les seves cases.`,
    h_inc_perill_cl: (p, ha) => `El <b>${p}</b> del bosc de la província és a les classes de més perill d'incendi (7 a 10 de 10): ${ha} hectàrees. L'escala és relativa.`,
    font_ri: "Font: Departament d'Agricultura (perímetres dels incendis, Agents Rurals; mapa de perill bàsic 2024) i Cadastre",
  };
  const es = {
    inc_anys: ["Hectáreas quemadas cada año", "Superficie quemada en incendios forestales dentro de la provincia (ha)"],
    inc_anys_noms: { gi: "Provincia de Girona" },
    inc_grans: ["Los incendios más grandes", "Hectáreas quemadas dentro de la provincia (municipio de inicio y año)"],
    inc_g_noms: { gi: "Hectáreas" },
    inc_wui_mun: ["Dónde hay más casas junto al bosque", "Viviendas a 100 m o menos del terreno forestal"],
    inc_wm_noms: { gi: "Junto al bosque", cat: "Junto a bosque de más peligro (clases 7 a 10)" },
    inc_perill_cl: ["Peligro de incendio del bosque", "Terreno forestal de la provincia por clase de peligro (de 10, muy alto, a 1, bajo; %)"],
    inc_cl_noms: { gi: "% del terreno forestal" },
    h_inc_anys: (t, a0, a, h, m) => `Desde ${a0} han ardido <b>${t} hectáreas</b> en la provincia. El peor año fue ${a}, con ${h}; la media de los últimos diez años es de ${m} hectáreas al año.`,
    h_inc_grans: (m, a, h) => `El incendio más grande fue el de ${m}, en ${a}: <b>${h} hectáreas</b> quemadas en la provincia.`,
    h_inc_wui_mun: (m, n, p) => `${m} es el municipio con más viviendas junto al bosque: <b>${n}</b>, el ${p} de sus viviendas.`,
    h_inc_perill_cl: (p, ha) => `El <b>${p}</b> del bosque de la provincia está en las clases de más peligro de incendio (7 a 10 de 10): ${ha} hectáreas. La escala es relativa.`,
    font_ri: "Fuente: Departament d'Agricultura (perímetros de los incendios, Agents Rurals; mapa de peligro básico 2024) y Catastro",
  };
  if (window.TERR && TERR.id === "esp") {
    ca.font_ri = "Font: EFFIS (Copernicus, Comissió Europea)"; es.font_ri = "Fuente: EFFIS (Copernicus, Comisión Europea)";
    ca.inc_grans = ["Els incendis més grans", "Hectàrees cremades (municipi que dona l'EFFIS i any)"];
    es.inc_grans = ["Los incendios más grandes", "Hectáreas quemadas (municipio que da el EFFIS y año)"];
    ca.h_inc_grans = (m, a, h) => `L'incendi més gran va ser el de ${m}, el ${a}: <b>${h} hectàrees</b> cremades.`;
    es.h_inc_grans = (m, a, h) => `El incendio más grande fue el de ${m}, en ${a}: <b>${h} hectáreas</b> quemadas.`;
  }
  window.PG.textos(ca, es);
  window.PG.grup((g, c) => (c && c.startsWith("inc_cl:") ? (LANG === "ca" ? "Classe " : "Clase ") + c.slice(7) : null));
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^inc_(anys|grans|wui_mun|perill_cl)$/.test(id)) return null;
    const X = (D.ri && D.ri.x) || {}, gs = sp.grups || [];
    if (id === "inc_anys") return X.ha_tot != null ? tp("h_inc_anys", fmt(X.ha_tot), X.a0, X.any_max, fmt(X.ha_max), fmt(X.mitja10)) : "";
    if (id === "inc_grans") { const g = gs[0]; const m = g && /^(.*) \((\d{4})\)$/.exec(g.g); return m ? tp("h_inc_grans", m[1], m[2], fmt(g.gi)) : ""; }
    if (id === "inc_wui_mun") { const g = gs[0]; return g ? tp("h_inc_wui_mun", g.g, fmt(g.gi), pct(g.p, 0)) : ""; }
    if (id === "inc_perill_cl") { const s = gs.filter((g) => +g.g >= 7); return s.length ? tp("h_inc_perill_cl", pct(s.reduce((a, g) => a + g.gi, 0), 0), fmt(s.reduce((a, g) => a + (g.n || 0), 0))) : ""; }
    return "";
  });

  window.pintaSeccioInc = () => {
    const R = D.ri, cont = document.getElementById("amb-inc");
    if (!cont) return;
    if (!R || !R.prov || !Object.keys(R.prov).length) { cont.hidden = true; return; }
    const X = R.x || {};
    cont.hidden = false;
    const altP = X.bosc_ha ? (100 * X.alt_ha) / X.bosc_ha : null;
    const prov = D.ref && D.ref.inc_bosc ? D.ref.inc_bosc.gi : null;
    cont.innerHTML = `<section class="al amb-inc">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub", (D.anys && D.anys.ri) || "1986-2024")}</p>
      <div class="xifres">
        ${X.crem != null ? tile(tx("x_crem"), pc(X.crem), tx("xn_crem", pc(X.crem), X.any_max, fmt(X.ha_max))) : ""}
        ${X.wui_n != null ? tile(tx("x_wui"), fmt(X.wui_n), tx("xn_wui", pc(X.wui), fmt(X.unif), X.wui_max ? X.wui_max[0] : "–", X.wui_max ? pct(X.wui_max[1], 0) : "–")) : ""}
        ${altP != null ? tile(tx("x_alt"), pct(altP, 0), tx("xn_alt", pct(altP, 0), pc(prov))) : ""}
        ${X.alt_risc != null ? tile(tx("x_mun"), fmt(X.alt_risc), tx("xn_mun", X.alt_risc, fmt(X.ppp_n || 0))) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-inc-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-inc-g"), R.prov, ["inc_anys", "inc_grans", "inc_wui_mun", "inc_perill_cl"], () => "font_ri");
  };
})();
