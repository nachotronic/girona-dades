"use strict";
/* Qualitat de l'aigua de bany (ACA, PlatgesCat): bloc de la fitxa municipal (m.bany, D.arees.pb) i apartat de la
   secció Medi ambient (D.bany.prov, D.bany.x). Usa les globals d'app.js (D, LANG, fmt, pct, tile), window.PG i window.tiraBany (mapa.js). */
(function () {
  const TX = {
    ca: {
      h: "Qualitat de l'aigua de bany",
      sub: (n) => `${n === 1 ? "La platja o zona de bany" : `Les ${n} platges i zones de bany`} que controla l'Agència Catalana de l'Aigua, amb la classificació de cada temporada: cada quadre és un any, i a la dreta, les temporades excel·lents.`,
      lleg: "Excel·lent", lleg_b: "Bona", lleg_s: "Suficient", lleg_i: "Insuficient",
      alt: (n, m) => `Des del 2022, <b>${n}</b> de ${m} anàlisis han sortit amb alteració (massa bacteris fecals).`,
      alt0: (m) => `Des del 2022, cap de les ${m} anàlisis ha sortit amb alteració.`,
      mapa: "Al mapa, el tema «Medi ambient» mostra cada platja i zona de bany de la província.",
      font: "Font: Agència Catalana de l'Aigua, PlatgesCat. La classificació de cada temporada es fa amb les quatre últimes (Directiva 2006/7/CE).",
      s_tit: "Qualitat de l'aigua de bany",
      s_sub: "Com de neta és l'aigua de les platges i zones de bany de la província, temporada a temporada, segons els controls de l'Agència Catalana de l'Aigua. Al mapa, el tema «Medi ambient» ho mostra a cada platja.",
      x_exc: (a) => `Platges excel·lents el ${a}`, xn_exc: (n, t, c) => `${n} de ${t} zones de bany de la província. A Catalunya, el ${c}`,
      x_no: "Sense excel·lent", xn_no: (l) => l,
      x_ev: (a0) => `Excel·lents el ${a0}`, xn_ev: (a, v) => `de les zones de bany de la província, quan va començar la sèrie; el ${a}, el ${v}`,
      x_mo: (a) => `Anàlisis del ${a}`, xn_mo: (n) => (n ? `${n} amb alteració` : "cap amb alteració"),
    },
    es: {
      h: "Calidad del agua de baño",
      sub: (n) => `${n === 1 ? "La playa o zona de baño" : `Las ${n} playas y zonas de baño`} que controla la Agència Catalana de l'Aigua, con la clasificación de cada temporada: cada cuadro es un año y, a la derecha, las temporadas excelentes.`,
      lleg: "Excelente", lleg_b: "Buena", lleg_s: "Suficiente", lleg_i: "Insuficiente",
      alt: (n, m) => `Desde 2022, <b>${n}</b> de ${m} análisis han salido con alteración (demasiadas bacterias fecales).`,
      alt0: (m) => `Desde 2022, ninguno de los ${m} análisis ha salido con alteración.`,
      mapa: "En el mapa, el tema «Medio ambiente» muestra cada playa y zona de baño de la provincia.",
      font: "Fuente: Agència Catalana de l'Aigua, PlatgesCat. La clasificación de cada temporada se hace con las cuatro últimas (Directiva 2006/7/CE).",
      s_tit: "Calidad del agua de baño",
      s_sub: "Lo limpia que está el agua de las playas y zonas de baño de la provincia, temporada a temporada, según los controles de la Agència Catalana de l'Aigua. En el mapa, el tema «Medio ambiente» lo muestra en cada playa.",
      x_exc: (a) => `Playas excelentes en ${a}`, xn_exc: (n, t, c) => `${n} de ${t} zonas de baño de la provincia. En Cataluña, el ${c}`,
      x_no: "Sin excelente", xn_no: (l) => l,
      x_ev: (a0) => `Excelentes en ${a0}`, xn_ev: (a, v) => `de las zonas de baño de la provincia, cuando empieza la serie; en ${a}, el ${v}`,
      x_mo: (a) => `Análisis de ${a}`, xn_mo: (n) => (n ? `${n} con alteración` : "ninguno con alteración"),
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const COL = { E: "#106b66", B: "#7fbfb2", S: "#ef8f2a", I: "#d7301f" };
  const llegenda = () => `<p class="bany-lleg">${[["E", "lleg"], ["B", "lleg_b"], ["S", "lleg_s"], ["I", "lleg_i"]].map(([k, t]) => `<span><i style="background:${COL[k]}"></i>${tx(t)}</span>`).join("")}</p>`;

  // Bloc de la fitxa: cada zona de bany del municipi amb la tira de temporades
  window.blocAiguaBany = (m) => {
    const b = m.bany, Z = D.arees && D.arees.pb;
    if (!b || !Z || !window.tiraBany) return "";
    const zs = (b.zones || []).map((id) => Z[id]).filter(Boolean);
    if (!zs.length) return "";
    const anys = [...new Set(zs.flatMap((g) => Object.keys(g.q || {})))].sort();
    const fila = (g) => { const q = g.q || {}, n = anys.filter((a) => q[a]).length, e = anys.filter((a) => q[a] === "E").length;
      return `<li><span class="bz-nom">${esc(g.n)}${g.t === "int" ? ` <small>interior</small>` : ""}</span><span class="bt-q">${anys.map((a) => `<i title="${a}${q[a] ? "" : " –"}" style="background:${q[a] ? COL[q[a]] : "transparent"}"></i>`).join("")}</span><span class="bz-n">${n ? `${e}/${n}` : "–"}</span></li>`; };
    const cap = anys.length ? `<li class="bz-cap"><span></span><span class="bt-a"><span>${anys[0]}</span><span>${anys[anys.length - 1]}</span></span><span class="bz-n">${LANG === "es" ? "excel." : "excel."}</span></li>` : "";
    const alt = b.mostres ? (b.alt ? tx("alt", fmt(b.alt), fmt(b.mostres)) : tx("alt0", fmt(b.mostres))) : "";
    return `<section class="fitxa-bloc fx-bany"><h3>${tx("h")}</h3><p class="fb-sub">${tx("sub", zs.length)}</p>
      ${llegenda()}<ul class="bany-zones">${cap}${zs.map(fila).join("")}</ul>
      ${alt ? `<p class="fx-dada">${alt}</p>` : ""}<p class="fx-dada">${tx("mapa")}</p>
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const ca = {
    bany_evol: ["Platges excel·lents, temporada a temporada", "Zones de bany amb qualitat excel·lent (%)"],
    bany_evol_noms: { gi: "Província de Girona", cat: "Catalunya" },
    bany_cls: ["La classificació de cada temporada", "Platges i zones de bany de la província segons la qualitat de l'aigua, últimes sis temporades"],
    bany_cls_noms: { gi: "Excel·lent", cat: "Bona", esp: "Suficient o insuficient" },
    bany_munis: ["Els municipis amb més temporades sense excel·lent", "Temporades excel·lents des del 2008 (% de les classificacions de les seves zones de bany)"],
    bany_munis_noms: { gi: "% excel·lent" },
    bany_alt: ["On l'aigua surt alterada més sovint", "Anàlisis amb alteració per massa bacteris fecals, des del 2022"],
    bany_alt_noms: { gi: "Anàlisis alterades" },
    h_bany_evol: (g, a, c) => `El ${a}, el <b>${g}</b> de les platges i zones de bany de la província van ser excel·lents (Catalunya: ${c}).`,
    h_bany_cls: (a, e, n) => `El ${a}, <b>${e}</b> de ${n} zones de bany van tenir una qualitat excel·lent.`,
    h_bany_munis: (m, p) => `<b>${m}</b> és el municipi amb menys temporades excel·lents: el ${p}.`,
    h_bany_alt: (z, n) => `<b>${z}</b> és la zona de bany amb més anàlisis alterades: ${n}.`,
    font_bany: "Font: Agència Catalana de l'Aigua, PlatgesCat",
  };
  const es = {
    bany_evol: ["Playas excelentes, temporada a temporada", "Zonas de baño con calidad excelente (%)"],
    bany_evol_noms: { gi: "Provincia de Girona", cat: "Cataluña" },
    bany_cls: ["La clasificación de cada temporada", "Playas y zonas de baño de la provincia según la calidad del agua, últimas seis temporadas"],
    bany_cls_noms: { gi: "Excelente", cat: "Buena", esp: "Suficiente o insuficiente" },
    bany_munis: ["Los municipios con más temporadas sin excelente", "Temporadas excelentes desde 2008 (% de las clasificaciones de sus zonas de baño)"],
    bany_munis_noms: { gi: "% excelente" },
    bany_alt: ["Dónde el agua sale alterada más a menudo", "Análisis con alteración por demasiadas bacterias fecales, desde 2022"],
    bany_alt_noms: { gi: "Análisis alterados" },
    h_bany_evol: (g, a, c) => `En ${a}, el <b>${g}</b> de las playas y zonas de baño de la provincia fueron excelentes (Cataluña: ${c}).`,
    h_bany_cls: (a, e, n) => `En ${a}, <b>${e}</b> de ${n} zonas de baño tuvieron una calidad excelente.`,
    h_bany_munis: (m, p) => `<b>${m}</b> es el municipio con menos temporadas excelentes: el ${p}.`,
    h_bany_alt: (z, n) => `<b>${z}</b> es la zona de baño con más análisis alterados: ${n}.`,
    font_bany: "Fuente: Agència Catalana de l'Aigua, PlatgesCat",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^bany_/.test(id)) return null;
    const gs = sp.grups || [];
    if (id === "bany_evol") { const g = sp.series.gi, c = sp.series.cat || []; const u = g[g.length - 1], uc = c.find((x) => x[0] === u[0]); return tp("h_bany_evol", pct(u[2], 0), u[1], uc ? pct(uc[2], 0) : "–"); }
    if (!gs.length) return "";
    if (id === "bany_cls") return tp("h_bany_cls", gs[0].g, fmt(gs[0].gi), fmt(gs[0].gi + gs[0].cat + gs[0].esp));
    if (id === "bany_munis") return tp("h_bany_munis", gs[0].g, pct(gs[0].gi, 0));
    if (id === "bany_alt") return tp("h_bany_alt", gs[0].g, fmt(gs[0].gi));
    return "";
  });

  window.pintaSeccioBany = () => {
    const B = D.bany, cont = document.getElementById("amb-bany");
    if (!cont) return;
    if (!B || !B.prov || !Object.keys(B.prov).length) { cont.hidden = true; return; }
    const X = B.x || {}, nom = (v) => ({ E: tx("lleg"), B: tx("lleg_b"), S: tx("lleg_s"), I: tx("lleg_i") })[v] || v;
    const no = (X.no_exc || []).slice(0, 4).map(([z, m, c]) => `${z} (${m}): ${nom(c).toLowerCase()}`).join("; ");
    cont.hidden = false;
    cont.innerHTML = `<section class="al amb-bany">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub")}</p>
      <div class="xifres">
        ${X.p_exc != null ? tile(tx("x_exc", X.any), pct(X.p_exc, 0), tx("xn_exc", fmt(X.n_exc), fmt(X.n_cls), pct(X.p_cat, 0))) : ""}
        ${X.n_no_exc ? tile(tx("x_no"), fmt(X.n_no_exc), tx("xn_no", no + (X.n_no_exc > 4 ? "…" : ""))) : ""}
        ${X.p_exc0 != null ? tile(tx("x_ev", X.a0), pct(X.p_exc0, 0), tx("xn_ev", X.any, pct(X.p_exc, 0))) : ""}
        ${X.mo_any ? tile(tx("x_mo", X.mo_any), fmt(X.mo_n), tx("xn_mo", fmt(X.mo_alt))) : ""}
      </div>
      <div class="pg-graella al-graella" id="amb-bany-g"></div></section>`;
    window.PG.pintaGrafics(document.getElementById("amb-bany-g"), B.prov, ["bany_evol", "bany_cls", "bany_munis", "bany_alt"], () => "font_bany");
  };
})();
