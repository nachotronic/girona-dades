"use strict";
/* Comparador: dos municipios cara a cara en todos los indicadores del mapa.
   Sección #s-cmp. Los valores salen de window.mapaDadesMun (mapa.js), los mismos que la ficha.
   Entradas: menú, botón «Compara» de la ficha, enlace #compara=INE1,INE2 y el buscador (botones [data-cmp]).
   Funciona igual en Girona, Cataluña y España (D.lazy: se bajan los dos municipios antes de pintar). */

(function () {
  const TX = {
    ca: {
      sobre: "Compara", h: "Dos municipis, cara a cara", lead: "Tria dos municipis i mira'ls costat a costat en totes les dades del web: on guanya cadascun, on s'assemblen i en què són més diferents.",
      mun_a: "Municipi 1", mun_b: "Municipi 2", ph: "Escriu un municipi", gira: "Intercanvia", vs: "vs",
      fitxa: "Fitxa", carregant: "Carregant les dades…", cap_dada: "Cap dada en comú.",
      cara: "Cara a cara", separa: "El que més els separa", separa_sub: "Indicadors en què un és dels primers i l'altre dels últims.",
      tots: "Tots els temes", temes: "Salta a un tema", hab: "hab.",
      pos: (p, n) => `${p}a de ${n}`, ref: "Ref.", sense: "sense dada", compartit: "mateixa àrea",
      escala: "Barra: del valor més baix al més alt dels municipis.", n_ind: (n) => `${n} indicadors amb dades dels dos municipis.`,
      enllac: "Copia l'enllaç", copiat: "Enllaç copiat",
      mes: (a, b, x) => `${a} en té ${x} que ${b}`,
    },
    es: {
      sobre: "Compara", h: "Dos municipios, cara a cara", lead: "Elige dos municipios y míralos lado a lado en todos los datos de la web: dónde gana cada uno, en qué se parecen y en qué son más distintos.",
      mun_a: "Municipio 1", mun_b: "Municipio 2", ph: "Escribe un municipio", gira: "Intercambiar", vs: "vs",
      fitxa: "Ficha", carregant: "Cargando los datos…", cap_dada: "Ningún dato en común.",
      cara: "Cara a cara", separa: "Lo que más los separa", separa_sub: "Indicadores en los que uno está entre los primeros y el otro entre los últimos.",
      tots: "Todos los temas", temes: "Salta a un tema", hab: "hab.",
      pos: (p, n) => `${p}.º de ${n}`, ref: "Ref.", sense: "sin dato", compartit: "misma área",
      escala: "Barra: del valor más bajo al más alto de los municipios.", n_ind: (n) => `${n} indicadores con datos de los dos municipios.`,
      enllac: "Copia el enlace", copiat: "Enlace copiado",
      mes: (a, b, x) => `${a} tiene ${x} que ${b}`,
    },
  };
  if (window.TERR && TERR.compara) ["ca", "es"].forEach((l) => Object.assign(TX[l], TERR.compara[l] || {}));
  const tx = (k, ...a) => { const v = TX[LANG][k]; return typeof v === "function" ? v(...a) : v; };
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const norm = (s) => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[’']/g, " ").replace(/[^a-z0-9ñç ]/g, " ").replace(/\s+/g, " ").trim();

  const sec = document.getElementById("s-cmp");
  if (!sec) return;
  const cos = sec.querySelector(".cmp-cos");
  let A = null, B = null, visible = false, torn = 0, muntat = false;
  const mun = (ine) => (D && D.municipios ? D.municipios.find((x) => x.ine === ine) : null);
  // En España hay nombres repetidos: se añade la provincia
  let repetits = null;
  const nomM = (m) => {
    if (!repetits) { const c = {}; D.municipios.forEach((x) => { c[x.nom] = (c[x.nom] || 0) + 1; }); repetits = c; }
    return repetits[m.nom] > 1 && m.comarca ? `${m.nom} (${m.comarca})` : m.nom;
  };
  const perDefecte = () => {
    const l = [...D.municipios].sort((x, y) => (y.poblacion || 0) - (x.poblacion || 0));
    return [l[0] && l[0].ine, l[1] && l[1].ine];
  };

  // ---------------------------------------------------------------- Selectores
  function selector(cls, et) {
    return `<div class="cmp-camp ${cls}"><label><span class="cmp-et"><i></i>${et}</span>
      <input type="search" autocomplete="off" spellcheck="false" placeholder="${esc(tx("ph"))}" role="combobox" aria-autocomplete="list" aria-expanded="false"></label>
      <ul class="cmp-llista" role="listbox" hidden></ul></div>`;
  }
  function munta() {
    cos.innerHTML = `<div class="cmp-tria">${selector("cmp-a", tx("mun_a"))}<button type="button" class="cmp-gira" title="${esc(tx("gira"))}" aria-label="${esc(tx("gira"))}">⇄</button>${selector("cmp-b", tx("mun_b"))}</div><div class="cmp-res" aria-live="polite"></div>`;
    [["cmp-a", 0], ["cmp-b", 1]].forEach(([cls, k]) => connecta(cos.querySelector(`.${cls}`), k));
    cos.querySelector(".cmp-gira").addEventListener("click", () => { [A, B] = [B, A]; actualitza(); });
    muntat = true;
  }
  function connecta(camp, k) {
    const inp = camp.querySelector("input"), ul = camp.querySelector("ul");
    let llista = [], act = -1;
    const tanca = () => { ul.hidden = true; inp.setAttribute("aria-expanded", "false"); act = -1; };
    const tria = (m) => { if (k === 0) A = m.ine; else B = m.ine; tanca(); inp.blur(); actualitza(); };
    const mostra = () => {
      const q = norm(inp.value);
      if (!q) { tanca(); return; }
      const res = [];
      D.municipios.forEach((m) => {
        const n = norm(m.nom);
        const p = n.startsWith(q) ? 0 : n.split(" ").some((w) => w.startsWith(q)) ? 1 : n.includes(q) ? 2 : -1;
        if (p >= 0) res.push([p, m]);
      });
      llista = res.sort((x, y) => x[0] - y[0] || (y[1].poblacion || 0) - (x[1].poblacion || 0)).slice(0, 8).map((x) => x[1]);
      act = llista.length ? 0 : -1;
      ul.innerHTML = llista.map((m, j) => `<li role="option" data-j="${j}" aria-selected="${j === act}"><b>${esc(m.nom)}</b><small>${esc(m.comarca || "")} · ${fmt(m.poblacion)} ${tx("hab")}</small></li>`).join("");
      ul.hidden = !llista.length; inp.setAttribute("aria-expanded", String(!ul.hidden));
    };
    inp.addEventListener("input", mostra);
    inp.addEventListener("focus", () => { inp.select(); });
    inp.addEventListener("keydown", (e) => {
      if (ul.hidden) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault(); act = (act + (e.key === "ArrowDown" ? 1 : -1) + llista.length) % llista.length;
        ul.querySelectorAll("li").forEach((li, j) => li.setAttribute("aria-selected", String(j === act)));
      } else if (e.key === "Enter") { e.preventDefault(); if (llista[act]) tria(llista[act]); } else if (e.key === "Escape") tanca();
    });
    inp.addEventListener("blur", () => setTimeout(() => { tanca(); posaNoms(); }, 150));
    ul.addEventListener("mousedown", (e) => { const li = e.target.closest("li"); if (li) { e.preventDefault(); tria(llista[+li.dataset.j]); } });
  }
  function posaNoms() {
    if (!muntat) return;
    const [ia, ib] = cos.querySelectorAll(".cmp-tria input");
    const ma = mun(A), mb = mun(B);
    if (document.activeElement !== ia) ia.value = ma ? nomM(ma) : "";
    if (document.activeElement !== ib) ib.value = mb ? nomM(mb) : "";
  }

  // ---------------------------------------------------------------- Dades
  // Indicadores de tasa (no recuentos), para «lo que más los separa»: los recuentos solo dicen cuál es más grande
  const TAXA = /%|‰|€|\bper\b|\bpor\b|mitj|medi|índex|índice|edat|edad|taxa|tasa|densitat|densidad|ràtio|ratio|anys|años|minuts|minutos|hores|horas|temperatura|graus|grados|m²|kwh|µg|dies|días/i;
  function fusiona(dA, dB) {
    const out = [];
    dA.temes.forEach(({ tema }, k) => {
      const fa = dA.temes[k].files, fb = dB.temes[k].files;
      const ib = new Map(fb.map((r) => [r.i.id, r]));
      const ia = new Map(fa.map((r) => [r.i.id, r]));
      const ids = [...new Set([...fa.map((r) => r.i.id), ...fb.map((r) => r.i.id)])];
      const ordre = window.mapaApi.IND.filter((i) => ids.includes(i.id));
      const files = ordre.map((i) => ({ i, a: ia.get(i.id) || null, b: ib.get(i.id) || null }));
      if (files.length) out.push({ tema, files });
    });
    return out;
  }
  function diferencies(temes) {
    const vist = new Set(), l = [];
    temes.forEach(({ files }) => files.forEach((f) => {
      const { i, a, b } = f;
      if (!a || !b || !i.v || a.nv < 20 || b.nv < 20) return;
      if (!TAXA.test(i.es[1] || "") && !TAXA.test(i.ca[1] || "")) return;
      if (/variaci|var\b/i.test(i.es[1] || "")) return;
      const clau = i.es[0];
      if (vist.has(clau)) return;
      const pa = (a.pos - 1) / Math.max(1, a.nv - 1), pb = (b.pos - 1) / Math.max(1, b.nv - 1);
      const d = Math.abs(pa - pb);
      if (d < 0.5 || a.v === b.v) return;
      vist.add(clau);
      l.push({ ...f, d });
    }));
    return l.sort((x, y) => y.d - x.d).slice(0, 8);
  }

  // ---------------------------------------------------------------- Pintar
  function fila(f, ma, mb) {
    const { i } = f, a = f.a, b = f.b, r = a || b;
    const mn = Math.min(...[a, b].filter(Boolean).map((x) => x.mn)), mx = Math.max(...[a, b].filter(Boolean).map((x) => x.mx));
    const X = (x) => (mx > mn ? 3 + ((x - mn) / (mx - mn)) * 94 : 50);
    const va = a ? a.v : null, vb = b ? b.v : null, gi = r.gi;
    const marca = (x, cls, tit) => (x != null && isFinite(x) ? `<i class="${cls}" style="left:${X(x).toFixed(1)}%" title="${esc(tit)}: ${esc(i.f(x))}"></i>` : "");
    const tram = va != null && vb != null ? `<s style="left:${X(Math.min(va, vb)).toFixed(1)}%;width:${(X(Math.max(va, vb)) - X(Math.min(va, vb))).toFixed(1)}%"></s>` : "";
    const gran = va != null && vb != null && va !== vb ? (va > vb ? "a" : "b") : "";
    const pos = (x) => (x && i.v ? `<small>${tx("pos", x.pos, x.nv)}</small>` : x && x.area ? `<small>${esc(x.area)}</small>` : "");
    const val = (x, k) => `<span class="cmp-v cmp-v${k}${gran === k ? " cmp-gran" : ""}">${x ? esc(i.f(x.v)) : `<em>${tx("sense")}</em>`}${pos(x)}</span>`;
    const compartit = !i.v && a && b && a.areaId === b.areaId;
    return `<div class="cmp-fila"><span class="cmp-nom">${esc(window.mapaApi.nomInd(i, true))}<small>${esc(i[LANG][1])}${compartit ? ` · ${tx("compartit")}` : ""}</small></span>
      ${val(a, "a")}<span class="cmp-strip" aria-hidden="true"><b></b>${tram}${marca(gi, "m-gi", t("ref_gi"))}${marca(va, "cmp-pa", ma.nom)}${marca(vb, "cmp-pb", mb.nom)}</span>${val(b, "b")}
      <span class="cmp-r" data-et="${esc(t("ref_gi_curt"))}">${gi != null ? esc(i.f(gi)) : "–"}</span></div>`;
  }
  const capFiles = (ma, mb) => `<div class="cmp-fila cmp-capf"><span></span><span class="cmp-v cmp-va"><i class="cmp-q cmp-qa"></i>${esc(ma.nom)}</span><span></span><span class="cmp-v cmp-vb"><i class="cmp-q cmp-qb"></i>${esc(mb.nom)}</span><span class="cmp-r">${esc(t("ref_gi_curt"))}</span></div>`;

  function caraACara(ma, mb, temes) {
    const tots = new Map(); temes.forEach(({ files }) => files.forEach((f) => tots.set(f.i.id, f)));
    const tria = (...ids) => ids.map((id) => tots.get(id)).find((f) => f && f.a && f.b);
    const llista = [tria("pob"), tria("renda", "aeat_bruta"), tria("lloguer", "av_alq", "cj_vt"), tria("cj_atur", "atur"), tria("edat", "majors65"), tria("estrangers"), tria("hut", "av_m2")].filter(Boolean);
    if (!llista.length) return "";
    return `<div class="cmp-cara">${llista.map(({ i, a, b }) => {
      const mx = Math.max(Math.abs(a.v), Math.abs(b.v)) || 1;
      const w = (v) => ((Math.abs(v) / mx) * 100).toFixed(1);
      return `<div class="cmp-duel"><span class="cmp-dv cmp-dva${a.v > b.v ? " cmp-gran" : ""}">${esc(i.f(a.v))}</span>
        <span class="cmp-dn">${esc(window.mapaApi.nomInd(i, true))}</span>
        <span class="cmp-dv cmp-dvb${b.v > a.v ? " cmp-gran" : ""}">${esc(i.f(b.v))}</span>
        <span class="cmp-db cmp-dba"><b style="width:${w(a.v)}%"></b></span><span class="cmp-db cmp-dbb"><b style="width:${w(b.v)}%"></b></span></div>`;
    }).join("")}</div>`;
  }

  async function pinta() {
    if (!muntat) munta();
    posaNoms();
    const res = cos.querySelector(".cmp-res");
    const ma = mun(A), mb = mun(B);
    if (!ma || !mb || !window.mapaDadesMun) { res.innerHTML = ""; return; }
    const meu = ++torn;
    if (!res.innerHTML) res.innerHTML = `<p class="cmp-carrega">${tx("carregant")}</p>`;
    res.classList.add("cmp-esperant");
    if (D.lazy && window.carregaMun) await Promise.all([window.carregaMun(ma.ine), window.carregaMun(mb.ine)]);
    if (!window.mapaApi.mapa && window.mapaLlest) await window.mapaLlest;
    const [dA, dB] = await Promise.all([window.mapaDadesMun(ma), window.mapaDadesMun(mb)]);
    if (meu !== torn) return;
    res.classList.remove("cmp-esperant");
    if (!dA || !dB) { res.innerHTML = `<p class="cmp-carrega">${tx("carregant")}</p>`; setTimeout(() => { if (meu === torn) pinta(); }, 800); return; }
    const temes = fusiona(dA, dB);
    const nAmb = temes.reduce((s, x) => s + x.files.filter((f) => f.a && f.b).length, 0);
    const difs = diferencies(temes);
    const capMun = (m, k) => `<div class="cmp-mun cmp-m${k}"><h3>${esc(m.nom)}</h3><p>${esc(m.comarca || "")} · ${fmt(m.poblacion)} ${tx("hab")}</p><button type="button" class="cmp-fitxa" data-ine="${m.ine}">${tx("fitxa")} →</button></div>`;
    res.innerHTML = `
      <div class="cmp-cap">${capMun(ma, "a")}<span class="cmp-vs">${tx("vs")}</span>${capMun(mb, "b")}</div>
      ${caraACara(ma, mb, temes)}
      ${difs.length ? `<section class="cmp-tema cmp-difs"><h4>${tx("separa")}</h4><p class="cmp-nota">${tx("separa_sub")}</p>${capFiles(ma, mb)}${difs.map((f) => fila(f, ma, mb)).join("")}</section>` : ""}
      <div class="cmp-tots"><h4>${tx("tots")}</h4><p class="cmp-nota">${tx("n_ind", fmt(nAmb))} ${tx("escala")} <span class="cmp-lleg"><i class="m-gi"></i>${esc(t("ref_gi"))}</span></p>
        <nav class="cmp-salts" aria-label="${esc(tx("temes"))}">${temes.map(({ tema }) => `<a href="#cmp-${tema.id}">${esc(tema[LANG])}</a>`).join("")}</nav></div>
      ${temes.map(({ tema, files }) => `<section class="cmp-tema" id="cmp-${tema.id}"><h4>${esc(tema[LANG])}</h4>${capFiles(ma, mb)}${files.map((f) => fila(f, ma, mb)).join("")}</section>`).join("") || `<p>${tx("cap_dada")}</p>`}
      <p class="cmp-peu"><button type="button" class="cmp-enllac">${tx("enllac")}</button></p>`;
    res.querySelectorAll(".cmp-fitxa").forEach((b) => b.addEventListener("click", () => { if (window.obreFitxa) window.obreFitxa(b.dataset.ine, true); }));
    const be = res.querySelector(".cmp-enllac");
    be.addEventListener("click", () => {
      const u = `${location.origin}${location.pathname}${location.search}#compara=${A},${B}`;
      (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => { be.textContent = tx("copiat"); setTimeout(() => { be.textContent = tx("enllac"); }, 2000); }).catch(() => { prompt("", u); });
    });
  }

  function actualitza(desplaca) {
    if (A && B && !window.EMB) try { history.replaceState(history.state, "", `#compara=${A},${B}`); } catch (e) { /* */ }
    if (desplaca) sec.scrollIntoView({ behavior: "smooth", block: "start" });
    if (visible || desplaca) pinta(); else posaNoms();
  }

  // Desde la ficha, el buscador o un enlace
  window.comparaMunicipis = (a, b, desplaca = true) => {
    if (!D) return;
    if (a && mun(a)) A = a;
    if (b && mun(b) && b !== A) B = b;
    else if (!b || b === A) { const [p0, p1] = perDefecte(); B = A === p0 ? p1 : p0; }
    actualitza(desplaca);
  };
  document.addEventListener("click", (e) => {
    const bt = e.target.closest("[data-cmp]");
    if (!bt) return;
    e.preventDefault();
    const [a, b] = bt.dataset.cmp.split(",");
    window.comparaMunicipis(a, b, true);
  });

  // app.js la llama al cargar y al cambiar de idioma
  window.pintaCompara = () => {
    if (!D || window.EMB) return;
    sec.querySelectorAll("[data-tc]").forEach((el) => { el.textContent = tx(el.dataset.tc); });
    if (!A || !B) {
      const h = /^#compara=(\d{5}),(\d{5})$/.exec(location.hash);
      if (h && mun(h[1]) && mun(h[2])) { [A, B] = [h[1], h[2]]; visible = true; setTimeout(() => sec.scrollIntoView({ block: "start" }), 50); }
      else [A, B] = perDefecte();
    }
    muntat = false;
    if (visible) pinta(); else { munta(); posaNoms(); }
  };
  // Se calcula cuando la sección se acerca a la pantalla
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((es) => { if (es.some((x) => x.isIntersecting) && !visible) { visible = true; pinta(); } }, { rootMargin: "400px 0px" }).observe(sec);
  } else visible = true;
})();
