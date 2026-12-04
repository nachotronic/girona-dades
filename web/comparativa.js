"use strict";
/* Catalunya davant d'Espanya a «La província»: població trimestral (INE, ECP), pobresa i desigualtat (INE, ECV),
   salaris (EAES), cost laboral (ETCL), comerç al detall (ICM), deute de la Generalitat (Banc d'Espanya) i llistes
   d'espera per comunitat (Ministeri de Sanitat, SISLE). Gràfics a D.prov (cv_*); textos, noms i titulars per a provincia.js.
   Gairebé tot és dada de comunitat autònoma: les sèries són «cat» i «esp». Els titulars comencen amb «A Catalunya» /
   «En Cataluña» perquè terrText (web de Catalunya) no els esborri. */
(function () {
  if (!window.PG) return;
  const ca = {
    cv_pob: ["Població", "Creixement de la població en un any (%)"],
    h_cv_pob: (n, f, d, p, c, e) => `Hi ha <b>${n} habitants</b> a la província (${f}), ${d} més que un any abans: <b>${p}</b>.${c ? ` Catalunya, ${c};` : ""} Espanya, ${e}.`,
    h_cv_pob_menys: (n, f, d, p, c, e) => `Hi ha <b>${n} habitants</b> a la província (${f}), ${d} menys que un any abans: <b>${p}</b>.${c ? ` Catalunya, ${c};` : ""} Espanya, ${e}.`,
    cv_arope: ["Pobresa o exclusió", "Població en risc de pobresa o exclusió social, taxa AROPE (%)"],
    h_cv_arope: (c, a, e, p, m) => `A Catalunya, el <b>${c}</b> de la població està en risc de pobresa o exclusió social (${a}), davant del ${e} d'Espanya. El ${p} viu per sota del llindar de pobresa i el ${m} pateix carència material i social severa.`,
    cv_gini: ["Desigualtat", "Índex de Gini de la renda (0 = tothom igual; 100 = una persona ho té tot)"],
    h_cv_gini: (c, a, e, s, se) => `A Catalunya, l'índex de Gini és de <b>${c}</b> (${a}), davant de ${e} a Espanya. El 20 % més ric ingressa <b>${s} vegades</b> el que ingressa el 20 % més pobre (Espanya, ${se}).`,
    cv_carencia: ["Què no es poden permetre", "Persones amb cada carència material (%)"],
    h_cv_carencia: (i, r, re, a) => `A Catalunya, el <b>${i}</b> de la població no pot afrontar una despesa imprevista i el <b>${r}</b> s'ha endarrerit a pagar el lloguer, la hipoteca o els rebuts de casa (${a}; Espanya, ${re}).`,
    cv: { imprevistos: "Una despesa imprevista", vacances: "Una setmana de vacances", mobles: "Canviar mobles vells", temperatura: "Tenir la casa calenta (o fresca)", retards: "Pagar a temps l'habitatge (s'han endarrerit)", cotxe: "Un cotxe", ordinador: "Un ordinador", carn: "Carn o peix cada dos dies" },
    cv_finmes: ["Arribar a final de mes", "Persones que hi arriben amb dificultat o molta dificultat (%)"],
    h_cv_finmes: (c, a, e, m) => `A Catalunya, el <b>${c}</b> de la població arriba a final de mes amb dificultat (${a}), davant del ${e} d'Espanya. Amb molta dificultat, el ${m}.`,
    cv_salari: ["Salari a Catalunya", "Guany brut anual mitjà per treballador (€)"],
    h_cv_salari: (c, a, e, m, d, h) => `A Catalunya, un treballador va guanyar <b>${c} €</b> bruts de mitjana el ${a}, davant dels ${e} € d'Espanya. La meitat va cobrar menys de ${m} €. Les dones, ${d} €; els homes, ${h} €.`,
    cv_cost: ["Cost d'un treballador", "Cost laboral per treballador i mes, mitjana de 4 trimestres (€)"],
    h_cv_cost: (c, t, s, e) => `A Catalunya, un treballador costa a l'empresa <b>${c} € al mes</b> (${t}), dels quals ${s} € són sou i la resta, cotitzacions i altres costos. A Espanya, ${e} €.`,
    cv_comerc: ["Vendes del comerç", "Comerç al detall a preus constants, mitjana de 12 mesos (índex, 2021 = 100)"],
    h_cv_comerc: (c, m, e, c12) => `A Catalunya, les vendes del comerç al detall, descomptada la inflació, han variat un <b>${c}</b> en un any (${m}); a Espanya, un ${e}. En els últims 12 mesos, ${c12}.`,
    cv_deute: ["Deute de la Generalitat", "Deute segons el protocol de dèficit excessiu (% del PIB)"],
    cv_deute_noms: { cat: "Generalitat", esp: "Totes les comunitats" },
    h_cv_deute: (m, t, p, h, e) => `La Generalitat deu <b>${m} milions d'euros</b> (${t}): el <b>${p}</b> del PIB català${h ? ` i ${h} € per habitant` : ""}. El conjunt de comunitats deu el ${e} del seu PIB.`,
    cv_espera: ["Esperar una operació, comunitat per comunitat", "Temps mitjà d'espera dels pacients pendents d'operar-se (dies)"],
    h_cv_espera: (c, m, e, pos, n, p, tx, m6, cc, ce) => `A Catalunya, els pacients pendents d'una operació porten <b>${c} dies</b> esperant de mitjana (${m}), davant de ${e} a Espanya: és la ${pos} comunitat amb més espera de ${n}. Són ${p} pacients, ${tx} per 1.000 habitants, i el ${m6} fa més de sis mesos que esperen. Per a l'especialista, ${cc} dies (Espanya, ${ce}).`,
    ord: ["primera", "segona", "tercera", "quarta", "cinquena", "sisena", "setena", "vuitena", "novena", "desena", "onzena", "dotzena", "tretzena", "catorzena", "quinzena", "setzena", "dissetena", "divuitena", "dinovena"],
    font_cv_pob: "Font: INE, Estadística contínua de població. Població resident a l'inici de cada trimestre (abans del 2021, semestre)",
    font_cv_ecv: "Font: INE, Enquesta de condicions de vida (per comunitat autònoma; no hi ha dada per província)",
    font_cv_salari: "Font: INE, Enquesta anual d'estructura salarial (per comunitat autònoma)",
    font_cv_cost: "Font: INE, Enquesta trimestral de cost laboral (per comunitat autònoma)",
    font_cv_comerc: "Font: INE, Índexs de comerç al detall (per comunitat autònoma)",
    font_cv_deute: "Font: Banc d'Espanya, Butlletí estadístic (quadres 13.9 i 13.10), i INE (població)",
    font_cv_espera: "Font: Ministeri de Sanitat, Sistema d'informació de llistes d'espera del SNS (SISLE), dades per comunitat. Espanya: suma de les comunitats",
  };
  const es = {
    cv_pob: ["Población", "Crecimiento de la población en un año (%)"],
    h_cv_pob: (n, f, d, p, c, e) => `Hay <b>${n} habitantes</b> en la provincia (${f}), ${d} más que un año antes: <b>${p}</b>.${c ? ` Cataluña, ${c};` : ""} España, ${e}.`,
    h_cv_pob_menys: (n, f, d, p, c, e) => `Hay <b>${n} habitantes</b> en la provincia (${f}), ${d} menos que un año antes: <b>${p}</b>.${c ? ` Cataluña, ${c};` : ""} España, ${e}.`,
    cv_arope: ["Pobreza o exclusión", "Población en riesgo de pobreza o exclusión social, tasa AROPE (%)"],
    h_cv_arope: (c, a, e, p, m) => `En Cataluña, el <b>${c}</b> de la población está en riesgo de pobreza o exclusión social (${a}), frente al ${e} de España. El ${p} vive por debajo del umbral de pobreza y el ${m} sufre carencia material y social severa.`,
    cv_gini: ["Desigualdad", "Índice de Gini de la renta (0 = todos igual; 100 = una persona lo tiene todo)"],
    h_cv_gini: (c, a, e, s, se) => `En Cataluña, el índice de Gini es de <b>${c}</b> (${a}), frente a ${e} en España. El 20 % más rico ingresa <b>${s} veces</b> lo que ingresa el 20 % más pobre (España, ${se}).`,
    cv_carencia: ["Lo que no se pueden permitir", "Personas con cada carencia material (%)"],
    h_cv_carencia: (i, r, re, a) => `En Cataluña, el <b>${i}</b> de la población no puede afrontar un gasto imprevisto y el <b>${r}</b> se ha retrasado en el pago del alquiler, la hipoteca o los recibos de casa (${a}; España, ${re}).`,
    cv: { imprevistos: "Un gasto imprevisto", vacances: "Una semana de vacaciones", mobles: "Cambiar muebles viejos", temperatura: "Tener la casa caliente (o fresca)", retards: "Pagar a tiempo la vivienda (se han retrasado)", cotxe: "Un coche", ordinador: "Un ordenador", carn: "Carne o pescado cada dos días" },
    cv_finmes: ["Llegar a fin de mes", "Personas que llegan con dificultad o mucha dificultad (%)"],
    h_cv_finmes: (c, a, e, m) => `En Cataluña, el <b>${c}</b> de la población llega a fin de mes con dificultad (${a}), frente al ${e} de España. Con mucha dificultad, el ${m}.`,
    cv_salari: ["Salario en Cataluña", "Ganancia bruta anual media por trabajador (€)"],
    h_cv_salari: (c, a, e, m, d, h) => `En Cataluña, un trabajador ganó <b>${c} €</b> brutos de media en ${a}, frente a los ${e} € de España. La mitad cobró menos de ${m} €. Las mujeres, ${d} €; los hombres, ${h} €.`,
    cv_cost: ["Lo que cuesta un trabajador", "Coste laboral por trabajador y mes, media de 4 trimestres (€)"],
    h_cv_cost: (c, t, s, e) => `En Cataluña, un trabajador le cuesta a la empresa <b>${c} € al mes</b> (${t}), de los que ${s} € son sueldo y el resto, cotizaciones y otros costes. En España, ${e} €.`,
    cv_comerc: ["Ventas del comercio", "Comercio minorista a precios constantes, media de 12 meses (índice, 2021 = 100)"],
    h_cv_comerc: (c, m, e, c12) => `En Cataluña, las ventas del comercio minorista, descontada la inflación, han variado un <b>${c}</b> en un año (${m}); en España, un ${e}. En los últimos 12 meses, ${c12}.`,
    cv_deute: ["Deuda de la Generalitat", "Deuda según el protocolo de déficit excesivo (% del PIB)"],
    cv_deute_noms: { cat: "Generalitat", esp: "Todas las comunidades" },
    h_cv_deute: (m, t, p, h, e) => `La Generalitat debe <b>${m} millones de euros</b> (${t}): el <b>${p}</b> del PIB catalán${h ? ` y ${h} € por habitante` : ""}. El conjunto de comunidades debe el ${e} de su PIB.`,
    cv_espera: ["Esperar una operación, comunidad por comunidad", "Tiempo medio de espera de los pacientes pendientes de operarse (días)"],
    h_cv_espera: (c, m, e, pos, n, p, tx, m6, cc, ce) => `En Cataluña, los pacientes pendientes de una operación llevan <b>${c} días</b> esperando de media (${m}), frente a ${e} en España: es la ${pos} comunidad con más espera de ${n}. Son ${p} pacientes, ${tx} por 1.000 habitantes, y el ${m6} lleva más de seis meses esperando. Para el especialista, ${cc} días (España, ${ce}).`,
    ord: ["primera", "segunda", "tercera", "cuarta", "quinta", "sexta", "séptima", "octava", "novena", "décima", "undécima", "duodécima", "decimotercera", "decimocuarta", "decimoquinta", "decimosexta", "decimoséptima", "decimoctava", "decimonovena"],
    font_cv_pob: "Fuente: INE, Estadística continua de población. Población residente al inicio de cada trimestre (antes de 2021, semestre)",
    font_cv_ecv: "Fuente: INE, Encuesta de condiciones de vida (por comunidad autónoma; no hay dato por provincia)",
    font_cv_salari: "Fuente: INE, Encuesta anual de estructura salarial (por comunidad autónoma)",
    font_cv_cost: "Fuente: INE, Encuesta trimestral de coste laboral (por comunidad autónoma)",
    font_cv_comerc: "Fuente: INE, Índices de comercio al por menor (por comunidad autónoma)",
    font_cv_deute: "Fuente: Banco de España, Boletín estadístico (cuadros 13.9 y 13.10), e INE (población)",
    font_cv_espera: "Fuente: Ministerio de Sanidad, Sistema de información de listas de espera del SNS (SISLE), datos por comunidad. España: suma de las comunidades",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.grup((g, c) => (c && c.startsWith("cv:") ? T().cv[c.slice(3)] || g : null));
  const ul = (s) => (s && s.length ? s[s.length - 1] : null);
  const et = (e) => window.PG.etiqueta(e);
  const mesTxt = (m) => et(m).toLowerCase();
  const sg = (v, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : ""}${pct(v, d)}`);
  window.cvFont = (id) => (/^cv_(arope|gini|carencia|finmes)$/.test(id) ? "font_cv_ecv" : "font_" + id);
  window.PG.titular((id, sp) => {
    if (!/^cv_/.test(id)) return null;
    const s = sp.series || {}, a = sp.abs || {};
    const c = ul(s.cat), e = ul(s.esp);
    if (id === "cv_pob") {
      const g = ul(s.gi); if (!g) return "";
      const ag = a.gi || {}, cc = window.TERR ? null : c;
      return tp(ag.d != null && ag.d < 0 ? "h_cv_pob_menys" : "h_cv_pob", fmt(ag.n), et(g[1]), fmt(Math.abs(ag.d || 0)), sg(g[2]), cc ? sg(cc[2]) : null, e ? sg(e[2]) : "–");
    }
    if (id === "cv_arope" && c) return tp("h_cv_arope", pct(c[2], 1), c[1], e ? pct(e[2], 1) : "–", pct(a.pob && a.pob.cat, 1), pct(a.car && a.car.cat, 1));
    if (id === "cv_gini" && c) return tp("h_cv_gini", fmt(c[2], 1), c[1], e ? fmt(e[2], 1) : "–", fmt(a.cat, 1), fmt(a.esp, 1));
    if (id === "cv_carencia") { const gs = sp.grups || [], i = gs.find((x) => x.g === "imprevistos"), r = gs.find((x) => x.g === "retards"); return i && r ? tp("h_cv_carencia", pct(i.cat, 1), pct(r.cat, 1), pct(r.esp, 1), sp.any) : ""; }
    if (id === "cv_finmes" && c) return tp("h_cv_finmes", pct(c[2], 1), c[1], e ? pct(e[2], 1) : "–", pct(a.cat, 1));
    if (id === "cv_salari" && c) return tp("h_cv_salari", fmt(c[2]), c[1], e ? fmt(e[2]) : "–", fmt(a.med && a.med.cat), fmt(a.d && a.d.cat), fmt(a.h && a.h.cat));
    if (id === "cv_cost" && c) { const x = a.cat || {}, y = a.esp || {}; return tp("h_cv_cost", fmt(x.tot), et(x.per || c[1]), fmt(x.sal), fmt(y.tot)); }
    if (id === "cv_comerc" && c) { const x = a.cat || {}, y = a.esp || {}; return tp("h_cv_comerc", sg(x.var), mesTxt(x.mes || c[1]), sg(y.var), sg(x.var12)); }
    if (id === "cv_deute" && c) return tp("h_cv_deute", fmt(a.mm), et(a.tri || c[1]), pct(c[2], 1), a.hab ? fmt(a.hab) : null, e ? pct(e[2], 1) : "–");
    if (id === "cv_espera" && c) { const x = a.cat || {}, y = a.esp || {}; return tp("h_cv_espera", fmt(c[2]), mesTxt(c[1]), e ? fmt(e[2]) : "–", a.pos ? T().ord[a.pos - 1] || a.pos : "–", a.n || "–", fmt(x.pacients), fmt(x.taxa, 1), pct(x.mes6, 1), fmt(x.cons_dies), fmt(y.cons_dies)); }
    return "";
  });
})();
