// Kit do motor HyperFrames (motion-designer): linguagem de movimento FIXA (base Apple, Designing Fluid Interfaces).
// O kit/video.py monta a página nesta ordem: D (dados) → este arquivo → anima.js do projeto → registro da timeline.
// D = { S: [[inicio, fim] de cada fala], T: {nome: segundo}, dur, fps, formato, trocas }
const S = D.S, T = D.T, DUR = D.dur, FPS = D.fps || 30;
const tl = gsap.timeline({ paused: true });
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const fr = n => n / FPS;                       // frames → segundos

// ---- mola física, descrita como a Apple descreve: resposta (s) + amortecimento (1 = sem quique) ----
// É a resposta ao degrau de um oscilador massa-mola (a mesma conta do spring() do Remotion, massa 1,
// rigidez (2π/resposta)², atrito 4π·amort/resposta). Devolve {ease, dur}; dur = tempo de assentamento.
function molaFisica(resposta, amort) {
  const w = 2 * Math.PI / resposta, z = amort;
  const dur = Math.min(1.6, 5 / (z * w));
  const x = t => {
    if (z < 1) { const wd = w * Math.sqrt(1 - z * z);
      return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z / Math.sqrt(1 - z * z)) * Math.sin(wd * t)); }
    return 1 - Math.exp(-w * t) * (1 + w * t);
  };
  const fim = x(dur);
  return { dur, ease: p => (p >= 1 ? 1 : x(p * dur) / fim) };
}
// Presets. Padrão sem quique; quique só onde houve "momento" (algo lançado, algo que chega).
const M = { padrao: molaFisica(.45, 1), entrada: molaFisica(.6, .9), chegada: molaFisica(.45, .78), estalo: molaFisica(.3, .62), lento: molaFisica(.9, 1) };

// ---- curvas (cubic-bezier resolvida em JS, sem plugin) ----
function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const fx = t => ((ax * t + bx) * t + cx) * t, fy = t => ((ay * t + by) * t + cy) * t, dx = t => (3 * ax * t + 2 * bx) * t + cx;
  return x => { if (x <= 0) return 0; if (x >= 1) return 1; let t = x;
    for (let i = 0; i < 8; i++) { const e = fx(t) - x; if (Math.abs(e) < 1e-5) break; const d = dx(t); if (Math.abs(d) < 1e-6) break; t -= e / d; }
    return fy(t); };
}
const suave = bezier(.16, 1, .3, 1), inOut = bezier(.65, 0, .35, 1);

// ---- verbos ----
const mola = (sel, de, para, t, p = M.chegada) => tl.fromTo(sel, de, Object.assign({ duration: p.dur, ease: p.ease }, para), t);
// entrada padrão de palco/janela/aparelho: sobe, cresce de leve e desembaça
const entra = (sel, t, p = M.entrada) => mola(sel, { y: 70, scale: .96, opacity: 0, filter: "blur(12px)" }, { y: 0, scale: 1, opacity: 1, filter: "blur(0px)" }, t, p);
// coisa que "chega" (notificação, cartão, ícone, menu)
const chega = (sel, t, p = M.chegada) => mola(sel, { scale: .5, opacity: 0 }, { scale: 1, opacity: 1 }, t, p);
// número rola até o k-ésimo valor (trecho curto = usar degraus(), não rolagem contínua)
const rola = (sel, k, t, dur) => { const n = $(sel + " .roll-in").children.length;
  tl.fromTo(sel + " .roll-in", { yPercent: 0 }, { yPercent: -100 * k / n, duration: dur || .6, ease: "power3.inOut" }, t); };
// degraus: cada valor entra e PARA (de `ini` a `fim`, espaçados por igual)
const degraus = (sel, ini, fim) => { const n = $(sel + " .roll-in").children.length, gap = (fim - ini) / Math.max(1, n - 1);
  for (let k = 1; k < n; k++) tl.to(sel + " .roll-in", { yPercent: -100 * k / n, duration: .18, ease: "power3.out" }, ini + (k - 1) * gap); };
// câmera com intenção: aproxima no ponto da ação (1,14 a 1,2) e volta a 1 antes da próxima
const zoom = (stage, origem, t, volta, esc = 1.15) => {
  tl.fromTo(stage, { scale: 1, transformOrigin: origem }, { scale: esc, transformOrigin: origem, duration: M.lento.dur, ease: M.lento.ease }, t);
  if (volta) tl.to(stage, { scale: 1, duration: M.lento.dur, ease: M.lento.ease }, volta);
};
// tudo flutua de leve (parado demais parece print)
const flutua = (sel, t0, dur, amp = 6) => tl.fromTo(sel, { y: 0 }, { y: -amp, duration: 1.5, yoyo: true, repeat: Math.max(0, Math.floor(dur / 1.5) - 1), ease: "sine.inOut" }, t0);
const pisca = (sel, t) => tl.to(sel + " .eye", { scaleY: .12, duration: .06, yoyo: true, repeat: 1, ease: "none" }, t);
// digitação: cada <em> aparece em sequência entre t0 e t1
const digita = (sel, t0, t1) => { const l = $$(sel + " em"); if (!l.length) return;
  tl.fromTo(l, { opacity: 0 }, { opacity: 1, duration: .01, stagger: Math.max(.02, (t1 - t0) / l.length) }, t0); };

// ---- regra fixa: toda cena sai com desfoque (9 frames); a próxima entra limpa ----
$$(".scene > .stage").forEach(st => {
  const c = st.parentElement, t0 = +c.dataset.start, d = +c.dataset.duration;
  if (c.dataset.semSaida !== undefined || d < .5) return;
  tl.to(st, { filter: "blur(14px)", opacity: 0, scale: .97, duration: .3, ease: "power2.in" }, t0 + d - .3);
});
if ($(".pglow")) tl.fromTo(".pglow", { scale: .92 }, { scale: 1.08, duration: 3, yoyo: true, repeat: Math.max(0, Math.floor(DUR / 3) - 1), ease: "sine.inOut" }, 0);

// ---- overlay: o painel troca entre topo (810) e cheio (1920) com mola ----
(D.trocas || []).forEach((tr, i) => { if (i === 0) return;
  tl.to("#panel", { height: tr[1] === "cheio" ? D.alt : D.topo, duration: M.padrao.dur, ease: M.padrao.ease }, tr[0]); });

// ---- peças prontas: o Python (kit/pecas.py) escreve data-k + tempos; aqui vira movimento ----
const num = (el, k, pad) => (el.dataset[k] === undefined ? pad : +el.dataset[k]);
const lista = (el, k) => (el.dataset[k] ? JSON.parse(el.dataset[k]) : []);
const K = {
  // frase palavra por palavra: opacidade + desfoque 16px→0 + subida 30px, 4 frames entre palavras, 16 frames cada
  frase(el) { const em = num(el, "em", 0), passo = num(el, "passo", fr(4)), destEm = num(el, "destEm", null);
    [...el.querySelectorAll(".pw")].forEach((p, i) => tl.fromTo(p, { y: 30, opacity: 0, filter: "blur(16px)" },
      { y: 0, opacity: 1, filter: "blur(0px)", duration: fr(16), ease: suave }, destEm !== null && p.classList.contains("dest") ? destEm - .05 : em + fr(3) + i * passo)); },
  check(el) { const em = num(el, "em", 0);
    mola(el, { scale: 0 }, { scale: 1 }, em, M.estalo);
    tl.fromTo(el.querySelector("path"), { strokeDashoffset: 44 }, { strokeDashoffset: 0, duration: fr(14), ease: suave }, em + fr(6)); },
  // cursor percorre pontos [t, x, y], aperta no clique e solta uma onda na cor da marca
  cursor(el) { const pts = lista(el, "pontos"), cl = lista(el, "cliques"), some = num(el, "some", null);
    if (!pts.length) return;
    tl.fromTo(el, { x: pts[0][1], y: pts[0][2], opacity: 0 }, { opacity: 1, duration: fr(6), ease: suave }, pts[0][0]);
    for (let i = 1; i < pts.length; i++) tl.to(el, { x: pts[i][1], y: pts[i][2], duration: pts[i][0] - pts[i - 1][0], ease: inOut }, pts[i - 1][0]);
    const seta = el.querySelector(".seta");
    cl.forEach((c, i) => { tl.to(seta, { scale: .8, duration: fr(3), ease: "none" }, c); tl.to(seta, { scale: 1, duration: fr(6), ease: "none" }, c + fr(3));
      const o = [...el.parentElement.querySelectorAll(".k-onda")].find(n => n.dataset.de === el.id && +n.dataset.i === i);
      if (o) { tl.fromTo(o, { scale: .25, opacity: 0 }, { opacity: .28, duration: .001 }, c); tl.to(o, { scale: 1.25, opacity: 0, duration: fr(16), ease: suave }, c + .002); } });
    if (some !== null) tl.to(el, { opacity: 0, duration: fr(8), ease: suave }, some); },
  // palco: círculo da marca cresce, aparelho sobe com mola 4 frames depois e flutua
  palco(el) { const em = num(el, "em", 0), ate = num(el, "ate", DUR);
    mola(el.querySelector(".k-circulo"), { scale: 0 }, { scale: 1 }, em, M.entrada);
    const ap = el.querySelector(".k-aparelho"), esc = num(el, "escala", 1.3);
    mola(ap, { y: 1000, scale: esc }, { y: 0, scale: esc }, em + fr(4), M.entrada);
    const d = ate - em - 1.2; if (d > 1.5) tl.to(ap.firstElementChild, { y: -5, duration: 1.5, yoyo: true, repeat: Math.max(1, Math.floor(d / 1.5) - 1), ease: "sine.inOut" }, em + 1.2); },
  // Dynamic Island: abre em data-abre e fecha em data-fecha
  ilha(el) { const abre = num(el, "abre", null), fecha = num(el, "fecha", null); if (abre === null) return;
    const cel = el.closest(".k-cel"), st = cel.querySelectorAll(".k-hora, .k-status"), dentro = el.querySelector(".k-ilha-in");
    tl.to(el, { width: 340, height: 78, duration: M.chegada.dur, ease: M.chegada.ease }, abre);
    tl.to(st, { opacity: 0, duration: .2 }, abre); tl.to(dentro, { opacity: 1, duration: .2 }, abre + .15);
    if (fecha !== null) { tl.to(dentro, { opacity: 0, duration: .15 }, fecha);
      tl.to(el, { width: 122, height: 36, duration: M.padrao.dur, ease: M.padrao.ease }, fecha); tl.to(st, { opacity: 1, duration: .2 }, fecha + .2); } },
  clawd(el) { const tchau = num(el, "tchau", null), anda = lista(el, "anda"), arma = num(el, "arma", null);
    if (tchau !== null) tl.to(el.querySelector(".armR"), { y: -12, duration: .13, yoyo: true, repeat: 3, ease: "sine.inOut" }, tchau);
    lista(el, "pisca").forEach(t => tl.to(el.querySelectorAll(".eye"), { scaleY: .12, duration: .06, yoyo: true, repeat: 1, ease: "none" }, t));
    if (anda.length === 2) { const n = Math.max(1, Math.round((anda[1] - anda[0]) / .08) | 1);
      tl.to(el.querySelectorAll(".l1, .l3"), { y: -7, duration: .08, yoyo: true, repeat: n, ease: "none" }, anda[0]);
      tl.to(el.querySelectorAll(".l2, .l4"), { y: -7, duration: .08, yoyo: true, repeat: n, ease: "none" }, anda[0] + .08); }
    if (arma !== null) mola(el.querySelector(".gun"), { scale: 0, rotation: 40, transformOrigin: "0% 100%" }, { scale: 1, rotation: 0 }, arma, M.estalo); },
  icone(el) { const em = num(el, "em", 0), sel = num(el, "sel", null), fim = num(el, "selFim", null);
    mola(el, { y: 40, scale: .7, opacity: 0 }, { y: 0, scale: 1, opacity: 1 }, em, M.chegada);
    if (sel !== null) { const anel = el.querySelector(".k-icone-anel"), lg = el.querySelector(".k-icone-l");
      tl.to(anel, { opacity: 1, duration: .25 }, sel); tl.to(el, { scale: 1.08, duration: M.chegada.dur, ease: M.chegada.ease }, sel); if (lg) tl.to(lg, { opacity: 1, duration: .25 }, sel);
      if (fim !== null) { tl.to(anel, { opacity: 0, duration: .25 }, fim); tl.to(el, { scale: 1, duration: M.padrao.dur, ease: M.padrao.ease }, fim); if (lg) tl.to(lg, { opacity: .55, duration: .25 }, fim); } } },
  roll(el) { const n = el.querySelector(".roll-in").children.length;
    lista(el, "passos").forEach(([t, k, dur]) => tl.to(el.querySelector(".roll-in"), { yPercent: -100 * k / n, duration: dur || .18, ease: dur ? "power3.inOut" : "power3.out" }, t)); },
  marca(el) { const em = num(el, "em", 0);
    tl.fromTo(el.querySelector(".k-marca-c"), { scale: 0 }, { scale: 1, duration: fr(20), ease: inOut }, em);
    const t = parseFloat(getComputedStyle(el).getPropertyValue("--t")) || 210, ls = [...el.querySelectorAll(".k-marca-p span")];
    ls.forEach((l, i) => mola(l, { y: t * .45, opacity: 0, filter: "blur(10px)" }, { y: 0, opacity: 1, filter: "blur(0px)" }, em + fr(12 + i * 2.5), M.chegada));
    const pt = el.querySelector(".k-marca-pt"); if (pt) mola(pt, { scale: 0 }, { scale: 1 }, em + fr(12 + ls.length * 2.5 + 4), M.estalo);
    const f = el.querySelector(".k-marca-f"); if (f) tl.fromTo(f, { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: fr(16), ease: suave }, em + fr(30)); },
};
$$("[data-k]").forEach(el => K[el.dataset.k] && K[el.dataset.k](el));
// atalhos sem peça: data-entra="t" (sobe e desembaça), data-chega="t" (chega com quique leve), data-flutua="t0,dur"
$$("[data-entra]").forEach(el => entra(el, +el.dataset.entra));
$$("[data-chega]").forEach(el => chega(el, +el.dataset.chega));
$$("[data-flutua]").forEach(el => { const [a, b] = el.dataset.flutua.split(",").map(Number); flutua(el, a, b); });
