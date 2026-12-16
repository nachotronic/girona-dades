"use strict";
/* Energia i connectivitat: sección con cifras y gráficos (D.en.prov, D.en.x) y bloque de la ficha municipal (m.en, m.en_f).
   Usa las globales de app.js (D, LANG, fmt, pct, tile) y window.PG (provincia.js). */
(function () {
  const LL = "ABCDEFG";
  const TX = {
    ca: {
      h: "Energia i connectivitat",
      sub: "Lletra energètica dels habitatges certificats, recàrrega elèctrica, gasolineres i cobertura d'internet.",
      cert: "Certificats energètics", cert_n: (n) => `${n} habitatges amb certificat`,
      cert_txt: (eg, ab, kwh) => `<b>${eg}</b> tenen lletra E, F o G i ${ab} una A o una B. Consum mitjà: ${kwh} kWh/m² l'any d'energia primària no renovable.`,
      rec: "Recàrrega", rec_txt: (n, r, kw) => `<b>${n}</b> punts de recàrrega per a cotxes elèctrics${r ? `, ${r} ${r === "1" ? "ràpid" : "de ràpids"} (50 kW o més)` : ""}${kw ? `; el més potent, de ${kw} kW` : ""}.`,
      rec_cap: "Cap punt de recàrrega públic al registre de la Generalitat.",
      gas: "Gasolineres", gas_txt: (n, g, d, dia) => `<b>${n}</b> ${n === "1" ? "gasolinera" : "gasolineres"}. El ${dia}, gasolina 95 a <b>${g}</b> i gasoil a ${d} (mediana).`,
      gas_bar: (r, g) => ` La més barata, ${r}: ${g} el litre de 95.`,
      gas_cols: ["Gasolinera", "Gasolina 95", "Gasolina 98", "Gasoil A", "GLP"], gas_restr: "venda restringida", gas_llista: (n) => (n === 1 ? "La gasolinera del municipi" : `Les ${n} gasolineres del municipi, de la més barata a la més cara`), gas_totes: (n) => `Veure les ${n} gasolineres`,
      x_dies: (d7, d30) => [d7, d30].filter(Boolean).join("; "), x_set: (v) => `fa una setmana, ${v}`, x_mes: (v) => `fa un mes, ${v}`,
      x_d: (d) => `Gasoil A, ${d}`, xn_d: (c, e) => `mediana de la província; Catalunya ${c}, Espanya ${e}`,
      x_bar: "La gasolina 95 més barata", xn_bar: (r, m) => `${r}, ${m}`, x_rang: "Diferència entre la més cara i la més barata", xn_rang: (n) => `en gasolina 95, entre ${n} gasolineres obertes al públic; un dipòsit de 50 litres`,
      top_g95: "Les 10 gasolineres amb la gasolina 95 més barata", top_diesel: "Les 10 gasolineres amb el gasoil més barat", top_car: "Les 5 més cares (gasolina 95)", top_dia: (d) => `Preus del ${d}. Només gasolineres obertes al públic.`,
      cob: "Internet", cob_txt: (a, f, g1, c5) => `Al juny del ${a}, <b>${f}</b> dels habitatges tenien fibra fins a casa, ${g1} podien tenir 1 Gbps i ${c5} cobertura 5G.`,
      font: "Fonts: ICAEN, Generalitat, Ministeri per a la Transició Ecològica i Ministeri per a la Transformació Digital.",
      sub_p: { cert: "Lletra energètica dels habitatges certificats", rec: "recàrrega elèctrica", gas: "gasolineres", cob: "cobertura d'internet" },
      font_p: { cert: "ICAEN", rec: "Generalitat", gas: "Ministeri per a la Transició Ecològica", cob: "Ministeri per a la Transformació Digital" }, i: " i ", fonts: (n) => (n > 1 ? "Fonts: " : "Font: "),
      x_cert: "Habitatges certificats amb lletra E, F o G", xn_cert: (n, ab, nous) => `de ${n} certificats; A o B, ${ab}${nous ? ` (els edificis nous, ${nous})` : ""}`,
      x_g95: (d) => `Gasolina 95, ${d}`, xn_g95: (c, e) => `mediana de la província; Catalunya ${c}, Espanya ${e}`,
      x_rec: "Punts de recàrrega elèctrica", xn_rec: (r, m, h) => `${r} de ràpids, en ${m} municipis; ${h} per 10.000 habitants`,
      x_cob: (a) => `Habitatges amb fibra, ${a}`, xn_cob: (g, c) => `${g} amb 1 Gbps i ${c} amb 5G`,
    },
    es: {
      h: "Energía y conectividad",
      sub: "Letra energética de las viviendas certificadas, recarga eléctrica, gasolineras y cobertura de internet.",
      cert: "Certificados energéticos", cert_n: (n) => `${n} viviendas con certificado`,
      cert_txt: (eg, ab, kwh) => `<b>${eg}</b> tienen letra E, F o G y ${ab} una A o una B. Consumo medio: ${kwh} kWh/m² al año de energía primaria no renovable.`,
      rec: "Recarga", rec_txt: (n, r, kw) => `<b>${n}</b> puntos de recarga para coches eléctricos${r ? `, ${r} ${r === "1" ? "rápido" : "rápidos"} (50 kW o más)` : ""}${kw ? `; el más potente, de ${kw} kW` : ""}.`,
      rec_cap: "Ningún punto de recarga público en el registro de la Generalitat.",
      gas: "Gasolineras", gas_txt: (n, g, d, dia) => `<b>${n}</b> ${n === "1" ? "gasolinera" : "gasolineras"}. El ${dia}, gasolina 95 a <b>${g}</b> y gasóleo a ${d} (mediana).`,
      gas_bar: (r, g) => ` La más barata, ${r}: ${g} el litro de 95.`,
      gas_cols: ["Gasolinera", "Gasolina 95", "Gasolina 98", "Gasóleo A", "GLP"], gas_restr: "venta restringida", gas_llista: (n) => (n === 1 ? "La gasolinera del municipio" : `Las ${n} gasolineras del municipio, de la más barata a la más cara`), gas_totes: (n) => `Ver las ${n} gasolineras`,
      x_dies: (d7, d30) => [d7, d30].filter(Boolean).join("; "), x_set: (v) => `hace una semana, ${v}`, x_mes: (v) => `hace un mes, ${v}`,
      x_d: (d) => `Gasóleo A, ${d}`, xn_d: (c, e) => `mediana de la provincia; Cataluña ${c}, España ${e}`,
      x_bar: "La gasolina 95 más barata", xn_bar: (r, m) => `${r}, ${m}`, x_rang: "Diferencia entre la más cara y la más barata", xn_rang: (n) => `en gasolina 95, entre ${n} gasolineras abiertas al público; un depósito de 50 litros`,
      top_g95: "Las 10 gasolineras con la gasolina 95 más barata", top_diesel: "Las 10 gasolineras con el gasóleo más barato", top_car: "Las 5 más caras (gasolina 95)", top_dia: (d) => `Precios del ${d}. Solo gasolineras abiertas al público.`,
      cob: "Internet", cob_txt: (a, f, g1, c5) => `En junio de ${a}, <b>${f}</b> de las viviendas tenían fibra hasta casa, ${g1} podían tener 1 Gbps y ${c5} cobertura 5G.`,
      font: "Fuentes: ICAEN, Generalitat, Ministerio para la Transición Ecológica y Ministerio para la Transformación Digital.",
      sub_p: { cert: "Letra energética de las viviendas certificadas", rec: "recarga eléctrica", gas: "gasolineras", cob: "cobertura de internet" },
      font_p: { cert: "ICAEN", rec: "Generalitat", gas: "Ministerio para la Transición Ecológica", cob: "Ministerio para la Transformación Digital" }, i: " y ", fonts: (n) => (n > 1 ? "Fuentes: " : "Fuente: "),
      x_cert: "Viviendas certificadas con letra E, F o G", xn_cert: (n, ab, nous) => `de ${n} certificados; A o B, ${ab}${nous ? ` (los edificios nuevos, ${nous})` : ""}`,
      x_g95: (d) => `Gasolina 95, ${d}`, xn_g95: (c, e) => `mediana de la provincia; Cataluña ${c}, España ${e}`,
      x_rec: "Puntos de recarga eléctrica", xn_rec: (r, m, h) => `${r} rápidos, en ${m} municipios; ${h} por 10.000 habitantes`,
      x_cob: (a) => `Viviendas con fibra, ${a}`, xn_cob: (g, c) => `${g} con 1 Gbps y ${c} con 5G`,
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const eur = (v, d = 3) => (v == null ? "–" : `${fmt(v, d)} €`);
  const dia = (d) => (d && window.PG ? window.PG.etiqueta(d) : d || "");

  // Barra con la distribución de letras A-G
  const barra = (dist) => {
    const n = dist.reduce((a, b) => a + b, 0);
    if (!n) return "";
    return `<div class="en-barra" role="img" aria-label="${LL.split("").map((l, i) => `${l}: ${pct(100 * dist[i] / n, 0)}`).join(", ")}">${dist.map((v, i) => v ? `<span class="en-${LL[i]}" style="flex:${v}" title="${LL[i]}: ${pct(100 * v / n, 1)}">${100 * v / n >= 6 ? LL[i] : ""}</span>` : "").join("")}</div>`;
  };

  // Gasolineras del municipio con sus precios (de la más barata a la más cara en gasolina 95)
  const taulaGas = (l) => {
    if (!l || !l.length) return "";
    const N = 8, ks = ["g95", "diesel", "g98", "glp"].filter((k, i) => i < 2 || l.some((e) => e[k] != null));
    const c = tx("gas_cols"), nomK = { g95: c[1], g98: c[2], diesel: c[3], glp: c[4] };
    const fila = (e, i) => `<tr${i >= N ? " hidden" : ""}><td><b>${esc(e.r)}</b>${e.a || !e.p ? `<small>${[e.a ? esc(e.a) : "", e.p ? "" : tx("gas_restr")].filter(Boolean).join(" · ")}</small>` : ""}</td>${ks.map((k) => `<td>${e[k] != null ? fmt(e[k], 3) : "–"}</td>`).join("")}</tr>`;
    return `<div class="gas-taula-c"><p class="fx-sub2">${tx("gas_llista", l.length)}</p><table class="gas-taula"><thead><tr><th>${c[0]}</th>${ks.map((k) => `<th>${nomK[k]} <small>€/l</small></th>`).join("")}</tr></thead><tbody>${l.map(fila).join("")}</tbody></table>${l.length > N ? `<button type="button" class="gas-mes" onclick="this.previousElementSibling.querySelectorAll('tr[hidden]').forEach((t)=>{t.hidden=false});this.remove()">${tx("gas_totes", l.length)}</button>` : ""}</div>`;
  };

  window.blocEnergia = (m) => {
    const f = m.en_f;
    if (!f) return "";
    const c = f.cert, r = f.rec, g = f.gas, o = f.cob, X = (D.en && D.en.x) || {};
    const cert = c && c.n >= 10 ? `<p class="fx-sub2">${tx("cert")}</p><p class="fx-dada">${tx("cert_n", fmt(c.n))}</p>${barra(c.dist)}
      <p class="fx-dada">${tx("cert_txt", pct(c.eg, 0), pct(c.ab, 1), fmt(c.kwh))}</p>` : "";
    // El registro de puntos de recarga es de la Generalitat: «ninguno» solo tiene sentido en Cataluña y si se ha descargado
    const recCat = D.anys && D.anys.en_rec && ["08", "17", "25", "43"].includes(m.ine.slice(0, 2));
    const rec = r || recCat ? `<p class="fx-sub2">${tx("rec")}</p><p class="fx-dada">${r ? tx("rec_txt", fmt(r.n), r.rapid ? fmt(r.rapid) : "", r.kw ? fmt(r.kw) : "") : tx("rec_cap")}</p>` : "";
    const gas = g ? `<p class="fx-sub2">${tx("gas")}</p><p class="fx-dada">${tx("gas_txt", fmt(g.n), eur(g.g95), eur(g.diesel), dia(X.carb && X.carb.dia))}${g.barata && g.n > 1 ? tx("gas_bar", esc(g.barata.rotul), eur(g.barata.g95)) : ""}</p>` : "";
    const cob = o && o.ftth != null ? `<p class="fx-sub2">${tx("cob")}</p><p class="fx-dada">${tx("cob_txt", D.anys && D.anys.en_cob, pct(o.ftth, o.ftth > 99 ? 1 : 0), pct(o["1g"], 0), pct(o["5g"], 0))}</p>` : "";
    if (!cert && !rec && !gas && !cob) return "";
    // Subtítulo y fuentes, solo de lo que sale (fuera de Cataluña no hay certificados ni recarga de la Generalitat)
    const parts = [["cert", cert], ["rec", rec], ["gas", gas], ["cob", cob]].filter((x) => x[1]).map((x) => x[0]);
    const llista = (l) => (l.length > 1 ? `${l.slice(0, -1).join(", ")}${tx("i")}${l[l.length - 1]}` : l[0]);
    const sub = llista(parts.map((k, n) => { const v = TX[LANG].sub_p[k]; return n ? v : v[0].toUpperCase() + v.slice(1); })) + ".";
    return `<section class="fitxa-bloc fx-ene"><h3>${tx("h")}</h3><p class="fb-sub">${sub}</p>
      <div class="fx-dues"><div>${cert}${cob}</div><div>${rec}${gas}</div></div>${g ? taulaGas(g.llista) : ""}
      <p class="fb-font">${tx("fonts", parts.length)}${llista(parts.map((k) => TX[LANG].font_p[k]))}.</p></section>`;
  };

  if (!window.PG) return;
  const ult = (s) => (s && s.length ? s[s.length - 1] : null);
  const ca = {
    ene_cert: ["Lletra energètica", "Habitatges existents certificats cada any, segons la lletra de consum (%)"],
    ene_cert_noms: { gi: "Lletra E, F o G", cat: "Lletra A o B" },
    h_ene_cert: (v, a, ab) => `El ${a}, <b>${v}</b> dels pisos i cases que es van certificar (sobretot per vendre'ls o llogar-los) tenien una E, una F o una G. Només ${ab} treien una A o una B.`,
    ene_carb: ["Preu dels carburants", "Mediana de les gasolineres de la província, el primer dia de cada mes (€/litre)"],
    ene_carb_noms: { gi: "Gasolina 95", cat: "Gasoil A", esp: "Gasolina 98", lle: "Autogas (GLP)" },
    h_ene_carb: (g, d, dia, mx, amx) => `El ${dia}, la gasolina 95 costava <b>${g}</b> el litre i el gasoil ${d}. El màxim de la sèrie va ser ${mx}, ${amx}.`,
    ene_marca: ["Preu per marca", "Mediana de les gasolineres obertes al públic de cada marca, avui (€/litre)"],
    ene_marca_noms: { gi: "Gasolina 95", cat: "Gasoil A" }, z_gas_altres: "Independents i altres marques", gas_n: "gasolineres", gas_n_1: "gasolinera",
    h_ene_marca: (b, bv, c, cv) => `La gasolina 95 més barata és la de <b>${b}</b> (${bv} de mediana) i la més cara, la de ${c} (${cv}).`,
    font_ene_marca: "Font: Ministeri per a la Transició Ecològica",
    ene_cob: ["Cobertura d'internet", "Habitatges de la província amb cobertura, mitjana ponderada per població (%)"],
    ene_cob_noms: { gi: "Fibra fins a casa (FTTH)", cat: "100 Mbps o més", esp: "5G" },
    h_ene_cob: (f, a, f0, a0) => `Al ${a}, <b>${f}</b> dels habitatges de la província tenien fibra fins a casa; el ${a0}, ${f0}.`,
    font_ene_cert: "Font: ICAEN", font_ene_carb: "Font: Ministeri per a la Transició Ecològica", font_ene_cob: "Font: Ministeri per a la Transformació Digital",
  };
  const es = {
    ene_cert: ["Letra energética", "Viviendas existentes certificadas cada año, según la letra de consumo (%)"],
    ene_cert_noms: { gi: "Letra E, F o G", cat: "Letra A o B" },
    h_ene_cert: (v, a, ab) => `En ${a}, <b>${v}</b> de los pisos y casas que se certificaron (sobre todo para venderlos o alquilarlos) tenían una E, una F o una G. Solo ${ab} sacaban una A o una B.`,
    ene_carb: ["Precio de los carburantes", "Mediana de las gasolineras de la provincia, el primer día de cada mes (€/litro)"],
    ene_carb_noms: { gi: "Gasolina 95", cat: "Gasóleo A", esp: "Gasolina 98", lle: "Autogás (GLP)" },
    h_ene_carb: (g, d, dia, mx, amx) => `El ${dia}, la gasolina 95 costaba <b>${g}</b> el litro y el gasóleo ${d}. El máximo de la serie fue ${mx}, en ${amx}.`,
    ene_marca: ["Precio por marca", "Mediana de las gasolineras abiertas al público de cada marca, hoy (€/litro)"],
    ene_marca_noms: { gi: "Gasolina 95", cat: "Gasóleo A" }, z_gas_altres: "Independientes y otras marcas", gas_n: "gasolineras", gas_n_1: "gasolinera",
    h_ene_marca: (b, bv, c, cv) => `La gasolina 95 más barata es la de <b>${b}</b> (${bv} de mediana) y la más cara, la de ${c} (${cv}).`,
    font_ene_marca: "Fuente: Ministerio para la Transición Ecológica",
    ene_cob: ["Cobertura de internet", "Viviendas de la provincia con cobertura, media ponderada por población (%)"],
    ene_cob_noms: { gi: "Fibra hasta casa (FTTH)", cat: "100 Mbps o más", esp: "5G" },
    h_ene_cob: (f, a, f0, a0) => `En ${a}, <b>${f}</b> de las viviendas de la provincia tenían fibra hasta casa; en ${a0}, ${f0}.`,
    font_ene_cert: "Fuente: ICAEN", font_ene_carb: "Fuente: Ministerio para la Transición Ecológica", font_ene_cob: "Fuente: Ministerio para la Transformación Digital",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id, sp) => {
    if (!/^ene_/.test(id)) return null;
    const s = sp.series || {}, g = ult(s.gi), c = ult(s.cat);
    if (id === "ene_cert" && g) return tp("h_ene_cert", pct(g[2], 0), g[1], c ? pct(c[2], 0) : "–");
    if (id === "ene_carb" && g) {
      const mx = s.gi.reduce((b, x) => (x[2] > b[2] ? x : b), s.gi[0]);
      return tp("h_ene_carb", eur(g[2]), c ? eur(c[2]) : "–", dia(g[1]), eur(mx[2]), dia(mx[1]).toLowerCase());
    }
    if (id === "ene_marca" && sp.grups) {
      const gs = sp.grups.filter((x) => !x.c && x.gi != null).sort((a, b) => a.gi - b.gi);
      if (gs.length < 2) return "";
      const b = gs[0], c = gs[gs.length - 1];
      return tp("h_ene_marca", b.g, eur(b.gi), c.g, eur(c.gi));
    }
    if (id === "ene_cob" && g) { const g0 = s.gi[0]; return tp("h_ene_cob", pct(g[2], 0), g[1], pct(g0[2], 0), g0[1]); }
    return "";
  });

  // Variación de la mediana de la provincia frente a hace una semana y un mes
  const canvi = (c, k) => {
    const d = c.diari && c.diari[k], v = c[k] && c[k].gi;
    if (!d || v == null) return "";
    const f = (r) => (r == null ? "" : `${eur(r)} (${v - r >= 0 ? "+" : "−"}${fmt(Math.abs(v - r) * 100, 1)} ${LANG === "es" ? "cént." : "cènt."})`);
    const t = tx("x_dies", d.d7 != null ? tx("x_set", f(d.d7)) : "", d.d30 != null ? tx("x_mes", f(d.d30)) : "");
    return t ? `. ${t[0].toUpperCase()}${t.slice(1)}` : "";
  };
  // Las gasolineras más baratas (y más caras) de hoy
  const pintaTops = (c) => {
    const el = document.getElementById("ene-gas");
    if (!el) return;
    if (!c || !c.top_g95 || !c.top_g95.length) { el.innerHTML = ""; return; }
    const llista = (tit, l) => `<div class="gas-top"><p class="al-ttit">${tit}</p><ol>${l.map((e) => `<li${e.ine ? ` data-ine="${e.ine}"` : ""}><span><b>${esc(e.r)}</b> <small>${esc(e.m)}${e.a ? ` · ${esc(e.a)}` : ""}</small></span><em>${fmt(e.v, 3)} €</em></li>`).join("")}</ol></div>`;
    el.innerHTML = `${llista(tx("top_g95"), c.top_g95)}${llista(tx("top_diesel"), c.top_diesel || [])}${c.car_g95 && c.car_g95.length ? llista(tx("top_car"), c.car_g95) : ""}<p class="gas-nota">${tx("top_dia", dia(c.dia))}</p>`;
    el.querySelectorAll("li[data-ine]").forEach((li) => li.addEventListener("click", () => window.obreFitxa && window.obreFitxa(li.dataset.ine, true)));
  };

  window.pintaSeccioEne = () => {
    const A = D.en && D.en.prov, sec = document.getElementById("s-ene");
    if (!A || !Object.keys(A).length) { if (sec) sec.hidden = true; return; }
    const ids = ["ene_cert", "ene_carb", "ene_marca", "ene_cob"].filter((k) => A[k]);
    window.PG.pintaGrafics(document.getElementById("ene-grafics"), A, ids, (id) => "font_" + id);
    const x = document.getElementById("ene-xifres"), X = D.en.x || {};
    pintaTops(X.carb);
    if (!x) return;
    const ce = X.cert, ca_ = X.carb, re = X.rec, co = X.cob;
    x.innerHTML = [
      ca_ && ca_.g95 && ca_.g95.gi ? tile(tx("x_g95", dia(ca_.dia)), eur(ca_.g95.gi), tx("xn_g95", eur(ca_.g95.cat), eur(ca_.g95.esp)) + canvi(ca_, "g95")) : "",
      ca_ && ca_.diesel && ca_.diesel.gi ? tile(tx("x_d", dia(ca_.dia)), eur(ca_.diesel.gi), tx("xn_d", eur(ca_.diesel.cat), eur(ca_.diesel.esp)) + canvi(ca_, "diesel")) : "",
      ca_ && ca_.top_g95 && ca_.car_g95 && ca_.car_g95.length ? tile(tx("x_rang"), eur(ca_.car_g95[0].v - ca_.top_g95[0].v, 2), tx("xn_rang", fmt(ca_.np || ca_.n)) + ` (${eur(50 * (ca_.car_g95[0].v - ca_.top_g95[0].v), 2)}).`) : "",
      ce ? tile(tx("x_cert"), pct(ce.eg, 0), tx("xn_cert", fmt(ce.n), pct(ce.ab, 0), ce.nous_ab != null ? pct(ce.nous_ab, 0) : "")) : "",
      re ? tile(tx("x_rec"), fmt(re.n), tx("xn_rec", fmt(re.rapid), fmt(re.mun), fmt(re.per10k, 1))) : "",
      co && co.ftth != null ? tile(tx("x_cob", co.any), pct(co.ftth, 0), tx("xn_cob", pct(co["1g"], 0), pct(co["5g"], 0))) : "",
    ].join("");
  };
})();
