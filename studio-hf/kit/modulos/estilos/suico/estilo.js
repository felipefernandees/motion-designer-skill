// ESTILO EDITORIAL SUÍÇO. Só DUAS curvas: o corte cubic-bezier(.7,0,.2,1) e a linear. Nada de mola (a mola do kit
// fica de fora de propósito: aqui o movimento é tipográfico, seco, de régua). Texto sobe de baixo da linha de base.
const SUICO = (() => {
  const bezier = EST.bezier;  // cubic-bezier em JS (base comum)
  const corte = bezier(.7, 0, .2, 1);
  // revela: cada linha sobe de dentro do recorte (130 %: com entrelinha apertada, 105 % deixa ascendente vazando) (passo de 2 a 4 quadros entre linhas)
  function revela(sel, t, op = {}) {
    $$(sel).forEach((el, i) => tl.fromTo(el, { yPercent: 130 }, { yPercent: 0, duration: op.dur ?? .55, ease: corte }, t + i * (op.passo ?? 3 / FPS)));
  }
  // sai: desce de volta pra dentro do recorte
  function some(sel, t, op = {}) { $$(sel).forEach((el, i) => tl.to(el, { yPercent: -130, duration: op.dur ?? .4, ease: corte }, t + i * (op.passo ?? 2 / FPS))); }
  // faca: a régua corta a página da esquerda pra direita
  function faca(sel, t, dur = .6) { tl.fromTo(sel, { scaleX: 0 }, { scaleX: 1, duration: dur, ease: corte }, t); }
  // bloco de cor: abre de um canto (eixo "x" ou "y")
  function bloco(sel, t, eixo = "y", dur = .5) { tl.fromTo(sel, { [eixo === "y" ? "scaleY" : "scaleX"]: 0 }, { [eixo === "y" ? "scaleY" : "scaleX"]: 1, duration: dur, ease: corte }, t); }
  // numeral que sobe em DEGRAUS: cada valor entra por baixo e o anterior sai por cima (troca seca, curva de corte)
  function degraus(sel, valores, t0, passo = .32) {
    const el = $(sel), caixa = el.querySelector(".e-m"); caixa.innerHTML = valores.map(v => `<span style="display:block">${v}</span>`).join("");
    caixa.style.height = "1em"; caixa.style.position = "relative";
    // largura pela contagem de algarismos (spans absolutos não dão largura à caixa; um texto fantasma acusaria sobreposição)
    caixa.style.width = Math.max(...valores.map(v => String(v).length)) * .64 + "em";
    const vs = caixa.children; [...vs].forEach((s, i) => { s.style.position = "absolute"; s.style.left = 0; s.style.top = 0; tl.set(s, { yPercent: i ? 130 : 0, autoAlpha: i ? 0 : 1 }, 0); });
    [...vs].forEach((s, i) => { if (!i) return; const t = t0 + (i - 1) * passo;  // fora do recorte, o valor some de vez (nada empilhado escondido)
      tl.set(s, { autoAlpha: 1 }, t); tl.to(vs[i - 1], { yPercent: -130, duration: passo * .9, ease: corte }, t); tl.to(s, { yPercent: 0, duration: passo * .9, ease: corte }, t);
      tl.set(vs[i - 1], { autoAlpha: 0 }, t + passo * .9); });
  }
  return { bezier, corte, revela, some, faca, bloco, degraus };
})();
