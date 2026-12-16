"use strict";
/* Nivel de estudios de la población de 15 años o más (INE, Censo anual de población, fuente estudis_cens).
   Bloque de la ficha municipal: m.est = {pri|sec1|sec2|sup|sup_h|sup_d: {año: %}}; referencias en D.est_ref
   ({est_*: {año: {gi, cat, esp}}, _p: {provincia: {clave: {año: %}}}}).
   Usa las globales de app.js (D, LANG, fmt, pct, tile, grafLinia). */
(function () {
  const TX = {
    ca: {
      tit: "Nivell d'estudis",
      sub: (a) => `Població de 15 anys i més segons el nivell de formació assolit (${a}). Cens anual de població de l'INE.`,
      k_sup: "Estudis superiors", k_sec2: "Batxillerat o FP", k_sec1: "ESO o equivalent", k_pri: "Primària o menys",
      n_ref: (p, e) => `Província: ${p}${e ? ` · Espanya: ${e}` : ""}`,
      k_bretxa: "Dones menys homes, superiors", n_bretxa: (d, h) => `Dones: ${d}; homes: ${h}`,
      bretxa: (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${fmt(Math.abs(v), 1)} <small>punts</small>`,
      g_niv: "Com es reparteix la població", g_sup: "Estudis superiors, any a any", u_pct: "%",
      prov: "Província", esp: "Espanya", prov_de: (p) => `Província de ${p}`,
      niv: { pri: "Primària o menys", sec1: "ESO", sec2: "Batxillerat o FP", sup: "Superiors" },
      font: "Font: INE, Censo de Población anual (nivell de formació assolit, agrupat). També al mapa, per secció censal.",
    },
    es: {
      tit: "Nivel de estudios",
      sub: (a) => `Población de 15 años y más según el nivel de formación alcanzado (${a}). Censo anual de población del INE.`,
      k_sup: "Estudios superiores", k_sec2: "Bachillerato o FP", k_sec1: "ESO o equivalente", k_pri: "Primaria o menos",
      n_ref: (p, e) => `Provincia: ${p}${e ? ` · España: ${e}` : ""}`,
      k_bretxa: "Mujeres menos hombres, superiores", n_bretxa: (d, h) => `Mujeres: ${d}; hombres: ${h}`,
      bretxa: (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${fmt(Math.abs(v), 1)} <small>puntos</small>`,
      g_niv: "Cómo se reparte la población", g_sup: "Estudios superiores, año a año", u_pct: "%",
      prov: "Provincia", esp: "España", prov_de: (p) => `Provincia de ${p}`,
      niv: { pri: "Primaria o menos", sec1: "ESO", sec2: "Bachillerato o FP", sup: "Superiores" },
      font: "Fuente: INE, Censo de Población anual (nivel de formación alcanzado, agrupado). También en el mapa, por sección censal.",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const NIV = ["sup", "sec2", "sec1", "pri"];
  const COL = { sup: "var(--barra)", sec2: "#4f9c95", sec1: "var(--barra-suau)", pri: "var(--vora)" };
  const ult = (o) => { const ks = Object.keys(o || {}).sort(); return ks.length ? ks[ks.length - 1] : null; };
  const serieEsp = (k) => { const o = {}; Object.entries((D.est_ref && D.est_ref["est_" + k]) || {}).forEach(([a, r]) => { if (r.esp != null) o[a] = r.esp; }); return o; };
  // Barra apilada con los cuatro niveles
  const barra = (nom, v) => `<div class="est-fila"><span class="est-nom">${nom}</span><span class="est-barra">${NIV.map((k) => (v[k] ? `<b style="width:${v[k]}%;background:${COL[k]}" title="${TX[LANG].niv[k]}: ${pct(v[k], 1)}">${v[k] >= 9 ? pct(v[k], 0) : ""}</b>` : "")).join("")}</span></div>`;

  window.fitxaEstudis = (cont, m) => {
    if (!cont) return;
    const o = m.est, a = o && ult(o.sup);
    if (!a) { cont.innerHTML = ""; return; }
    const P = (D.est_ref && D.est_ref._p && D.est_ref._p[m.ine.slice(0, 2)]) || {};
    const esEsp = window.TERR && TERR.id === "esp";
    const pv = (k) => (P[k] ? P[k][a] : null);
    const ev = (k) => { const r = D.est_ref && D.est_ref["est_" + k] && D.est_ref["est_" + k][a]; return r ? r.esp : null; };
    const tiles = NIV.map((k) => (o[k] && o[k][a] != null ? tile(tx("k_" + k), pct(o[k][a], 1), tx("n_ref", pct(pv(k), 1), ev(k) != null ? pct(ev(k), 1) : null)) : ""));
    const d = o.sup_d && o.sup_d[a], h = o.sup_h && o.sup_h[a];
    if (d != null && h != null) tiles.push(tile(tx("k_bretxa"), tx("bretxa", d - h), tx("n_bretxa", pct(d, 1), pct(h, 1))));
    const vM = Object.fromEntries(NIV.map((k) => [k, o[k] ? o[k][a] : null]));
    const vP = Object.fromEntries(NIV.map((k) => [k, pv(k)]));
    const vE = Object.fromEntries(NIV.map((k) => [k, ev(k)]));
    const nomP = esEsp && m.comarca ? tx("prov_de", m.comarca) : tx("prov");
    cont.innerHTML = `<section class="tb fx-est"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub", a)}</p>
      <div class="xifres">${tiles.join("")}</div>
      <div class="dos">
        <figure class="grafic"><figcaption><span>${tx("g_niv")}</span><span class="unitat">${tx("u_pct")}</span></figcaption>
          <div class="est-barres">${barra(m.nom, vM)}${vP.sup != null ? barra(nomP, vP) : ""}${vE.sup != null ? barra(tx("esp"), vE) : ""}</div>
          <p class="est-llegenda">${NIV.map((k) => `<span><i style="background:${COL[k]}"></i>${TX[LANG].niv[k]}</span>`).join("")}</p></figure>
        <figure class="grafic"><figcaption><span>${tx("g_sup")}</span><span class="unitat">${tx("u_pct")}</span></figcaption><div class="g-est"></div></figure>
      </div>
      <p class="fb-font">${tx("font")}</p></section>`;
    if (!window.grafLinia) return;
    grafLinia(cont.querySelector(".g-est"), [
      { nom: m.nom, color: "var(--serie-1)", dades: o.sup },
      { nom: nomP, color: "var(--serie-2)", dades: P.sup || {} },
      { nom: tx("esp"), color: "var(--text-3)", dades: serieEsp("sup") },
    ], (v) => pct(v, 1));
  };
})();
