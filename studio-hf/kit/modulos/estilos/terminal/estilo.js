// ESTILO TERMINAL CRT · TERM: liga o tubo, digita, aparece seco, enche barra ASCII, cintila e varre. Tudo por quadro.
// Gramática do "ASCII / CRT Terminal" do lemo-opuscar (LemoLab, MIT), reescrita em DOM + CSS: ver NOTICE.
const TERM = (() => {
  const { quadro, hash, quadroDe, clamp } = EST;
  // liga o tubo: ponto → linha → tela, com um clarão (0,45 s)
  function liga(sel, t = 0) {
    tl.fromTo(sel, { scaleX: .02, scaleY: .004, filter: "brightness(4)" }, { scaleX: 1, scaleY: .004, duration: .16, ease: "power2.out" }, t);
    tl.to(sel, { scaleY: 1, duration: .2, ease: "power3.out" }, t + .16);
    tl.to(sel, { filter: "brightness(1)", duration: .3, ease: "power2.out" }, t + .2);
  }
  function desliga(sel, t) { tl.to(sel, { scaleY: .004, filter: "brightness(3)", duration: .12, ease: "power2.in" }, t); tl.to(sel, { scaleX: 0, duration: .1 }, t + .12); }
  // física por quadro: cintilação de 1 a 2 %, faixa de varredura descendo, cursor piscando ~2 vezes por segundo
  function tubo(sel) {
    const tela = $(sel), varre = tela.querySelector(".e-term-varre"), H = tela.clientHeight || 1012;
    quadro(t => { const f = quadroDe(t); tela.style.opacity = (0.985 + hash(f) * .015).toFixed(3);
      varre.style.transform = `translateY(${((t * .55) % 1.3) * (H + 200) - 200}px)`;
      $$(".e-term-cur").forEach(c => { c.style.opacity = Math.floor(t * 2.2) % 2 ? .15 : 1; }); });
  }
  // linhas: data-term-em (aparece seco), data-term-digita (digita em cps), data-term-barra (enche em degraus de célula)
  function linhas(raiz = document) {
    raiz.querySelectorAll("[data-term-em]").forEach(el => { tl.set(el, { autoAlpha: 0 }, 0); tl.set(el, { autoAlpha: 1 }, +el.dataset.termEm); });
    raiz.querySelectorAll("[data-term-digita]").forEach(el => {
      const t0 = +el.dataset.termDigita, cps = +el.dataset.cps || 42, tx = el.dataset.texto, alvo = el.querySelector(".tx");
      tl.set(el, { autoAlpha: 0 }, 0); tl.set(el, { autoAlpha: 1 }, Math.max(0, t0 - .25));
      quadro(t => { const n = clamp(Math.floor((t - t0) * cps), 0, tx.length); if (alvo.textContent.length !== n) alvo.textContent = tx.slice(0, n); });
    });
    raiz.querySelectorAll("[data-term-barra]").forEach(el => {
      const [a, b] = el.dataset.termBarra.split(",").map(Number), L = +el.dataset.larg || 22, fim = el.dataset.fim || "", alvo = el.querySelector(".b");
      quadro(t => { const p = clamp((t - a) / (b - a)), n = Math.round(p * L);
        alvo.innerHTML = ` [${"█".repeat(n)}${"░".repeat(L - n)}]` + (p >= 1 ? fim : ` ${String(Math.round(p * 100)).padStart(3)}%`); });  // no fim, o resultado no lugar da porcentagem
    });
  }
  // limpa a tela (corte seco) no instante t
  function limpa(sel, t) { tl.set(sel, { display: "none" }, t); }  // sai do layout: o que vem depois ocupa o centro
  return { liga, desliga, tubo, linhas, limpa };
})();
