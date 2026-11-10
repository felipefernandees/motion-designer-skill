// Módulo RECEITAS: movimento dos modelos (revelacao_heroi, trio_recursos, ambiente). Entra por modelos.usar(v),
// depois do kit.js (usa tl, M, mola, suave, inOut, $$) e antes do anima.js. Tudo na timeline pausada, determinístico.
(function () {
  const lista = (el, k) => (el.dataset[k] ? JSON.parse(el.dataset[k]) : []);
  const par = s => s.split(",").map(Number);

  // grão animado sem relógio: a textura pula de lugar 12 vezes por segundo (passos fixos, sempre igual no render)
  $$(".rc-grao").forEach(g => {
    const n = Math.max(1, Math.round(DUR * 12));
    tl.fromTo(g, { x: 0, y: 0 }, { x: 173 * n % 256, y: 97 * n % 256, duration: DUR, ease: "steps(" + n + ")" }, 0);
  });

  // ---- revelação do herói ----
  $$("[data-rc='heroi']").forEach(el => {
    const [a0, a1] = par(el.dataset.ant), r0 = +el.dataset.rev, [s0, s1] = par(el.dataset.seg);
    const cam = el.querySelector(".rc-cam"), hin = el.querySelector(".rc-h-in"), borda = el.querySelector(".rc-borda");
    const sheen = el.querySelector(".rc-sheen"), flash = el.querySelector(".rc-flash"), sombra = el.querySelector(".rc-sombra");
    const cone = el.querySelector(".rc-cone"), atmos = el.querySelectorAll(".rc-atmos"), lin = el.querySelector(".rc-linha-in");
    const macros = lista(el, "macros");

    // ambiente nasce antes do objeto: luz fechada e fraca, atmosfera desfocada respirando devagar
    if (cone) tl.fromTo(cone, { opacity: .35, scaleX: .55 }, { opacity: .55, scaleX: .62, duration: Math.max(.1, r0 - a0), ease: "power1.inOut" }, a0);
    if (atmos.length) tl.fromTo(atmos, { opacity: .25, scale: .9 }, { opacity: .45, scale: 1, duration: Math.max(.1, r0 - a0), ease: "power1.inOut" }, a0);

    // antecipação: câmera em macro num detalhe por tempo forte; foco puxa (desfoque → nítido) a cada troca
    // o ponto (x%, y%) do herói fica parado na escala; o deslocamento leva esse ponto pro centro da tela
    const W = cam.offsetWidth, H = cam.offsetHeight, desloc = (x, y) => [(50 - x) / 100 * W, (50 - y) / 100 * H];
    macros.forEach((m, i) => {
      const [x, y, esc, t] = m, prox = i + 1 < macros.length ? macros[i + 1][3] : r0, [dx, dy] = desloc(x, y);
      tl.set(cam, { scale: esc, x: dx, y: dy, transformOrigin: x + "% " + y + "%", rotationX: 0 }, t);
      tl.fromTo(cam, { scale: esc }, { scale: esc * 1.07, duration: Math.max(.1, prox - t), ease: "power1.inOut" }, t);
      // 1º quadro do vídeo já nítido (gancho): o puxão de foco forte só nas trocas seguintes
      if (i === 0 && t < .05) tl.fromTo(hin, { filter: "blur(3px) brightness(.7)" }, { filter: "blur(0px) brightness(.8)", duration: .3, ease: suave }, t);
      else tl.fromTo(hin, { filter: "blur(14px) brightness(.45)" }, { filter: "blur(0px) brightness(.8)", duration: .55, ease: suave }, t);
    });

    // revelação NO drop: recua do macro pro herói inteiro com um quique só, luz acende, flash curto
    const um = macros[macros.length - 1] || [50, 50, 1.08], [ux, uy] = desloc(um[0], um[1]);
    tl.fromTo(cam, { scale: um[2] * 1.07, x: ux, y: uy }, { scale: 1, x: 0, y: 0, duration: M.chegada.dur, ease: M.chegada.ease }, r0);
    tl.fromTo(cam, { rotationX: 9 }, { rotationX: 0, duration: M.entrada.dur, ease: M.entrada.ease }, r0);
    tl.fromTo(hin, { filter: "blur(4px) brightness(1.25)" }, { filter: "blur(0px) brightness(1)", duration: .5, ease: suave }, r0);
    tl.fromTo(flash, { opacity: 0 }, { opacity: 1, duration: .05, ease: "none" }, r0);
    tl.to(flash, { opacity: 0, duration: .5, ease: suave }, r0 + .05);
    tl.fromTo(borda, { opacity: 0 }, { opacity: 1, duration: .3, ease: suave }, r0);
    tl.fromTo(sombra, { opacity: 0 }, { opacity: 1, duration: .6, ease: suave }, r0);
    if (cone) tl.to(cone, { opacity: 1, scaleX: 1, duration: M.lento.dur, ease: M.lento.ease }, r0);
    if (atmos.length) tl.to(atmos, { opacity: .9, duration: M.lento.dur, ease: M.lento.ease }, r0);

    // assentou (escala 1, sem deslocamento): a origem volta pro centro sem salto; o que vier depois escala pelo meio
    tl.set(cam, { transformOrigin: "50% 50%" }, r0 + M.chegada.dur);
    // segura: brilho especular passa UMA vez; câmera aproxima bem devagar; linha entra por máscara
    tl.fromTo(sheen, { xPercent: -120, opacity: 1 }, { xPercent: 330, opacity: 1, duration: .9, ease: inOut }, +el.dataset.brilhoEm);
    tl.to(sheen, { opacity: 0, duration: .01 }, +el.dataset.brilhoEm + .9);
    tl.to(cam, { scale: 1.03, duration: Math.max(.1, s1 - s0 + (s0 - r0) - M.chegada.dur), ease: "power1.inOut" }, r0 + M.chegada.dur);
    // linha por máscara; invisível fora da vez (o check não conta texto escondido atrás da máscara)
    if (lin) { tl.set(lin, { autoAlpha: 0 }, 0); tl.set(lin, { autoAlpha: 1 }, +el.dataset.linhaEm);
      mola(lin, { yPercent: 115 }, { yPercent: 0 }, +el.dataset.linhaEm, M.entrada); }
  });

  // ---- trio de recursos: nascem do herói, um aceso por vez, voltam pra ele ----
  $$("[data-rc='trio']").forEach(el => {
    const itens = [...el.querySelectorAll(".rc-item")], fecha = el.dataset.fecha !== undefined ? +el.dataset.fecha : null;
    const palco = el.closest(".rc-palco") || el.parentElement, cam = palco.querySelector(".rc-cam"), hin = palco.querySelector(".rc-h-in");
    const recua = +el.dataset.recua || .86, t0 = +itens[0].dataset.em;
    // o herói recua e perde um pouco de foco: a profundidade passa pros cards
    if (cam) tl.to(cam, { scale: recua, duration: M.padrao.dur, ease: M.padrao.ease }, t0 - .12);
    if (hin) tl.to(hin, { filter: "blur(3px) brightness(.62)", duration: M.padrao.dur, ease: M.padrao.ease }, t0 - .12);
    itens.forEach((it, i) => {
      const t = +it.dataset.em, x = +it.dataset.x, y = +it.dataset.y, card = it.querySelector(".rc-item-in");
      // nasce do centro do herói, menor e desfocado, e chega no lugar com um quique
      tl.fromTo(it, { x: x * .15, y: y * .15, scale: .35, opacity: 0, filter: "blur(16px)" },
        { x, y, scale: 1, opacity: 1, filter: "blur(0px)", duration: M.chegada.dur, ease: M.chegada.ease }, t);
      tl.fromTo(it, { rotationY: x > 0 ? -16 : 16 }, { rotationY: 0, duration: M.entrada.dur, ease: M.entrada.ease }, t);
      // um aceso por vez: acende quando é a vez dele e apaga quando o próximo chega
      const ac = +it.dataset.acende, prox = i + 1 < itens.length ? +itens[i + 1].dataset.acende : null;
      tl.fromTo(card, { "--aceso": 0 }, { "--aceso": 1, duration: .2, ease: suave }, ac);
      if (prox !== null) { tl.to(card, { "--aceso": 0, duration: .25, ease: suave }, prox); tl.to(it, { opacity: .82, scale: .94, duration: M.padrao.dur, ease: M.padrao.ease }, prox); }
    });
    if (fecha !== null) {
      itens.forEach((it, i) => tl.to(it, { x: 0, y: 0, scale: .25, opacity: 0, filter: "blur(10px)", duration: M.padrao.dur, ease: "power2.in" }, fecha + i * .05));
      if (hin) tl.to(hin, { filter: "blur(0px) brightness(1)", duration: M.padrao.dur, ease: M.padrao.ease }, fecha);
    }
  });
})();
