"use strict";
/* Web de España (TERR.id === "esp"): repaso de la ficha municipal después de pintarla.
   Los bloques vienen de Girona en xifres y comparan con «la provincia» (que en España es el conjunto de España:
   construir_web pone gi := esp) y con Cataluña. Aquí:
   - «Cataluña» desaparece de tablas, notas y gráficos en los municipios de fuera de Cataluña;
   - «Provincia» se quita donde ya está «España» (mismo dato) y, si no está, pasa a llamarse «España»;
   - los bloques con fuentes de la Generalitat (o de otros organismos catalanes) van al final de la ficha
     en los municipios de fuera de Cataluña.
   Los bloques con la provincia de verdad del municipio (nivel de estudios, .fx-est) se dejan como están. */
(function () {
  if (!window.TERR || TERR.id !== "esp") return;
  const CAT = ["08", "17", "25", "43"];
  const esCat = (s) => /^\s*Catalu(nya|ña)\s*$/i.test(s || "");
  const esProv = (s) => /^\s*Prov[ií]ncia\s*$/i.test(s || "");
  const esEsp = (s) => /^\s*Espa(nya|ña)\s*$/i.test(s || "");
  const ESP = () => (LANG === "es" ? "España" : "Espanya");
  const PROVREAL = ".fx-est";
  // Organismos catalanes en la línea de fuentes de un bloque
  const FONT_CAT = /Generalitat|Idescat|Catalu(nya|ña)|Xifra|Diputació|ICAEN|CatSalut|Departament|Mossos|Bombers|Agència (Catalana|Tributària de Catalunya)|Servei Català|Meteocat|Incasòl|Agents Rurals|ATM|Consorci|Diputación de Girona/;
  let munCat = true;

  // Series de los gráficos de línea (app.js llama a esto antes de dibujar en la ficha)
  window.fitxaSeriesEsp = (cont, series) => {
    if (!cont || !cont.closest || !cont.closest("#fitxa") || cont.closest(PROVREAL)) return series;
    // El municipio abierto (app.js lo guarda en «seleccionat» antes de pintar)
    if (typeof seleccionat !== "undefined" && seleccionat) munCat = CAT.includes(String(seleccionat).slice(0, 2));
    let s = series.filter((x) => munCat || !esCat(x.nom));
    const hiHaEsp = s.some((x) => esEsp(x.nom));
    s = s.flatMap((x) => (esProv(x.nom) ? (hiHaEsp ? [] : [{ ...x, nom: ESP() }]) : [x]));
    return s;
  };

  // Columnas de las tablas: se quita la de Cataluña (fuera de Cataluña) y la de Provincia si ya está España
  function taula(t) {
    const caps = [...t.querySelectorAll("thead th")];
    if (!caps.length) return;
    const nom = (th) => th.textContent;
    const hiHaEsp = caps.some((th) => esEsp(nom(th)));
    const fora = [];
    caps.forEach((th, i) => {
      if (esCat(nom(th)) && !munCat) fora.push(i);
      else if (esProv(nom(th))) { if (hiHaEsp) fora.push(i); else th.textContent = ESP(); }
    });
    if (!fora.length) return;
    t.querySelectorAll("tr").forEach((tr) => {
      const cs = [...tr.children];
      fora.forEach((i) => { if (cs[i]) cs[i].remove(); });
    });
  }

  // Notas de las cifras: «Provincia: x» es España; «Cataluña: x» sobra fuera de Cataluña; «España: –» no dice nada
  function nota(p) {
    let h = p.innerHTML;
    if (!munCat) h = h.replace(/[;,·]?\s*Catalu(nya|ña)[: ]\s*[^;,·)]*/g, "");
    h = h.replace(/\bProv[ií]ncia:/g, `${ESP()}:`).replace(/[.;,·]?\s*Espa(nya|ña):\s*–/g, "");
    if (h !== p.innerHTML) p.innerHTML = h;
  }
  // Etiquetas sueltas de las barras («45,7 % · Provincia 60,3 %»)
  function textos(arrel) {
    const w = document.createTreeWalker(arrel, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      if (n.parentElement && n.parentElement.closest(PROVREAL)) continue;
      const v = n.nodeValue.replace(/\bProv[ií]ncia (?=[-−+]?\d)/g, `${ESP()} `);
      if (v !== n.nodeValue) n.nodeValue = v;
    }
  }

  window.netejaFitxaEsp = (f, m) => {
    munCat = CAT.includes(String(m.ine).slice(0, 2));
    const fora = (el) => !el.closest(PROVREAL);
    f.querySelectorAll(".tb-taula table, table.tb").forEach((t) => { if (fora(t)) taula(t); });
    f.querySelectorAll(".xifra .nota").forEach((p) => { if (fora(p)) nota(p); });
    textos(f);
    if (munCat) return;
    // Bloques con fuentes catalanas, al final (antes del ayuntamiento y de la lista de todos los indicadores)
    const fi = f.querySelector(".fitxa-ind");
    if (!fi) return;
    // Cada bloque es una <section> hija de uno de los contenedores de la ficha (.fitxa-extra, .fitxa-tur...)
    const blocs = [...f.children].filter((c) => /^fitxa-/.test(c.className) && c !== fi).flatMap((c) => [...c.querySelectorAll(":scope > section")]);
    blocs.forEach((s) => {
      const ft = s.querySelector(".fb-font");
      if (ft && FONT_CAT.test(ft.textContent)) fi.parentNode.insertBefore(s, fi);
    });
  };
})();
