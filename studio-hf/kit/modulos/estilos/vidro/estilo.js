// ESTILO VIDRO ESCURO PREMIUM. Entradas curtas (0,2 a 0,3 s), revelação POR LUZ (a coisa sai do escuro), números que
// embaralham e travam com mola, um brilho (<= 20 % da largura) que cruza o vidro. Nada de fade de opacidade solto.
const VIDRO = (() => {
  const { clamp, hash, quadroDe } = EST;
  // revela pela luz: brilho 0 -> 1 e um leve desfoque que fecha (a peça "acende"), com a mola de chegada
  function luz(sel, t, op = {}) {
    tl.fromTo(sel, { filter: "brightness(0) blur(10px)", scale: op.escala ?? 1.04, autoAlpha: 1 },
      { filter: "brightness(1) blur(0px)", scale: 1, duration: op.dur ?? .55, ease: M.chegada.ease, stagger: op.passo ?? .07 }, t);
    tl.set(sel, { autoAlpha: 0 }, 0); tl.set(sel, { autoAlpha: 1 }, t);
  }
  // fonte de luz do fundo andando (a luz fria passeia, devagar)
  function anda(sel, de = [30, 10], ate = [62, 22], t0 = 0, t1 = DUR) {
    tl.fromTo(sel, { "--e-luz-x": de[0] + "%", "--e-luz-y": de[1] + "%" }, { "--e-luz-x": ate[0] + "%", "--e-luz-y": ate[1] + "%", duration: t1 - t0, ease: "sine.inOut" }, t0);
  }
  // brilho que cruza o painel (::after): --e-brilho de -30 a 130
  function brilho(sel, t, dur = .9) { tl.fromTo(sel, { "--e-brilho": -30 }, { "--e-brilho": 130, duration: dur, ease: "power2.inOut" }, t); }
  // dígitos embaralham e travam um a um (da esquerda pra direita), cada trava com um estalo de escala
  function embaralha(sel, final, t0, t1, op = {}) {
    const el = typeof sel === "string" ? $(sel) : sel, txt = String(final), n = txt.length, cj = op.conjunto || "0123456789";
    EST.quadro(t => {
      const p = clamp((t - t0) / (t1 - t0)), f = quadroDe(t); let s = "";
      for (let i = 0; i < n; i++) { const trava = (i + 1) / n; const ch = txt[i];
        s += (p >= trava || !/[0-9A-Za-z]/.test(ch)) ? ch : cj[(hash(f * 7.3 + i * 13.1) * cj.length) | 0]; }
      el.textContent = t < t0 ? (op.antes ?? s) : s;
    }, Math.max(0, t0 - .01), t1 + .02);
    tl.fromTo(el, { scale: 1.06 }, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }, t1);
  }
  return { luz, anda, brilho, embaralha };
})();
