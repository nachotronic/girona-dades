"use strict";
/* SIDAMUN (MITECO, Observatorio de Equidad Territorial; fuente sidamun): bloque de la ficha «A quina distància».
   m.sdm = {t_hosp, t_autov, t5, t20, t50 (minutos en coche), hosp, autov, m5, m20, m50 (nombres), degurba, fua,
            optica, dental, correus, farmacia, csalut, consultori, hospitals (número), inc_cc, sequera (%)};
   referencias en D.ref.sdm_* ({gi, cat, esp}). Usa las globales de app.js (D, LANG, fmt, tile). */
(function () {
  const TX = {
    ca: {
      tit: "A quina distància",
      sub: "Temps en cotxe fins als serveis i les ciutats més propers, i serveis que hi ha al municipi. Sistema Integrat de Dades Municipals (SIDAMUN) del Ministeri per a la Transició Ecològica.",
      hosp: "Hospital més proper", autov: "Autopista o autovia", t50: "Ciutat de 50.000 hab.", t20: "Ciutat de 20.000 hab.", t5: "Poble de 5.000 hab.",
      aqui: "Al mateix municipi", min: "min", ref: (p, e) => [p != null ? `Província: ${fmt(p, 0)} min` : "", e != null ? `Espanya: ${fmt(e, 0)} min` : ""].filter(Boolean).join(" · "),
      deg: "Grau d'urbanització", fua: (f) => `Àrea urbana funcional de ${f}`, fua_no: "Fora de les àrees urbanes funcionals",
      DEG: { Urbano: "Urbà", Intermedio: "Intermedi", Rural: "Rural" },
      serveis: "Serveis al municipi", optica: "Òptiques", dental: "Clíniques dentals", correus: "Oficines de Correus", farmacia: "Farmàcies",
      csalut: "Centres de salut", consultori: "Consultoris locals", hospitals: "Hospitals", cap: "0",
      font: "Font: MITECO, SIDAMUN (temps: Institut Geogràfic Nacional, 2022; centres sanitaris: Registre general de centres del Ministeri de Sanitat, 2026). També al mapa, temes Territori i Salut.",
    },
    es: {
      tit: "A qué distancia",
      sub: "Tiempo en coche hasta los servicios y las ciudades más cercanos, y servicios que hay en el municipio. Sistema Integrado de Datos Municipales (SIDAMUN) del Ministerio para la Transición Ecológica.",
      hosp: "Hospital más cercano", autov: "Autopista o autovía", t50: "Ciudad de 50.000 hab.", t20: "Ciudad de 20.000 hab.", t5: "Pueblo de 5.000 hab.",
      aqui: "En el mismo municipio", min: "min", ref: (p, e) => [p != null ? `Provincia: ${fmt(p, 0)} min` : "", e != null ? `España: ${fmt(e, 0)} min` : ""].filter(Boolean).join(" · "),
      deg: "Grado de urbanización", fua: (f) => `Área urbana funcional de ${f}`, fua_no: "Fuera de las áreas urbanas funcionales",
      DEG: { Urbano: "Urbano", Intermedio: "Intermedio", Rural: "Rural" },
      serveis: "Servicios en el municipio", optica: "Ópticas", dental: "Clínicas dentales", correus: "Oficinas de Correos", farmacia: "Farmacias",
      csalut: "Centros de salud", consultori: "Consultorios locales", hospitals: "Hospitales", cap: "0",
      font: "Fuente: MITECO, SIDAMUN (tiempos: Instituto Geográfico Nacional, 2022; centros sanitarios: Registro general de centros del Ministerio de Sanidad, 2026). También en el mapa, temas Territorio y Salud.",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  // «Hospital Universitari De Girona Dr. Josep Trueta» -> «Hospital Universitari de Girona Dr. Josep Trueta»
  const MIN = new Set(["De", "Del", "La", "Las", "Los", "El", "Y", "I", "D'", "L'", "En"]);
  const nom = (s) => String(s).split(" ").map((w, i) => (i && MIN.has(w) ? w.toLowerCase() : w)).join(" ");

  window.fitxaSidamun = (cont, m) => {
    if (!cont) return;
    const o = m.sdm;
    if (!o || o.t_hosp == null) { cont.innerHTML = ""; return; }
    const esEsp = window.TERR && TERR.id === "esp";
    const ref = (id) => (D.ref && D.ref[id]) || {};
    const temps = [["t_hosp", "hosp", "sdm_hosp"], ["t_autov", "autov", "sdm_autov"], ["t50", "m50", "sdm_t50"], ["t20", "m20", "sdm_t20"], ["t5", "m5", "sdm_t5"]];
    let tiles = "";
    temps.forEach(([k, kn, id]) => {
      const v = o[k];
      if (v == null) return;
      const r = ref(id);
      const lloc = o[kn] ? nom(o[kn]) : "";
      const aqui = v === 0 && /^m\d/.test(kn);
      const nota = [aqui ? tx("aqui") : esc(lloc), tx("ref", esEsp ? null : r.gi, r.esp)].filter(Boolean).join("<br>");
      tiles += tile(tx(k === "t_hosp" ? "hosp" : k === "t_autov" ? "autov" : k), aqui ? "0 <small>min</small>" : `${fmt(v, v < 10 ? 1 : 0)} <small>${tx("min")}</small>`, nota);
    });
    if (o.degurba) tiles += tile(tx("deg"), tx("DEG")[o.degurba] || esc(o.degurba), o.fua ? esc(tx("fua", o.fua)) : tx("fua_no"));
    const serveis = ["farmacia", "optica", "dental", "correus", "csalut", "consultori", "hospitals"].filter((k) => o[k] != null);
    const llista = serveis.length ? `<div class="sdm-serveis"><h4>${tx("serveis")}</h4><ul>${serveis.map((k) =>
      `<li><span>${tx(k)}</span><b>${o[k] ? fmt(o[k]) : tx("cap")}</b></li>`).join("")}</ul></div>` : "";
    cont.innerHTML = `<section class="tb fx-sdm"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub")}</p>
      <div class="xifres">${tiles}</div>${llista}
      <p class="fb-font">${tx("font")}</p></section>`;
  };
})();
