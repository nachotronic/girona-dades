"use strict";
/* Portada: mapa pequeño (SVG) junto al buscador, para que la primera pantalla enseñe datos.
   Pestañas con cuatro indicadores del mapa grande; el valor del territorio, el municipio más alto y el más bajo.
   Usa las globales de app.js (D, t, LANG, fmt, mostraTip, amagaTip) y window.indMapa / window.geoMunP de mapa.js. */
(function () {
  const RAMPA_CLAR = ["#e4f2ef", "#bfe0da", "#8fc7be", "#5aa9a0", "#2f8a82", "#106b66", "#00423f"];
  const RAMPA_FOSC = ["#12302d", "#174440", "#1d5a55", "#25726b", "#3a8f86", "#64b3a8", "#a4dbd2"];
  const fosc = () => matchMedia("(prefers-color-scheme: dark)").matches && document.documentElement.dataset.theme !== "light";
  const NS = "http://www.w3.org/2000/svg";

  // [id del indicador (o alternativas), pestaña, titular, unidad corta, "alto"/"bajo"]
  const PESTANYES = [
    { ids: ["lloguer"], ca: ["Lloguer", "Quant costa llogar un pis", "€/mes", "Més car", "Més barat"], es: ["Alquiler", "Cuánto cuesta alquilar un piso", "€/mes", "Más caro", "Más barato"] },
    { ids: ["renda"], ca: ["Renda", "Quant ingressa cada veí", "€/any", "Més renda", "Menys renda"], es: ["Renta", "Cuánto ingresa cada vecino", "€/año", "Más renta", "Menos renta"] },
    { ids: ["cj_atur", "atur"], ca: ["Atur", "On costa més trobar feina", "", "Més atur", "Menys atur"], es: ["Paro", "Dónde cuesta más encontrar trabajo", "", "Más paro", "Menos paro"] },
    { ids: ["estrangers"], ca: ["Estrangers", "On viuen més estrangers", "", "Més estrangers", "Menys estrangers"], es: ["Extranjeros", "Dónde viven más extranjeros", "", "Más extranjeros", "Menos extranjeros"] },
  ];
  let actiu = 0, geo = null, camins = null, dades = [];

  // «Sénia, la» → «la Sénia»; «Escala, l'» → «l'Escala»
  const nomCurt = (n) => { const m = /^(.*), (la|el|les|els|l'|los|las|lo)$/i.exec(n || ""); return m ? (m[2].endsWith("'") ? m[2] + m[1] : `${m[2]} ${m[1]}`) : n; };
  const txt = (p) => p[LANG === "es" ? "es" : "ca"];
  const nomTerr = () => t("ref_gi_curt") || t("ref_gi");

  function indDe(p) {
    const api = window.indMapa;
    if (!api) return null;
    for (const id of p.ids) {
      const i = api.IND.find((x) => x.id === id);
      if (i && !(window.indBuit && window.indBuit(i))) return i;
    }
    return null;
  }
  function valor(i, m) {
    if (i.per || (!i.v && i.t)) { const a = window.indMapa.anysDe(i).slice(-1)[0]; return a ? i.t(m, a) : null; }
    return i.v(m);
  }
  function quantils(v) {
    const s = v.filter((x) => x != null && isFinite(x)).sort((a, b) => a - b);
    const k = RAMPA_CLAR.length;
    return Array.from({ length: k - 1 }, (_, i) => s[Math.floor(((i + 1) / k) * (s.length - 1))]);
  }

  // Proyección equirectangular corregida por la latitud media: suficiente a esta escala
  function dibuixaCamins(svg) {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    const anells = (g) => (g.type === "Polygon" ? g.coordinates : g.type === "MultiPolygon" ? g.coordinates.flat() : []);
    geo.features.forEach((f) => anells(f.geometry).forEach((r) => r.forEach(([x, y]) => { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; })));
    const k = Math.cos((((y0 + y1) / 2) * Math.PI) / 180);
    const W = 600, esc = W / ((x1 - x0) * k), H = Math.round((y1 - y0) * esc);
    svg.setAttribute("viewBox", `-14 -14 ${W + 28} ${H + 28}`);
    const px = (x) => ((x - x0) * k * esc).toFixed(1), py = (y) => ((y1 - y) * esc).toFixed(1);
    const g = document.createElementNS(NS, "g");
    camins = {};
    geo.features.forEach((f) => {
      const ine = f.properties.ine;
      if (!ine) return;
      let d = "";
      anells(f.geometry).forEach((r) => {
        let ant = "";
        r.forEach(([x, y], j) => { const p = `${px(x)},${py(y)}`; if (p !== ant) { d += (j ? "L" : "M") + p; ant = p; } });
        d += "Z";
      });
      const p = document.createElementNS(NS, "path");
      p.setAttribute("d", d);
      p.dataset.ine = ine;
      g.appendChild(p);
      camins[ine] = p;
    });
    svg.appendChild(g);
    const top = document.createElementNS(NS, "g");
    top.setAttribute("class", "pt-dest");
    svg.appendChild(top);
  }

  function pinta() {
    const fig = document.getElementById("portada");
    if (!fig || !D || !geo) return;
    const p = PESTANYES[actiu], i = indDe(p);
    const tx = txt(p);
    const tabs = fig.querySelector(".pt-tabs");
    const disp = PESTANYES.map((q, k) => [q, k]).filter(([q]) => indDe(q));
    tabs.innerHTML = disp.map(([q, k]) => `<button type="button" role="tab" aria-selected="${k === actiu}" data-k="${k}">${txt(q)[0]}</button>`).join("");
    if (!i) return;
    const svg = fig.querySelector(".pt-mapa");
    if (!camins) dibuixaCamins(svg);
    const rampa = fosc() ? RAMPA_FOSC : RAMPA_CLAR, sense = fosc() ? "#23262a" : "#e9ebed";
    dades = D.municipios.map((m) => [m, valor(i, m)]).filter(([, v]) => v != null && isFinite(v));
    const cuts = quantils(dades.map(([, v]) => v));
    const vPer = {};
    dades.forEach(([m, v]) => { vPer[m.ine] = v; });
    Object.entries(camins).forEach(([ine, el]) => {
      const v = vPer[ine];
      let c = 0; if (v != null) while (c < cuts.length && v >= cuts[c]) c++;
      el.setAttribute("fill", v == null ? sense : rampa[c]);
    });
    // Extremos entre municipios con un mínimo de población (evita pueblos de 50 habitantes)
    const minPob = D.municipios.length > 400 ? 5000 : 2000;
    const grans = dades.filter(([m]) => m.poblacion >= minPob).sort((a, b) => b[1] - a[1]);
    const [alt, baix] = [grans[0], grans[grans.length - 1]];
    fig.hidden = false; // getBBox necesita la figura visible
    const dest = svg.querySelector(".pt-dest");
    dest.innerHTML = "";
    [[alt, "pt-alt"], [baix, "pt-baix"]].forEach(([x, cls]) => {
      if (!x || !camins[x[0].ine]) return;
      const u = camins[x[0].ine].cloneNode(); u.removeAttribute("fill"); u.setAttribute("class", cls); dest.appendChild(u);
      // Anillo alrededor: los municipios pequeños casi no se ven solo con el contorno
      const bb = camins[x[0].ine].getBBox(), c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (bb.x + bb.width / 2).toFixed(1)); c.setAttribute("cy", (bb.y + bb.height / 2).toFixed(1));
      c.setAttribute("r", Math.max(9, Math.max(bb.width, bb.height) / 2 + 5).toFixed(1)); c.setAttribute("class", cls); dest.appendChild(c);
    });
    const vt = window.indMapa.valorProvincia(i);
    const f = i.c || i.f || ((v) => fmt(v));
    const unitat = tx[2] ? ` <small>${tx[2]}</small>` : "";
    const numTerr = vt != null ? (tx[2] ? fmt(vt) : i.f(vt)) : null;
    const nomInd = i[LANG === "es" ? "es" : "ca"][1];
    const fv = (v) => (tx[2] ? `${fmt(v)} ${tx[2].split("/")[0]}` : i.f(v));
    fig.querySelector(".pt-tit").textContent = tx[1];
    fig.querySelector(".pt-ind").textContent = nomInd;
    fig.querySelector(".pt-xifra").innerHTML = numTerr ? `<span class="pt-et">${nomTerr()}</span><span class="pt-num">${numTerr}${unitat}</span>` : "";
    const fila = (x, cls, et) => (x ? `<li class="${cls}"><span class="pt-et">${et}</span><button type="button" data-ine="${x[0].ine}">${nomCurt(x[0].nom)}</button><b>${fv(x[1])}</b></li>` : "");
    fig.querySelector(".pt-extrems").innerHTML = fila(alt, "pt-alt", tx[3]) + fila(baix, "pt-baix", tx[4]);
    fig.querySelector(".pt-nota").textContent = LANG === "es" ? `Entre municipios de más de ${fmt(minPob)} habitantes.` : `Entre municipis de més de ${fmt(minPob)} habitants.`;
    // Leyenda: rampa con los cortes
    const ll = fig.querySelector(".pt-llegenda");
    ll.innerHTML = `<span class="pt-rampa">${rampa.map((c) => `<i style="background:${c}"></i>`).join("")}</span><span class="pt-ticks"><span>${f(dades.reduce((a, [, v]) => Math.min(a, v), Infinity))}</span><span>${f(dades.reduce((a, [, v]) => Math.max(a, v), -Infinity))}</span></span>`;
    fig.querySelector(".pt-obre").textContent = LANG === "es" ? "Abrir el mapa completo →" : "Obre el mapa complet →";
    fig.dataset.ind = i.id;
    fig.hidden = false;
  }

  function obreMapa(ine) {
    const fig = document.getElementById("portada");
    if (!fig || !window.mapaIndicador) return;
    window.mapaIndicador(fig.dataset.ind);
    if (ine && window.mapaApi) setTimeout(() => window.mapaApi.selecciona(ine), 350);
  }

  function inicia() {
    const fig = document.getElementById("portada");
    if (!fig || fig.dataset.ok) return;
    fig.dataset.ok = "1";
    fig.querySelector(".pt-tabs").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-k]"); if (!b) return;
      actiu = +b.dataset.k; pinta();
    });
    fig.querySelector(".pt-extrems").addEventListener("click", (e) => { const b = e.target.closest("button[data-ine]"); if (b) obreMapa(b.dataset.ine); });
    fig.querySelector(".pt-obre").addEventListener("click", () => obreMapa());
    const svg = fig.querySelector(".pt-mapa");
    svg.addEventListener("pointermove", (e) => {
      const el = e.target.closest("path[data-ine]");
      if (!el) { amagaTip(); return; }
      const m = D.municipios.find((x) => x.ine === el.dataset.ine);
      const i = indDe(PESTANYES[actiu]);
      const v = m && i ? valor(i, m) : null;
      mostraTip(`<strong>${m ? m.nom : ""}</strong><br>${v != null ? i.f(v) : t("sense_dades") || "–"}`, e.clientX, e.clientY);
    });
    svg.addEventListener("pointerleave", () => amagaTip());
    svg.addEventListener("click", (e) => { const el = e.target.closest("path[data-ine]"); obreMapa(el && el.dataset.ine); });
  }

  window.pintaPortada = () => {
    if (window.EMB) return;
    inicia();
    if (geo) { pinta(); return; }
    (window.geoMunP || (window.geoMunP = fetch("datos/municipis.geojson").then((r) => r.json()))).then((g) => { geo = g; pinta(); });
  };
})();
