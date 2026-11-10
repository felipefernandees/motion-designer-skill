// ESTILO NANQUIM / AQUARELA ORIENTAL. 60 a 80 % de papel vazio; as coisas são PINTADAS em cena, traço por traço.
// Traço = linha central x pressão x ruído de largura + cerdas de pincel seco; aguada = 3 passadas tremidas a 1/3 de opacidade.
// Gramática dos estilos ink-wash e watercolor do lemo-opuscar (LemoLab, MIT), código escrito do zero: ver NOTICE.
const NANQUIM = (() => {
  const { rng, clamp, lerp, mix, css, rgb } = EST;
  const TONS = [.96, .82, .6, .34, .16];  // 5 tons de tinta (opacidade)
  const tinta = () => rgb(getComputedStyle(document.getElementById("root")).getPropertyValue("--e-tinta").trim() || "#1A1714");
  // pressão: entra, carrega, alivia (perfil de pincel)
  const pressao = { cheio: u => Math.sin(Math.PI * Math.pow(u, .8)) * .85 + .15 * (1 - u),
    agulha: u => Math.pow(Math.sin(Math.PI * u), .6) * (1 - u * .5), lamina: u => (u < .12 ? u / .12 : 1) * (1 - Math.pow(u, 3) * .8) };
  function amostra(pts, passo = 3) { const out = []; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / passo));
    for (let j = 0; j < n; j++) out.push([lerp(a[0], b[0], j / n), lerp(a[1], b[1], j / n)]); } out.push(pts[pts.length - 1]); return out; }
  function suave(pts) { if (pts.length < 3) return pts; const o = [pts[0]]; for (let i = 1; i < pts.length - 1; i++) { const a = pts[i - 1], b = pts[i], c = pts[i + 1];
    for (let k = 0; k < 6; k++) { const u = k / 6, m1 = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], m2 = [(b[0] + c[0]) / 2, (b[1] + c[1]) / 2];
      o.push([(1 - u) * (1 - u) * m1[0] + 2 * u * (1 - u) * b[0] + u * u * m2[0], (1 - u) * (1 - u) * m1[1] + 2 * u * (1 - u) * b[1] + u * u * m2[1]]); } } o.push(pts[pts.length - 1]); return o; }
  // traço de pincel pintado até a fração p (0..1). op: {larg, tom (0..4), seed, perfil, cerdas}
  function traco(g, pts, p = 1, op = {}) {
    if (p <= 0) return; const P = amostra(suave(pts)), r = rng(op.seed || 1), W = op.larg || 18, f = pressao[op.perfil || "cheio"], cor = op.cor ? rgb(op.cor) : tinta();
    const N = Math.max(2, Math.floor(P.length * clamp(p))), lado = [], ruido = [];
    for (let i = 0; i < P.length; i++) ruido.push((r() - .5) * .44);
    for (let i = 0; i < N; i++) { const u = i / (P.length - 1), a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
      const w = W * f(u) * (1 + (ruido[i] + ruido[Math.max(0, i - 1)] + ruido[Math.min(P.length - 1, i + 1)]) / 3); lado.push([P[i], -dy / l, dx / l, w]); }
    // corpo (opacidade ~.6 do tom) e borda mais escura onde a tinta acumula
    g.save(); g.fillStyle = css(cor, TONS[op.tom ?? 0] * .62); g.beginPath();
    lado.forEach(([q, nx, ny, w], i) => (i ? g.lineTo(q[0] + nx * w / 2, q[1] + ny * w / 2) : g.moveTo(q[0] + nx * w / 2, q[1] + ny * w / 2)));
    for (let i = lado.length - 1; i >= 0; i--) { const [q, nx, ny, w] = lado[i]; g.lineTo(q[0] - nx * w / 2, q[1] - ny * w / 2); } g.closePath(); g.fill();
    // cerdas: linhas finas que se rompem (pincel seco) com fim sorteado de .72 a 1 do comprimento
    const nc = op.cerdas ?? 7; g.lineCap = "round";
    for (let c = 0; c < nc; c++) { const off = (c / (nc - 1) - .5) * .9, fim = .72 + r() * .28, quebra = r(), al = .35 + r() * .45; g.strokeStyle = css(cor, TONS[op.tom ?? 0] * al);
      g.lineWidth = Math.max(.8, W * .09); g.beginPath(); let on = false;
      lado.forEach(([q, nx, ny, w], i) => { const u = i / (P.length - 1); if (u > fim) return; const seco = Math.sin(u * 23 + c * 4.1 + quebra * 6) > .55 + u * .3;
        const x = q[0] + nx * w * off, y = q[1] + ny * w * off; if (seco) { on = false; return; } on ? g.lineTo(x, y) : g.moveTo(x, y); on = true; }); g.stroke(); }
    g.restore();
  }
  // aguada: o mesmo polígono em 3 passadas tremidas, cada uma a 1/3 (a borda escurece onde elas discordam)
  function aguada(g, poly, a = 1, op = {}) {
    if (a <= 0) return; const r = rng(op.seed || 3), cor = op.cor ? rgb(op.cor) : tinta(), al = (op.forca ?? .34) * a;
    g.save(); g.filter = `blur(${op.borrao ?? 1.4}px)`;
    for (let k = 0; k < 3; k++) { g.fillStyle = css(cor, al / 3); g.beginPath(); poly.forEach(([x, y], i) => { const jx = (r() - .5) * (op.tremor ?? 7), jy = (r() - .5) * (op.tremor ?? 7); i ? g.lineTo(x + jx, y + jy) : g.moveTo(x + jx, y + jy); }); g.closePath(); g.fill(); }
    g.restore();
  }
  // névoa cor de papel subindo (transição e profundidade das montanhas)
  function nevoa(g, y, h, a, W) { const gr = g.createLinearGradient(0, y + h, 0, y); const pp = getComputedStyle(document.getElementById("root")).getPropertyValue("--e-papel").trim() || "#F2ECDE";
    gr.addColorStop(0, pp); gr.addColorStop(1, "rgba(0,0,0,0)"); g.save(); g.globalAlpha = a; g.fillStyle = gr; g.fillRect(0, y, W, h); g.restore(); }
  function montanha(x0, x1, base, alt, seed) { const r = rng(seed), pts = [[x0, base]], n = 9; for (let i = 0; i <= n; i++) { const u = i / n, x = lerp(x0, x1, u); pts.push([x, base - alt * Math.pow(Math.sin(Math.PI * u), 1.4) * (.75 + r() * .35)]); } pts.push([x1, base]); return pts; }
  function palco(sel, desenha, op = {}) { return EST.tela(sel, (g, t, W, H) => { g.clearRect(0, 0, W, H); desenha(g, t, W, H); }, op); }
  // selo vermelho (carimbo): entra com estalo e assenta, como pressionado
  const carimba = (sel, t) => { tl.fromTo(sel, { scale: 1.6, opacity: 0, rotation: -8 }, { scale: 1, opacity: 1, rotation: -3, duration: M.estalo.dur, ease: M.estalo.ease }, t); };
  return { TONS, traco, aguada, nevoa, montanha, palco, carimba, pressao };
})();
