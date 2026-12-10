"use strict";
/* Europa: la provincia frente a las regiones de la UE (Eurostat, NUTS 3). Sección #s-eu con cifras y
   gráficos (D.eu.prov, D.eu.x, D.eu.noms). Usa las globales de app.js (D, LANG, fmt, pct, tile) y window.PG (provincia.js). */
(function () {
  if (!window.PG) return;
  const TX = {
    ca: {
      x_pib: (a) => `PIB per habitant en paritat de poder de compra, ${a}`, xn_pib: (p, n, e) => `mitjana de la UE = 100${p ? `; regió ${p} de ${n}` : ""}; Espanya, ${e}`,
      x_eur: (a) => `PIB per habitant, ${a}`, xn_eur: "en euros corrents",
      x_prod: (a) => `Valor afegit per persona ocupada, ${a}`, xn_prod: (e) => `milers d'euros l'any; Espanya, ${e}`,
      x_tur: (a) => `Nits turístiques per habitant, ${a}`, xn_tur: (p, n, x) => `${p ? `regió ${p} de ${n} de la UE; ` : ""}el ${x} són de residents a l'estranger`,
      x_mig: (a) => `Saldo migratori, ${a}`, xn_mig: (n, p, t) => `per 1.000 habitants; sense immigració la població baixaria (${n})${p ? `; regió ${p} de ${t} de la UE` : ""}`,
      mil: "mil €",
    },
    es: {
      x_pib: (a) => `PIB por habitante en paridad de poder de compra, ${a}`, xn_pib: (p, n, e) => `media de la UE = 100${p ? `; región ${p} de ${n}` : ""}; España, ${e}`,
      x_eur: (a) => `PIB por habitante, ${a}`, xn_eur: "en euros corrientes",
      x_prod: (a) => `Valor añadido por persona ocupada, ${a}`, xn_prod: (e) => `miles de euros al año; España, ${e}`,
      x_tur: (a) => `Noches turísticas por habitante, ${a}`, xn_tur: (p, n, x) => `${p ? `región ${p} de ${n} de la UE; ` : ""}el ${x} son de residentes en el extranjero`,
      x_mig: (a) => `Saldo migratorio, ${a}`, xn_mig: (n, p, t) => `por 1.000 habitantes; sin inmigración la población bajaría (${n})${p ? `; región ${p} de ${t} de la UE` : ""}`,
      mil: "mil €",
    },
  };
  if (window.TERR && TERR.id === "esp") {
    // Web de toda España: sin la comparación de España consigo misma
    Object.assign(TX.ca, { xn_pib: () => "mitjana de la UE = 100", xn_prod: () => "milers d'euros l'any" });
    Object.assign(TX.es, { xn_pib: () => "media de la UE = 100", xn_prod: () => "miles de euros al año" });
  }
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };

  const ca = {
    eu_pib: ["PIB per habitant davant la UE", "PIB per habitant en paritat de poder de compra (mitjana de la UE = 100)"],
    h_eu_pib: (v, a, p, n, v0, e) => `El PIB per habitant de la província, ajustat pel cost de la vida, és el <b>${v} % de la mitjana de la UE</b> (${a})${p ? `: la regió ${p} de ${n}` : ""}. El 2008 era el ${v0} %. Espanya, el ${e} %.`,
    eu_regions: ["Girona i les regions veïnes", "PIB per habitant en paritat de poder de compra (mitjana de la UE = 100)"],
    eu_regions_noms: { gi: "PIB per habitant (UE = 100)" },
    h_eu_regions: (v, a, fr, mx, vmx) => `El ${a}, la província (<b>${v}</b>) treia ${fr != null ? `${v - fr} punts a la Catalunya Nord, a l'altra banda de la frontera (${fr}). ` : ""}D'aquesta llista, la regió més rica és ${mx} (${vmx}).`,
    eu_vab: ["De què viu la província", "Valor afegit brut per branca d'activitat (% del total)"],
    h_eu_vab: (v, a, c, e) => `El comerç, el transport, l'hoteleria i la informació generen el <b>${v}</b> del valor afegit de la província (${a})${c ? `, més que a Catalunya (${c})` : ""} i a Espanya (${e}).`,
    eu_prod: ["Productivitat", "Valor afegit brut per persona ocupada (milers d'euros corrents)"],
    h_eu_prod: (v, a, c, e) => `Cada persona ocupada a la província genera <b>${v} mil euros</b> de valor afegit l'any (${a})${c ? `; a Catalunya, ${c} mil` : ""}; a Espanya, ${e} mil.`,
    eu_ocup: ["Llocs de treball", "Persones ocupades (índex, 2000 = 100)"],
    h_eu_ocup: (d, a, n, c, e) => `La província té ${d} persones ocupades que el 2000: <b>${n}</b> el ${a}.${c ? ` Catalunya, ${c};` : ""} Espanya, ${e}.`,
    eu_tur: ["Les regions més turístiques de la UE", "Nits en hotels, càmpings i apartaments turístics per habitant"],
    eu_tur_noms: { gi: "Nits per habitant" },
    h_eu_tur: (v, a, p, n, r, vr) => `La província va sumar <b>${v} nits turístiques per habitant</b> el ${a}${p ? `: és la <b>regió ${p} de ${n}</b> de la UE` : ""}. La primera és ${r} (${vr}).`,
    eu_pob: ["Per què creix la població", "Creixement de la població per 1.000 habitants"],
    h_eu_pob: (t, a, m, n, nf) => `El ${a} la població de la província va créixer un <b>${t} per 1.000</b>, ${n < 0 ? `tot gràcies a la immigració (${m}): hi moren més persones que no en neixen (${nf})` : `sobretot per la immigració (${m}); el creixement natural hi suma ${nf}`}.`,
    eu_nace: { agri: "Agricultura, ramaderia i pesca", ind: "Indústria i energia", cons: "Construcció", com: "Comerç, transport, hoteleria i informació", fin: "Finances, immobiliàries i serveis a empreses", pub: "Administració, educació, sanitat i altres" },
    eu_dem: { nat: "Creixement natural (naixements menys morts)", mig: "Saldo migratori", tot: "Creixement total" },
    font_eu: "Font: Eurostat, comptes regionals, ocupació, turisme i demografia per regions NUTS 3. Paritat de poder de compra: corregeix les diferències de preus entre països",
    mes_q: (v) => `un ${v} més`, menys_q: (v) => `un ${v} menys`,
  };
  const es = {
    eu_pib: ["PIB por habitante frente a la UE", "PIB por habitante en paridad de poder de compra (media de la UE = 100)"],
    h_eu_pib: (v, a, p, n, v0, e) => `El PIB por habitante de la provincia, ajustado por el coste de la vida, es el <b>${v} % de la media de la UE</b> (${a})${p ? `: la región ${p} de ${n}` : ""}. En 2008 era el ${v0} %. España, el ${e} %.`,
    eu_regions: ["Girona y las regiones vecinas", "PIB por habitante en paridad de poder de compra (media de la UE = 100)"],
    eu_regions_noms: { gi: "PIB por habitante (UE = 100)" },
    h_eu_regions: (v, a, fr, mx, vmx) => `En ${a}, la provincia (<b>${v}</b>) sacaba ${fr != null ? `${v - fr} puntos a la Cataluña Norte, al otro lado de la frontera (${fr}). ` : ""}De esta lista, la región más rica es ${mx} (${vmx}).`,
    eu_vab: ["De qué vive la provincia", "Valor añadido bruto por rama de actividad (% del total)"],
    h_eu_vab: (v, a, c, e) => `El comercio, el transporte, la hostelería y la información generan el <b>${v}</b> del valor añadido de la provincia (${a})${c ? `, más que en Cataluña (${c})` : ""} y en España (${e}).`,
    eu_prod: ["Productividad", "Valor añadido bruto por persona ocupada (miles de euros corrientes)"],
    h_eu_prod: (v, a, c, e) => `Cada persona ocupada en la provincia genera <b>${v} mil euros</b> de valor añadido al año (${a})${c ? `; en Cataluña, ${c} mil` : ""}; en España, ${e} mil.`,
    eu_ocup: ["Puestos de trabajo", "Personas ocupadas (índice, 2000 = 100)"],
    h_eu_ocup: (d, a, n, c, e) => `La provincia tiene ${d} personas ocupadas que en 2000: <b>${n}</b> en ${a}.${c ? ` Cataluña, ${c};` : ""} España, ${e}.`,
    eu_tur: ["Las regiones más turísticas de la UE", "Noches en hoteles, campings y apartamentos turísticos por habitante"],
    eu_tur_noms: { gi: "Noches por habitante" },
    h_eu_tur: (v, a, p, n, r, vr) => `La provincia sumó <b>${v} noches turísticas por habitante</b> en ${a}${p ? `: es la <b>región ${p} de ${n}</b> de la UE` : ""}. La primera es ${r} (${vr}).`,
    eu_pob: ["Por qué crece la población", "Crecimiento de la población por 1.000 habitantes"],
    h_eu_pob: (t, a, m, n, nf) => `En ${a} la población de la provincia creció un <b>${t} por 1.000</b>, ${n < 0 ? `todo gracias a la inmigración (${m}): mueren más personas de las que nacen (${nf})` : `sobre todo por la inmigración (${m}); el crecimiento natural suma ${nf}`}.`,
    eu_nace: { agri: "Agricultura, ganadería y pesca", ind: "Industria y energía", cons: "Construcción", com: "Comercio, transporte, hostelería e información", fin: "Finanzas, inmobiliarias y servicios a empresas", pub: "Administración, educación, sanidad y otros" },
    eu_dem: { nat: "Crecimiento natural (nacimientos menos muertes)", mig: "Saldo migratorio", tot: "Crecimiento total" },
    font_eu: "Fuente: Eurostat, cuentas regionales, empleo, turismo y demografía por regiones NUTS 3. Paridad de poder de compra: corrige las diferencias de precios entre países",
    mes_q: (v) => `un ${v} más`, menys_q: (v) => `un ${v} menos`,
  };
  if (window.TERR && TERR.id === "esp") {
    // Web de toda España: España frente a la UE y sus provincias más ricas y más pobres
    Object.assign(ca, {
      eu_regions: ["Les províncies més riques i més pobres", "PIB per habitant en paritat de poder de compra (mitjana de la UE = 100)"],
      h_eu_regions: (v, a, fr, mx, vmx) => `El ${a}, el PIB per habitant d'Espanya era <b>${v}</b> (UE = 100). La primera de la llista és ${mx} (${vmx}).`,
    });
    Object.assign(es, {
      eu_regions: ["Las provincias más ricas y más pobres", "PIB por habitante en paridad de poder de compra (media de la UE = 100)"],
      h_eu_regions: (v, a, fr, mx, vmx) => `En ${a}, el PIB por habitante de España era <b>${v}</b> (UE = 100). La primera de la lista es ${mx} (${vmx}).`,
    });
  }
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  const nomEu = (c) => { const n = D.eu && D.eu.noms && D.eu.noms[c]; return n ? n[LANG === "es" ? 1 : 0] : c; };
  window.PG.grup((g, c) => (c && c.startsWith("eu:") ? nomEu(c.slice(3)) : c && c.startsWith("nace:") ? T().eu_nace[c.slice(5)] : c && c.startsWith("dem:") ? T().eu_dem[c.slice(4)] : null));
  const ul = (s) => (s && s.length ? s[s.length - 1] : null);
  const terrC = () => (window.TERR ? (TERR.id === "esp" ? "ES" : "ES51") : "ES512");
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  const delta = (v) => (v >= 100 ? tp("mes_q", pct(v - 100, 0)) : tp("menys_q", pct(100 - v, 0)));
  const sg = (v) => (v > 0 ? "+" : "") + fmt(v, 1);

  window.PG.titular((id, sp) => {
    if (!/^eu_/.test(id)) return null;
    const X = (D.eu && D.eu.x) || {}, s = sp.series || {}, g = ul(s.gi);
    const at = (k) => (g && s[k] ? s[k].find((q) => q[0] === g[0]) || null : null), c = window.TERR ? null : at("cat"), e = at("esp");
    const gs = sp.grups || [];
    if (id === "eu_pib" && g) { const p = X.pib || {}, g0 = (s.gi || []).find((q) => q[0] === 2008); return tt(tp("h_eu_pib", fmt(g[2]), g[1], p.pos ? fmt(p.pos) : null, fmt(p.n), g0 ? fmt(g0[2]) : "–", e ? fmt(e[2]) : "–")); }
    if (id === "eu_regions") {
      const me = gs.find((x) => x.c === `eu:${terrC()}`), fr = gs.find((x) => x.c === "eu:FRJ15"), mx = gs.filter((x) => !/^eu:(ES|EU27_2020)$/.test(x.c))[0];
      return me && mx ? tt(tp("h_eu_regions", me.gi, sp.any, fr ? fr.gi : null, nomGrupEu(mx), mx.gi)) : "";
    }
    if (id === "eu_vab") { const x = gs.find((q) => q.g === "com"); return x ? tt(tp("h_eu_vab", pct(x.gi, 1), sp.any, x.cat != null && !window.TERR ? pct(x.cat, 1) : null, pct(x.esp, 1))) : ""; }
    if (id === "eu_prod" && g) return tt(tp("h_eu_prod", fmt(g[2], 1), g[1], c ? fmt(c[2], 1) : null, e ? fmt(e[2], 1) : "–"));
    if (id === "eu_ocup" && g) { const v = X.vab || {}; return tt(tp("h_eu_ocup", delta(g[2]), g[1], fmt(v.ocup), c ? delta(c[2]) : null, e ? delta(e[2]) : "–")); }
    if (id === "eu_tur") { const x = X.tur || {}, r = gs[0]; return x.hab != null && r ? tt(tp("h_eu_tur", fmt(x.hab, 1), x.any, x.pos ? fmt(x.pos) : null, fmt(x.n), nomGrupEu(r), fmt(r.gi, 1))) : ""; }
    if (id === "eu_pob") { const t = gs.find((q) => q.g === "tot"), m = gs.find((q) => q.g === "mig"), n = gs.find((q) => q.g === "nat"); return t && m && n ? tt(tp("h_eu_pob", fmt(t.gi, 1), sp.any, sg(m.gi), n.gi, fmt(n.gi, 1))) : ""; }
    return "";
  });
  const nomGrupEu = (x) => (x.c && x.c.startsWith("eu:") ? nomEu(x.c.slice(3)) : x.g);

  window.pintaSeccioEu = () => {
    const E = D.eu || {}, A = E.prov, X = E.x || {}, sec = document.getElementById("s-eu");
    if (!A || !Object.keys(A).length) { if (sec) sec.hidden = true; return; }
    const ids = ["eu_pib", "eu_regions", "eu_vab", "eu_prod", "eu_ocup", "eu_tur", "eu_pob"].filter((k) => A[k]);
    window.PG.pintaGrafics(document.getElementById("eu-grafics"), A, ids, () => "font_eu");
    const x = document.getElementById("eu-xifres");
    if (!x) return;
    const p = X.pib, v = X.vab, t = X.tur, d = X.pob;
    x.innerHTML = [
      p ? tile(tx("x_pib", p.any), fmt(p.pps), tx("xn_pib", p.pos ? fmt(p.pos) : null, fmt(p.n), fmt(p.esp))) : "",
      p && p.eur ? tile(tx("x_eur", p.any), `${fmt(p.eur)} €`, tx("xn_eur")) : "",
      v && v.prod ? tile(tx("x_prod", v.any), `${fmt(v.prod, 1)} ${tx("mil")}`, tx("xn_prod", fmt(v.prod_esp, 1))) : "",
      t && t.hab ? tile(tx("x_tur", t.any), fmt(t.hab, 1), tx("xn_tur", t.pos ? fmt(t.pos) : null, fmt(t.n), pct(t.ext, 0))) : "",
      d && d.mig != null ? tile(tx("x_mig", d.any), sg(d.mig), tx("xn_mig", fmt(d.nat, 1), d.pos ? fmt(d.pos) : null, fmt(d.n))) : "",
    ].map(tt).join("");
  };
})();
