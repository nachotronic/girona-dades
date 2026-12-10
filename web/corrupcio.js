"use strict";
/* Baròmetre de la corrupció (Oficina Antifrau) a «Diners públics» (D.dp.prov: ac_*), pintat per diners.js.
   Enquesta de tot Catalunya: la província surt dels microdades (unes 200 entrevistes), amb el marge d'error a la nota. */
(function () {
  if (!window.PG) return;
  const A = () => ((typeof D !== "undefined" && D.dp && D.dp.prov && D.dp.prov.ac_quanta) || {}).abs || {};
  const ca = {
    ac_noms: { gi: "Província de Girona", cat: "Catalunya" },
    ac_quanta: ["Quanta corrupció hi ha", "Quanta corrupció creu que hi ha a Catalunya (% de persones)"],
    h_ac_quanta: (v, c, a) => `El ${a}, el <b>${v}</b> dels residents a la província creia que a Catalunya hi ha molta o bastant corrupció (tot Catalunya, ${c}).`,
    ac_quanta_nota: () => window.TERR
      ? `Enquesta de l'Oficina Antifrau a ${fmt(A().n_cat || 2000)} persones de 16 anys o més de tot Catalunya (marge d'error, ±${A().marge || 2} punts).`
      : `Enquesta de l'Oficina Antifrau a ${fmt(A().n_cat || 2000)} persones de 16 anys o més de tot Catalunya; ${fmt(A().n_gi || 0)} viuen a la província, i per això el marge d'error de la província és d'uns ±${A().marge || 7} punts. La marca «més/menys que Catalunya» només surt quan la diferència amb la resta de Catalunya és estadísticament significativa. Les preguntes parlen de Catalunya, no de la província.`,
    ac_evol: ["Va a més o a menys", "Com ha canviat la corrupció en els últims anys (% de persones)"],
    h_ac_evol: (v, b, c) => `El <b>${v}</b> creu que la corrupció ha augmentat en els últims anys i el ${b}, que ha disminuït (tot Catalunya: ${c} creu que ha augmentat).`,
    ac_inst: ["On la veuen", "Creu que la corrupció hi és molt o bastant estesa (% de persones)"],
    h_ac_inst: (n, v, m, mv) => `On més corrupció veuen els residents a la província és en <b>${n}</b> (${v}); on menys, en ${m} (${mv}).`,
    ac_tramits: ["En quins tràmits", "Creu que la corrupció hi és molt o bastant estesa (% de persones)"],
    h_ac_tramits: (n, v, m, mv) => `El tràmit amb més corrupció, segons els residents a la província: <b>${n}</b> (${v}); el que menys, ${m} (${mv}).`,
    ac_ambits: ["En quins serveis", "Creu que la corrupció hi és molt o bastant estesa (% de persones)"],
    h_ac_ambits: (n, v, m, mv) => `L'àmbit amb més corrupció, segons els residents a la província: <b>${n}</b> (${v}); el que menys, ${m} (${mv}).`,
    ac_just: ["Què justifiquem", "Ho troba molt o bastant justificable (% de persones)"],
    h_ac_just: (n, v, m, mv) => `El que més es perdona a la província és <b>${n}</b>: el ${v} ho troba molt o bastant justificable. El que menys, ${m} (${mv}).`,
    ac_conf: ["En qui confien", "Confiança per lluitar contra la corrupció (de 0 a 10, mitjana)"],
    h_ac_conf: (n, v, m, mv) => `Per lluitar contra la corrupció, els residents a la província confien més en <b>${n}</b> (${v} sobre 10) i menys en ${m} (${mv}).`,
    ac_conf_nota: "La confiança en l'Oficina Antifrau només es pregunta a qui la coneix.",
    ac_actituds: ["Què en pensa la gent", "% de persones"],
    h_ac_actituds: (an, f, v) => `El <b>${f}</b> dels residents a la província creu que els partits es financen il·legalment, el ${v} tornaria a votar el seu partit encara que tingués casos de corrupció si ha millorat l'economia i el ${an} coneix l'Oficina Antifrau.`,
    ac_s_quanta: ["Des del 2010", "Creu que a Catalunya hi ha molta o bastant corrupció (% de qui respon)"],
    h_ac_s: (a, v, a0, v0, c) => `A la província, el <b>${v}</b> el ${a}, davant del ${v0} del ${a0}. A tot Catalunya, el ${c}.`,
    ac_s_quanta_nota: "A la província s'hi van fer unes 80 entrevistes per edició del 2012 al 2020 (el 2010, 410; el 2024, 143): els salts d'una edició a l'altra poden ser soroll. Fins al 2020 les enquestes eren per telèfon i el 2024, per internet.",
    ac_s_augment: ["Ha augmentat?", "Creu que en els últims anys la corrupció ha augmentat a Catalunya (% de qui respon)"],
    ac_s_vota: ["Votar un partit amb corrupció", "Continuaria votant el seu partit amb casos de corrupció si ha governat bé l'economia (% de qui respon)"],
    acg: {
      "acq:molta": "Molta", "acq:bastant": "Bastant", "acq:poca": "Poca", "acq:gens": "Gens",
      "ace:augment": "Ha augmentat", "ace:igual": "S'ha mantingut", "ace:baixa": "Ha disminuït",
      "aci:a": "Partits polítics", "aci:b": "Entitats financeres", "aci:c": "Sindicats", "aci:d": "Ajuntaments", "aci:e": "Parlament de Catalunya",
      "aci:f": "Mitjans de comunicació", "aci:g": "Administració de la Generalitat", "aci:h": "Clubs esportius", "aci:i": "Fundacions i associacions",
      "aci:j": "Universitats", "aci:k": "Empreses privades",
      "act:a": "Contractes públics", "act:b": "Llicències i autoritzacions", "act:c": "Subvencions a entitats", "act:d": "Ajuts a empreses",
      "act:e": "Fons europeus", "act:f": "Selecció de personal", "act:g": "Inspecció i control", "act:h": "Elaboració de lleis i normes", "act:i": "Multes i sancions",
      "aca:a": "Urbanisme", "aca:b": "Obra pública", "aca:c": "Justícia", "aca:d": "Habitatge protegit", "aca:e": "Policia",
      "aca:f": "Serveis socials", "aca:g": "Sanitat", "aca:h": "Cultura", "aca:i": "Educació",
      "acj:a": "Empadronar un fill a casa dels avis per tenir plaça a l'escola", "acj:b": "Quedar-se una cartera amb 200 € i les dades del propietari",
      "acj:c": "Que un familiar s'atribueixi una multa de trànsit per no perdre punts", "acj:d": "Passar despeses personals com a despeses de feina",
      "acj:e": "Colar-se al metro", "acj:f": "Amagar ingressos per pagar menys IRPF", "acj:g": "Copiar en un examen",
      "acj:h": "Col·locar un familiar o amic en un ens públic", "acj:i": "Pagar sense factura per estalviar-se l'IVA", "acj:j": "Inflar el currículum",
      "acj:k": "Trucar a un metge amic per saltar-se la llista d'espera",
      "acc:a": "Policia", "acc:b": "Justícia", "acc:c": "Mitjans i periodistes", "acc:d": "Oficina Antifrau", "acc:e": "ONG i associacions",
      "acx:antifrau": "Coneix l'Oficina Antifrau", "acx:finan": "Creu que els partits es financen il·legalment", "acx:polit": "Creu que els càrrecs polítics són poc o gens honestos",
      "acx:funcio": "Creu que el personal de l'administració és poc o gens honest", "acx:apartar": "Apartaria del càrrec qui és investigat fins a la sentència",
      "acx:vota": "Votaria el seu partit amb corrupció si ha millorat l'economia", "acx:ajudar": "Creu que un ciutadà pot ajudar a lluitar-hi",
      "acx:privilegi": "Veu molt o bastant tracte de favor als propers al govern", "acx:transp": "Veu les administracions poc o gens transparents",
    },
    min: { aci: "les entitats", act: "els tràmits", aca: "els serveis" },
    font_ac: "Font: Oficina Antifrau de Catalunya, «La corrupció a Catalunya: percepcions i actituds ciutadanes» (microdades del Registre d'Estudis d'Opinió del CEO)",
  };
  const es = {
    ac_noms: { gi: "Provincia de Girona", cat: "Cataluña" },
    ac_quanta: ["Cuánta corrupción hay", "Cuánta corrupción cree que hay en Cataluña (% de personas)"],
    h_ac_quanta: (v, c, a) => `En ${a}, el <b>${v}</b> de los residentes en la provincia creía que en Cataluña hay mucha o bastante corrupción (toda Cataluña, ${c}).`,
    ac_quanta_nota: () => window.TERR
      ? `Encuesta de la Oficina Antifraude a ${fmt(A().n_cat || 2000)} personas de 16 años o más de toda Cataluña (margen de error, ±${A().marge || 2} puntos).`
      : `Encuesta de la Oficina Antifraude a ${fmt(A().n_cat || 2000)} personas de 16 años o más de toda Cataluña; ${fmt(A().n_gi || 0)} viven en la provincia, así que el margen de error de la provincia ronda los ±${A().marge || 7} puntos. La marca «más/menos que Cataluña» solo sale cuando la diferencia con el resto de Cataluña es estadísticamente significativa. Las preguntas hablan de Cataluña, no de la provincia.`,
    ac_evol: ["Va a más o a menos", "Cómo ha cambiado la corrupción en los últimos años (% de personas)"],
    h_ac_evol: (v, b, c) => `El <b>${v}</b> cree que la corrupción ha aumentado en los últimos años y el ${b}, que ha disminuido (toda Cataluña: ${c} cree que ha aumentado).`,
    ac_inst: ["Dónde la ven", "Cree que la corrupción está muy o bastante extendida (% de personas)"],
    h_ac_inst: (n, v, m, mv) => `Donde más corrupción ven los residentes en la provincia es en <b>${n}</b> (${v}); donde menos, en ${m} (${mv}).`,
    ac_tramits: ["En qué trámites", "Cree que la corrupción está muy o bastante extendida (% de personas)"],
    h_ac_tramits: (n, v, m, mv) => `El trámite con más corrupción, según los residentes en la provincia: <b>${n}</b> (${v}); el que menos, ${m} (${mv}).`,
    ac_ambits: ["En qué servicios", "Cree que la corrupción está muy o bastante extendida (% de personas)"],
    h_ac_ambits: (n, v, m, mv) => `El ámbito con más corrupción, según los residentes en la provincia: <b>${n}</b> (${v}); el que menos, ${m} (${mv}).`,
    ac_just: ["Qué justificamos", "Lo ve muy o bastante justificable (% de personas)"],
    h_ac_just: (n, v, m, mv) => `Lo que más se perdona en la provincia es <b>${n}</b>: el ${v} lo ve muy o bastante justificable. Lo que menos, ${m} (${mv}).`,
    ac_conf: ["En quién confían", "Confianza para luchar contra la corrupción (de 0 a 10, media)"],
    h_ac_conf: (n, v, m, mv) => `Para luchar contra la corrupción, los residentes en la provincia confían más en <b>${n}</b> (${v} sobre 10) y menos en ${m} (${mv}).`,
    ac_conf_nota: "La confianza en la Oficina Antifraude solo se pregunta a quien la conoce.",
    ac_actituds: ["Qué piensa la gente", "% de personas"],
    h_ac_actituds: (an, f, v) => `El <b>${f}</b> de los residentes en la provincia cree que los partidos se financian ilegalmente, el ${v} volvería a votar a su partido aunque tuviera casos de corrupción si ha mejorado la economía y el ${an} conoce la Oficina Antifraude.`,
    ac_s_quanta: ["Desde 2010", "Cree que en Cataluña hay mucha o bastante corrupción (% de quien responde)"],
    h_ac_s: (a, v, a0, v0, c) => `En la provincia, el <b>${v}</b> en ${a}, frente al ${v0} de ${a0}. En toda Cataluña, el ${c}.`,
    ac_s_quanta_nota: "En la provincia se hicieron unas 80 entrevistas por edición de 2012 a 2020 (en 2010, 410; en 2024, 143): los saltos de una edición a otra pueden ser ruido. Hasta 2020 las encuestas eran por teléfono y en 2024, por internet.",
    ac_s_augment: ["¿Ha aumentado?", "Cree que en los últimos años la corrupción ha aumentado en Cataluña (% de quien responde)"],
    ac_s_vota: ["Votar a un partido con corrupción", "Seguiría votando a su partido con casos de corrupción si ha gobernado bien la economía (% de quien responde)"],
    acg: {
      "acq:molta": "Mucha", "acq:bastant": "Bastante", "acq:poca": "Poca", "acq:gens": "Nada",
      "ace:augment": "Ha aumentado", "ace:igual": "Se ha mantenido", "ace:baixa": "Ha disminuido",
      "aci:a": "Partidos políticos", "aci:b": "Entidades financieras", "aci:c": "Sindicatos", "aci:d": "Ayuntamientos", "aci:e": "Parlament de Catalunya",
      "aci:f": "Medios de comunicación", "aci:g": "Administración de la Generalitat", "aci:h": "Clubes deportivos", "aci:i": "Fundaciones y asociaciones",
      "aci:j": "Universidades", "aci:k": "Empresas privadas",
      "act:a": "Contratos públicos", "act:b": "Licencias y autorizaciones", "act:c": "Subvenciones a entidades", "act:d": "Ayudas a empresas",
      "act:e": "Fondos europeos", "act:f": "Selección de personal", "act:g": "Inspección y control", "act:h": "Elaboración de leyes y normas", "act:i": "Multas y sanciones",
      "aca:a": "Urbanismo", "aca:b": "Obra pública", "aca:c": "Justicia", "aca:d": "Vivienda protegida", "aca:e": "Policía",
      "aca:f": "Servicios sociales", "aca:g": "Sanidad", "aca:h": "Cultura", "aca:i": "Educación",
      "acj:a": "Empadronar a un hijo en casa de los abuelos para tener plaza en el colegio", "acj:b": "Quedarse una cartera con 200 € y los datos del dueño",
      "acj:c": "Que un familiar se atribuya una multa de tráfico para no perder puntos", "acj:d": "Pasar gastos personales como gastos de trabajo",
      "acj:e": "Colarse en el metro", "acj:f": "Ocultar ingresos para pagar menos IRPF", "acj:g": "Copiar en un examen",
      "acj:h": "Colocar a un familiar o amigo en un organismo público", "acj:i": "Pagar sin factura para ahorrarse el IVA", "acj:j": "Inflar el currículum",
      "acj:k": "Llamar a un médico amigo para saltarse la lista de espera",
      "acc:a": "Policía", "acc:b": "Justicia", "acc:c": "Medios y periodistas", "acc:d": "Oficina Antifraude", "acc:e": "ONG y asociaciones",
      "acx:antifrau": "Conoce la Oficina Antifraude", "acx:finan": "Cree que los partidos se financian ilegalmente", "acx:polit": "Cree que los cargos políticos son poco o nada honestos",
      "acx:funcio": "Cree que el personal de la administración es poco o nada honesto", "acx:apartar": "Apartaría del cargo al investigado hasta la sentencia",
      "acx:vota": "Votaría a su partido con corrupción si ha mejorado la economía", "acx:ajudar": "Cree que un ciudadano puede ayudar a combatirla",
      "acx:privilegi": "Ve mucho o bastante trato de favor a los cercanos al gobierno", "acx:transp": "Ve las administraciones poco o nada transparentes",
    },
    font_ac: "Fuente: Oficina Antifraude de Cataluña, «La corrupción en Cataluña: percepciones y actitudes ciudadanas» (microdatos del Registre d'Estudis d'Opinió del CEO)",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  const nom = (c) => T().acg[c] || c;
  const minus = (s) => (/^(Parlament|Oficina|ONG|IRPF)/.test(s) ? s : s.charAt(0).toLowerCase() + s.slice(1));
  window.PG.grup((g, c) => (c && /^ac[a-z]:/.test(c) ? nom(c) : null));
  const p0 = (v) => (v == null ? "–" : pct(v, 0));
  window.PG.titular((id, sp) => {
    if (!/^ac_/.test(id)) return null;
    const gs = sp.grups || [], a = sp.abs || {}, G = (c) => gs.find((x) => x.c === c) || {};
    const s2 = (k, x, y) => (G(x)[k] != null && G(y)[k] != null ? G(x)[k] + G(y)[k] : null);
    if (id === "ac_quanta") return tp("h_ac_quanta", p0(s2("gi", "acq:molta", "acq:bastant")), p0(s2("cat", "acq:molta", "acq:bastant")), a.any);
    if (id === "ac_evol") return tp("h_ac_evol", p0(G("ace:augment").gi), p0(G("ace:baixa").gi), p0(G("ace:augment").cat));
    if (/^ac_(inst|tramits|ambits|just|conf)$/.test(id)) {
      const o = gs.filter((x) => x.gi != null).sort((x, y) => y.gi - x.gi);
      if (o.length < 2) return "";
      const f = id === "ac_conf" ? (v) => fmt(v, 1) : p0, u = o[o.length - 1];
      return tp("h_" + id, minus(nom(o[0].c)), f(o[0].gi), minus(nom(u.c)), f(u.gi));
    }
    if (id === "ac_actituds") return tp("h_ac_actituds", p0(G("acx:antifrau").gi), p0(G("acx:finan").gi), p0(G("acx:vota").gi));
    if (/^ac_s_/.test(id)) { const s = (sp.series || {}).gi || [], c = (sp.series || {}).cat || []; return s.length > 1 ? tp("h_ac_s", s[s.length - 1][1], p0(s[s.length - 1][2]), s[0][1], p0(s[0][2]), p0(c.length ? c[c.length - 1][2] : null)) : ""; }
    return "";
  });
})();
