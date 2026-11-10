// ESTILO AZULEJO / MOSAICO. Parede de azulejo pintado à mão: vidrado branco, padrão na cor da marca (o "cobalto"),
// cada peça um pouco diferente (espessura, matiz), sombreado de grisalha na borda, faixa de brilho que cruza o vidrado.
// As peças ACENDEM em ordem de distância de um ponto (nunca aparecem por fade): biscoito de barro -> vidrado com lampejo.
// Estilo próprio do módulo (o lemo-opuscar não tem azulejo); a ideia de "aparecer acendendo" vem da gramática de luz dos estilos dele.
const AZULEJO = (() => {
  const { rng, clamp, lerp, mix, css, rgb, hash2, mol } = EST;
  function paleta() {
    const dest = rgb("--dest");
    return { vidrado: rgb("#F3EFE6"), cobalto: mix(dest, "#0B1E5B", .18), cobaltoClaro: mix(dest, "#F3EFE6", .45),
      rejunte: mix("--bg", "#CFC6B6", .7), barro: mix("--bg", "#C49A74", .8), tinta: mix(dest, "#0A0F24", .55) };
  }
  // pincelada: caminho com tremor de mão (o padrão é pintado, não vetorial)
  const mao = (r, a) => (r() - .5) * a;
  function pinta(g, s, r, P, lisa) {
    const c = P.cobalto, cc = P.cobaltoClaro, esp = 1 + mao(r, .18), deriva = mao(r, .12);
    const cor = mix(c, deriva > 0 ? "#2B1B6B" : "#0E3A6E", Math.abs(deriva)), corC = mix(cc, cor, .15);
    g.save(); g.lineJoin = g.lineCap = "round";
    // vidrado: almofada clara no canto de cima, levemente mais grosso no centro
    const v = mix(P.vidrado, mix(P.vidrado, "#E9DFC8", 1), r() * .35);
    g.fillStyle = css(v); g.fillRect(0, 0, s, s);
    const al = g.createRadialGradient(s * .3, s * .25, 0, s * .3, s * .25, s * .9); al.addColorStop(0, "rgba(255,255,255,.35)"); al.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = al; g.fillRect(0, 0, s, s);
    if (!lisa) {
      // cantos: quarto de roda em aguada + anel escuro (fecha uma roda inteira com os vizinhos)
      [[0, 0], [s, 0], [0, s], [s, s]].forEach(([x, y]) => {
        g.fillStyle = css(corC, .78); g.beginPath(); g.arc(x + mao(r, 2), y + mao(r, 2), s * .38 * esp, 0, Math.PI * 2); g.fill();
        g.strokeStyle = css(cor, .92); g.lineWidth = s * .024 * esp; g.beginPath(); g.arc(x, y, s * .27 * esp, 0, Math.PI * 2); g.stroke();
        g.fillStyle = css(cor, .95); g.beginPath(); g.arc(x, y, s * .1 * esp, 0, Math.PI * 2); g.fill();
      });
      // losango que liga os meios das bordas (continua no vizinho)
      g.strokeStyle = css(cor, .88); g.lineWidth = s * .02 * esp; g.beginPath();
      [[.5, .02], [.98, .5], [.5, .98], [.02, .5], [.5, .02]].forEach(([u, w], i) => (i ? g.lineTo(u * s + mao(r, 1.5), w * s + mao(r, 1.5)) : g.moveTo(u * s, w * s))); g.stroke();
      // quadrifólio central em cobalto cheio, olho branco
      g.fillStyle = css(cor, .93);
      [[0, -1], [1, 0], [0, 1], [-1, 0]].forEach(([dx, dy]) => { g.beginPath(); g.ellipse(s * (.5 + dx * .105), s * (.5 + dy * .105), s * .1 * esp, s * .1 * esp, 0, 0, Math.PI * 2); g.fill(); });
      g.fillStyle = css(v); g.beginPath(); g.arc(s * .5, s * .5, s * .045, 0, Math.PI * 2); g.fill();
      // pontinhos nos meios das bordas
      g.fillStyle = css(cor, .9); [[.5, 0], [1, .5], [.5, 1], [0, .5]].forEach(([u, w]) => { g.beginPath(); g.arc(u * s, w * s, s * .05 * esp, 0, Math.PI * 2); g.fill(); });
    }
    // craquelê fino do vidrado
    g.strokeStyle = "rgba(60,50,30,.07)"; g.lineWidth = .7;
    for (let k = 0; k < 5; k++) { let x = r() * s, y = r() * s; g.beginPath(); g.moveTo(x, y); for (let j = 0; j < 4; j++) { x += mao(r, s * .3); y += mao(r, s * .3); g.lineTo(x, y); } g.stroke(); }
    // grisalha: o vidrado escorre e escurece na borda (3 traços a .14/.16/.22)
    [[.14, 2], [.16, 5], [.22, 1]].forEach(([a, d]) => { g.strokeStyle = `rgba(40,30,20,${a})`; g.lineWidth = d === 1 ? 1.5 : 3; g.strokeRect(d, d, s - 2 * d, s - 2 * d); });
    g.restore();
  }
  function sprites(s, n, P, seed) { const out = []; for (let k = 0; k <= n; k++) { const c = document.createElement("canvas"); c.width = c.height = s;
    pinta(c.getContext("2d"), s, rng(seed + k * 31), P, k === n); out.push(c); } return out; }  // o último é a peça lisa (cartela)
  /* parede(sel, op): op = { tam: 180, junta: 5, origem: [x, y] (de onde a onda acende), t0: .2, passo: .0011 s/px,
     cartela: [c0, r0, c1, r1] (peças lisas pro texto, com moldura pintada), biscoito: true (barro antes de acender),
     faixa: [t0, t1] (brilho que cruza o vidrado), seed } */
  function parede(sel, op = {}) {
    const P = paleta(), s = op.tam || 180, j = op.junta ?? 5, seed = op.seed || 5, V = sprites(s, 6, P, seed);
    let cart = op.cartela;
    return EST.tela(sel, (g, t, W, H) => {
      const cols = Math.ceil(W / s) + 1, rows = Math.ceil(H / s) + 1, ox = (W - cols * s) / 2, oy = (H - rows * s) / 2;
      const [px, py] = op.origem || [W / 2, H / 2];
      g.fillStyle = css(P.rejunte); g.fillRect(0, 0, W, H);
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const x = ox + c * s, y = oy + r * s, d = Math.hypot(x + s / 2 - px, y + s / 2 - py), T = (op.t0 ?? .2) + d * (op.passo ?? .0011) + hash2(c, r) * .05;
        const lisa = cart && c >= cart[0] && c <= cart[2] && r >= cart[1] && r <= cart[3];
        if (t < T) { if (op.biscoito !== false) { g.fillStyle = css(mix(P.barro, "#000", hash2(c + 3, r) * .12)); g.fillRect(x + j / 2 + 3, y + j / 2 + 3, s - j - 6, s - j - 6); } continue; }
        const k = mol(t, T, M.chegada), sc = lerp(.86, 1, k), m = (s - j) * sc, sp = lisa ? V[6] : V[(hash2(c, r + 7) * 6) | 0];
        g.save(); g.translate(x + s / 2, y + s / 2); g.rotate(mao(rng(c * 97 + r), .012)); g.drawImage(sp, -m / 2, -m / 2, m, m);
        const fl = Math.exp(-(t - T) / .16) * .55; if (fl > .01) { g.globalCompositeOperation = "lighter"; g.fillStyle = `rgba(255,250,235,${fl})`; g.fillRect(-m / 2, -m / 2, m, m); }
        g.restore();
      }
      if (cart) { // moldura pintada em volta da cartela: dupla, cobalto, só depois que todas as peças dela acenderam
        const x0 = ox + cart[0] * s + 14, y0 = oy + cart[1] * s + 14, x1 = ox + (cart[2] + 1) * s - 14, y1 = oy + (cart[3] + 1) * s - 14;
        const Tm = (op.t0 ?? .2) + Math.hypot((x0 + x1) / 2 - px, (y0 + y1) / 2 - py) * (op.passo ?? .0011) + .25, p = clamp((t - Tm) / .6);
        if (p > 0) { const r2 = rng(seed + 9); g.save(); g.strokeStyle = css(P.cobalto, .95); g.lineJoin = "round";
          [[0, 7], [16, 3]].forEach(([d, w]) => { g.lineWidth = w; g.beginPath(); const per = [[x0 + d, y0 + d], [x1 - d, y0 + d], [x1 - d, y1 - d], [x0 + d, y1 - d], [x0 + d, y0 + d]];
            const tot = per.length - 1, ate = p * tot; per.forEach(([a, b], i) => { if (i > ate + 1) return; const f = Math.min(1, ate - (i - 1)), q = i ? [lerp(per[i - 1][0], a, f), lerp(per[i - 1][1], b, f)] : [a, b];
              i ? g.lineTo(q[0] + mao(r2, 1.2), q[1] + mao(r2, 1.2)) : g.moveTo(a, b); }); g.stroke(); }); g.restore(); }
      }
      // faixa de brilho: banda diagonal estreita (<= 20 % do quadro) passando pelo vidrado
      if (op.faixa) { const p = clamp((t - op.faixa[0]) / (op.faixa[1] - op.faixa[0])); if (p > 0 && p < 1) {
        const cx = lerp(-W * .3, W * 1.3, EST.eio(p)), gr = g.createLinearGradient(cx - 260, 0, cx + 260, H * .35);
        gr.addColorStop(0, "rgba(255,255,255,0)"); gr.addColorStop(.5, "rgba(255,255,255,.22)"); gr.addColorStop(1, "rgba(255,255,255,0)");
        g.save(); g.globalCompositeOperation = "soft-light"; g.fillStyle = gr; g.fillRect(0, 0, W, H); g.globalCompositeOperation = "lighter"; g.globalAlpha = .35; g.fillRect(0, 0, W, H); g.restore(); } }
    }, op);
  }
  return { paleta, parede, sprites };
})();
