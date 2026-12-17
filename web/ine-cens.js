"use strict";
/* INE, operacions noves: índex de preus del lloguer (IPVA), cens anual (situació professional, estat civil,
   arribada, residència anterior, activitat), divorcis i nacionalitzacions.
   Bloc de la fitxa municipal (m.ic) i gràfics de «La província» (D.prov.ipva_*, div_evol, nac_evol, cens_*; D.ic.x).
   Usa les globals d'app.js (D, LANG, fmt, pct, tile, grafLinia) i window.PG. */
(function () {
  const TX = {
    ca: {
      tit: "Lloguer i feina segons l'INE",
      sub: "Índex de preus de l'habitatge en lloguer (a partir de les declaracions de la renda) i cens anual de població de l'INE.",
      k_ipva: "Pujada anual del lloguer", n_ipva: (a, p) => `${a}, contractes vigents (INE). Província: ${p}`,
      k_ipva15: "Pujada des del 2015", n_ipva15: (a, p) => `fins al ${a}. Província: ${p}`,
      k_temp: "Assalariats temporals", n_temp: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      k_aut: "Autònoms sense assalariats", n_aut: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      k_emp: "Empresaris amb assalariats", n_emp: (a, p) => `dels ocupats (cens ${a}). Província: ${p}`,
      g_ipva: "Variació anual del lloguer des del 2015", g_sp: "Com treballen els ocupats", u_pct: "%",
      prov: "Província", esp: "Espanya",
      font: "Fonts: INE, Índice de Precios de Vivienda en Alquiler (municipis de més de 10.000 habitants) i Censo de Población anual (municipis de 500 habitants o més).",
      sp_emp: "Empresaris amb assalariats", sp_aut: "Autònoms sense assalariats", sp_fix: "Assalariats fixos", sp_temp: "Assalariats temporals",
      tit2: "Habitatges i mudances segons l'INE",
      sub2: "Habitatges buits i no principals del cens del 2021 i persones que vénen a viure al municipi o se'n van.",
      k_vac: "Habitatges buits", n_vac: (p) => `segons el consum elèctric (cens 2021). Província: ${p}`,
      k_np: "Habitatges no principals", n_np: (p) => `segones residències i buits (cens 2021). Província: ${p}`,
      k_mig: "Saldo migratori", n_mig: (a, n, p) => `${n} persones el ${a}, per 1.000 habitants. Província: ${p}`,
      g_mig: "Saldo migratori per 1.000 habitants", u_mil: "‰",
      font2: "Fonts: INE, Censo de Población y Viviendas 2021 i Estadística de Migraciones y Cambios de Residencia.",
      tit3: "Pobles, nuclis i veïnats", sub3: (a) => `Població de cada entitat de població del municipi l'1 de gener del ${a}, segons el Nomenclàtor de l'INE.`,
      k_ent: "Entitats de població", n_ent: "pobles, nuclis, urbanitzacions i veïnats amb gent",
      k_fora: "Fora del nucli principal", n_fora: (p) => `dels habitants. Província: ${p}`, k_dis: "Disseminat", n_dis: (p) => `cases aïllades, fora de qualsevol nucli. Província: ${p}`,
      c_ent: "Entitat", c_pob: (a) => `Habitants ${a}`, c_var: (a) => `Des del ${a}`, c_65: "65 anys o més", c_ext: "Estrangers", totes: (n) => `Veure les ${n} entitats`,
      font3: "Font: INE, Nomenclátor: Población del Padrón Continuo por Unidad Poblacional. Una entitat pot tenir un o més nuclis i població disseminada.",
    },
    es: {
      tit: "Alquiler y trabajo según el INE",
      sub: "Índice de precios de la vivienda en alquiler (a partir de las declaraciones de la renta) y censo anual de población del INE.",
      k_ipva: "Subida anual del alquiler", n_ipva: (a, p) => `${a}, contratos vigentes (INE). Provincia: ${p}`,
      k_ipva15: "Subida desde 2015", n_ipva15: (a, p) => `hasta ${a}. Provincia: ${p}`,
      k_temp: "Asalariados temporales", n_temp: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      k_aut: "Autónomos sin asalariados", n_aut: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      k_emp: "Empresarios con asalariados", n_emp: (a, p) => `de los ocupados (censo ${a}). Provincia: ${p}`,
      g_ipva: "Variación anual del alquiler desde 2015", g_sp: "Cómo trabajan los ocupados", u_pct: "%",
      prov: "Provincia", esp: "España",
      font: "Fuentes: INE, Índice de Precios de Vivienda en Alquiler (municipios de más de 10.000 habitantes) y Censo de Población anual (municipios de 500 habitantes o más).",
      sp_emp: "Empresarios con asalariados", sp_aut: "Autónomos sin asalariados", sp_fix: "Asalariados fijos", sp_temp: "Asalariados temporales",
      tit2: "Viviendas y mudanzas según el INE",
      sub2: "Viviendas vacías y no principales del censo de 2021 y personas que vienen a vivir al municipio o se van.",
      k_vac: "Viviendas vacías", n_vac: (p) => `según el consumo eléctrico (censo 2021). Provincia: ${p}`,
      k_np: "Viviendas no principales", n_np: (p) => `segundas residencias y vacías (censo 2021). Provincia: ${p}`,
      k_mig: "Saldo migratorio", n_mig: (a, n, p) => `${n} personas en ${a}, por 1.000 habitantes. Provincia: ${p}`,
      g_mig: "Saldo migratorio por 1.000 habitantes", u_mil: "‰",
      font2: "Fuentes: INE, Censo de Población y Viviendas 2021 y Estadística de Migraciones y Cambios de Residencia.",
      tit3: "Pueblos, núcleos y barrios", sub3: (a) => `Población de cada entidad de población del municipio a 1 de enero de ${a}, según el Nomenclátor del INE.`,
      k_ent: "Entidades de población", n_ent: "pueblos, núcleos, urbanizaciones y barrios con gente",
      k_fora: "Fuera del núcleo principal", n_fora: (p) => `de los habitantes. Provincia: ${p}`, k_dis: "Diseminado", n_dis: (p) => `casas aisladas, fuera de cualquier núcleo. Provincia: ${p}`,
      c_ent: "Entidad", c_pob: (a) => `Habitantes ${a}`, c_var: (a) => `Desde ${a}`, c_65: "65 años o más", c_ext: "Extranjeros", totes: (n) => `Ver las ${n} entidades`,
      font3: "Fuente: INE, Nomenclátor: Población del Padrón Continuo por Unidad Poblacional. Una entidad puede tener uno o más núcleos y población diseminada.",
    },
  };
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const ref = (k, a, z) => { const r = D.ic && D.ic.ref && D.ic.ref[k] && D.ic.ref[k][a]; return r && r[z] != null ? r[z] : null; };
  const serieRef = (k, z) => { const o = {}; Object.entries((D.ic && D.ic.ref && D.ic.ref[k]) || {}).forEach(([a, r]) => { if (r[z] != null) o[a] = r[z]; }); return o; };
  const ult = (o) => { const ks = Object.keys(o || {}).sort(); return ks.length ? ks[ks.length - 1] : null; };
  // Des del 2015: abans hi ha variacions negatives que el gràfic de la fitxa no dibuixa sota zero
  const des15 = (o) => Object.fromEntries(Object.entries(o || {}).filter(([a]) => +a >= 2015));

  const sig = (v, d) => (v == null ? "–" : `${v > 0 ? "+" : ""}${fmt(v, d)}`);
  // Habitatges del cens 2021 i saldo migratori (m.ic.cv_*, mig_*)
  const blocViv = (m) => {
    const o = m.ic || {}, tiles = [];
    if (o.cv_vac && o.cv_vac["2021"] != null) tiles.push(tile(tx("k_vac"), pct(o.cv_vac["2021"], 1), tx("n_vac", pct(ref("cv_vac", "2021", "gi") ?? ref("cv_vac", "2021", "esp"), 1))));
    if (o.cv_np && o.cv_np["2021"] != null) tiles.push(tile(tx("k_np"), pct(o.cv_np["2021"], 1), tx("n_np", pct(ref("cv_np", "2021", "gi") ?? ref("cv_np", "2021", "esp"), 1))));
    const am = ult(o.mig_t);
    if (am) tiles.push(tile(tx("k_mig"), sig(o.mig_t[am], 1), tx("n_mig", am, sig((o.mig_n || {})[am], 0), sig(ref("mig_t", am, "gi") ?? ref("mig_t", am, "esp"), 1))));
    if (!tiles.length) return "";
    return `<section class="tb fx-icv"><h3 class="ajt-tit">${tx("tit2")}</h3>
      <p class="tb-sub">${tx("sub2")}</p>
      <div class="xifres">${tiles.join("")}</div>
      ${am && Object.keys(o.mig_t).length > 1 ? `<div class="dos"><figure class="grafic"><figcaption><span>${tx("g_mig")}</span><span class="unitat">${tx("u_mil")}</span></figcaption><div class="g-mig"></div></figure></div>` : ""}
      <p class="fb-font">${tx("font2")}</p></section>`;
  };

  // Nomenclátor: entitats de població del municipi (m.nuc = {a, a0, l: [[nom, pob, pob a0, % 65+, % estrangers]]})
  const N_NUC = 12;
  const blocNuc = (m) => {
    const n = m.nuc, o = m.ic || {};
    if (!n || !n.l || !n.l.length) return "";
    const a = String(n.a), tiles = [];
    const ent = n.l.filter((x) => x[1] > 0).length;
    tiles.push(tile(tx("k_ent"), fmt(ent), tx("n_ent")));
    if (o.nom_fora && o.nom_fora[a] != null) tiles.push(tile(tx("k_fora"), pct(o.nom_fora[a], 1), tx("n_fora", pct(ref("nom_fora", a, "gi"), 1))));
    if (o.nom_dis && o.nom_dis[a] != null) tiles.push(tile(tx("k_dis"), pct(o.nom_dis[a], 1), tx("n_dis", pct(ref("nom_dis", a, "gi"), 1))));
    const vr = (x) => (x[2] == null || !x[2] ? "–" : pct((x[1] / x[2] - 1) * 100, 0, true));
    const files = n.l.map((x, i) => `<tr${i >= N_NUC ? " hidden" : ""}><td>${x[0]}</td><td class="tb-v">${fmt(x[1])}</td>${n.a0 ? `<td>${vr(x)}</td>` : ""}<td>${x[3] == null ? "–" : pct(x[3], 0)}</td><td>${x[4] == null ? "–" : pct(x[4], 0)}</td></tr>`).join("");
    const taula = n.l.length > 1 ? `<div class="tb-taula fx-nuc-t"><table><thead><tr><th>${tx("c_ent")}</th><th class="tb-v">${tx("c_pob", n.a)}</th>${n.a0 ? `<th>${tx("c_var", n.a0)}</th>` : ""}<th>${tx("c_65")}</th><th>${tx("c_ext")}</th></tr></thead><tbody>${files}</tbody></table>${n.l.length > N_NUC ? `<button type="button" class="gas-mes" onclick="this.previousElementSibling.querySelectorAll('tr[hidden]').forEach((t)=>{t.hidden=false});this.remove()">${tx("totes", n.l.length)}</button>` : ""}</div>` : "";
    return `<section class="tb fx-nuc"><h3 class="ajt-tit">${tx("tit3")}</h3>
      <p class="tb-sub">${tx("sub3", n.a)}</p>
      <div class="xifres">${tiles.join("")}</div>${taula}
      <p class="fb-font">${tx("font3")}</p></section>`;
  };

  window.fitxaIneCens = (cont, m) => {
    if (!cont) return;
    const o = m.ic;
    if (!o) { cont.innerHTML = blocNuc(m); return; }
    const viv = blocNuc(m) + blocViv(m);
    const pintaMig = () => {
      const g = cont.querySelector(".g-mig");
      if (!g || !window.grafLinia) return;
      const sr = [{ nom: m.nom, color: "var(--serie-1)", dades: o.mig_t }];
      const pg = serieRef("mig_t", "gi");
      if (Object.keys(pg).length) sr.push({ nom: tx("prov"), color: "var(--serie-2)", dades: pg });
      sr.push({ nom: tx("esp"), color: "var(--text-3)", dades: serieRef("mig_t", "esp") });
      grafLinia(g, sr, (v) => sig(v, 1));
    };
    const tiles = [];
    const ai = ult(o.ipva_var), a15 = ult(o.ipva_15), ac = ult(o.sp_temp);
    if (ai) tiles.push(tile(tx("k_ipva"), pct(o.ipva_var[ai], 1, true), tx("n_ipva", ai, pct(ref("ipva_var", ai, "gi"), 1, true))));
    if (a15) tiles.push(tile(tx("k_ipva15"), pct(o.ipva_15[a15], 0, true), tx("n_ipva15", a15, pct(ref("ipva_15", a15, "gi"), 0, true))));
    if (ac) {
      tiles.push(tile(tx("k_temp"), pct(o.sp_temp[ac], 1), tx("n_temp", ac, pct(ref("sp_temp", ac, "gi"), 1))));
      if (o.sp_aut) tiles.push(tile(tx("k_aut"), pct(o.sp_aut[ac], 1), tx("n_aut", ac, pct(ref("sp_aut", ac, "gi"), 1))));
      if (o.sp_emp) tiles.push(tile(tx("k_emp"), pct(o.sp_emp[ac], 1), tx("n_emp", ac, pct(ref("sp_emp", ac, "gi"), 1))));
    }
    if (!tiles.length) { cont.innerHTML = viv; pintaMig(); return; }
    cont.innerHTML = viv + `<section class="tb fx-ic"><h3 class="ajt-tit">${tx("tit")}</h3>
      <p class="tb-sub">${tx("sub")}</p>
      <div class="xifres">${tiles.join("")}</div>
      <div class="dos">
        ${ai ? `<figure class="grafic"><figcaption><span>${tx("g_ipva")}</span><span class="unitat">${tx("u_pct")}</span></figcaption><div class="g-ipva"></div></figure>` : ""}
        ${ac ? `<figure class="grafic"><figcaption><span>${tx("g_sp")}</span><span class="unitat">${tx("u_pct")}</span></figcaption><div class="g-sp"></div></figure>` : ""}
      </div>
      <p class="fb-font">${tx("font")}</p></section>`;
    pintaMig();
    if (!window.grafLinia) return;
    const fp = (v) => pct(v, 1);
    if (ai) grafLinia(cont.querySelector(".g-ipva"), [
      { nom: m.nom, color: "var(--serie-1)", dades: des15(o.ipva_var) },
      { nom: tx("prov"), color: "var(--serie-2)", dades: des15(serieRef("ipva_var", "gi")) },
      { nom: tx("esp"), color: "var(--text-3)", dades: des15(serieRef("ipva_var", "esp")) },
    ], (v) => pct(v, 1, true));
    if (ac) grafLinia(cont.querySelector(".g-sp"), [
      { nom: tx("sp_temp"), color: "var(--serie-1)", dades: o.sp_temp },
      { nom: tx("sp_aut"), color: "var(--serie-2)", dades: o.sp_aut || {} },
      { nom: tx("sp_emp"), color: "var(--text-3)", dades: o.sp_emp || {} },
    ], fp);
  };

  if (!window.PG) return;
  window.PG.grup((g, c) => (c && c.startsWith("cens:") ? TX[LANG][c.slice(5)] || g : null));
  const GR = {
    ca: { cv_np: "No principals (segones residències i buits)", cv_esp: "D'ús esporàdic (poc consum elèctric)", cv_vac: "Buits (sense consum elèctric o gairebé)",
      mig_i: "Amb la resta d'Espanya", mig_e: "Amb l'estranger", mat_ms: "Entre persones del mateix sexe", mat_ex: "Amb algun cònjuge estranger",
      agr: "Agricultura i pesca", ind: "Indústria i energia", cons: "Construcció", com: "Comerç, transport, hoteleria i comunicacions", fin: "Finances, immobiliàries i serveis a empreses", pub: "Administració, educació, sanitat i altres serveis" },
    es: { cv_np: "No principales (segundas residencias y vacías)", cv_esp: "De uso esporádico (poco consumo eléctrico)", cv_vac: "Vacías (sin consumo eléctrico o casi)",
      mig_i: "Con el resto de España", mig_e: "Con el extranjero", mat_ms: "Entre personas del mismo sexo", mat_ex: "Con algún cónyuge extranjero",
      agr: "Agricultura y pesca", ind: "Industria y energía", cons: "Construcción", com: "Comercio, transporte, hostelería y comunicaciones", fin: "Finanzas, inmobiliarias y servicios a empresas", pub: "Administración, educación, sanidad y otros servicios" },
  };
  window.PG.grup((g, c) => (c && /^(cv|mig|mat|vab):/.test(c) ? GR[LANG][c.split(":")[1]] || g : null));
  const ca = {
    ipva_evol: ["El lloguer segons l'INE", "Variació anual de l'índex de preus de l'habitatge en lloguer (%)"],
    ipva_munis: ["On ha pujat més el lloguer", "Variació de l'índex de preus del lloguer des del 2015 (%), municipis de més de 10.000 habitants"], ipva_m_noms: { gi: "% des del 2015" },
    ipva_evol_nota: "L'INE el calcula amb les declaracions de l'IRPF dels propietaris: són tots els contractes vigents, no només els nous, i per això puja més a poc a poc que els preus dels anuncis o de les fiances noves.",
    div_evol: ["Divorcis", "Divorcis, separacions i nul·litats per 1.000 habitants"],
    nac_evol: ["Nous espanyols", "Estrangers residents que obtenen la nacionalitat espanyola, per 1.000 estrangers"], nac_z_noms: { cat: "Catalunya", esp: "Espanya" },
    nac_evol_nota: "L'INE només ho publica per comunitats autònomes: no hi ha la xifra de la província de Girona.",
    cens_sitprof: ["Com treballen els ocupats", "Ocupats segons la situació professional (%)"], cens_m_noms: { gi: "Municipis de 500 habitants o més" },
    h_ipva_evol: (v, a, e, p, pe) => `El lloguer dels contractes vigents va pujar un <b>${v}</b> el ${a} a la província (Espanya, ${e}). Des del 2015, un ${p} (Espanya, ${pe}).`,
    h_ipva_munis: (mx, vmx, mn, vmn) => `A <b>${mx}</b> el lloguer ha pujat un ${vmx} des del 2015; a ${mn}, un ${vmn}.`,
    h_div_evol: (n, a, t, te, mx, amx) => `<b>${n}</b> divorcis, separacions i nul·litats a la província el ${a}: ${t} per 1.000 habitants (Espanya, ${te}). El màxim de la sèrie, ${mx} el ${amx}.`,
    h_nac_evol: (n, a, t, te, r) => `<b>${n}</b> estrangers residents a Catalunya van obtenir la nacionalitat espanyola el ${a}: ${t} per cada 1.000 estrangers (Espanya, ${te}). ${r} per residència.`,
    h_cens_sitprof: (t, a, au, e, t0, a0) => `El ${a}, el <b>${t}</b> dels ocupats tenien un contracte temporal (el ${t0} el ${a0}, abans de la reforma laboral); el ${au} eren autònoms sense assalariats i el ${e}, empresaris amb assalariats.`,
    font_ipva: "Font: INE, Índice de Precios de Vivienda en Alquiler (IPVA)", font_div: "Font: INE, Estadística de nulidades, separaciones y divorcios; població, Estadística continua de población",
    font_anes: "Font: INE, Estadística de adquisiciones de nacionalidad española de residentes; estrangers, Estadística continua de población", font_cens: "Font: INE, Censo de Población anual",
    hab_cens: ["Habitatges buits i segones residències", "Habitatges segons l'ús, cens del 2021 (% del total)"],
    hab_cens_nota: "L'INE fa servir el consum elèctric de cada habitatge: buit si no en té o en té un de molt baix, d'ús esporàdic si gasta entre 250 i 750 kWh l'any. Els no principals són tots els que no són la residència habitual de ningú.",
    mig_evol: ["Qui ve i qui se'n va", "Saldo migratori per 1.000 habitants: persones que hi vénen a viure menys les que se'n van"],
    mig_tipus: ["D'on ve la gent", "Saldo migratori per 1.000 habitants, segons l'origen o el destí"],
    pib_evol: ["PIB per habitant", "Producte interior brut per habitant, a preus corrents (€)"],
    pib_provs: ["La riquesa de cada província", "PIB per habitant de les províncies d'Espanya (€)"], pib_p_noms: { gi: "€ per habitant" },
    pib_vab: ["De què viu l'economia", "Valor afegit brut per branques d'activitat (% del total)"],
    mat_evol: ["Casaments", "Matrimonis per 1.000 habitants"],
    mat_tipus: ["Com són els casaments", "Matrimonis segons el sexe i la nacionalitat dels cònjuges (%)"],
    h_hab_cens: (v, e, es_, n) => `El <b>${v}</b> dels habitatges de la província estaven buits el 2021, segons el consum elèctric (Espanya, ${e}). Un altre ${es_} només s'usaven de tant en tant, i en total el ${n} no eren la residència habitual de ningú.`,
    h_mig_evol: (v, a, e, i, x) => `El ${a} la província va guanyar <b>${v} habitants per cada 1.000</b> per migracions (Espanya, ${e}): ${x} per l'arribada de l'estranger i ${i} per les mudances amb la resta d'Espanya.`,
    h_mig_tipus: (x, a, i) => `Gairebé tot el creixement ve de l'estranger: ${x} per 1.000 habitants el ${a}, davant de ${i} pel saldo amb la resta d'Espanya.`,
    h_pib_evol: (v, a, c, e) => `El PIB per habitant de la província va ser de <b>${v} €</b> el ${a} (avanç de l'INE), davant dels ${c} € de Catalunya i els ${e} € d'Espanya.`,
    h_pib_provs: (n, p, t, mx, vmx, mn, vmn) => `<b>${n}</b> és la província número ${p} de ${t} en PIB per habitant. La primera, ${mx} (${vmx} €); l'última, ${mn} (${vmn} €).`,
    h_pib_vab: (c, e, i, ie) => `Comerç, transport, hoteleria i comunicacions fan el <b>${c}</b> de l'economia de la província (Espanya, ${e}); la indústria, el ${i} (Espanya, ${ie}).`,
    h_mat_evol: (n, a, t, te, t0, a0) => `<b>${n}</b> casaments de residents a la província el ${a}: ${t} per 1.000 habitants (Espanya, ${te}). El ${a0} eren ${t0}.`,
    h_mat_tipus: (x, a, ms, xe) => `El ${a}, el <b>${x}</b> dels matrimonis tenien algun cònjuge estranger (Espanya, ${xe}) i el ${ms} eren entre persones del mateix sexe.`,
    font_cv: "Font: INE, Censo de Población y Viviendas 2021", font_mig: "Font: INE, Estadística de Migraciones y Cambios de Residencia; població, padró municipal",
    font_pib: "Font: INE, Contabilidad Regional de España (l'últim any és un avanç)", font_mat: "Font: INE, Movimiento Natural de la Población (matrimonis per lloc de residència); població, Estadística continua de población",
  };
  const es = {
    ipva_evol: ["El alquiler según el INE", "Variación anual del índice de precios de la vivienda en alquiler (%)"],
    ipva_munis: ["Dónde ha subido más el alquiler", "Variación del índice de precios del alquiler desde 2015 (%), municipios de más de 10.000 habitantes"], ipva_m_noms: { gi: "% desde 2015" },
    ipva_evol_nota: "El INE lo calcula con las declaraciones del IRPF de los propietarios: son todos los contratos vigentes, no solo los nuevos, y por eso sube más despacio que los precios de los anuncios o de las fianzas nuevas.",
    div_evol: ["Divorcios", "Divorcios, separaciones y nulidades por 1.000 habitantes"],
    nac_evol: ["Nuevos españoles", "Extranjeros residentes que obtienen la nacionalidad española, por 1.000 extranjeros"], nac_z_noms: { cat: "Cataluña", esp: "España" },
    nac_evol_nota: "El INE solo lo publica por comunidades autónomas: no hay la cifra de la provincia de Girona.",
    cens_sitprof: ["Cómo trabajan los ocupados", "Ocupados según la situación profesional (%)"], cens_m_noms: { gi: "Municipios de 500 habitantes o más" },
    h_ipva_evol: (v, a, e, p, pe) => `El alquiler de los contratos vigentes subió un <b>${v}</b> en ${a} en la provincia (España, ${e}). Desde 2015, un ${p} (España, ${pe}).`,
    h_ipva_munis: (mx, vmx, mn, vmn) => `En <b>${mx}</b> el alquiler ha subido un ${vmx} desde 2015; en ${mn}, un ${vmn}.`,
    h_div_evol: (n, a, t, te, mx, amx) => `<b>${n}</b> divorcios, separaciones y nulidades en la provincia en ${a}: ${t} por 1.000 habitantes (España, ${te}). El máximo de la serie, ${mx} en ${amx}.`,
    h_nac_evol: (n, a, t, te, r) => `<b>${n}</b> extranjeros residentes en Cataluña obtuvieron la nacionalidad española en ${a}: ${t} por cada 1.000 extranjeros (España, ${te}). ${r} por residencia.`,
    h_cens_sitprof: (t, a, au, e, t0, a0) => `En ${a}, el <b>${t}</b> de los ocupados tenían un contrato temporal (el ${t0} en ${a0}, antes de la reforma laboral); el ${au} eran autónomos sin asalariados y el ${e}, empresarios con asalariados.`,
    font_ipva: "Fuente: INE, Índice de Precios de Vivienda en Alquiler (IPVA)", font_div: "Fuente: INE, Estadística de nulidades, separaciones y divorcios; población, Estadística continua de población",
    font_anes: "Fuente: INE, Estadística de adquisiciones de nacionalidad española de residentes; extranjeros, Estadística continua de población", font_cens: "Fuente: INE, Censo de Población anual",
    hab_cens: ["Viviendas vacías y segundas residencias", "Viviendas según el uso, censo de 2021 (% del total)"],
    hab_cens_nota: "El INE usa el consumo eléctrico de cada vivienda: vacía si no tiene o tiene uno muy bajo, de uso esporádico si gasta entre 250 y 750 kWh al año. Las no principales son todas las que no son la residencia habitual de nadie.",
    mig_evol: ["Quién viene y quién se va", "Saldo migratorio por 1.000 habitantes: personas que vienen a vivir menos las que se van"],
    mig_tipus: ["De dónde viene la gente", "Saldo migratorio por 1.000 habitantes, según el origen o el destino"],
    pib_evol: ["PIB por habitante", "Producto interior bruto por habitante, a precios corrientes (€)"],
    pib_provs: ["La riqueza de cada provincia", "PIB por habitante de las provincias de España (€)"], pib_p_noms: { gi: "€ por habitante" },
    pib_vab: ["De qué vive la economía", "Valor añadido bruto por ramas de actividad (% del total)"],
    mat_evol: ["Bodas", "Matrimonios por 1.000 habitantes"],
    mat_tipus: ["Cómo son las bodas", "Matrimonios según el sexo y la nacionalidad de los cónyuges (%)"],
    h_hab_cens: (v, e, es_, n) => `El <b>${v}</b> de las viviendas de la provincia estaban vacías en 2021, según el consumo eléctrico (España, ${e}). Otro ${es_} solo se usaban de vez en cuando, y en total el ${n} no eran la residencia habitual de nadie.`,
    h_mig_evol: (v, a, e, i, x) => `En ${a} la provincia ganó <b>${v} habitantes por cada 1.000</b> por migraciones (España, ${e}): ${x} por la llegada desde el extranjero y ${i} por las mudanzas con el resto de España.`,
    h_mig_tipus: (x, a, i) => `Casi todo el crecimiento viene del extranjero: ${x} por 1.000 habitantes en ${a}, frente a ${i} por el saldo con el resto de España.`,
    h_pib_evol: (v, a, c, e) => `El PIB por habitante de la provincia fue de <b>${v} €</b> en ${a} (avance del INE), frente a los ${c} € de Cataluña y los ${e} € de España.`,
    h_pib_provs: (n, p, t, mx, vmx, mn, vmn) => `<b>${n}</b> es la provincia número ${p} de ${t} en PIB por habitante. La primera, ${mx} (${vmx} €); la última, ${mn} (${vmn} €).`,
    h_pib_vab: (c, e, i, ie) => `Comercio, transporte, hostelería y comunicaciones hacen el <b>${c}</b> de la economía de la provincia (España, ${e}); la industria, el ${i} (España, ${ie}).`,
    h_mat_evol: (n, a, t, te, t0, a0) => `<b>${n}</b> bodas de residentes en la provincia en ${a}: ${t} por 1.000 habitantes (España, ${te}). En ${a0} eran ${t0}.`,
    h_mat_tipus: (x, a, ms, xe) => `En ${a}, el <b>${x}</b> de los matrimonios tenían algún cónyuge extranjero (España, ${xe}) y el ${ms} eran entre personas del mismo sexo.`,
    font_cv: "Fuente: INE, Censo de Población y Viviendas 2021", font_mig: "Fuente: INE, Estadística de Migraciones y Cambios de Residencia; población, padrón municipal",
    font_pib: "Fuente: INE, Contabilidad Regional de España (el último año es un avance)", font_mat: "Fuente: INE, Movimiento Natural de la Población (matrimonios por lugar de residencia); población, Estadística continua de población",
  };
  window.PG.textos(ca, es);
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  window.PG.titular((id) => {
    const X = (D.ic && D.ic.x) || {};
    if (id === "ipva_evol" && X.ipva_var != null) return tp("h_ipva_evol", pct(X.ipva_var, 1, true), X.ipva_any, pct(X.ipva_var_esp, 1, true), pct(X.ipva_15, 0, true), pct(X.ipva_15_esp, 0, true));
    if (id === "ipva_munis" && X.ipva_max) return tp("h_ipva_munis", X.ipva_max[0], pct(X.ipva_max[1], 0), X.ipva_min[0], pct(X.ipva_min[1], 0));
    if (id === "div_evol" && X.div_n != null) return tp("h_div_evol", fmt(X.div_n), X.div_any, fmt(X.div_taxa, 2), fmt(X.div_taxa_esp, 2), fmt(X.div_max[1]), X.div_max[0]);
    if (id === "nac_evol" && X.nac_n != null) return tp("h_nac_evol", fmt(X.nac_n), X.nac_any, fmt(X.nac_taxa, 1), fmt(X.nac_taxa_esp, 1), (LANG === "es" ? "El " : "El ") + pct((100 * X.nac_res) / X.nac_n, 0));
    const sg = (v) => (v == null ? "–" : `${v > 0 ? "+" : ""}${fmt(v, 1)}`);
    if (id === "hab_cens" && X.cv_vac != null) return tp("h_hab_cens", pct(X.cv_vac, 1), pct(X.cv_vac_esp, 1), pct(X.cv_esp, 1), pct(X.cv_np, 1));
    if (id === "mig_evol" && X.mig_t != null) return tp("h_mig_evol", fmt(X.mig_t, 1), X.mig_any, fmt(X.mig_t_esp, 1), sg(X.mig_i), sg(X.mig_e));
    if (id === "mig_tipus" && X.mig_e != null) return tp("h_mig_tipus", sg(X.mig_e), X.mig_any, sg(X.mig_i));
    if (id === "pib_evol" && X.pib_gi != null) return tp("h_pib_evol", fmt(X.pib_gi), X.pib_any, fmt(X.pib_cat), fmt(X.pib_esp));
    if (id === "pib_provs" && X.pib_max) {
      if (X.pib_pos && X.pib_pos.length === 1) return tp("h_pib_provs", X.pib_pos[0][0], X.pib_pos[0][1], X.pib_np, X.pib_max[0], fmt(X.pib_max[1]), X.pib_min[0], fmt(X.pib_min[1]));
      return null;
    }
    if (id === "pib_vab" && X.vab_gi && X.vab_gi.com != null) return tp("h_pib_vab", pct(X.vab_gi.com, 1), pct(X.vab_esp.com, 1), pct(X.vab_gi.ind, 1), pct(X.vab_esp.ind, 1));
    if (id === "mat_evol" && X.mat_n != null) return tp("h_mat_evol", fmt(X.mat_n), X.mat_any, fmt(X.mat_taxa, 2), fmt(X.mat_taxa_esp, 2), fmt(X.mat_taxa0, 2), X.mat_a0);
    if (id === "mat_tipus" && X.mat_ex != null) return tp("h_mat_tipus", pct(X.mat_ex, 1), X.mat_any, pct(X.mat_ms, 1), pct(X.mat_ex_esp, 1));
    if (id === "cens_sitprof" && X.sp_temp != null) return tp("h_cens_sitprof", pct(X.sp_temp, 1), X.cens_any, pct(X.sp_aut, 1), pct(X.sp_emp, 1), pct(X.sp_temp0, 1), X.cens_any0);
    return null;
  });
})();
