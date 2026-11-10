// COMPONENTES DE INTERFACE · UI. A animação que já é padrão de mercado, com números de mercado:
// mola de forma (amortecimento ~0,72, assenta em 0,35 s) = M.estalo; troca de conteúdo = desfoque de 12 px + 0,15 s;
// morph de forma = 0,8 s em cubic-bezier(.45,0,.15,1); escalonamento de 2 a 4 quadros. Tudo na timeline, nada de CSS transition.
const UI = (() => {
  const { clamp, lerp, fase, eio, mol, quadro, bezier } = EST, morph = bezier(.45, 0, .15, 1);
  const el = s => (typeof s === "string" ? $(s) : s);
  const cor = (e, nome) => EST.css(EST.rgb(getComputedStyle(e).getPropertyValue(nome).trim() || "#888"));
  // troca de conteúdo: sai com desfoque pra cima, entra com desfoque de baixo
  function troca(sai, entra, t, op = {}) {
    if (sai) tl.to(sai, { filter: "blur(12px)", autoAlpha: 0, y: -(op.y ?? 14), duration: .15, ease: "power2.in" }, t);
    if (entra) tl.fromTo(entra, { filter: "blur(12px)", autoAlpha: 0, y: op.y ?? 14 }, { filter: "blur(0px)", autoAlpha: 1, y: 0, duration: .26, ease: "power3.out", immediateRender: false }, t + .08);
  }
  // traço que se desenha (check)
  function risca(path, t, dur = .32) { const L = 24; path.style.strokeDasharray = L; tl.fromTo(path, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: dur, ease: "power2.out" }, t); }

  // TOGGLE: a ponta da frente estica (largura cresce), depois a de trás alcança (x anda e a largura volta): duas molas
  function toggle(sel, t, op = {}) {
    const e = el(sel).querySelector(".ui-toggle") || el(sel), k = e.querySelector(".ui-tg-knob"), curso = op.curso ?? 58, desliga = op.desliga;
    // 1) a ponta da frente estica; 2) anda esticado até encostar no fim; 3) a de trás alcança (encolhe e assenta). Nunca passa da borda.
    tl.to(k, { width: 82, duration: .12, ease: "power2.out" }, t);
    tl.to(k, { x: curso - 22, duration: .18, ease: "power2.inOut" }, t + .05);
    tl.to(k, { x: curso, width: 60, duration: M.chegada.dur, ease: M.chegada.ease }, t + .2);
    tl.to(e, { backgroundColor: cor(e, "--ui-acento"), boxShadow: "inset 0 0 0 1px rgba(0,0,0,0), inset 0 2px 4px rgba(0,0,0,.1)", duration: .22, ease: "power2.out" }, t + .04);
    if (desliga) { tl.to(k, { width: 82, x: curso - 22, duration: .12, ease: "power2.out" }, desliga); tl.to(k, { x: 0, duration: M.estalo.dur, ease: M.estalo.ease }, desliga + .05);
      tl.to(k, { width: 60, duration: M.chegada.dur, ease: M.chegada.ease }, desliga + .12); tl.to(e, { backgroundColor: cor(e, "--ui-sup2"), duration: .22 }, desliga + .04); }
  }

  // PÍLULA DE STATUS: [[t, estado], ...]. "construindo" pulsa; chegar em "no-ar" dá um estouro no ponto
  const COR = { fila: "--ui-fila", construindo: "--ui-alerta", "no-ar": "--ui-ok", erro: "--ui-erro" };
  function pilula(sel, passos) {
    const e = el(sel), dot = e.querySelector(".ui-pil-dot"), anel = dot.querySelector("i"), txt = k => [...e.querySelectorAll(".ui-pil-txt > span")].find(s => s.dataset.e === k);
    let atual = e.dataset.inicial || "fila";
    e.querySelectorAll(".ui-pil-txt > span").forEach(s => tl.set(s, { autoAlpha: s.dataset.e === atual ? 1 : 0 }, 0));
    tl.set(dot, { backgroundColor: cor(e, COR[atual]) }, 0);
    const linha = [[0, atual], ...passos];
    passos.forEach(([t, est]) => { troca(txt(atual), txt(est), t); tl.to(dot, { backgroundColor: cor(e, COR[est] || "--ui-acento"), duration: .2 }, t + .05);
      if (est === "no-ar") tl.fromTo(dot, { scale: 1.6 }, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease, immediateRender: false }, t + .05); atual = est; });
    quadro(t => { let est = linha[0][1], t0 = 0; linha.forEach(([a, b]) => { if (t >= a) { est = b; t0 = a; } });
      let s = 1, o = 0;
      if (est === "construindo") { const f = ((t - t0) / .9) % 1; s = 1 + 1.7 * f; o = .55 * (1 - f); }
      else if (est === "no-ar" && t - t0 < .7) { const f = (t - t0) / .7; s = 1 + 2.4 * EST.eo(f); o = .7 * (1 - f); }
      anel.style.transform = `scale(${s})`; anel.style.opacity = o; });
  }

  // BOTÃO: t0 = clique (texto some, vira círculo, spinner); t1 = sucesso (verde, check risca, volta com o texto final)
  function botao(sel, t0, t1, op = {}) {
    const e = el(sel), W = +e.dataset.larg || 380, H = 100, tx = e.querySelector(".ui-btn-txt"), sp = e.querySelector(".ui-btn-spin"), ok = e.querySelector(".ui-btn-ok"), fim = e.querySelector(".ui-btn-fim");
    tl.set([sp, ok, fim], { autoAlpha: 0 }, 0);
    tl.to(e, { scale: .95, duration: .09, ease: "power2.out" }, t0 - .09); tl.to(e, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }, t0);
    troca(tx, null, t0); tl.to(e, { width: H, duration: .55, ease: morph }, t0 + .05);
    tl.fromTo(sp, { autoAlpha: 0, scale: .6 }, { autoAlpha: 1, scale: 1, duration: .25, ease: "power3.out", immediateRender: false }, t0 + .3);
    quadro(t => { sp.style.rotate = ((t - t0) * 600) + "deg"; }, t0, t1 + .2);
    tl.to(sp, { autoAlpha: 0, scale: .6, duration: .12, ease: "power2.in" }, t1);
    tl.to(e, { backgroundColor: cor(e, "--ui-ok"), boxShadow: "0 1px 0 rgba(255,255,255,.25) inset, 0 10px 24px -8px rgba(34,197,94,.55)", duration: .2 }, t1);
    tl.fromTo(ok, { autoAlpha: 0, scale: .4 }, { autoAlpha: 1, scale: 1, duration: M.estalo.dur, ease: M.estalo.ease, immediateRender: false }, t1 + .06);
    risca(ok.querySelector("path"), t1 + .08);
    const volta = t1 + (op.espera ?? .5);
    tl.to(ok, { autoAlpha: 0, scale: .6, duration: .14, ease: "power2.in" }, volta);
    tl.to(e, { width: op.largFinal || W, duration: .55, ease: morph }, volta);
    troca(null, fim, volta + .12); risca(fim.querySelector("path"), volta + .25);
  }

  // PROGRESSO: enche com hesitação realista (com pausas), brilho correndo; no 100 % troca o rótulo e fica verde
  const CURVA = [[0, 0], [.16, .2], [.26, .27], [.5, .46], [.58, .49], [.84, .87], [1, 1]];
  function prog(u) { u = clamp(u); for (let i = 1; i < CURVA.length; i++) if (u <= CURVA[i][0]) { const [a, b] = [CURVA[i - 1], CURVA[i]]; return lerp(a[1], b[1], eio((u - a[0]) / (b[0] - a[0]))); } return 1; }
  function progresso(sel, t0, t1) {
    const e = el(sel), barra = e.querySelector(".ui-prog-barra"), brilho = barra.querySelector("i"), pct = e.querySelector(".pct"), a = e.querySelector(".ui-prog-rot .a"), b = e.querySelector(".ui-prog-rot .b");
    tl.set(b, { autoAlpha: 0 }, 0);
    quadro(t => { const p = prog((t - t0) / (t1 - t0)); barra.style.transform = `scaleX(${p})`; pct.textContent = Math.round(p * 100) + "%";
      brilho.style.transform = `translateX(${(((t - t0) / 1.1) % 1) * 450 - 120}%)`; brilho.style.opacity = t < t1 ? 1 : 0; });
    troca(a, b, t1 + .05); tl.to(barra, { backgroundColor: cor(e, "--ui-ok"), duration: .25 }, t1); tl.to(pct, { color: cor(e, "--ui-ok-txt"), duration: .25 }, t1);  // texto verde mais escuro: o verde da barra não passa 3:1 no branco
    tl.fromTo(e, { scale: 1 }, { keyframes: [{ scale: 1.025, duration: .1, ease: "power2.out" }, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }] }, t1);
  }

  // TOAST: entra com mola (de cima ou de baixo), ícone estala 0,12 s depois, check risca; sai acelerando pro mesmo lado
  function toast(sel, t, op = {}) {
    const e = el(sel), d = op.de === "baixo" ? 1 : -1, ic = e.querySelector(".ui-toast-ico"), p = ic.querySelector(".ui-traco");
    tl.set(e, { autoAlpha: 0 }, 0);
    tl.fromTo(e, { y: 170 * d, scale: .92, autoAlpha: 1 }, { y: 0, scale: 1, duration: M.entrada.dur, ease: M.entrada.ease, immediateRender: false }, t);
    tl.fromTo(ic, { scale: 0, rotation: -25 }, { scale: 1, rotation: 0, duration: M.estalo.dur, ease: M.estalo.ease, immediateRender: false }, t + .12);
    if (p) risca(p, t + .2);
    if (op.sai) tl.to(e, { y: 190 * d, scale: .96, autoAlpha: 0, duration: .32, ease: "power3.in" }, op.sai);
  }

  // PLAYER: play vira pause (dois polígonos que se transformam), barra corre, capa com equalizador; scrub = [t, destino 0..1]
  const PLAY = [[[8, 5], [13.5, 8.5], [13.5, 15.5], [8, 19]], [[13.5, 8.5], [19, 12], [19, 12], [13.5, 15.5]]];
  const PAUSA = [[[6, 5], [10, 5], [10, 19], [6, 19]], [[14, 5], [18, 5], [18, 19], [14, 19]]];
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  function player(sel, op = {}) {
    const e = el(sel), [pa, pb] = e.querySelectorAll(".ui-pl-play path"), cheio = e.querySelector(".ui-pl-cheio"), pino = e.querySelector(".ui-pl-pino"), ag = e.querySelector(".ag");
    const barras = e.querySelectorAll(".ui-pl-capa i"), [mm, ss] = (e.dataset.total || "3:24").split(":").map(Number), total = mm * 60 + ss;
    const play = op.play ?? .5, pausa = op.pausa ?? 1e9, de = op.de ?? .18, vel = op.vel ?? .045, sc = op.scrub;
    const tocando = t => t >= play && t < pausa;
    const forma = k => [0, 1].map(i => "M" + PLAY[i].map((q, j) => `${lerp(q[0], PAUSA[i][j][0], k)},${lerp(q[1], PAUSA[i][j][1], k)}`).join("L") + "Z");
    const corre = (a, b) => Math.max(0, Math.min(b, pausa) - Math.max(a, play));
    quadro(t => {
      // forma do botão: transforma em 0,3 s com a mola de forma
      const k = clamp(mol(t, play, M.estalo)) - clamp(mol(t, pausa, M.estalo)); const [da, db] = forma(clamp(k)); pa.setAttribute("d", da); pb.setAttribute("d", db);
      let v = de + corre(0, t) * vel;
      if (sc && t >= sc[0]) { const base = de + corre(0, sc[0]) * vel, q = mol(t, sc[0], M.chegada); v = lerp(base, sc[1], q) + corre(sc[0], t) * vel; }
      v = clamp(v); cheio.style.width = v * 100 + "%"; pino.style.left = v * 100 + "%"; ag.textContent = mmss(v * total);
      const arrasta = sc && t > sc[0] - .18 && t < sc[0] + .55; pino.style.transform = `scale(${arrasta ? 1.35 : 1})`;
      barras.forEach((b, i) => { const amp = tocando(t) ? .55 + .45 * Math.abs(Math.sin(t * (5.2 + i * 1.3) + i * 1.7)) : .25; b.style.transform = `scaleY(${amp})`; });
    });
    tl.fromTo(e.querySelector(".ui-pl-play"), { scale: 1 }, { keyframes: [{ scale: .9, duration: .08 }, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }] }, play - .08);
  }

  // CURSOR: anda em arco curto com ease de mão (power3.inOut), clique = encolhe e solta + anel
  function cursor(sel, chaves) {
    const e = el(sel), anel = e.querySelector(".ui-cur-anel");
    // posição por transform (x/y), nunca left/top: left/top travam no pixel inteiro e o movimento lento treme
    e.style.left = "0px"; e.style.top = "0px"; tl.set(e, { x: chaves[0].x, y: chaves[0].y }, 0);
    chaves.forEach((c, i) => { if (i) { const a = chaves[i - 1], dur = c.dur ?? Math.min(.75, c.t - a.t);
        tl.to(e, { x: c.x, duration: dur, ease: "power3.inOut" }, c.t - dur); tl.to(e, { y: c.y, duration: dur, ease: "power2.inOut" }, c.t - dur); }
      if (c.clique) { tl.to(e, { scale: .82, duration: .08, ease: "power2.out" }, c.t); tl.to(e, { scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }, c.t + .08);
        tl.fromTo(anel, { scale: .4, opacity: .85 }, { scale: 1.5, opacity: 0, duration: .45, ease: "power2.out", immediateRender: false }, c.t + .02); } });
  }

  // entrada genérica de componente: sobe 40 px com a mola de entrada (escalonamento de 3 quadros)
  function entra(sel, t, op = {}) { tl.fromTo(sel, { y: op.y ?? 40, autoAlpha: 0, scale: op.escala ?? .97 }, { y: 0, autoAlpha: 1, scale: 1, duration: M.entrada.dur, ease: M.entrada.ease, stagger: op.passo ?? 3 / FPS }, t); }
  return { troca, risca, toggle, pilula, botao, progresso, toast, player, cursor, entra, morph };
})();
