"use strict";
/* Accidents de treball a la secció Feina: Departament d'Empresa i Treball (Anuari de l'Idescat). Gràfics a D.prov
   (sin_*), pintats per treball.js; textos, noms de grup i titulars. */
(function () {
  if (!window.PG) return;
  const ca = {
    sin_sect: ["Accidents de treball", "Accidents amb baixa en jornada, per sector (% del total)"],
    h_sin_sect: (n, g, m, it, a, c, cm) => `<b>${n} accidents de treball amb baixa</b> a la província el ${a}, ${g} de greus i <b>${m} de mortals</b>; i ${it} més anant o tornant de la feina${c ? `. A Catalunya, ${c} i ${cm} morts` : ""}.`,
    sin_com: ["Accidents de treball per comarca", "Accidents amb baixa en jornada per cada 1.000 afiliats"],
    h_sin_com: (c, v, cv, a, f) => `On més accidents hi ha per treballador és a <b>${c}</b>: ${v} amb baixa per cada 1.000 afiliats el ${a}${cv ? `, davant dels ${cv} de Catalunya` : ""}.${f ? ` Sense ${f}, que són només en part de la província.` : ""}`,
    sin_evol: ["Accidents de treball, any a any", "Accidents amb baixa en jornada"],
    h_sin_evol: (v, a, v0, a0) => `<b>${v}</b> accidents amb baixa el ${a}, davant dels ${v0} del ${a0}.`,
    sin: { agri: "Agricultura", ind: "Indústria", cons: "Construcció", serv: "Serveis", cat: "Catalunya (índex d'incidència)" },
    acc: "accidents", acc_1: "accident", i: "i",
    font_sin: "Font: Departament d'Empresa i Treball, a l'Anuari estadístic de Catalunya (Idescat), i Xifra (afiliats). Dades de l'últim any, provisionals",
  };
  const es = {
    sin_sect: ["Accidentes de trabajo", "Accidentes con baja en jornada, por sector (% del total)"],
    h_sin_sect: (n, g, m, it, a, c, cm) => `<b>${n} accidentes de trabajo con baja</b> en la provincia en ${a}, ${g} graves y <b>${m} mortales</b>; y ${it} más yendo o volviendo del trabajo${c ? `. En Cataluña, ${c} y ${cm} muertos` : ""}.`,
    sin_com: ["Accidentes de trabajo por comarca", "Accidentes con baja en jornada por cada 1.000 afiliados"],
    h_sin_com: (c, v, cv, a, f) => `Donde más accidentes hay por trabajador es en <b>${c}</b>: ${v} con baja por cada 1.000 afiliados en ${a}${cv ? `, frente a los ${cv} de Cataluña` : ""}.${f ? ` Sin ${f}, que solo están en parte en la provincia.` : ""}`,
    sin_evol: ["Accidentes de trabajo, año a año", "Accidentes con baja en jornada"],
    h_sin_evol: (v, a, v0, a0) => `<b>${v}</b> accidentes con baja en ${a}, frente a los ${v0} de ${a0}.`,
    sin: { agri: "Agricultura", ind: "Industria", cons: "Construcción", serv: "Servicios", cat: "Cataluña (índice de incidencia)" },
    acc: "accidentes", acc_1: "accidente", i: "y",
    font_sin: "Fuente: Departament d'Empresa i Treball, en el Anuario estadístico de Cataluña (Idescat), y Xifra (afiliados). Datos del último año, provisionales",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("sin:") ? T().sin[c.slice(4)] : null));
  const tt = (x) => (window.TERR && window.terrText ? window.terrText(x) : x);
  window.PG.titular((id, sp) => {
    if (!/^sin_/.test(id)) return null;
    const a = sp.abs || {}, gs = sp.grups || [];
    if (id === "sin_sect") return tt(tp("h_sin_sect", fmt(a.amb), fmt(a.greus), fmt(a.mortals), fmt(a.itinere), sp.any, window.TERR ? null : fmt(a.cat_amb), fmt(a.cat_mortals)));
    if (id === "sin_com") {
      const c = gs.filter((x) => !x.c), cat = gs.find((x) => x.c === "sin:cat"), f = (a.fora || []).join(` ${tp("i")} `);
      return c.length ? tt(tp("h_sin_com", c[0].g, fmt(c[0].gi, 1), cat ? fmt(cat.gi, 1) : null, sp.any, f)) : "";
    }
    if (id === "sin_evol") { const s = (sp.series || {}).gi || []; return s.length > 1 ? tt(tp("h_sin_evol", fmt(s[s.length - 1][2]), s[s.length - 1][1], fmt(s[0][2]), s[0][1])) : ""; }
    return "";
  });
})();
