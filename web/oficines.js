"use strict";
/* Oficinas bancarias del municipio (Banco de España, Registro de oficinas; fuente oficines_banc).
   Bloque de la ficha: m.ofb = {n|h|e: {año: v}, dif|var: {último año: v}, ent: [[entidad, oficinas], ...]};
   D.anys.ofb (último año), ofb_0 (primero), ofb_data (fecha); provincia en D.prov.ofb_h (trimestral) y D.ref.bancs.
   Usa las globales de app.js (D, LANG, fmt, pct, tile, grafLinia). */
(function () {
  const TX = {
    ca: {
      tit: "Oficines bancàries",
      sub: (d) => `Oficines operatives de bancs, caixes i cooperatives de crèdit el ${d}. Registre d'oficines del Banc d'Espanya.`,
      k_n: "Oficines obertes", n_n: (e) => (e === 1 ? "D'una sola entitat" : `De ${e} entitats`),
      k_h: "Per 10.000 habitants", n_h: (p, e) => [p ? `Província: ${p}` : "", e ? `Espanya: ${e}` : ""].filter(Boolean).join(" · "),
      k_dif: (a) => `Canvi des del ${a}`, n_dif: (n0, a) => `N'hi havia ${n0} el ${a}`,
      dif: (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${fmt(Math.abs(v))} <small>${Math.abs(v) === 1 ? "oficina" : "oficines"}</small>`,
      cap: (nom) => `${nom} no té cap oficina bancària.`,
      cap_des: (nom, a) => `${nom} no té cap oficina bancària: l'última va tancar després del ${a}.`,
      cap_mai: (nom, a) => `${nom} no ha tingut cap oficina bancària des del ${a}.`,
      g_n: "Oficines al municipi, any a any", g_h: "Oficines per 10.000 habitants", g_ent: "Qui hi té oficines",
      u_of: "oficines", prov: "Província", esp: "Espanya", prov_de: (p) => `Província de ${p}`,
      font: "Font: Banc d'Espanya, Registre d'oficines d'entitats supervisades (31 de desembre de cada any i l'últim trimestre publicat). També al mapa, tema Territori.",
    },
    es: {
      tit: "Oficinas bancarias",
      sub: (d) => `Oficinas operativas de bancos, cajas y cooperativas de crédito el ${d}. Registro de oficinas del Banco de España.`,
      k_n: "Oficinas abiertas", n_n: (e) => (e === 1 ? "De una sola entidad" : `De ${e} entidades`),
      k_h: "Por 10.000 habitantes", n_h: (p, e) => [p ? `Provincia: ${p}` : "", e ? `España: ${e}` : ""].filter(Boolean).join(" · "),
      k_dif: (a) => `Cambio desde ${a}`, n_dif: (n0, a) => `Había ${n0} en ${a}`,
      dif: (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${fmt(Math.abs(v))} <small>${Math.abs(v) === 1 ? "oficina" : "oficinas"}</small>`,
      cap: (nom) => `${nom} no tiene ninguna oficina bancaria.`,
      cap_des: (nom, a) => `${nom} no tiene ninguna oficina bancaria: la última cerró después de ${a}.`,
      cap_mai: (nom, a) => `${nom} no ha tenido ninguna oficina bancaria desde ${a}.`,
      g_n: "Oficinas en el municipio, año a año", g_h: "Oficinas por 10.000 habitantes", g_ent: "Quién tiene oficinas",
      u_of: "oficinas", prov: "Provincia", esp: "España", prov_de: (p) => `Provincia de ${p}`,
      font: "Fuente: Banco de España, Registro de oficinas de entidades supervisadas (31 de diciembre de cada año y el último trimestre publicado). También en el mapa, tema Territorio.",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  // Nombres del registro en mayúsculas: «BANCO SANTANDER, S.A.» -> «Banco Santander»
  const MIN = new Set(["de", "del", "la", "las", "los", "y", "i", "d", "el", "en"]);
  const nomEnt = (s) => s.replace(/,?\s*(S\.?\s*A\.?\s*U?\.?|S\.?\s*C\.?\s*C\.?|SOCIEDAD COOPERATIVA DE CREDITO|S\.A\.E\.|SUCURSAL EN ESPA[ÑN]A)\s*$/i, "").replace(/,\s*$/, "").trim()
    .toLowerCase().split(/(\s+)/).map((w, i) => (i && MIN.has(w) ? w : w.replace(/^[\p{L}]/u, (c) => c.toUpperCase()))).join("")
    .replace(/\b(Bbva|Ing|Bnp|Ubs|Ico|Mdb|Bmn|Ccm)\b/g, (x) => x.toUpperCase())
    .replace(/^Banco Bilbao Vizcaya Argentaria$/, "BBVA").replace(/^Caixabank$/, "CaixaBank").replace(/^Ibercaja Banco$/, "Ibercaja");
  const provAny = () => {
    const s = D.prov && D.prov.ofb_h && D.prov.ofb_h.series && D.prov.ofb_h.series.gi;
    const o = {};
    (s || []).forEach((p) => { o[String(p[1]).slice(0, 4)] = p[2]; });
    return o;
  };
  const dataTxt = () => { const x = D.anys && D.anys.ofb_data; if (!x) return ""; const [y, mm, dd] = x.split("-"); return `${+dd}/${+mm}/${y}`; };

  window.fitxaOficines = (cont, m) => {
    if (!cont) return;
    const o = m.ofb, a = D.anys && D.anys.ofb, a0 = D.anys && D.anys.ofb_0;
    if (!o || !a || !o.n || o.n[a] == null) { cont.innerHTML = ""; return; }
    const n = o.n[a], e = (o.e || {})[a] || 0, h = (o.h || {})[a];
    const esEsp = window.TERR && TERR.id === "esp";
    const pa = provAny(), r = (D.ref && D.ref.bancs) || {};
    const nomP = esEsp && m.comarca ? tx("prov_de", m.comarca) : tx("prov");
    let tiles = "", cap = "";
    if (n === 0) {
      const anys = Object.keys(o.n).sort(), amb = anys.filter((y) => o.n[y] > 0);
      cap = `<p class="ofb-cap">${amb.length ? tx("cap_des", m.nom, amb[amb.length - 1]) : tx("cap_mai", m.nom, anys[0])}</p>`;
      if (!amb.length) { cont.innerHTML = `<section class="tb fx-ofb"><h3 class="ajt-tit">${tx("tit")}</h3>${cap}<p class="fb-font">${tx("font")}</p></section>`; return; }
    }
    tiles += tile(tx("k_n"), fmt(n), n ? tx("n_n", e) : "");
    if (h != null) tiles += tile(tx("k_h"), fmt(h, 1), tx("n_h", !esEsp && pa[a] != null ? fmt(pa[a], 1) : null, r.esp != null ? fmt(r.esp, 1) : null));
    if (a0 && a0 < a && o.n[a0] != null) tiles += tile(tx("k_dif", a0), tx("dif", n - o.n[a0]), tx("n_dif", fmt(o.n[a0]), a0) + (o.var && o.var[a] != null ? ` (${pct(o.var[a], 0, true)})` : ""));
    const ent = (o.ent || []).slice(0, 8), mx = Math.max(1, ...ent.map((x) => x[1]));
    const llista = ent.length ? `<figure class="grafic"><figcaption><span>${tx("g_ent")}</span><span class="unitat">${tx("u_of")}</span></figcaption>
        <div class="ofb-ents">${ent.map(([nom, v]) => `<div class="ofb-ent"><span class="ofb-nom" title="${nom}">${nomEnt(nom)}</span><span class="ofb-barra"><b style="width:${(v / mx) * 100}%"></b></span><span class="ofb-v">${fmt(v)}</span></div>`).join("")}</div></figure>` : "";
    cont.innerHTML = `<section class="tb fx-ofb"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub", dataTxt())}</p>${cap}
      <div class="xifres">${tiles}</div>
      <div class="dos">
        <figure class="grafic"><figcaption><span>${tx("g_n")}</span><span class="unitat">${tx("u_of")}</span></figcaption><div class="g-ofb"></div></figure>
        ${llista || `<figure class="grafic"><figcaption><span>${tx("g_h")}</span></figcaption><div class="g-ofbh"></div></figure>`}
      </div>
      <p class="fb-font">${tx("font")}</p></section>`;
    if (!window.grafLinia) return;
    grafLinia(cont.querySelector(".g-ofb"), [{ nom: m.nom, color: "var(--serie-1)", dades: o.n }]);
    const gh = cont.querySelector(".g-ofbh");
    if (gh) grafLinia(gh, [{ nom: m.nom, color: "var(--serie-1)", dades: o.h || {} }, ...(esEsp ? [] : [{ nom: nomP, color: "var(--serie-2)", dades: pa }])], (v) => fmt(v, 1));
  };
})();
