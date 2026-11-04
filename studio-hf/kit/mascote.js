// Formato MASCOTE (kit/mascote.py): o movimento é o do reels original, aprovado pelo criador da skill.
// Corte seco com entrada rápida, manchete na palavra, mascote com boca na voz, contador e grade como progresso.
// EVM = { spr: [[t, id do sprite]], passos: [[t, n]], grade: nº de células } vem do Python.

// cada tela entra esmaecida e enche em ~0,18s; a 2ª linha da manchete entra na palavra (data-t2)
$$(".scene").forEach(c => {
  const t0 = +c.dataset.start, st = c.querySelector(".stage");
  tl.fromTo(st, { opacity: .3 }, { opacity: 1, duration: .18, ease: "power1.out" }, t0);
  const l2 = c.querySelector(".l2");
  if (l2) { const t2 = +l2.dataset.t2;
    if (t2 > t0 + .04) { tl.set(l2, { opacity: 0 }, t0); tl.fromTo(l2, { opacity: .3 }, { opacity: 1, duration: .18, ease: "power1.out" }, t2); } }
});

// contador $ NN/TT
EVM.passos.forEach(([t, n], i) => { if (i && EVM.passos[i - 1][1] === n) return;
  tl.set(".cnt", { display: "none" }, t); tl.set("#c" + n, { display: "inline" }, t); });

// mascote: um sprite visível por vez (pose x boca); pulinho leve quando a POSE muda
let poseAnt = null;
EVM.spr.forEach(([t, id]) => {
  tl.set(".spr", { opacity: 0 }, t); tl.set("#" + id, { opacity: 1 }, t);
  const p = id.slice(2, id.lastIndexOf("-"));
  if (p !== poseAnt) { if (poseAnt) tl.fromTo("#masc-in", { y: 16 }, { y: 0, duration: M.chegada.dur, ease: M.chegada.ease }, t); poseAnt = p; }
});

// grade de contribuições enchendo como barra de progresso do vídeo
const VERDES = ["#9be9a8", "#40c463", "#30a14e", "#216e39"];
for (let k = 0; k < EVM.grade; k++) tl.set("#g" + k, { backgroundColor: VERDES[(k * 7 + (k >> 2)) % 4] }, Math.max(.05, DUR * (k + 1) / (EVM.grade + 2)));

// verbos dos cards (data-chega e data-entra já vêm do kit.js)
const entM = (el, t) => tl.fromTo(el, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: .25, ease: suave }, t);
$$("[data-surge]").forEach(el => entM(el, +el.dataset.surge));
$$(".dig").forEach(el => { const l = el.querySelectorAll("em"), a = +el.dataset.t0, b = +el.dataset.t1;
  tl.fromTo(l, { opacity: 0 }, { opacity: 1, duration: .01, stagger: Math.max(.02, (b - a) / l.length) }, a); });
$$(".conta").forEach(el => { const o = { v: +el.dataset.de }, fim = +el.dataset.ate, mil = el.dataset.mil !== undefined;
  const fmt = x => mil ? (x / 1000).toFixed(1).replace(".", ",") : Math.round(x).toLocaleString("pt-BR");
  el.textContent = fmt(o.v);
  tl.to(o, { v: fim, duration: +el.dataset.t1 - +el.dataset.t0, ease: "power2.out", onUpdate: () => { el.textContent = fmt(o.v); } }, +el.dataset.t0); });
$$("[data-enche]").forEach(el => { const [a, b] = el.dataset.enche.split(",").map(Number);
  tl.fromTo(el, { width: "0%" }, { width: "100%", duration: Math.max(.1, b - a), ease: "power1.inOut" }, a); });
$$("[data-ondas]").forEach(el => { const [a, b] = el.dataset.ondas.split(",").map(Number);
  el.querySelectorAll(".ob").forEach((o, i) => { const h = +getComputedStyle(o).getPropertyValue("--a") || .5, n = Math.max(1, Math.floor((b - a) / .22));
    tl.fromTo(o, { scaleY: h }, { scaleY: Math.max(.15, 1.05 - h), duration: .22, yoyo: true, repeat: n, ease: "sine.inOut" }, a + (i % 5) * .03); }); });
$$("[data-pisca]").forEach(el => { const [a, b] = el.dataset.pisca.split(",").map(Number);
  for (let t = a; t < b; t += .5) { tl.set(el, { opacity: .25 }, t + .25); tl.set(el, { opacity: 1 }, t + .5); } });
$$("[data-cai]").forEach(el => mola(el, { y: -90, opacity: 0 }, { y: 0, opacity: 1 }, +el.dataset.cai, M.chegada));
$$("[data-sel]").forEach(el => tl.set(el, { backgroundColor: getComputedStyle(document.getElementById("root")).getPropertyValue("--dest"), color: "#fff" }, +el.dataset.sel));
const acesos = $$("[data-acende]");
acesos.forEach((el, i) => { const t = +el.dataset.acende, cor = getComputedStyle(document.getElementById("root")).getPropertyValue("--dest");
  tl.set(el, { backgroundColor: cor, color: "#fff", borderColor: cor }, t);
  if (acesos[i + 1]) tl.set(el, { backgroundColor: "#fff", color: "#1f2328", borderColor: "#d0d7de" }, +acesos[i + 1].dataset.acende); });
$$(".caret").forEach(el => { const c = el.closest(".scene"), a = +c.dataset.start, b = a + +c.dataset.duration;
  for (let t = a + .5; t < b; t += 1) { tl.set(el, { opacity: 0 }, t); tl.set(el, { opacity: 1 }, t + .5); } });
