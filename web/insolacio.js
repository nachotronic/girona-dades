"use strict";
/* Hores de sol i potencial fotovoltaic (PVGIS): bloque de la ficha municipal (m.ins, m.ins_m) y gráficos
   de la sección Energia (D.ins.prov, D.ins.x). Usa las globales de app.js (D, LANG, fmt, pct, tile) y window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Hores de sol i plaques solars",
      sub: (p) => `Quant sol hi toca i quanta electricitat faria una placa solar, segons dades de satèl·lit del ${p.replace("-", " al ")}, al lloc on viu la gent i amb l'ombra de les muntanyes.`,
      k_h: "Hores de sol a l'any", k_kwh: "Producció d'1 kWp", k_hsp: "Hores solars pic", k_ombra: "Es perd per les muntanyes",
      n_prov: (v) => `província: ${v}`, n_kwh: (v, h) => `kWh l'any (${h} hores solars pic al dia); província: ${v}`, n_hsp: (v) => `kWh/m² al dia; província: ${v}`, n_ombra: (v) => `de la producció; província: ${v}`,
      g_sol: "Hores de sol cada mes", g_kwh: "Producció d'1 kWp cada mes", u_h: "hores", u_kwh: "kWh", prov: "província",
      casa: (kwh, pl) => `Una instal·lació típica d'una casa, de 4 kWp (unes ${pl} plaques de 450 W), faria uns <b>${kwh} kWh</b> l'any.`,
      casa_cons: (c, n) => ` El consum elèctric domèstic aquí és de ${c} kWh per habitant: n'hi hauria per a unes ${n} persones.`,
      inst: (w, p, c) => `Les plaques d'autoconsum inscrites al registre (${w} W per habitant) fan uns <b>${p} kWh per habitant</b> l'any${c ? `, l'equivalent al ${c} del consum elèctric domèstic` : ""}.`,
      millor: (m, v) => `El mes amb més sol és ${m} (${v} hores)`, pitjor: (m, v) => ` i el que menys, ${m} (${v}).`,
      font: "Font: PVGIS (Comissió Europea, JRC), dades de satèl·lit SARAH-3; consum: ICAEN; plaques: Registre d'autoconsum de Catalunya. No té en compte ombres d'edificis ni d'arbres.",
      mesos: ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"],
      // Sección
      s_tit: "Hores de sol i plaques solars",
      s_sub: (p) => `Mitjanes de satèl·lit del ${p.replace("-", " al ")} (PVGIS) en un punt de cada secció censal. Al mapa, el tema «Energia» té les hores de sol, la producció d'una placa i l'ombra del relleu per municipi i per secció.`,
      x_h: "Hores de sol a l'any", xn_h: (mx, vmx, mn, vmn) => `mitjana de la província; ${mx} en té ${vmx} i ${mn}, ${vmn}`,
      x_kwh: "Producció d'1 kWp de plaques", xn_kwh: (s, b, h) => `kWh l'any a la província (${h} hores solars pic al dia); Sevilla ${s}, Berlín ${b}`,
      x_hsp: "Hores solars pic", xn_hsp: "kWh/m² al dia sobre la placa inclinada",
      x_ombra: "Producció perduda per les muntanyes", xn_ombra: (m, v) => `a la província; a ${m}, ${v}`,
    },
    es: {
      tit: "Horas de sol y placas solares",
      sub: (p) => `Cuánto sol da y cuánta electricidad haría una placa solar, según datos de satélite de ${p.replace("-", " a ")}, en el lugar donde vive la gente y con la sombra de las montañas.`,
      k_h: "Horas de sol al año", k_kwh: "Producción de 1 kWp", k_hsp: "Horas solares pico", k_ombra: "Se pierde por las montañas",
      n_prov: (v) => `provincia: ${v}`, n_kwh: (v, h) => `kWh al año (${h} horas solares pico al día); provincia: ${v}`, n_hsp: (v) => `kWh/m² al día; provincia: ${v}`, n_ombra: (v) => `de la producción; provincia: ${v}`,
      g_sol: "Horas de sol cada mes", g_kwh: "Producción de 1 kWp cada mes", u_h: "horas", u_kwh: "kWh", prov: "provincia",
      casa: (kwh, pl) => `Una instalación típica de una casa, de 4 kWp (unas ${pl} placas de 450 W), produciría unos <b>${kwh} kWh</b> al año.`,
      casa_cons: (c, n) => ` El consumo eléctrico doméstico aquí es de ${c} kWh por habitante: daría para unas ${n} personas.`,
      inst: (w, p, c) => `Las placas de autoconsumo inscritas en el registro (${w} W por habitante) producen unos <b>${p} kWh por habitante</b> al año${c ? `, el equivalente al ${c} del consumo eléctrico doméstico` : ""}.`,
      millor: (m, v) => `El mes con más sol es ${m} (${v} horas)`, pitjor: (m, v) => ` y el que menos, ${m} (${v}).`,
      font: "Fuente: PVGIS (Comisión Europea, JRC), datos de satélite SARAH-3; consumo: ICAEN; placas: Registro de autoconsumo de Cataluña. No tiene en cuenta sombras de edificios ni de árboles.",
      mesos: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
      s_tit: "Horas de sol y placas solares",
      s_sub: (p) => `Medias de satélite de ${p.replace("-", " a ")} (PVGIS) en un punto de cada sección censal. En el mapa, el tema «Energía» tiene las horas de sol, la producción de una placa y la sombra del relieve por municipio y por sección.`,
      x_h: "Horas de sol al año", xn_h: (mx, vmx, mn, vmn) => `media de la provincia; ${mx} tiene ${vmx} y ${mn}, ${vmn}`,
      x_kwh: "Producción de 1 kWp de placas", xn_kwh: (s, b, h) => `kWh al año en la provincia (${h} horas solares pico al día); Sevilla ${s}, Berlín ${b}`,
      x_hsp: "Horas solares pico", xn_hsp: "kWh/m² al día sobre la placa inclinada",
      x_ombra: "Producción perdida por las montañas", xn_ombra: (m, v) => `en la provincia; en ${m}, ${v}`,
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k) => { const r = D.ref && D.ref["ins_" + k]; return r ? r.gi : null; };
  const INICIALS = { ca: "GFMAMJJASOND", es: "EFMAMJJASOND" };

  // Estilos propios del bloque (columnas mensuales)
  const css = document.createElement("style");
  css.textContent = `.ins-mes{display:grid;grid-template-columns:repeat(12,1fr);gap:3px;align-items:end;height:130px;margin:8px 0 2px;border-bottom:1px solid var(--text-1,#0f1113)}
.ins-mes .im-c{position:relative;height:100%;display:flex;align-items:flex-end}
.ins-mes .im-b{width:100%;background:var(--serie-1)}
.ins-mes .im-p{position:absolute;left:-1px;right:-1px;height:0;border-top:2px solid var(--serie-2)}
.ins-mes-et{display:grid;grid-template-columns:repeat(12,1fr);gap:3px;font:11px/1.4 "IBM Plex Mono",monospace;text-align:center;color:var(--text-3,#6b7075)}
.ins-lleg{font:11px/1.4 "IBM Plex Mono",monospace;color:var(--text-3,#6b7075);margin:4px 0 0}
.ins-lleg i{display:inline-block;width:10px;height:10px;vertical-align:-1px;margin:0 4px 0 10px;background:var(--serie-1)}
.ins-lleg i.p{height:0;border-top:2px solid var(--serie-2);background:none;vertical-align:3px}
.fx-ins .ins-txt{margin:10px 0 0}`;
  document.head.appendChild(css);

  function columnes(vals, prov, f, nom) {
    const ok = (vals || []).filter((v) => v != null);
    if (!ok.length) return "";
    const mx = Math.max(...ok, ...(prov || []).filter((v) => v != null)) || 1;
    const MS = TX[LANG].mesos;
    return `<div class="ins-mes" role="img" aria-label="${vals.map((v, i) => `${MS[i]}: ${f(v)}`).join(", ")}">${vals.map((v, i) => `<div class="im-c" title="${MS[i]}: ${f(v)}${prov && prov[i] != null ? ` (${tx("prov")}: ${f(prov[i])})` : ""}">
      <div class="im-b" style="height:${((v || 0) / mx) * 100}%"></div>${prov && prov[i] != null ? `<div class="im-p" style="bottom:${(prov[i] / mx) * 100}%"></div>` : ""}</div>`).join("")}</div>
      <div class="ins-mes-et">${INICIALS[LANG].split("").map((l) => `<span>${l}</span>`).join("")}</div>
      <p class="ins-lleg"><i></i>${nom}<i class="p"></i>${tx("prov")}</p>`;
  }

  // Media mensual de la provincia (ponderada por población) a partir de los municipios
  let provMes = null;
  function mesProv() {
    if (provMes) return provMes;
    const o = { sol: Array(12).fill(0), kwh: Array(12).fill(0) }, w = Array(12).fill(0);
    D.municipios.forEach((m) => { if (!m.ins_m || !m.poblacion) return; for (let i = 0; i < 12; i++) { if (m.ins_m.sol[i] != null && m.ins_m.kwh[i] != null) { o.sol[i] += m.ins_m.sol[i] * m.poblacion; o.kwh[i] += m.ins_m.kwh[i] * m.poblacion; w[i] += m.poblacion; } } });
    provMes = { sol: o.sol.map((v, i) => (w[i] ? v / w[i] : null)), kwh: o.kwh.map((v, i) => (w[i] ? v / w[i] : null)) };
    return provMes;
  }

  window.fitxaInsolacio = (cont, m) => {
    const s = m.ins, mm = m.ins_m;
    if (!cont) return;
    if (!s || s.h == null) { cont.innerHTML = ""; return; }
    const P = mesProv(), MS = TX[LANG].mesos;
    let txt = "";
    if (mm && mm.sol) {
      const i1 = mm.sol.indexOf(Math.max(...mm.sol)), i0 = mm.sol.indexOf(Math.min(...mm.sol));
      txt += tx("millor", MS[i1], fmt(mm.sol[i1])) + tx("pitjor", MS[i0], fmt(mm.sol[i0])) + " ";
    }
    const casa = s.kwh * 4;
    txt += tx("casa", fmt(Math.round(casa / 10) * 10), 9);
    const cons = m.x && m.x.kwh_dom;
    if (cons) txt += tx("casa_cons", fmt(cons), fmt(Math.round(casa / cons)));
    const a = D.anys && D.anys.sol, w = m.sol && m.sol.w && a ? m.sol.w[a] : null;
    let inst = "";
    if (w != null) {
      const p = (w * s.kwh) / 1000;
      inst = `<p class="fx-dada ins-txt">${tx("inst", fmt(w), fmt(p), cons && p / cons <= 1 ? pct((100 * p) / cons, 0) : "")}</p>`;
    }
    cont.innerHTML = `<section class="tb fx-ins"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub", (D.anys && D.anys.ins) || "2005-2023")}</p>
      <div class="xifres">
        ${tile(tx("k_h"), fmt(s.h), tx("n_prov", fmt(ref("h"))))}
        ${tile(tx("k_kwh"), `${fmt(s.kwh)} <small>kWh</small>`, tx("n_kwh", fmt(ref("kwh")), fmt(s.hsp, 1)))}
        ${tile(tx("k_ombra"), pct(s.ombra, 1), tx("n_ombra", pct(ref("ombra"), 1)))}
      </div>
      <div class="dos">
        <figure class="grafic"><figcaption><span>${tx("g_sol")}</span><span class="unitat">${tx("u_h")}</span></figcaption>${mm ? columnes(mm.sol, P.sol, (v) => fmt(v), m.nom) : ""}</figure>
        <figure class="grafic"><figcaption><span>${tx("g_kwh")}</span><span class="unitat">${tx("u_kwh")}</span></figcaption>${mm ? columnes(mm.kwh, P.kwh, (v) => fmt(v), m.nom) : ""}</figure>
      </div>
      <p class="fx-dada ins-txt">${txt}</p>${inst}
      <p class="fb-font">${tx("font")}</p></section>`;
  };

  if (!window.PG) return;
  const NOMS = {
    ca: { gi: "Província de Girona", almeria: "Almeria", sevilla: "Sevilla", madrid: "Madrid", lleida: "Lleida", barcelona: "Barcelona", perpinya: "Perpinyà", bilbao: "Bilbao", coruna: "la Corunya", paris: "París", berlin: "Berlín" },
    es: { gi: "Provincia de Girona", almeria: "Almería", sevilla: "Sevilla", madrid: "Madrid", lleida: "Lleida", barcelona: "Barcelona", perpinya: "Perpiñán", bilbao: "Bilbao", coruna: "A Coruña", paris: "París", berlin: "Berlín" },
  };
  window.PG.grup((g, c) => (c && c.startsWith("ins:") ? NOMS[LANG][c.slice(4)] || g : null));
  const ca = {
    ins_mes_sol: ["Hores de sol cada mes", "Hores amb sol directe en un any tipus (mitjana de la província)"],
    ins_mes_kwh: ["Electricitat d'una placa cada mes", "Producció d'1 kWp de plaques ben orientades (kWh)"],
    ins_z_noms: { gi: "Província de Girona", cat: "Sevilla", esp: "Berlín" },
    ins_ciutats: ["Girona i altres ciutats", "Producció anual d'1 kWp de plaques ben orientades (kWh)"],
    ins_c_noms: { gi: "kWh l'any" },
    ins_munis: ["Els municipis amb més i menys sol", "Hores de sol a l'any (mitjana ponderada pels habitatges)"],
    ins_m_noms: { gi: "Hores de sol" },
    ins_anys: ["Radiació solar de cada any", "Radiació global sobre un pla horitzontal (kWh/m² l'any)"],
    ins_anys_noms: { gi: "Girona (satèl·lit)", cat: "Girona (estació del Meteocat)", esp: "Puigcerdà (satèl·lit)" },
    h_ins_mes_sol: (j, d) => `Al juliol hi ha <b>${j} hores</b> de sol; al desembre, ${d}.`,
    h_ins_mes_kwh: (j, d, r) => `Una placa fa al juliol ${r} vegades el que fa al desembre: <b>${j} kWh</b> davant de ${d}.`,
    h_ins_ciutats: (g, s, b) => `Una placa a Girona fa <b>${g} kWh</b> l'any: menys que a Sevilla (${s}), però ${b} més que a Berlín.`,
    h_ins_munis: (mx, vmx, mn, vmn, o) => `<b>${mx}</b> és el municipi amb més sol (${vmx} hores l'any); ${mn}, amb ${vmn}, el que menys${o ? `: les muntanyes li tapen el sol i perd un ${o} de producció` : ""}.`,
    h_ins_anys: (a, v, a0, v0) => `Segons el satèl·lit, l'any amb més sol a Girona va ser el ${a}, amb <b>${v} kWh/m²</b>, i el que menys, el ${a0} (${v0}). L'estació del Meteocat ho confirma amb poca diferència.`,
    font_ins: "Font: PVGIS (Comissió Europea, JRC), dades de satèl·lit SARAH-3; Meteocat",
  };
  const es = {
    ins_mes_sol: ["Horas de sol cada mes", "Horas con sol directo en un año tipo (media de la provincia)"],
    ins_mes_kwh: ["Electricidad de una placa cada mes", "Producción de 1 kWp de placas bien orientadas (kWh)"],
    ins_z_noms: { gi: "Provincia de Girona", cat: "Sevilla", esp: "Berlín" },
    ins_ciutats: ["Girona y otras ciudades", "Producción anual de 1 kWp de placas bien orientadas (kWh)"],
    ins_c_noms: { gi: "kWh al año" },
    ins_munis: ["Los municipios con más y menos sol", "Horas de sol al año (media ponderada por las viviendas)"],
    ins_m_noms: { gi: "Horas de sol" },
    ins_anys: ["Radiación solar de cada año", "Radiación global sobre un plano horizontal (kWh/m² al año)"],
    ins_anys_noms: { gi: "Girona (satélite)", cat: "Girona (estación del Meteocat)", esp: "Puigcerdà (satélite)" },
    h_ins_mes_sol: (j, d) => `En julio hay <b>${j} horas</b> de sol; en diciembre, ${d}.`,
    h_ins_mes_kwh: (j, d, r) => `Una placa produce en julio ${r} veces lo que en diciembre: <b>${j} kWh</b> frente a ${d}.`,
    h_ins_ciutats: (g, s, b) => `Una placa en Girona produce <b>${g} kWh</b> al año: menos que en Sevilla (${s}), pero ${b} más que en Berlín.`,
    h_ins_munis: (mx, vmx, mn, vmn, o) => `<b>${mx}</b> es el municipio con más sol (${vmx} horas al año); ${mn}, con ${vmn}, el que menos${o ? `: las montañas le tapan el sol y pierde un ${o} de producción` : ""}.`,
    h_ins_anys: (a, v, a0, v0) => `Según el satélite, el año con más sol en Girona fue ${a}, con <b>${v} kWh/m²</b>, y el que menos, ${a0} (${v0}). La estación del Meteocat lo confirma con poca diferencia.`,
    font_ins: "Fuente: PVGIS (Comisión Europea, JRC), datos de satélite SARAH-3; Meteocat",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^ins_/.test(id)) return null;
    const gs = sp.grups || [];
    if (id === "ins_mes_sol" && gs.length === 12) return tp("h_ins_mes_sol", fmt(gs[6].gi), fmt(gs[11].gi));
    if (id === "ins_mes_kwh" && gs.length === 12) return tp("h_ins_mes_kwh", fmt(gs[6].gi), fmt(gs[11].gi), fmt(gs[6].gi / gs[11].gi, 1));
    if (id === "ins_ciutats") {
      const g = gs.find((x) => x.g === "gi"), s = gs.find((x) => x.g === "sevilla"), b = gs.find((x) => x.g === "berlin");
      return g && s && b ? tp("h_ins_ciutats", fmt(g.gi), fmt(s.gi), pct((100 * g.gi) / b.gi - 100, 0)) : "";
    }
    if (id === "ins_munis" && gs.length) { const a = gs[0], z = gs[gs.length - 1]; return tp("h_ins_munis", a.g, fmt(a.gi), z.g, fmt(z.gi), z.o >= 3 ? pct(z.o, 0) : ""); }
    if (id === "ins_anys") {
      const s = (sp.series && sp.series.gi) || [];
      if (!s.length) return "";
      const mx = s.reduce((b, x) => (x[2] > b[2] ? x : b), s[0]), mn = s.reduce((b, x) => (x[2] < b[2] ? x : b), s[0]);
      return tp("h_ins_anys", mx[1], fmt(mx[2]), mn[1], fmt(mn[2]));
    }
    return "";
  });

  window.pintaSeccioIns = () => {
    const I = D.ins, cont = document.getElementById("ene-ins");
    if (!cont) return;
    if (!I || !I.prov || !Object.keys(I.prov).length) { cont.hidden = true; return; }
    const X = I.x || {};
    cont.hidden = false;
    cont.innerHTML = `<section class="al ene-ins">
      <h3 class="al-tit">${tx("s_tit")}</h3><p class="al-sub">${tx("s_sub", X.per || "2005-2023")}</p>
      <div class="xifres">
        ${X.h != null ? tile(tx("x_h"), fmt(X.h), tx("xn_h", X.max[0], fmt(X.max[1]), X.min[0], fmt(X.min[1]))) : ""}
        ${X.kwh != null ? tile(tx("x_kwh"), `${fmt(X.kwh)} <small>kWh</small>`, tx("xn_kwh", fmt(X.sev), fmt(X.ber), fmt(X.hsp, 1))) : ""}
        ${X.ombra != null ? tile(tx("x_ombra"), pct(X.ombra, 1), tx("xn_ombra", X.mo[0], pct(X.mo[1], 0))) : ""}
      </div>
      <div class="pg-graella al-graella" id="ene-ins-g"></div></section>`;
    // Nombres de las series de los gráficos de una sola serie
    ["ins_ciutats", "ins_munis"].forEach((k) => { if (I.prov[k]) I.prov[k].noms = k === "ins_ciutats" ? "ins_c" : "ins_m"; });
    window.PG.pintaGrafics(document.getElementById("ene-ins-g"), I.prov, ["ins_mes_sol", "ins_mes_kwh", "ins_ciutats", "ins_munis", "ins_anys"], () => "font_ins");
  };
})();
