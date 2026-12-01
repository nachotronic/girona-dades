"use strict";
/* Mapes de soroll: bloque de la ficha municipal (m.sor) y gráficos de la sección Medi ambient (D.sor.prov, D.sor.x).
   Usa las globales de app.js (D, LANG, fmt, pct, tile, esc) y window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Soroll",
      sub_ag: "Quanta gent viu amb soroll per sobre dels límits de la UE, segons el mapa estratègic de soroll de l'aglomeració de Girona i Salt (dades del 2022).",
      sub_car: "Quanta gent viu amb soroll de les grans carreteres, segons els mapes estratègics de soroll de la Generalitat i el Ministeri de Transports (dades del 2022).",
      sub_mca: "El mapa de capacitat acústica fixa quant soroll es permet a cada zona del municipi.",
      k_t55: "Més de 55 dB de dia", k_t65: "Més de 65 dB de dia", k_tn50: "Més de 50 dB de nit",
      n_t55: (p) => `dels habitatges; unes ${p} persones`, n_t65: "dels habitatges: soroll molt alt", n_tn50: (p) => `dels habitatges; unes ${p} persones no dormen tranquil·les`,
      k_car55: "Persones amb soroll de carreteres", n_car55: (v, g) => `${v} dels veïns a més de 55 dB; província: ${g}`,
      k_car65: "Més de 65 dB", n_car65: "dels veïns: soroll molt alt", k_carn: "Soroll de nit", n_carn: "dels veïns a més de 50 dB de nit",
      fonts: "D'on ve el soroll (habitatges a més de 55 dB)",
      f: { v: "Trànsit de carrers i carreteres", f: "Tren", i: "Indústria", o: "Oci i activitats" },
      crr: "Carreteres que hi fan més soroll",
      pers: "persones",
      cap: "Cap habitatge del municipi no és a prop d'una carretera de les que tenen mapa de soroll (més de 3 milions de vehicles l'any).",
      mca_si: (a) => `Té mapa de capacitat acústica aprovat (${a}).`, mca_no: (e) => `No té mapa de capacitat acústica aprovat${e ? ` (estat: ${e.toLowerCase()})` : ""}.`,
      font: "Font: Generalitat, mapes estratègics de soroll i mapes de capacitat acústica; Ministeri de Transports (SICA, MITECO); Cadastre i INE. Els veïns exposats a cada tram de carretera es reparteixen entre les seccions segons la gent que viu a prop del tram (més lluny com més soroll fa).",
      // Sección
      s_tit: "Soroll a les ciutats i a les carreteres",
      s_sub: "Mapes estratègics de soroll de la fase 4 (dades del 2022): l'aglomeració de Girona i Salt i les carreteres de més de 3 milions de vehicles l'any. Al mapa, el tema «Medi ambient» ho baixa a cada secció censal, municipi i tram de carretera.",
      x_ag: "Girona i Salt a més de 55 dB", xn_ag: (v65, n50) => `dels habitatges de dia; ${v65} a més de 65 dB i ${n50} a més de 50 dB de nit`,
      x_car: "Persones amb soroll de carreteres", xn_car: (n, ap) => `a més de 55 dB al llarg de ${n} trams de carretera${ap ? `; l'AP-7, ${ap}` : ""}`,
      x_mca: "Municipis amb mapa de capacitat acústica", xn_mca: (tot, p) => `de ${tot}, on viu el ${p} de la població`,
    },
    es: {
      tit: "Ruido",
      sub_ag: "Cuánta gente vive con ruido por encima de los límites de la UE, según el mapa estratégico de ruido de la aglomeración de Girona y Salt (datos de 2022).",
      sub_car: "Cuánta gente vive con ruido de las grandes carreteras, según los mapas estratégicos de ruido de la Generalitat y el Ministerio de Transportes (datos de 2022).",
      sub_mca: "El mapa de capacidad acústica fija cuánto ruido se permite en cada zona del municipio.",
      k_t55: "Más de 55 dB de día", k_t65: "Más de 65 dB de día", k_tn50: "Más de 50 dB de noche",
      n_t55: (p) => `de las viviendas; unas ${p} personas`, n_t65: "de las viviendas: ruido muy alto", n_tn50: (p) => `de las viviendas; unas ${p} personas no duermen tranquilas`,
      k_car55: "Personas con ruido de carreteras", n_car55: (v, g) => `${v} de los vecinos a más de 55 dB; provincia: ${g}`,
      k_car65: "Más de 65 dB", n_car65: "de los vecinos: ruido muy alto", k_carn: "Ruido de noche", n_carn: "de los vecinos a más de 50 dB de noche",
      fonts: "De dónde viene el ruido (viviendas a más de 55 dB)",
      f: { v: "Tráfico de calles y carreteras", f: "Tren", i: "Industria", o: "Ocio y actividades" },
      crr: "Carreteras que más ruido hacen",
      pers: "personas",
      cap: "Ninguna vivienda del municipio está cerca de una de las carreteras con mapa de ruido (más de 3 millones de vehículos al año).",
      mca_si: (a) => `Tiene mapa de capacidad acústica aprobado (${a}).`, mca_no: (e) => `No tiene mapa de capacidad acústica aprobado${e ? ` (estado: ${e.toLowerCase()})` : ""}.`,
      font: "Fuente: Generalitat, mapas estratégicos de ruido y mapas de capacidad acústica; Ministerio de Transportes (SICA, MITECO); Catastro e INE. Los vecinos expuestos a cada tramo de carretera se reparten entre las secciones según la gente que vive cerca del tramo (más lejos cuanto más ruido hace).",
      s_tit: "Ruido en las ciudades y en las carreteras",
      s_sub: "Mapas estratégicos de ruido de la fase 4 (datos de 2022): la aglomeración de Girona y Salt y las carreteras de más de 3 millones de vehículos al año. En el mapa, el tema «Medio ambiente» lo baja a cada sección censal, municipio y tramo de carretera.",
      x_ag: "Girona y Salt a más de 55 dB", xn_ag: (v65, n50) => `de las viviendas de día; ${v65} a más de 65 dB y ${n50} a más de 50 dB de noche`,
      x_car: "Personas con ruido de carreteras", xn_car: (n, ap) => `a más de 55 dB a lo largo de ${n} tramos de carretera${ap ? `; la AP-7, ${ap}` : ""}`,
      x_mca: "Municipios con mapa de capacidad acústica", xn_mca: (tot, p) => `de ${tot}, donde vive el ${p} de la población`,
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const r100 = (v) => fmt(Math.round(v / 100) * 100);

  const css = document.createElement("style");
  css.textContent = `.fx-sor .sor-fonts{list-style:none;margin:6px 0 0;padding:0;font:13px/1.5 "IBM Plex Mono",monospace}
.fx-sor .sor-fonts li{display:grid;grid-template-columns:minmax(0,1fr) 120px 52px;gap:8px;align-items:center;padding:3px 0;border-bottom:1px solid var(--line,#e3e5e8)}
.fx-sor .sor-fonts .sb{height:10px;background:var(--serie-1)}
.fx-sor .sor-fonts b{text-align:right}
.fx-sor .fx-dada{margin:10px 0 0}`;
  document.head.appendChild(css);

  window.blocSoroll = (m) => {
    const s = m.sor;
    if (!s) return "";
    let cos = "", sub = "";
    if (s.ag_t55 != null) {
      sub = tx("sub_ag");
      const mx = Math.max(...["v", "f", "i", "o"].map((k) => s["ag_" + k + "55"] || 0), 1);
      cos = `<div class="xifres">
        ${tile(tx("k_t55"), pct(s.ag_t55, 0), tx("n_t55", r100(s.ag_p55 || 0)))}
        ${tile(tx("k_t65"), pct(s.ag_t65, 1), tx("n_t65"))}
        ${tile(tx("k_tn50"), pct(s.ag_tn50, 0), tx("n_tn50", r100(s.ag_pn50 || 0)))}
      </div>
      <p class="fx-sub2">${tx("fonts")}</p>
      <ul class="sor-fonts">${["v", "f", "i", "o"].filter((k) => s["ag_" + k + "55"] != null).map((k) => `<li><span>${tx("f")[k]}</span><span><span class="sb" style="display:block;width:${(100 * s["ag_" + k + "55"]) / mx}%"></span></span><b>${pct(s["ag_" + k + "55"], 1)}</b></li>`).join("")}</ul>`;
    } else if (s.car55 != null) {
      sub = tx("sub_car");
      const g = D.ref && D.ref.sor_car55_p ? D.ref.sor_car55_p.gi : null;
      cos = s.car55 > 0 ? `<div class="xifres">
        ${tile(tx("k_car55"), fmt(s.car55), tx("n_car55", pct(s.car55_p, 1), g != null ? pct(g, 1) : "–"))}
        ${tile(tx("k_car65"), pct(s.car65_p, 1), tx("n_car65"))}
        ${tile(tx("k_carn"), pct(s.carn_p, 1), tx("n_carn"))}
      </div>${s.crr && s.crr.length ? `<p class="fx-dada">${tx("crr")}: ${s.crr.map(([c, v]) => `<b>${esc(c)}</b> (${fmt(v)} ${tx("pers")})`).join(" · ")}</p>` : ""}` : `<p class="fx-dada">${tx("cap")}</p>`;
    }
    const mca = s.mca ? tx("mca_si", s.mca) : s.mca_e !== undefined || D.sor ? tx("mca_no", s.mca_e) : "";
    if (!cos && !mca) return "";
    return `<section class="fitxa-bloc fx-sor"><h3>${tx("tit")}</h3><p class="fb-sub">${sub || tx("sub_mca")}</p>
      ${cos}${mca ? `<p class="fx-dada">${mca} ${sub ? tx("sub_mca") : ""}</p>` : ""}
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const NF = { ca: TX.ca.f, es: TX.es.f };
  window.PG.grup((g, c) => (c && c.startsWith("sorf:") ? (c.slice(5) === "t" ? (LANG === "ca" ? "Tot el soroll" : "Todo el ruido") : NF[LANG][c.slice(5)]) || g : c && /^(sec|car|any):/.test(c) ? g : null));
  const ca = {
    sor_fonts: ["D'on ve el soroll a Girona i Salt", "Habitatges exposats a cada font de soroll (%)"],
    sor_f_noms: { gi: "Més de 55 dB (Lden)", cat: "Més de 65 dB (Lden)", esp: "Més de 50 dB de nit (Ln)" },
    sor_seccions: ["Els barris amb més soroll", "Habitatges de cada secció censal de Girona i Salt per sobre de cada nivell (%)"],
    sor_s_noms: { gi: "Més de 65 dB (Lden)", cat: "Més de 55 dB de nit (Ln)" },
    sor_trams: ["Les carreteres que molesten més gent", "Persones que viuen a més de 55 dB pel soroll de cada tram"],
    sor_t_noms: { gi: "Més de 55 dB (Lden)", cat: "Més de 50 dB de nit (Ln)" },
    sor_munis: ["Els pobles amb més soroll de carreteres", "Veïns exposats a més de 55 dB pel trànsit de les grans carreteres (%)"],
    sor_m_noms: { gi: "Més de 55 dB (Lden)" },
    sor_mca: ["Mapes de capacitat acústica", "Municipis que aproven el mapa cada any"],
    sor_c_noms: { gi: "Municipis" },
    h_sor_fonts: (v, f, o) => `El trànsit és gairebé tot el soroll: <b>${v}</b> dels habitatges hi estan exposats per sobre de 55 dB, davant del ${f} pel tren i el ${o} per l'oci.`,
    h_sor_seccions: (s, v) => `A la secció <b>${s}</b>, el <b>${v}</b> dels habitatges passa de 65 dB de dia.`,
    h_sor_trams: (c, v) => `El tram que molesta més gent és el de la <b>${c}</b>: <b>${v} persones</b> hi viuen a més de 55 dB.`,
    h_sor_munis: (m, v) => `A <b>${m}</b>, el <b>${v}</b> dels veïns viu amb soroll de carretera per sobre de 55 dB.`,
    h_sor_mca: (n, a) => `<b>${n} municipis</b> tenen el mapa aprovat; el darrer, el ${a}.`,
    font_sor: "Font: Generalitat, mapes estratègics de soroll (fase 4, 2022) i mapes de capacitat acústica; Ministeri de Transports (SICA); Cadastre i INE",
  };
  const es = {
    sor_fonts: ["De dónde viene el ruido en Girona y Salt", "Viviendas expuestas a cada fuente de ruido (%)"],
    sor_f_noms: { gi: "Más de 55 dB (Lden)", cat: "Más de 65 dB (Lden)", esp: "Más de 50 dB de noche (Ln)" },
    sor_seccions: ["Los barrios con más ruido", "Viviendas de cada sección censal de Girona y Salt por encima de cada nivel (%)"],
    sor_s_noms: { gi: "Más de 65 dB (Lden)", cat: "Más de 55 dB de noche (Ln)" },
    sor_trams: ["Las carreteras que molestan a más gente", "Personas que viven a más de 55 dB por el ruido de cada tramo"],
    sor_t_noms: { gi: "Más de 55 dB (Lden)", cat: "Más de 50 dB de noche (Ln)" },
    sor_munis: ["Los pueblos con más ruido de carreteras", "Vecinos expuestos a más de 55 dB por el tráfico de las grandes carreteras (%)"],
    sor_m_noms: { gi: "Más de 55 dB (Lden)" },
    sor_mca: ["Mapas de capacidad acústica", "Municipios que aprueban el mapa cada año"],
    sor_c_noms: { gi: "Municipios" },
    h_sor_fonts: (v, f, o) => `El tráfico es casi todo el ruido: el <b>${v}</b> de las viviendas está expuesto por encima de 55 dB, frente al ${f} por el tren y el ${o} por el ocio.`,
    h_sor_seccions: (s, v) => `En la sección <b>${s}</b>, el <b>${v}</b> de las viviendas pasa de 65 dB de día.`,
    h_sor_trams: (c, v) => `El tramo que molesta a más gente es el de la <b>${c}</b>: <b>${v} personas</b> viven a más de 55 dB.`,
    h_sor_munis: (m, v) => `En <b>${m}</b>, el <b>${v}</b> de los vecinos vive con ruido de carretera por encima de 55 dB.`,
    h_sor_mca: (n, a) => `<b>${n} municipios</b> tienen el mapa aprobado; el último, en ${a}.`,
    font_sor: "Fuente: Generalitat, mapas estratégicos de ruido (fase 4, 2022) y mapas de capacidad acústica; Ministerio de Transportes (SICA); Catastro e INE",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^sor_/.test(id)) return null;
    const gs = sp.grups || [], g = gs[0];
    if (!g) return "";
    if (id === "sor_fonts") { const k = (c) => gs.find((x) => x.g === c) || {}; return tp("h_sor_fonts", pct(k("v").gi, 0), pct(k("f").gi, 1), pct(k("o").gi, 1)); }
    if (id === "sor_seccions") return tp("h_sor_seccions", g.g, pct(g.gi, 0));
    if (id === "sor_trams") return tp("h_sor_trams", g.g, fmt(g.gi));
    if (id === "sor_munis") return tp("h_sor_munis", g.g, pct(g.gi, 1));
    if (id === "sor_mca") return tp("h_sor_mca", fmt(gs.reduce((a, x) => a + x.gi, 0)), gs[gs.length - 1].g);
    return "";
  });

  window.pintaSeccioSor = () => {
    const S = D.sor, cont = document.getElementById("amb-sor");
    if (!cont) return;
    if (!S || !S.prov || !Object.keys(S.prov).length) { cont.hidden = true; return; }
    const X = S.x || {}, A = X.aglo, C = X.car, M = X.mca;
    cont.hidden = false;
    cont.innerHTML = `<section class="al amb-sor">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub")}</p>
      <div class="xifres">
        ${A && A.t55 != null ? tile(tx("x_ag"), pct(A.t55, 0), tx("xn_ag", pct(A.t65, 0), pct(A.tn50, 0))) : ""}
        ${C ? tile(tx("x_car"), fmt(C.p55), tx("xn_car", fmt(C.n), C.ap7 ? fmt(C.ap7) : "")) : ""}
        ${M ? tile(tx("x_mca"), fmt(M.n), tx("xn_mca", fmt(M.tot), pct(M.pob, 0))) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-sor-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-sor-g"), S.prov, ["sor_fonts", "sor_seccions", "sor_trams", "sor_munis", "sor_mca"], () => "font_sor");
  };
})();
