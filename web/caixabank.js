"use strict";
/* CaixaBank Research, «Economia en temps real»: despesa amb targeta, habitatge, salaris i turisme.
   Gràfics de «La província» (D.prov.cbr_*, scripts/caixabank_web.py): textos, noms de sèrie i de grup i titulars per a
   provincia.js. Bloc de la fitxa per als municipis amb dades (m.cbr: c = despesa a botigues mes a mes, acc/esf/rec =
   habitatge de les capitals i grans ciutats) i D.cbr (la regió: Catalunya o Espanya).
   Usa les globals d'app.js (D, LANG, fmt, pct, tile). */
(function () {
  if (!window.PG) return;
  const CA_CCAA = { "Andalucía": "Andalusia", "Aragón": "Aragó", "Asturias": "Astúries", "Baleares": "Illes Balears", "Canarias": "Canàries", "Castilla y León": "Castella i Lleó", "Castilla-La Mancha": "Castella-la Manxa", "Cataluña": "Catalunya", "C. Valenciana": "País Valencià", "Galicia": "Galícia", "Murcia": "Múrcia", "Navarra": "Navarra", "País Vasco": "País Basc", "España": "Espanya" };
  const GR = {
    ca: {
      "sec:PRIMERA NECESIDAD": "Primera necessitat", "sec:COMERCIO MINORISTA": "Comerç: roba, llar, tecnologia...", "sec:OCIO Y HOSTELERIA": "Oci, bars i restaurants", "sec:TRANSPORTE Y GASOLINERAS": "Transport i benzineres",
      "edat:16_29": "De 16 a 29 anys", "edat:30_49": "De 30 a 49 anys", "edat:50_64": "De 50 a 64 anys", "edat:65+": "65 anys o més",
      "ingr:0_1000": "Ingressos de menys de 1.000 €/mes", "ingr:1000_2000": "De 1.000 a 2.000 €/mes", "ingr:2000_MAS": "Més de 2.000 €/mes",
      "pais:FRANCIA": "França", "pais:ALEMANIA": "Alemanya", "pais:REINO UNIDO": "Regne Unit", "pais:PAISES BAJOS": "Països Baixos", "pais:ITALIA": "Itàlia", "pais:PORTUGAL": "Portugal", "pais:ESTADOS UNIDOS DE AMERICA": "Estats Units", "pais:CHINA": "Xina", "pais:JAPON": "Japó", "pais:COREA DEL SUR": "Corea del Sud", "pais:AUSTRALIA": "Austràlia",
      "reg:LATINOAMERICA": "Amèrica Llatina", "reg:EUROPA DEL ESTE": "Europa de l'Est", "reg:ORIENTE MEDIO": "Orient Mitjà", "reg:AFRICA": "Àfrica", tot_ext: "Tots els turistes estrangers",
      "s:tot": "Total", "s:edat:1": "De 16 a 29 anys", "s:edat:2": "De 30 a 49 anys", "s:edat:3": "De 50 a 64 anys", "s:gen:M": "Dones", "s:gen:V": "Homes", "s:pubpri:PRI": "Sector privat", "s:pubpri:PUB": "Sector públic",
    },
    es: {
      "sec:PRIMERA NECESIDAD": "Primera necesidad", "sec:COMERCIO MINORISTA": "Comercio: ropa, hogar, tecnología...", "sec:OCIO Y HOSTELERIA": "Ocio, bares y restaurantes", "sec:TRANSPORTE Y GASOLINERAS": "Transporte y gasolineras",
      "edat:16_29": "De 16 a 29 años", "edat:30_49": "De 30 a 49 años", "edat:50_64": "De 50 a 64 años", "edat:65+": "65 años o más",
      "ingr:0_1000": "Ingresos de menos de 1.000 €/mes", "ingr:1000_2000": "De 1.000 a 2.000 €/mes", "ingr:2000_MAS": "Más de 2.000 €/mes",
      "pais:FRANCIA": "Francia", "pais:ALEMANIA": "Alemania", "pais:REINO UNIDO": "Reino Unido", "pais:PAISES BAJOS": "Países Bajos", "pais:ITALIA": "Italia", "pais:PORTUGAL": "Portugal", "pais:ESTADOS UNIDOS DE AMERICA": "Estados Unidos", "pais:CHINA": "China", "pais:JAPON": "Japón", "pais:COREA DEL SUR": "Corea del Sur", "pais:AUSTRALIA": "Australia",
      "reg:LATINOAMERICA": "Latinoamérica", "reg:EUROPA DEL ESTE": "Europa del Este", "reg:ORIENTE MEDIO": "Oriente Próximo", "reg:AFRICA": "África", tot_ext: "Todos los turistas extranjeros",
      "s:tot": "Total", "s:edat:1": "De 16 a 29 años", "s:edat:2": "De 30 a 49 años", "s:edat:3": "De 50 a 64 años", "s:gen:M": "Mujeres", "s:gen:V": "Hombres", "s:pubpri:PRI": "Sector privado", "s:pubpri:PUB": "Sector público",
    },
  };
  const ca = {
    cbr_cons: ["Despesa amb targeta a les botigues", "Variació respecte al mateix mes de l'any anterior, mitjana de tres mesos (%)"],
    cbr_cons_nota: "Pagaments amb targeta i retirades als caixers de CaixaBank, de clients i no clients, als municipis de més de 35.000 habitants. No són euros: és com creix o baixa la despesa. Mitjana mòbil de tres mesos perquè els mesos solts salten molt per Setmana Santa i pels dies feiners.",
    cbr_munis: ["Despesa a les botigues, municipi per municipi", "Variació mitjana dels últims 12 mesos respecte a l'any anterior (%)"],
    cbr_munis_nota: "Només hi ha dades dels municipis de més de 35.000 habitants.",
    cbr_canal: ["Botiga, internet o rebut", "Variació de la despesa respecte a l'any anterior, mitjana de tres mesos (%)"],
    cbr_canal_nota: "Botiga: pagaments amb targeta i caixers. Internet: compres en línia amb targeta. Rebuts: llum, aigua, gas, telèfon i assegurances domiciliats.",
    cbr_sec: ["En què es gasta més i qui gasta més", "Variació de la despesa a les botigues, mitjana dels últims 12 mesos (%)"],
    cbr_sec_nota: "Edat i ingressos del titular de la targeta (ingressos mensuals per nòmina o prestació).",
    cbr_tur: ["Despesa dels turistes amb targeta", "Variació respecte a l'any anterior, mitjana de tres mesos (%)"],
    cbr_tur_nota: "Estrangers: targetes emeses fora d'Espanya als TPV i caixers de CaixaBank. D'altres comunitats: clients de CaixaBank que gasten fora de la seva comunitat.",
    cbr_tur_pais: ["Quins turistes estrangers gasten més que l'any passat", "Variació de la despesa amb targeta, mitjana dels últims 12 mesos (%)"],
    cbr_acc: ["Quants anys de sou costa un pis", "Anys d'ingressos nets de la llar mediana per comprar un pis de 94 m²"],
    cbr_acc_nota: "Preu del m² del Ministeri d'Habitatge i ingressos de la llar estimats amb les nòmines i prestacions d'atur dels clients de CaixaBank; mètode del Banc d'Espanya. Mitjana mòbil.",
    cbr_acc_cap: ["Les 50 capitals de província", "Anys d'ingressos nets de la llar mediana per comprar un pis de 94 m²"],
    cbr_esf: ["Quina part del sou se'n va en el lloguer", "Lloguer sobre els ingressos de la llar que lloga, en mediana (%)"],
    cbr_esf_nota: "Rebuts de lloguer domiciliats a CaixaBank (mitjana de sis mesos) i ingressos de la mateixa llar.",
    cbr_lloguer: ["Quant puja el rebut del lloguer", "Variació respecte a un any abans del rebut que paga cada llogater (%)"],
    cbr_lloguer_nota: "Es compara cada rebut amb el que pagava la mateixa persona un any abans: mesura la pujada als contractes vius, no el preu dels pisos nous.",
    cbr_sal: ["Quant pugen els sous", "Pujada de la nòmina respecte a un any abans, en mediana (%)"],
    cbr_sal_nota: "Nòmines ingressades a CaixaBank: es calcula la pujada de cada persona i se'n pren la mediana (mitjana de dos mesos).",
    cbr_sal_grup: ["A qui li puja més el sou", "Pujada de la nòmina respecte a un any abans, en mediana, l'últim mes (%)"],
    cbr_c_gi_noms: { gi: "Girona", lle: "Figueres", bcn: "Blanes", tar: "Lloret de Mar", cat: "Catalunya" },
    cbr_c_cat_noms: { gi: "Catalunya", bcn: "Barcelona", cat: "Girona", lle: "Lleida", tar: "Tarragona", esp: "Espanya" },
    cbr_c_esp_noms: { gi: "Espanya", bcn: "Madrid", lle: "Barcelona", tar: "València", cat: "Sevilla" },
    cbr_b_gi_noms: { gi: "Municipis", cat: "Catalunya", esp: "Espanya" },
    cbr_b_cat_noms: { gi: "Municipis", cat: "Catalunya", esp: "Espanya" },
    cbr_b_esp_noms: { gi: "Comunitats", cat: "Catalunya", esp: "Espanya" },
    cbr_canal_noms: { gi: "A botigues", cat: "Per internet", esp: "Rebuts domiciliats" },
    cbr_r_gi_noms: { gi: "Catalunya", esp: "Espanya" }, cbr_r_cat_noms: { gi: "Catalunya", esp: "Espanya" }, cbr_r_esp_noms: { gi: "Espanya" },
    cbr_t_gi_noms: { gi: "Estrangers a Catalunya", cat: "D'altres comunitats a Catalunya", esp: "Estrangers a tot Espanya" },
    cbr_t_cat_noms: { gi: "Estrangers a Catalunya", cat: "D'altres comunitats a Catalunya", esp: "Estrangers a tot Espanya" },
    cbr_t_esp_noms: { gi: "Estrangers" },
    cbr_tp_gi_noms: { gi: "Per país d'origen", esp: "Total" }, cbr_tp_cat_noms: { gi: "Per país d'origen", esp: "Total" }, cbr_tp_esp_noms: { gi: "Per país d'origen", esp: "Total" },
    cbr_a_gi_noms: { gi: "Girona", bcn: "Barcelona", lle: "Lleida", tar: "Tarragona", cat: "Catalunya", esp: "Espanya" },
    cbr_a_cat_noms: { gi: "Catalunya", bcn: "Barcelona", cat: "Girona", lle: "Lleida", tar: "Tarragona", esp: "Espanya" },
    cbr_a_esp_noms: { gi: "Espanya", bcn: "Madrid", lle: "Barcelona", tar: "Palma", cat: "Màlaga" },
    cbr_ac_gi_noms: { gi: "Girona", cat: "Altres capitals catalanes", esp: "Resta de capitals" },
    cbr_ac_cat_noms: { gi: "Capitals catalanes", esp: "Resta de capitals" }, cbr_ac_esp_noms: { gi: "Capitals" },
    cbr_e_gi_noms: { gi: "Catalunya", cat: "Altres comunitats", esp: "Espanya" }, cbr_e_cat_noms: { gi: "Catalunya", cat: "Altres comunitats", esp: "Espanya" },
    cbr_e_esp_noms: { gi: "Comunitats", esp: "Espanya" },
    cbr_l_gi_noms: { gi: "Catalunya", bcn: "Barcelona", esp: "Espanya" }, cbr_l_cat_noms: { gi: "Catalunya", bcn: "Barcelona", esp: "Espanya" },
    cbr_l_esp_noms: { gi: "Espanya", bcn: "Madrid", lle: "Barcelona", tar: "València" },
    font_cbr: "Font: CaixaBank Research, Economia en temps real (dades internes anonimitzades de CaixaBank)",
    // titulars
    h_cbr_cons: (q, nom, v, resta) => `${q}, la despesa amb targeta a les botigues ${de(nom)} va ${v >= 0 ? "créixer" : "baixar"} un <b>${pct(Math.abs(v), 1)}</b> respecte a un any abans${resta ? `; ${resta}` : ""}.`,
    h_cbr_munis: (mx, vmx, mn, vmn, reg, vreg) => `En els últims 12 mesos, <b>${mx}</b> és on més ha crescut la despesa a les botigues (${pct(vmx, 1, true)} de mitjana) i ${mn}, on menys (${pct(vmn, 1, true)}). ${reg}: ${pct(vreg, 1, true)}.`,
    h_cbr_canal: (q, reg, b, i, r) => `${q}, a ${reg} la despesa a les botigues va ${b >= 0 ? "pujar" : "baixar"} un <b>${pct(Math.abs(b), 1)}</b>; les compres per internet, un ${pct(i, 1, true)}, i els rebuts, un ${pct(r, 1, true)}.`,
    h_cbr_sec: (reg, mx, vmx, mn, vmn, j, vj, g, vg) => `A ${reg}, en els últims 12 mesos la despesa que més ha crescut és la de <b>${mx.toLowerCase()}</b> (${pct(vmx, 1, true)}) i la que menys, la de ${mn.toLowerCase()} (${pct(vmn, 1, true)}). Per edat, els joves de 16 a 29 anys: ${pct(vj, 1, true)}; els de 65 o més: ${pct(vg, 1, true)}.`,
    h_cbr_tur: (q, reg, e, d) => `${q}, els turistes estrangers van gastar un <b>${pct(Math.abs(e), 1)} ${e >= 0 ? "més" : "menys"}</b> amb targeta a ${reg} que un any abans${d != null ? ` i els d'altres comunitats, un ${pct(Math.abs(d), 1)} ${d >= 0 ? "més" : "menys"}` : ""}.`,
    h_cbr_tur_pais: (reg, mx, vmx, mn, vmn, t) => `A ${reg}, els turistes que més han augmentat la despesa en els últims 12 mesos són els <b>${de(mx)}</b> (${pct(vmx, 1, true)}); els que menys, els ${de(mn)} (${pct(vmn, 1, true)}). Tots els estrangers: ${pct(t, 1, true)}.`,
    h_cbr_acc: (nom, v, mes, v0, a0, resta) => `Una llar de ${nom} necessita <b>${fmt(v, 1)} anys</b> d'ingressos nets per comprar un pis de 94 m² (${mes}), davant de ${fmt(v0, 1)} el ${a0}${resta ? `. ${resta}` : ""}.`,
    h_cbr_acc_cap: (nom, pos, n, v, e, mx, vmx, mn, vmn) => `${nom} és la <b>${pos}a</b> capital de ${n} on costa més comprar un pis: ${fmt(v, 1)} anys de sou, davant de ${fmt(e, 1)} a Espanya. La més cara és ${mx} (${fmt(vmx, 1)}) i la més barata, ${mn} (${fmt(vmn, 1)}).`,
    h_cbr_acc_cap_esp: (mx, vmx, mn, vmn, e) => `La capital on costa més comprar un pis és <b>${mx}</b>: ${fmt(vmx, 1)} anys de sou. La més barata, ${mn} (${fmt(vmn, 1)}). Mitjana d'Espanya: ${fmt(e, 1)}.`,
    h_cbr_esf: (reg, v, e, mx, vmx, mes) => `${reg === "Espanya" ? "A Espanya" : "A " + reg}, qui lloga hi destina el <b>${pct(v, 1)}</b> dels ingressos de la llar (${mes})${e != null ? `; a Espanya, el ${pct(e, 1)}` : ""}. Al capdavant, ${mx} (${pct(vmx, 1)}).`,
    h_cbr_lloguer: (q, reg, v, resta) => `${q}, el rebut del lloguer a ${reg} era un <b>${pct(v, 1)}</b> més car que un any abans${resta ? `; ${resta}` : ""}.`,
    h_cbr_sal: (q, reg, v, e, pos, n, mx, vmx) => `${q}, el sou mitjà a ${reg} havia pujat un <b>${pct(v, 1)}</b> en un any${e != null ? `, davant del ${pct(e, 1)} d'Espanya` : ""}.${pos ? ` És la ${pos}a comunitat de ${n} on més pugen; al capdavant, ${mx} (${pct(vmx, 1)}).` : ""}`,
    h_cbr_sal_grup: (reg, mx, vmx, mn, vmn) => `A ${reg}, el sou puja més <b>${mx}</b> (${pct(vmx, 1, true)}) i menys ${mn} (${pct(vmn, 1, true)}).`,
    qui: { "edat:1": "als joves de 16 a 29 anys", "edat:2": "als que tenen de 30 a 49 anys", "edat:3": "als que tenen de 50 a 64 anys", "gen:M": "a les dones", "gen:V": "als homes", "pubpri:PRI": "al sector privat", "pubpri:PUB": "al sector públic" },
    // fitxa
    fx_tit: "Despesa amb targeta i habitatge",
    fx_sub: "CaixaBank Research mesura cada mes com canvia la despesa amb targeta als municipis de més de 35.000 habitants i quant costa comprar o llogar a les capitals.",
    fx_k_c: (m) => `Despesa a botigues, ${m}`, fx_n_c: (a, r, rn) => `Mitjana 12 mesos: ${a}${r ? ` (${rn}: ${r})` : ""}`,
    fx_k_acc: "Anys de sou per comprar un pis", fx_n_acc: (p, n, e) => `${p}a capital més cara de ${n}${e ? ` · Espanya: ${e}` : ""}`,
    fx_k_esf: "Del sou, al lloguer", fx_n_esf: (r, rn) => (r ? `${rn}: ${r}` : ""),
    fx_k_rec: "Pujada del rebut del lloguer", fx_n_rec: (m) => `Respecte a un any abans (${m})`,
    cbr_fx: ["Despesa amb targeta a les botigues", "Variació respecte a l'any anterior, mitjana de tres mesos (%)"],
    cbr_fxa: ["Anys de sou per comprar un pis", "Anys d'ingressos nets de la llar mediana (pis de 94 m²)"],
    reg_cat: "Catalunya", reg_esp: "Espanya",
  };
  const es = {
    cbr_cons: ["Gasto con tarjeta en las tiendas", "Variación respecto al mismo mes del año anterior, media de tres meses (%)"],
    cbr_cons_nota: "Pagos con tarjeta y retiradas en los cajeros de CaixaBank, de clientes y no clientes, en los municipios de más de 35.000 habitantes. No son euros: es cómo crece o baja el gasto. Media móvil de tres meses porque los meses sueltos saltan mucho por Semana Santa y por los días laborables.",
    cbr_munis: ["Gasto en las tiendas, municipio a municipio", "Variación media de los últimos 12 meses respecto al año anterior (%)"],
    cbr_munis_nota: "Solo hay datos de los municipios de más de 35.000 habitantes.",
    cbr_canal: ["Tienda, internet o recibo", "Variación del gasto respecto al año anterior, media de tres meses (%)"],
    cbr_canal_nota: "Tienda: pagos con tarjeta y cajeros. Internet: compras en línea con tarjeta. Recibos: luz, agua, gas, teléfono y seguros domiciliados.",
    cbr_sec: ["En qué se gasta más y quién gasta más", "Variación del gasto en las tiendas, media de los últimos 12 meses (%)"],
    cbr_sec_nota: "Edad e ingresos del titular de la tarjeta (ingresos mensuales por nómina o prestación).",
    cbr_tur: ["Gasto de los turistas con tarjeta", "Variación respecto al año anterior, media de tres meses (%)"],
    cbr_tur_nota: "Extranjeros: tarjetas emitidas fuera de España en los TPV y cajeros de CaixaBank. De otras comunidades: clientes de CaixaBank que gastan fuera de su comunidad.",
    cbr_tur_pais: ["Qué turistas extranjeros gastan más que el año pasado", "Variación del gasto con tarjeta, media de los últimos 12 meses (%)"],
    cbr_acc: ["Cuántos años de sueldo cuesta un piso", "Años de ingresos netos del hogar mediano para comprar un piso de 94 m²"],
    cbr_acc_nota: "Precio del m² del Ministerio de Vivienda e ingresos del hogar estimados con las nóminas y prestaciones de paro de los clientes de CaixaBank; método del Banco de España. Media móvil.",
    cbr_acc_cap: ["Las 50 capitales de provincia", "Años de ingresos netos del hogar mediano para comprar un piso de 94 m²"],
    cbr_esf: ["Qué parte del sueldo se va en el alquiler", "Alquiler sobre los ingresos del hogar que alquila, en mediana (%)"],
    cbr_esf_nota: "Recibos de alquiler domiciliados en CaixaBank (media de seis meses) e ingresos del mismo hogar.",
    cbr_lloguer: ["Cuánto sube el recibo del alquiler", "Variación respecto a un año antes del recibo que paga cada inquilino (%)"],
    cbr_lloguer_nota: "Se compara cada recibo con el que pagaba la misma persona un año antes: mide la subida en los contratos vivos, no el precio de los pisos nuevos.",
    cbr_sal: ["Cuánto suben los sueldos", "Subida de la nómina respecto a un año antes, en mediana (%)"],
    cbr_sal_nota: "Nóminas ingresadas en CaixaBank: se calcula la subida de cada persona y se toma la mediana (media de dos meses).",
    cbr_sal_grup: ["A quién le sube más el sueldo", "Subida de la nómina respecto a un año antes, en mediana, el último mes (%)"],
    cbr_c_gi_noms: { gi: "Girona", lle: "Figueres", bcn: "Blanes", tar: "Lloret de Mar", cat: "Cataluña" },
    cbr_c_cat_noms: { gi: "Cataluña", bcn: "Barcelona", cat: "Girona", lle: "Lleida", tar: "Tarragona", esp: "España" },
    cbr_c_esp_noms: { gi: "España", bcn: "Madrid", lle: "Barcelona", tar: "Valencia", cat: "Sevilla" },
    cbr_b_gi_noms: { gi: "Municipios", cat: "Cataluña", esp: "España" },
    cbr_b_cat_noms: { gi: "Municipios", cat: "Cataluña", esp: "España" },
    cbr_b_esp_noms: { gi: "Comunidades", cat: "Cataluña", esp: "España" },
    cbr_canal_noms: { gi: "En tiendas", cat: "Por internet", esp: "Recibos domiciliados" },
    cbr_r_gi_noms: { gi: "Cataluña", esp: "España" }, cbr_r_cat_noms: { gi: "Cataluña", esp: "España" }, cbr_r_esp_noms: { gi: "España" },
    cbr_t_gi_noms: { gi: "Extranjeros en Cataluña", cat: "De otras comunidades en Cataluña", esp: "Extranjeros en toda España" },
    cbr_t_cat_noms: { gi: "Extranjeros en Cataluña", cat: "De otras comunidades en Cataluña", esp: "Extranjeros en toda España" },
    cbr_t_esp_noms: { gi: "Extranjeros" },
    cbr_tp_gi_noms: { gi: "Por país de origen", esp: "Total" }, cbr_tp_cat_noms: { gi: "Por país de origen", esp: "Total" }, cbr_tp_esp_noms: { gi: "Por país de origen", esp: "Total" },
    cbr_a_gi_noms: { gi: "Girona", bcn: "Barcelona", lle: "Lleida", tar: "Tarragona", cat: "Cataluña", esp: "España" },
    cbr_a_cat_noms: { gi: "Cataluña", bcn: "Barcelona", cat: "Girona", lle: "Lleida", tar: "Tarragona", esp: "España" },
    cbr_a_esp_noms: { gi: "España", bcn: "Madrid", lle: "Barcelona", tar: "Palma", cat: "Málaga" },
    cbr_ac_gi_noms: { gi: "Girona", cat: "Otras capitales catalanas", esp: "Resto de capitales" },
    cbr_ac_cat_noms: { gi: "Capitales catalanas", esp: "Resto de capitales" }, cbr_ac_esp_noms: { gi: "Capitales" },
    cbr_e_gi_noms: { gi: "Cataluña", cat: "Otras comunidades", esp: "España" }, cbr_e_cat_noms: { gi: "Cataluña", cat: "Otras comunidades", esp: "España" },
    cbr_e_esp_noms: { gi: "Comunidades", esp: "España" },
    cbr_l_gi_noms: { gi: "Cataluña", bcn: "Barcelona", esp: "España" }, cbr_l_cat_noms: { gi: "Cataluña", bcn: "Barcelona", esp: "España" },
    cbr_l_esp_noms: { gi: "España", bcn: "Madrid", lle: "Barcelona", tar: "Valencia" },
    font_cbr: "Fuente: CaixaBank Research, Economía en tiempo real (datos internos anonimizados de CaixaBank)",
    h_cbr_cons: (q, nom, v, resta) => `${q}, el gasto con tarjeta en las tiendas de ${nom} ${v >= 0 ? "creció" : "bajó"} un <b>${pct(Math.abs(v), 1)}</b> respecto a un año antes${resta ? `; ${resta}` : ""}.`,
    h_cbr_munis: (mx, vmx, mn, vmn, reg, vreg) => `En los últimos 12 meses, <b>${mx}</b> es donde más ha crecido el gasto en las tiendas (${pct(vmx, 1, true)} de media) y ${mn}, donde menos (${pct(vmn, 1, true)}). ${reg}: ${pct(vreg, 1, true)}.`,
    h_cbr_canal: (q, reg, b, i, r) => `${q}, en ${reg} el gasto en las tiendas ${b >= 0 ? "subió" : "bajó"} un <b>${pct(Math.abs(b), 1)}</b>; las compras por internet, un ${pct(i, 1, true)}, y los recibos, un ${pct(r, 1, true)}.`,
    h_cbr_sec: (reg, mx, vmx, mn, vmn, j, vj, g, vg) => `En ${reg}, en los últimos 12 meses el gasto que más ha crecido es el de <b>${mx.toLowerCase()}</b> (${pct(vmx, 1, true)}) y el que menos, el de ${mn.toLowerCase()} (${pct(vmn, 1, true)}). Por edad, los jóvenes de 16 a 29 años: ${pct(vj, 1, true)}; los de 65 o más: ${pct(vg, 1, true)}.`,
    h_cbr_tur: (q, reg, e, d) => `${q}, los turistas extranjeros gastaron un <b>${pct(Math.abs(e), 1)} ${e >= 0 ? "más" : "menos"}</b> con tarjeta en ${reg} que un año antes${d != null ? ` y los de otras comunidades, un ${pct(Math.abs(d), 1)} ${d >= 0 ? "más" : "menos"}` : ""}.`,
    h_cbr_tur_pais: (reg, mx, vmx, mn, vmn, t) => `En ${reg}, los turistas que más han aumentado el gasto en los últimos 12 meses son los de <b>${mx}</b> (${pct(vmx, 1, true)}); los que menos, los de ${mn} (${pct(vmn, 1, true)}). Todos los extranjeros: ${pct(t, 1, true)}.`,
    h_cbr_acc: (nom, v, mes, v0, a0, resta) => `Un hogar de ${nom} necesita <b>${fmt(v, 1)} años</b> de ingresos netos para comprar un piso de 94 m² (${mes}), frente a ${fmt(v0, 1)} en ${a0}${resta ? `. ${resta}` : ""}.`,
    h_cbr_acc_cap: (nom, pos, n, v, e, mx, vmx, mn, vmn) => `${nom} es la <b>${pos}.ª</b> capital de ${n} donde más cuesta comprar un piso: ${fmt(v, 1)} años de sueldo, frente a ${fmt(e, 1)} en España. La más cara es ${mx} (${fmt(vmx, 1)}) y la más barata, ${mn} (${fmt(vmn, 1)}).`,
    h_cbr_acc_cap_esp: (mx, vmx, mn, vmn, e) => `La capital donde más cuesta comprar un piso es <b>${mx}</b>: ${fmt(vmx, 1)} años de sueldo. La más barata, ${mn} (${fmt(vmn, 1)}). Media de España: ${fmt(e, 1)}.`,
    h_cbr_esf: (reg, v, e, mx, vmx, mes) => `En ${reg}, quien alquila destina al alquiler el <b>${pct(v, 1)}</b> de los ingresos del hogar (${mes})${e != null ? `; en España, el ${pct(e, 1)}` : ""}. A la cabeza, ${mx} (${pct(vmx, 1)}).`,
    h_cbr_lloguer: (q, reg, v, resta) => `${q}, el recibo del alquiler en ${reg} era un <b>${pct(v, 1)}</b> más caro que un año antes${resta ? `; ${resta}` : ""}.`,
    h_cbr_sal: (q, reg, v, e, pos, n, mx, vmx) => `${q}, el sueldo mediano en ${reg} había subido un <b>${pct(v, 1)}</b> en un año${e != null ? `, frente al ${pct(e, 1)} de España` : ""}.${pos ? ` Es la ${pos}.ª comunidad de ${n} donde más suben; a la cabeza, ${mx} (${pct(vmx, 1)}).` : ""}`,
    h_cbr_sal_grup: (reg, mx, vmx, mn, vmn) => `En ${reg}, el sueldo sube más <b>${mx}</b> (${pct(vmx, 1, true)}) y menos ${mn} (${pct(vmn, 1, true)}).`,
    qui: { "edat:1": "a los jóvenes de 16 a 29 años", "edat:2": "a quienes tienen de 30 a 49 años", "edat:3": "a quienes tienen de 50 a 64 años", "gen:M": "a las mujeres", "gen:V": "a los hombres", "pubpri:PRI": "en el sector privado", "pubpri:PUB": "en el sector público" },
    fx_tit: "Gasto con tarjeta y vivienda",
    fx_sub: "CaixaBank Research mide cada mes cómo cambia el gasto con tarjeta en los municipios de más de 35.000 habitantes y cuánto cuesta comprar o alquilar en las capitales.",
    fx_k_c: (m) => `Gasto en tiendas, ${m}`, fx_n_c: (a, r, rn) => `Media 12 meses: ${a}${r ? ` (${rn}: ${r})` : ""}`,
    fx_k_acc: "Años de sueldo para comprar un piso", fx_n_acc: (p, n, e) => `${p}.ª capital más cara de ${n}${e ? ` · España: ${e}` : ""}`,
    fx_k_esf: "Del sueldo, al alquiler", fx_n_esf: (r, rn) => (r ? `${rn}: ${r}` : ""),
    fx_k_rec: "Subida del recibo del alquiler", fx_n_rec: (m) => `Respecto a un año antes (${m})`,
    cbr_fx: ["Gasto con tarjeta en las tiendas", "Variación respecto al año anterior, media de tres meses (%)"],
    cbr_fxa: ["Años de sueldo para comprar un piso", "Años de ingresos netos del hogar mediano (piso de 94 m²)"],
    reg_cat: "Cataluña", reg_esp: "España",
  };
  const priv = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => /^(cbr_|font_cbr)/.test(k)));
  window.PG.textos(priv(ca), priv(es));
  const T = () => (LANG === "es" ? es : ca);
  const tp = (k, ...a) => { const v = T()[k]; return typeof v === "function" ? v(...a) : v; };
  const ccaa = (n) => (LANG === "ca" ? CA_CCAA[n] || n : n);
  window.PG.grup((g, c) => {
    if (!c) return null;
    if (c.startsWith("cbr:")) return GR[LANG][c.slice(4)] || null;
    if (c.startsWith("cbrs:")) return GR[LANG]["s:" + c.slice(5)] || null;
    if (c.startsWith("cbrc:")) return ccaa(c.slice(5));
    return null;
  });
  const esp = () => window.TERR && TERR.id === "esp";
  const reg = () => tp(esp() ? "reg_esp" : "reg_cat");
  const ult = (s) => (s && s.length ? s[s.length - 1] : null);
  const nomS = (sp, k) => (T()[sp.noms + "_noms"] || {})[k] || k;
  // «En la mitjana de setembre a novembre del 2026» / «En la media de septiembre a noviembre de 2026»
  const mesos3 = (e) => {
    const m = /^(\d{4})-(\d{2})$/.exec(e || ""); if (!m) return e;
    const M = LANG === "ca" ? ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"] : ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
    const a = M[(+m[2] + 9) % 12], b = M[+m[2] - 1];
    return LANG === "ca" ? `De ${a} a ${b} del ${m[1]}` : `De ${a} a ${b} de ${m[1]}`;
  };
  const mesTxt = (e) => window.PG.etiqueta(e).toLowerCase();
  const quanMes = (e) => {
    const m = /^(\d{4})-(\d{2})$/.exec(e || ""); if (!m) return e;
    const n = mesTxt(e).replace(/\s\d{4}$/, "");
    return LANG === "ca" ? `${/^[aeiou]/.test(n) ? "A l'" : "Al "}${n} del ${m[1]}` : `En ${n} de ${m[1]}`;
  };
  const extrems = (gs, k) => { const f = gs.filter((g) => g[k] != null); if (!f.length) return null; const s = [...f].sort((a, b) => b[k] - a[k]); return [s[0], s[s.length - 1]]; };
  const de = (n) => (/^[aeiouàèéíòóúAEIOUÀÈÉÍÒÓÚ]/.test(n) ? "d'" + n : "de " + n);
  const nomG = (g) => (g.c && g.c.startsWith("cbrc:") ? ccaa(g.c.slice(5)) : g.c && g.c.startsWith("cbr:") ? GR[LANG][g.c.slice(4)] || g.g : g.c && g.c.startsWith("cbrs:") ? GR[LANG]["s:" + g.c.slice(5)] || g.g : g.g);

  window.PG.titular((id, sp) => {
    if (!/^cbr_/.test(id)) return null;
    const S = sp.series || {}, gs = sp.grups || [];
    if (id === "cbr_cons") {
      const g = ult(S.gi); if (!g) return "";
      const resta = ["lle", "bcn", "tar", "cat", "esp"].filter((k) => ult(S[k])).map((k) => `${nomS(sp, k)}, ${pct(ult(S[k])[2], 1, true)}`).join("; ");
      return tp("h_cbr_cons", mesos3(g[1]), nomS(sp, "gi"), g[2], resta);
    }
    if (id === "cbr_munis") {
      const m = extrems(gs, "gi"); if (!m) return "";
      const r = gs.find((g) => g.c === (esp() ? "z:esp" : "z:cat"));
      return tp("h_cbr_munis", nomG(m[0]), m[0].gi, nomG(m[1]), m[1].gi, reg(), r ? r[esp() ? "esp" : "cat"] : null);
    }
    if (id === "cbr_canal") { const b = ult(S.gi), i = ult(S.cat), r = ult(S.esp); return b ? tp("h_cbr_canal", mesos3(b[1]), reg(), b[2], i && i[2], r && r[2]) : ""; }
    if (id === "cbr_sec") {
      const m = extrems(gs.filter((g) => g.g.startsWith("sec:")), "gi"), j = gs.find((g) => g.g === "edat:16_29"), v = gs.find((g) => g.g === "edat:65+");
      return m && j && v ? tp("h_cbr_sec", reg(), nomG(m[0]), m[0].gi, nomG(m[1]), m[1].gi, null, j.gi, null, v.gi) : "";
    }
    if (id === "cbr_tur") { const e = ult(S.gi), d = ult(S.cat); return e ? tp("h_cbr_tur", mesos3(e[1]), reg(), e[2], d && d[2]) : ""; }
    if (id === "cbr_tur_pais") { const m = extrems(gs, "gi"), t = gs.find((g) => g.c === "cbr:tot_ext"); return m ? tp("h_cbr_tur_pais", reg(), nomG(m[0]), m[0].gi, nomG(m[1]), m[1].gi, t && t.esp) : ""; }
    if (id === "cbr_acc") {
      const g = ult(S.gi), g0 = S.gi && S.gi[0]; if (!g) return "";
      const resta = ["bcn", "lle", "tar", "cat", "esp"].filter((k) => ult(S[k])).map((k) => `${nomS(sp, k)}: ${fmt(ult(S[k])[2], 1)}`).join("; ");
      return tp("h_cbr_acc", nomS(sp, "gi"), g[2], mesTxt(g[1]), g0[2], g0[1].slice(0, 4), resta);
    }
    if (id === "cbr_acc_cap") {
      const v = (g) => g.gi != null ? g.gi : g.cat != null ? g.cat : g.esp;
      const a = gs[0], z = gs[gs.length - 1], e = (sp.abs || {}).esp;
      if (!a) return "";
      if (!window.TERR) { const i = gs.findIndex((g) => g.ine === "17079"); if (i < 0) return ""; return tp("h_cbr_acc_cap", gs[i].g, i + 1, gs.length, v(gs[i]), e, a.g, v(a), z.g, v(z)); }
      return tp("h_cbr_acc_cap_esp", a.g, v(a), z.g, v(z), e);
    }
    if (id === "cbr_esf") {
      const k = esp() ? "esp" : "gi", r = esp() ? gs.find((g) => g.c === "z:esp") : gs.find((g) => g.gi != null);
      const e = gs.find((g) => g.c === "z:esp"), f = gs.filter((g) => !g.c || g.c !== "z:esp"), mx = f[0];
      if (!r || !mx) return "";
      return tp("h_cbr_esf", reg(), r[k], esp() ? null : e && e.esp, nomG(mx), mx.gi != null ? mx.gi : mx.cat, mesTxt(sp.mes));
    }
    if (id === "cbr_lloguer") {
      const g = ult(S.gi); if (!g) return "";
      const resta = ["bcn", "lle", "tar", "esp"].filter((k) => ult(S[k])).map((k) => `${nomS(sp, k)}, ${pct(ult(S[k])[2], 1, true)}`).join("; ");
      return tp("h_cbr_lloguer", quanMes(g[1]), nomS(sp, "gi"), g[2], resta);
    }
    if (id === "cbr_sal") {
      const g = ult(S.gi), e = ult(S.esp), a = sp.abs || {}; if (!g) return "";
      return tp("h_cbr_sal", quanMes(g[1]), reg(), g[2], e && e[2], esp() ? null : a.pos, a.n, ccaa(a.max || ""), a.vmax);
    }
    if (id === "cbr_sal_grup") { const m = extrems(gs.filter((g) => g.g !== "tot"), "gi"); return m ? tp("h_cbr_sal_grup", reg(), T().qui[m[0].g], m[0].gi, T().qui[m[1].g], m[1].gi) : ""; }
    if (id === "cbr_fx" || id === "cbr_fxa") return "";
    return "";
  });

  // Mitjana mòbil de tres mesos d'un diccionari {mes: valor} -> [[x, mes, v]]
  const mm3 = (o) => {
    const ks = Object.keys(o || {}).sort(), out = [];
    for (let i = 2; i < ks.length; i++) {
      const v = [o[ks[i - 2]], o[ks[i - 1]], o[ks[i]]];
      if (v.every((x) => x != null)) out.push([+ks[i].slice(0, 4) + (+ks[i].slice(5, 7) - 1) / 12, ks[i], Math.round(((v[0] + v[1] + v[2]) / 3) * 10) / 10]);
    }
    return out;
  };
  const serie = (o) => Object.keys(o || {}).sort().map((k) => [+k.slice(0, 4) + (+k.slice(5, 7) - 1) / 12, k, o[k]]);

  window.fitxaCaixabank = (cont, m) => {
    if (!cont) return;
    const o = m.cbr, X = D.cbr || {};
    if (!o || (!o.c && !o.acc && !o.esf)) { cont.innerHTML = ""; return; }
    const rn = reg();
    let tiles = "";
    if (o.c) {
      const ks = Object.keys(o.c).sort(), u = ks[ks.length - 1], ru = X.reg && X.reg[u];
      tiles += tile(tp("fx_k_c", mesTxt(u)), pct(o.c[u], 1, true), tp("fx_n_c", pct(o.c12, 1, true), X.reg12 != null ? pct(X.reg12, 1, true) : null, rn) + (ru != null ? ` · ${rn} ${mesTxt(u).replace(/\s\d{4}$/, "")}: ${pct(ru, 1, true)}` : ""));
    }
    if (o.acc) {
      const ks = Object.keys(o.acc).sort(), u = ks[ks.length - 1];
      tiles += tile(tp("fx_k_acc"), fmt(o.acc[u], 1), o.acc_pos ? tp("fx_n_acc", o.acc_pos[0], o.acc_pos[1], X.acc_esp != null ? fmt(X.acc_esp, 1) : null) : "");
    }
    if (o.esf) {
      const ks = Object.keys(o.esf).sort(), u = ks[ks.length - 1];
      tiles += tile(tp("fx_k_esf"), pct(o.esf[u], 1), tp("fx_n_esf", !esp() && X.esf_cat != null ? pct(X.esf_cat, 1) : X.esf_esp != null ? pct(X.esf_esp, 1) : null, esp() ? tp("reg_esp") : rn));
    }
    if (o.rec) {
      const ks = Object.keys(o.rec).sort(), u = ks[ks.length - 1];
      tiles += tile(tp("fx_k_rec"), pct(o.rec[u], 1, true), tp("fx_n_rec", mesTxt(u)));
    }
    cont.innerHTML = `<section class="tb fx-cbr"><h3 class="ajt-tit">${tp("fx_tit")}</h3>
      <p class="tb-sub">${tp("fx_sub")}</p>
      <div class="xifres">${tiles}</div>
      <div class="pg-graella cbr-fx-g"></div></section>`;
    const P = {}, ids = [];
    const nn = (gi) => ({ cbr_fx_noms: { gi, cat: rn } });
    if (o.c) {
      P.cbr_fx = { tipus: "linia", u: "%", dec: 1, zero: false, noms: "cbr_fx", series: { gi: mm3(o.c), ...(X.reg ? { cat: mm3(X.reg) } : {}) } };
      ids.push("cbr_fx");
    }
    if (o.acc) {
      P.cbr_fxa = { tipus: "linia", u: "", dec: 1, zero: false, noms: "cbr_fx", series: { gi: serie(o.acc), ...(X.acc_reg ? { cat: serie(X.acc_reg) } : {}) } };
      ids.push("cbr_fxa");
    }
    window.PG.textos(nn(m.nom), nn(m.nom));
    window.PG.pintaGrafics(cont.querySelector(".cbr-fx-g"), P, ids, () => "font_cbr");
  };
})();
