"use strict";
/* Cintillo «Últimes dades»: los últimos datos que han cambiado de verdad (D.novetats, de data/novetats.json, que
   escribe scripts/novetats.py en cada actualización). Cada aviso dice qué fuente, cuándo y qué hay de nuevo
   (el mes, trimestre o año que acaba de entrar, datos nuevos o registros nuevos) y lleva a su sección.
   Una fuente nueva sin nombre aquí sale con su identificador: añadirla a NOMS. */
(function () {
  // fuente → [catalán, castellano, sección]
  const NOMS = {
    conjuntura: ["Atur i contractes (SEPE)", "Paro y contratos (SEPE)", "s-tre"],
    afiliacio: ["Afiliació a la Seguretat Social", "Afiliación a la Seguridad Social", "s-tre"],
    afiliats_ss: ["Afiliats per municipi (Seguretat Social)", "Afiliados por municipio (Seguridad Social)", "s-tre"],
    xifra_treball: ["Mercat de treball (Xifra)", "Mercado de trabajo (Xifra)", "s-tre"],
    xifra: ["Xifra, Diputació de Girona", "Xifra, Diputació de Girona", "s-mapa"],
    xifra_municipal: ["Dades municipals (Xifra)", "Datos municipales (Xifra)", "s-mapa"],
    aena: ["Passatgers de l'aeroport (Aena)", "Pasajeros del aeropuerto (Aena)", "s-conj"],
    dgt: ["Matriculacions (DGT)", "Matriculaciones (DGT)", "s-conj"],
    transferencias: ["Cotxes de segona mà (DGT)", "Coches de segunda mano (DGT)", "s-conj"],
    imv: ["Ingrés Mínim Vital", "Ingreso Mínimo Vital", "s-soc"],
    pensions: ["Pensions (Seguretat Social)", "Pensiones (Seguridad Social)", "s-prov"],
    banca: ["Crèdits, dipòsits i euríbor", "Créditos, depósitos y euríbor", "s-prov"],
    oficines_banc: ["Oficines bancàries per municipi (Banc d'Espanya)", "Oficinas bancarias por municipio (Banco de España)", "s-mapa"],
    colegiats: ["Metges i infermers col·legiats", "Médicos y enfermeros colegiados", "s-mapa"],
    rcp: ["Empleats públics, Guardia Civil i Policia Nacional", "Empleados públicos, Guardia Civil y Policía Nacional", "s-mapa"],
    sidamun: ["Temps a l'hospital i serveis (SIDAMUN)", "Tiempo al hospital y servicios (SIDAMUN)", "s-mapa"],
    llistes_espera: ["Llistes d'espera", "Listas de espera", "s-salut"],
    salut: ["Salut: receptes, infeccions i CAP", "Salud: recetas, infecciones y CAP", "s-salut"],
    hospitals: ["Hospitals", "Hospitales", "s-salut"],
    policia: ["Delictes (Mossos)", "Delitos (Mossos)", "s-mapa"],
    interior: ["Balanç de criminalitat (Interior)", "Balance de criminalidad (Interior)", "s-mapa"],
    cgpj: ["Justícia (CGPJ)", "Justicia (CGPJ)", "s-mapa"],
    condemnats: ["Condemnats per nacionalitat (INE)", "Condenados por nacionalidad (INE)", "s-prov"],
    emergencies: ["Bombers i incendis", "Bomberos e incendios", "s-amb"],
    demografia: ["Naixements i defuncions", "Nacimientos y defunciones", "s-dem"],
    comparativa: ["Catalunya davant d'Espanya", "Cataluña frente a España", "s-prov"],
    turisme: ["Turisme (INE)", "Turismo (INE)", "s-tur"],
    generalitat: ["Lloguers i habitatge (Generalitat)", "Alquileres y vivienda (Generalitat)", "s-mapa"],
    habitatge: ["Habitatge (Generalitat)", "Vivienda (Generalitat)", "s-mapa"],
    compravendes: ["Compravendes per municipi", "Compraventas por municipio", "s-mapa"],
    mitma: ["Compravendes i preu (Ministeri)", "Compraventas y precio (Ministerio)", "s-mapa"],
    catastro: ["Edificis (Cadastre)", "Edificios (Catastro)", "s-mapa"],
    cadastre: ["Estadístiques del Cadastre", "Estadísticas del Catastro", "s-mapa"],
    ine: ["Renda de les llars (INE)", "Renta de los hogares (INE)", "s-mapa"],
    ine_cens: ["Cens, lloguer i migracions (INE)", "Censo, alquiler y migraciones (INE)", "s-mapa"],
    estudis_cens: ["Nivell d'estudis (INE)", "Nivel de estudios (INE)", "s-mapa"],
    padro: ["Padró i empreses (INE)", "Padrón y empresas (INE)", "s-mapa"],
    nacionalitat: ["Població per nacionalitat", "Población por nacionalidad", "s-mapa"],
    emex: ["El municipi en xifres (Idescat)", "El municipi en xifres (Idescat)", "s-mapa"],
    aeat: ["IRPF per municipi (AEAT)", "IRPF por municipio (AEAT)", "s-mapa"],
    anuari_aeat: ["Anuari de l'AEAT: IRPF, salaris i pensions", "Anuario de la AEAT: IRPF, salarios y pensiones", "s-prov"],
    aeat_vivienda: ["Lloguer declarat a l'IRPF", "Alquiler declarado en el IRPF", "s-mapa"],
    tributs: ["Impostos municipals", "Impuestos municipales", "s-mapa"],
    pressupostos: ["Pressupostos municipals", "Presupuestos municipales", "s-mapa"],
    liquidacions: ["Taxes municipals (Hisenda)", "Tasas municipales (Hacienda)", "s-mapa"],
    aigua: ["Preu de l'aigua (ACA)", "Precio del agua (ACA)", "s-amb"],
    aigua_bany: ["Aigües de bany", "Aguas de baño", "s-amb"],
    medi_ambient: ["Aire, clima i embassaments", "Aire, clima y embalses", "s-amb"],
    zqa: ["Zones de qualitat de l'aire", "Zonas de calidad del aire", "s-amb"],
    inundacio: ["Zones inundables", "Zonas inundables", "s-amb"],
    risc_incendi: ["Risc d'incendi forestal", "Riesgo de incendio forestal", "s-amb"],
    soroll: ["Mapes de soroll", "Mapas de ruido", "s-amb"],
    gbif: ["Plantes (GBIF)", "Plantas (GBIF)", "s-amb"],
    insolacio: ["Hores de sol (Meteocat)", "Horas de sol (Meteocat)", "s-ene"],
    energia: ["Energia i connectivitat", "Energía y conectividad", "s-ene"],
    carburants: ["Preu dels carburants", "Precio de los carburantes", "s-ene"],
    diners_publics: ["Subvencions i contractes públics", "Subvenciones y contratos públicos", "s-dp"],
    placsp: ["Licitacions públiques", "Licitaciones públicas", "s-dp"],
    subastes: ["Subhastes (BOE)", "Subastas (BOE)", "s-dp"],
    antifrau: ["Baròmetre de la corrupció", "Barómetro de la corrupción", "s-dp"],
    social: ["Serveis socials i dependència", "Servicios sociales y dependencia", "s-soc"],
    culte: ["Centres de culte", "Centros de culto", "s-soc"],
    cultura: ["Cultura i agenda", "Cultura y agenda", "s-mapa"],
    educacio: ["Educació", "Educación", "s-mapa"],
    centres_es: ["Centres educatius (Ministeri)", "Centros educativos (Ministerio)", "s-mapa"],
    universitaris: ["Universitaris", "Universitarios", "s-mapa"],
    comerc: ["Comerç", "Comercio", "s-mapa"],
    exportacions: ["Exportacions (Duanes)", "Exportaciones (Aduanas)", "s-exp"],
    transit: ["Accidents de trànsit", "Accidentes de tráfico", "s-mapa"],
    vehicles: ["Parc de vehicles (DGT)", "Parque de vehículos (DGT)", "s-mapa"],
    eleccions: ["Eleccions", "Elecciones", "s-mapa"],
    mapaelectoral: ["Eleccions històriques", "Elecciones históricas", "s-mapa"],
    notariado: ["Notaries", "Notarías", "s-not"],
    urbans: ["Indicadors urbans (INE)", "Indicadores urbanos (INE)", "s-urb"],
    eurostat: ["Regions europees (Eurostat)", "Regiones europeas (Eurostat)", "s-eu"],
    provincia: ["Sèries de la província (INE)", "Series de la provincia (INE)", "s-prov"],
    sinistralitat: ["Accidents de treball", "Accidentes de trabajo", "s-tre"],
    emq: ["Mobilitat quotidiana", "Movilidad cotidiana", "s-mob"],
    mortalitat: ["Anàlisi de la mortalitat", "Análisis de la mortalidad", "s-dem"],
    esca: ["Enquesta de salut (ESCA)", "Encuesta de salud (ESCA)", "s-salut"],
    sem: ["Emergències mèdiques (SEM)", "Emergencias médicas (SEM)", "s-salut"],
    pimec: ["Anuari de la pime (PIMEC)", "Anuario de la pyme (PIMEC)", "s-prov"],
    referencies: ["Valors de Catalunya i Espanya", "Valores de Cataluña y España", "s-mapa"],
  };
  const MESOS = {
    ca: ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"],
    es: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
  };
  const TX = {
    ca: { et: "Últimes dades", nou: "Dades noves", reg: (n) => `${n} registres nous`, de: (p) => `Dades ${p}`, fins: (p) => `fins ${p}` },
    es: { et: "Últimos datos", nou: "Datos nuevos", reg: (n) => `${n} registros nuevos`, de: (p) => `Datos ${p}`, fins: (p) => `hasta ${p}` },
  };
  const ca = () => LANG === "ca";
  const n0 = (n) => n.toLocaleString(ca() ? "ca-ES" : "es-ES");

  // '2026-11' → «de novembre de 2026» / «d'octubre de 2026»; '2026' → «del 2026»; '2026-T3' → «del 3r trimestre de 2026»
  function periode(p, fins) {
    const a = p.slice(0, 4);
    if (p.length === 4) return ca() ? (fins ? `al ${a}` : `del ${a}`) : (fins ? a : `de ${a}`);
    if (p.includes("-T")) {
      const q = p.slice(-1);
      return ca() ? `${fins ? "al" : "del"} ${q}${["r", "n", "r", "t"][q - 1]} trimestre de ${a}` : `${fins ? "el" : "del"} ${q}.º trimestre de ${a}`;
    }
    const m = MESOS[LANG][+p.slice(5, 7) - 1];
    if (p.length === 7) {
      if (ca()) return fins ? `a ${m} de ${a}` : (/^[aeiou]/.test(m) ? `d'${m} de ${a}` : `de ${m} de ${a}`);
      return `${fins ? "" : "de "}${m} de ${a}`.trim();
    }
    const d = +p.slice(8, 10);
    return ca() ? `${fins ? "al" : "del"} ${d} ${/^[aeiou]/.test(m) ? "d'" : "de "}${m}` : `${fins ? "el" : "del"} ${d} de ${m}`;
  }

  function que(f) {
    const tx = TX[LANG];
    if (f.tipus === "periode" && f.p) return tx.de(periode(f.p, false));
    if (f.tipus === "nou") return f.p ? `${tx.nou} ${tx.fins(periode(f.p, true))}` : tx.nou;
    return f.files ? `+${tx.reg(n0(f.files))}` : tx.nou;
  }

  function dia(d) {
    const x = new Date(d);
    return x.toLocaleDateString(ca() ? "ca-ES" : "es-ES", { day: "numeric", month: "short" }).replace(/\.$/, "").replace(/ de /, " ");
  }

  function pinta() {
    const caixa = document.getElementById("novetats");
    if (!caixa || typeof D === "undefined" || !D) return;
    const fets = (D.novetats || []).filter((f) => f && f.font);
    if (!fets.length) { caixa.hidden = true; return; }
    caixa.hidden = false;
    caixa.querySelector(".nv-et").textContent = TX[LANG].et;
    caixa.querySelector(".nv-pausa").setAttribute("aria-label", ca() ? "Atura la cinta" : "Detén la cinta");
    const items = fets.map((f) => {
      const n = NOMS[f.font] || [f.font, f.font, "s-totes-fonts"];
      const sec = document.getElementById(n[2]);
      const href = "#" + (sec && !sec.hidden ? n[2] : "s-totes-fonts");
      const a = document.createElement("a");
      a.className = "nv-item";
      a.href = href;
      const dd = document.createElement("time");
      dd.className = "nv-dia";
      dd.dateTime = f.d;
      dd.textContent = dia(f.d);
      const nom = document.createElement("strong");
      nom.textContent = n[ca() ? 0 : 1];
      const q = document.createElement("span");
      q.className = "nv-que";
      q.textContent = que(f);
      a.append(dd, nom, q);
      const li = document.createElement("li");
      li.appendChild(a);
      return li;
    });
    const ul = caixa.querySelector(".nv-llista");
    ul.replaceChildren(...items);
    // Cinta que corre: se duplica la lista para que el bucle no tenga salto
    const pista = caixa.querySelector(".nv-pista");
    pista.querySelectorAll(".nv-llista.copia").forEach((x) => x.remove());
    const copia = ul.cloneNode(true);
    copia.classList.add("copia");
    copia.setAttribute("aria-hidden", "true");
    copia.querySelectorAll("a").forEach((a) => a.setAttribute("tabindex", "-1"));
    pista.appendChild(copia);
    // Velocidad constante (unos 60 px/s) sea cual sea la longitud
    requestAnimationFrame(() => { pista.style.setProperty("--nv-dur", Math.max(30, ul.scrollWidth / 60) + "s"); });
  }

  const boto = document.querySelector("#novetats .nv-pausa");
  if (boto) boto.addEventListener("click", () => {
    const c = document.getElementById("novetats");
    const p = c.classList.toggle("aturat");
    boto.setAttribute("aria-pressed", String(p));
  });

  window.pintaNovetats = pinta;
})();
