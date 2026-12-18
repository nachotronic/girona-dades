"use strict";
/* Drogues entre els estudiants de 14 a 18 anys a la secció Salut: enquesta ESTUDES (Pla Nacional sobre Drogues).
   Només hi ha dades per comunitat autònoma. Gràfics a D.salut (est_*, scripts/estudes_web.py); textos, noms de grup
   i titulars per a provincia.js. A la web d'Espanya els gràfics porten només Espanya (claus "esp" o "gi"). */
(function () {
  if (!window.PG) return;
  const CA_CCAA = { "Andalucía": "Andalusia", "Aragón": "Aragó", "Baleares": "Illes Balears", "Canarias": "Canàries", "Castilla y León": "Castella i Lleó", "Castilla-La Mancha": "Castella-la Manxa", "Cataluña": "Catalunya", "C. Valenciana": "País Valencià", "Galicia": "Galícia", "Murcia": "Múrcia", "País Vasco": "País Basc", "España": "Espanya" };
  const ca = {
    est_sust: ["Drogues entre els estudiants", "Estudiants de 14 a 18 anys que n'han consumit l'últim mes (%)"],
    est_sust_nota: "L'enquesta dona dades per comunitat autònoma, no per província. Cigarretes electròniques: últims 12 mesos.",
    h_est_sust: (z, a, b, c, t, ea, ec, et, any, n) => `${z === "esp" ? "A Espanya" : "A Catalunya"}, el <b>${a}</b> dels estudiants de 14 a 18 anys ha begut alcohol l'últim mes i el ${b} s'ha emborratxat; el <b>${c}</b> ha fumat cànnabis i el ${t}, tabac${ea ? ` (Espanya: ${ea}, ${ec} i ${et})` : ""}. Enquesta del ${any} a ${n} alumnes${z === "esp" ? "" : " catalans"}.`,
    est_ccaa_can: ["Cànnabis, comunitat per comunitat", "Estudiants de 14 a 18 anys que n'han fumat l'últim mes (%)"],
    est_ccaa_alc: ["Alcohol, comunitat per comunitat", "Estudiants de 14 a 18 anys que n'han begut l'últim mes (%)"],
    h_est_ccaa: (s, pos, n, v, e, mx, vmx) => `Catalunya és ${/^[aeiou]/.test(pos) ? "l'" : "la "}<b>${pos}</b> comunitat de ${n} on més estudiants ${s}: el <b>${v}</b>, davant del ${e} d'Espanya. Al capdavant, ${mx}, amb el ${vmx}.`,
    h_est_ccaa_esp: (s, e, mx, vmx, mn, vmn) => `A Espanya, el <b>${e}</b> dels estudiants de 14 a 18 anys ${s}. Al capdavant, ${mx} (${vmx}); a la cua, ${mn} (${vmn}).`,
    s_can: "ha fumat cànnabis l'últim mes", s_alc: "ha begut alcohol l'últim mes",
    s_can_pl: "han fumat cànnabis l'últim mes", s_alc_pl: "han begut alcohol l'últim mes",
    est_evol: ["Drogues entre els estudiants, des del 1998", "Estudiants de 14 a 18 anys que n'han consumit l'últim mes a Espanya (%)"],
    est_evol_nota: "Hipnosedants: tranquil·litzants o pastilles per dormir, amb recepta o sense. Sèrie només d'Espanya: les comunitats no tenen sèrie publicada.",
    h_est_evol: (c, a, cmx, amx, t0, t, l0, l, a0) => `A Espanya, el <b>${c}</b> dels estudiants ha fumat cànnabis l'últim mes (${a}), davant del ${cmx} del ${amx}. El tabac ha baixat del ${t0} del ${a0} al <b>${t}</b> i l'alcohol, del ${l0} al ${l}.`,
    est_edat: ["A quina edat comencen", "Edat mitjana del primer consum (anys)"],
    h_est_edat: (z, a, t, c, ea, et, ec) => `${z === "esp" ? "A Espanya" : "A Catalunya"}, els estudiants proven l'alcohol als <b>${a} anys</b> de mitjana, el tabac als ${t} i el cànnabis als <b>${c}</b>${ea ? ` (Espanya: ${ea}, ${et} i ${ec})` : ""}.`,
    est_noms: { cat: "Catalunya", esp: "Espanya" },
    estc_noms: { gi: "Catalunya", cat: "Espanya", esp: "Altres comunitats" },
    estc_e_noms: { gi: "Espanya", esp: "Comunitats" },
    este_noms: { gi: "Alcohol", cat: "Tabac", esp: "Cànnabis", lle: "Hipnosedants" },
    est: { alc: "Alcohol", bor: "S'han emborratxat", tab: "Tabac", tabd: "Tabac cada dia", can: "Cànnabis", ecig: "Cigarretes electròniques" },
    ord: ["primera", "segona", "tercera", "quarta", "cinquena", "sisena", "setena", "vuitena", "novena", "desena", "onzena", "dotzena", "tretzena", "catorzena", "quinzena", "setzena", "dissetena", "divuitena", "dinovena"],
    font_est: "Font: Ministeri de Sanitat, Pla Nacional sobre Drogues, Enquesta sobre l'ús de drogues a l'ensenyament secundari (ESTUDES)",
  };
  const es = {
    est_sust: ["Drogas entre los estudiantes", "Estudiantes de 14 a 18 años que las han consumido en el último mes (%)"],
    est_sust_nota: "La encuesta da datos por comunidad autónoma, no por provincia. Cigarrillos electrónicos: últimos 12 meses.",
    h_est_sust: (z, a, b, c, t, ea, ec, et, any, n) => `En ${z === "esp" ? "España" : "Cataluña"}, el <b>${a}</b> de los estudiantes de 14 a 18 años ha bebido alcohol en el último mes y el ${b} se ha emborrachado; el <b>${c}</b> ha fumado cannabis y el ${t}, tabaco${ea ? ` (España: ${ea}, ${ec} y ${et})` : ""}. Encuesta de ${any} a ${n} alumnos${z === "esp" ? "" : " catalanes"}.`,
    est_ccaa_can: ["Cannabis, comunidad por comunidad", "Estudiantes de 14 a 18 años que lo han fumado en el último mes (%)"],
    est_ccaa_alc: ["Alcohol, comunidad por comunidad", "Estudiantes de 14 a 18 años que lo han bebido en el último mes (%)"],
    h_est_ccaa: (s, pos, n, v, e, mx, vmx) => `Cataluña es la <b>${pos}</b> comunidad de ${n} donde más estudiantes ${s}: el <b>${v}</b>, frente al ${e} de España. A la cabeza, ${mx}, con el ${vmx}.`,
    h_est_ccaa_esp: (s, e, mx, vmx, mn, vmn) => `En España, el <b>${e}</b> de los estudiantes de 14 a 18 años ${s}. A la cabeza, ${mx} (${vmx}); a la cola, ${mn} (${vmn}).`,
    s_can: "ha fumado cannabis en el último mes", s_alc: "ha bebido alcohol en el último mes",
    s_can_pl: "han fumado cannabis en el último mes", s_alc_pl: "han bebido alcohol en el último mes",
    est_evol: ["Drogas entre los estudiantes, desde 1998", "Estudiantes de 14 a 18 años que las han consumido en el último mes en España (%)"],
    est_evol_nota: "Hipnosedantes: tranquilizantes o pastillas para dormir, con o sin receta. Serie solo de España: las comunidades no tienen serie publicada.",
    h_est_evol: (c, a, cmx, amx, t0, t, l0, l, a0) => `En España, el <b>${c}</b> de los estudiantes ha fumado cannabis en el último mes (${a}), frente al ${cmx} de ${amx}. El tabaco ha bajado del ${t0} de ${a0} al <b>${t}</b> y el alcohol, del ${l0} al ${l}.`,
    est_edat: ["A qué edad empiezan", "Edad media del primer consumo (años)"],
    h_est_edat: (z, a, t, c, ea, et, ec) => `En ${z === "esp" ? "España" : "Cataluña"}, los estudiantes prueban el alcohol a los <b>${a} años</b> de media, el tabaco a los ${t} y el cannabis a los <b>${c}</b>${ea ? ` (España: ${ea}, ${et} y ${ec})` : ""}.`,
    est_noms: { cat: "Cataluña", esp: "España" },
    estc_noms: { gi: "Cataluña", cat: "España", esp: "Otras comunidades" },
    estc_e_noms: { gi: "España", esp: "Comunidades" },
    este_noms: { gi: "Alcohol", cat: "Tabaco", esp: "Cannabis", lle: "Hipnosedantes" },
    est: { alc: "Alcohol", bor: "Se han emborrachado", tab: "Tabaco", tabd: "Tabaco a diario", can: "Cannabis", ecig: "Cigarrillos electrónicos" },
    ord: ["primera", "segunda", "tercera", "cuarta", "quinta", "sexta", "séptima", "octava", "novena", "décima", "undécima", "duodécima", "decimotercera", "decimocuarta", "decimoquinta", "decimosexta", "decimoséptima", "decimoctava", "decimonovena"],
    font_est: "Fuente: Ministerio de Sanidad, Plan Nacional sobre Drogas, Encuesta sobre uso de drogas en Enseñanzas Secundarias en España (ESTUDES)",
  };
  // Les claus «ord» i «s_*» no han d'xafar les d'altres mòduls: només es fan servir aquí
  const priv = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => k !== "ord" && !/^s_/.test(k)));
  window.PG.textos(priv(ca), priv(es));
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  const ccaa = (n) => (LANG === "ca" ? CA_CCAA[n] || n : n);
  window.PG.grup((g, c) => (c && c.startsWith("est:") ? T().est[c.slice(4)] || g : c && c.startsWith("estc:") ? ccaa(c.slice(5)) : null));
  const p1 = (v) => (v == null ? "–" : pct(v, 1));
  const f1 = (v) => (v == null ? "–" : fmt(v, 1));
  const ult = (s) => (s && s.length ? s[s.length - 1] : null);
  window.PG.titular((id, sp) => {
    if (!/^est_/.test(id)) return null;
    const gs = sp.grups || [], a = sp.abs || {};
    const gr = (k) => gs.find((x) => x.g === k) || {};
    const ks = sp.claus || [];
    const z = ks.includes("cat") ? "cat" : "esp", amb = z === "cat";
    if (id === "est_sust") {
      const al = gr("alc"), bo = gr("bor"), ca_ = gr("can"), ta = gr("tab");
      return tp("h_est_sust", z, p1(al[z]), p1(bo[z]), p1(ca_[z]), p1(ta[z]), amb ? p1(al.esp) : null, amb ? p1(ca_.esp) : null, amb ? p1(ta.esp) : null, sp.any, fmt(a[z]));
    }
    if (id === "est_ccaa_can" || id === "est_ccaa_alc") {
      const s = T()[id === "est_ccaa_can" ? "s_can" : "s_alc"];
      if (sp.noms === "estc_e") { const e = gs.find((x) => x.g === "España") || {}; return tp("h_est_ccaa_esp", s, p1(e.gi), ccaa(a.max), p1(a.vmax), ccaa(a.min), p1(a.vmin)); }
      const c = gs.find((x) => x.g === "Cataluña") || {}, e = gs.find((x) => x.g === "España") || {};
      return tp("h_est_ccaa", T()[(id === "est_ccaa_can" ? "s_can" : "s_alc") + "_pl"], T().ord[a.pos - 1] || a.pos, a.n, p1(c.gi), p1(e.cat), ccaa(a.max), p1(a.vmax));
    }
    if (id === "est_evol") {
      const S = sp.series || {}, c = S.esp || [], t = S.cat || [], l = S.gi || [];
      if (!c.length || !t.length || !l.length) return "";
      const mx = c.reduce((m, x) => (x[2] > m[2] ? x : m), c[0]);
      return tp("h_est_evol", p1(ult(c)[2]), ult(c)[1], p1(mx[2]), mx[1], p1(t[0][2]), p1(ult(t)[2]), p1(l[0][2]), p1(ult(l)[2]), t[0][1]);
    }
    if (id === "est_edat") {
      const al = gr("alc"), ta = gr("tab"), ca_ = gr("can");
      return tp("h_est_edat", z, f1(al[z]), f1(ta[z]), f1(ca_[z]), amb ? f1(al.esp) : null, amb ? f1(ta.esp) : null, amb ? f1(ca_.esp) : null);
    }
    return "";
  });
})();
