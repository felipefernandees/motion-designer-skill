// ESTILO BLUEPRINT TÉCNICO. Só azul e branco (a cor da marca entra UMA vez, no carimbo). A folha tem ruído de cópia
// heliográfica, grade fina e marcas de dobra. O desenho acontece na ordem de prancheta: eixo, contorno, detalhe,
// hachura, cota, balão, rótulo. Gramática do estilo blueprint do lemo-opuscar (LemoLab, MIT), código escrito do zero: ver NOTICE.
const BLUEPRINT = (() => {
  const { rng, clamp, lerp, mix, css, rgb, fbm, eio } = EST;
  const ORDEM = { eixo: 0, contorno: 1, linha: 1, retangulo: 1, circulo: 1, detalhe: 2, hachura: 3, cota: 4, balao: 5, rotulo: 6, texto: 6 };
  function paleta() {
    // azul de cópia: se a marca já é azul, puxa dela; senão, o azul clássico
    const d = rgb("--dest"), azul = d[2] > d[0] * 1.25 && d[2] > d[1] ? mix(d, "#1E3F86", .55) : rgb("#1E3F86");
    return { escuro: mix(azul, "#0B1C44", .45), claro: mix(azul, "#3567B8", .5), giz: [236, 243, 255] };
  }
  // folha: fbm entre os dois azuis + grade menor/maior + dobras (uma vez, num canvas fora da tela)
  function folha(W, H, seed = 2) {
    const P = paleta(), c = document.createElement("canvas"), k = 4; c.width = W / k; c.height = H / k; const g = c.getContext("2d"), im = g.createImageData(c.width, c.height), r = rng(seed);
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) { const n = fbm(x / 60 + seed, y / 60, 4) * .85 + r() * .15, q = mix(P.escuro, P.claro, n), i = (y * c.width + x) * 4;
      im.data[i] = q[0]; im.data[i + 1] = q[1]; im.data[i + 2] = q[2]; im.data[i + 3] = 255; }
    g.putImageData(im, 0, 0);
    const f = document.createElement("canvas"); f.width = W; f.height = H; const h = f.getContext("2d"); h.imageSmoothingEnabled = true; h.drawImage(c, 0, 0, W, H);
    [[24, .07, .5], [120, .14, 1]].forEach(([p, a, lw]) => { h.strokeStyle = css(P.giz, a); h.lineWidth = lw; h.beginPath();
      for (let x = 0; x <= W; x += p) { h.moveTo(x + .5, 0); h.lineTo(x + .5, H); } for (let y = 0; y <= H; y += p) { h.moveTo(0, y + .5); h.lineTo(W, y + .5); } h.stroke(); });
    [[W / 3, 0, W / 3, H], [W * 2 / 3, 0, W * 2 / 3, H], [0, H / 2, W, H / 2]].forEach(([a, b, c2, d2]) => { // dobras: claro de um lado, escuro do outro
      const v = a === c2; h.fillStyle = "rgba(255,255,255,.035)"; v ? h.fillRect(a - 18, 0, 18, H) : h.fillRect(0, b - 18, W, 18);
      h.fillStyle = "rgba(0,10,40,.08)"; v ? h.fillRect(a, 0, 14, H) : h.fillRect(0, b, W, 14); });
    const vg = h.createRadialGradient(W / 2, H / 2, H * .3, W / 2, H / 2, W * .75); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,8,30,.45)"); h.fillStyle = vg; h.fillRect(0, 0, W, H);
    return f;
  }
  // traço de giz técnico: linha parcial (p 0..1) com leve variação de pressão
  function parcial(g, pts, p) { if (p <= 0) return; let tot = 0; const L = []; for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); L.push(l); tot += l; }
    let ate = tot * clamp(p); g.beginPath(); g.moveTo(...pts[0]); for (let i = 1; i < pts.length && ate > 0; i++) { const f = Math.min(1, ate / L[i - 1]);
      g.lineTo(lerp(pts[i - 1][0], pts[i][0], f), lerp(pts[i - 1][1], pts[i][1], f)); ate -= L[i - 1]; } g.stroke(); }
  const ret = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]];
  const roda = (x, y, r, n = 64) => Array.from({ length: n + 1 }, (_, i) => [x + Math.cos(-Math.PI / 2 + i / n * Math.PI * 2) * r, y + Math.sin(-Math.PI / 2 + i / n * Math.PI * 2) * r]);
  function seta(g, x, y, a, s) { g.beginPath(); g.moveTo(x, y); g.lineTo(x - Math.cos(a - .32) * s, y - Math.sin(a - .32) * s); g.lineTo(x - Math.cos(a + .32) * s, y - Math.sin(a + .32) * s); g.closePath(); g.fill(); }
  /* desenho(sel, itens, op): cada item = {tipo, ...}, desenhado em [t0, t1] (se faltar, a ordem de prancheta distribui
     entre op.inicio e op.fim; op.de/op.ate continuam sendo a janela em que o canvas desenha). Tipos: eixo {a, b}; contorno|linha {pts} | retangulo {x,y,w,h} | circulo {x,y,r};
     detalhe {pts}; hachura {x,y,w,h, ang, passo}; cota {a, b, off, texto}; balao {x, y, n, de:[x,y]}; rotulo {x, y, texto, tam} */
  function desenho(sel, itens, op = {}) {
    let fundo = null; const P = paleta(), giz = P.giz, de = op.inicio ?? .2, ate = op.fim ?? DUR * .8;  // inicio/fim = cronograma do desenho; de/ate = janela do canvas
    const ord = itens.map((it, i) => ({ ...it, _o: (ORDEM[it.tipo] ?? 1) * 100 + i })).sort((a, b) => a._o - b._o), n = ord.length;
    ord.forEach((it, i) => { if (it.t0 === undefined) { it.t0 = lerp(de, ate, i / n); it.t1 = it.t0 + Math.max(.25, (ate - de) / n * 1.6); } });
    return EST.tela(sel, (g, t, W, H) => {
      if (!fundo) fundo = folha(W, H, op.seed || 2); g.drawImage(fundo, 0, 0);
      const z = op.zoom ? op.zoom(t) : 1, lw = (w) => w * Math.pow(z, .65) / z;  // espessura não engorda com o zoom
      g.save(); if (op.camera) { const c = op.camera(t); g.translate(W / 2, H / 2); g.scale(c.k, c.k); g.translate(-c.x, -c.y); }
      g.lineCap = g.lineJoin = "round"; g.strokeStyle = css(giz, .92); g.fillStyle = css(giz, .92);
      ord.forEach(it => { const p = eio((t - it.t0) / (it.t1 - it.t0)); if (p <= 0) return; g.save();
        if (it.tipo === "eixo") { g.setLineDash([28, 8, 4, 8]); g.lineWidth = lw(1.4); g.strokeStyle = css(giz, .55); parcial(g, [it.a, it.b], p); }
        else if (it.tipo === "retangulo") { g.lineWidth = lw(it.lw || 3.2); parcial(g, ret(it.x, it.y, it.w, it.h), p); }
        else if (it.tipo === "circulo") { g.lineWidth = lw(it.lw || 3.2); parcial(g, roda(it.x, it.y, it.r), p); }
        else if (it.tipo === "contorno" || it.tipo === "linha") { g.lineWidth = lw(it.lw || 3.2); parcial(g, it.pts, p); }
        else if (it.tipo === "detalhe") { g.lineWidth = lw(it.lw || 1.6); g.strokeStyle = css(giz, .8); parcial(g, it.pts, p); }
        else if (it.tipo === "hachura") { g.beginPath(); g.rect(it.x, it.y, it.w, it.h); g.clip(); g.lineWidth = lw(1.1); g.strokeStyle = css(giz, .45);
          const a = (it.ang ?? 45) * Math.PI / 180, ps = it.passo || 14, D = it.w + it.h, m = Math.ceil(2 * D / ps * p);
          for (let k = 0; k < m; k++) { const o = -D + k * ps, cx = it.x + it.w / 2 + Math.cos(a + Math.PI / 2) * o, cy = it.y + it.h / 2 + Math.sin(a + Math.PI / 2) * o;
            g.beginPath(); g.moveTo(cx - Math.cos(a) * D, cy - Math.sin(a) * D); g.lineTo(cx + Math.cos(a) * D, cy + Math.sin(a) * D); g.stroke(); } }
        else if (it.tipo === "cota") { const [a, b] = [it.a, it.b], an = Math.atan2(b[1] - a[1], b[0] - a[0]), nx = -Math.sin(an) * (it.off || 40), ny = Math.cos(an) * (it.off || 40);
          g.lineWidth = lw(1.3); g.strokeStyle = css(giz, .75); g.fillStyle = css(giz, .85);
          parcial(g, [[a[0], a[1]], [a[0] + nx * 1.15, a[1] + ny * 1.15]], p * 2); parcial(g, [[b[0], b[1]], [b[0] + nx * 1.15, b[1] + ny * 1.15]], p * 2);
          const A = [a[0] + nx, a[1] + ny], B = [b[0] + nx, b[1] + ny], m = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], q = clamp(p * 1.4 - .2);
          parcial(g, [m, A], q); parcial(g, [m, B], q); if (q >= 1) { seta(g, A[0], A[1], an + Math.PI, 16); seta(g, B[0], B[1], an, 16); }
          if (it.texto && p > .6) { g.globalAlpha = clamp((p - .6) / .3); g.save(); g.translate(m[0], m[1]); g.rotate(Math.abs(an) > Math.PI / 2 ? an + Math.PI : an);
            g.font = `500 ${it.tam || 26}px "Geist Mono", monospace`; g.textAlign = "center"; const w = g.measureText(it.texto).width + 18;
            g.drawImage(fundo, m[0] - w / 2, m[1] - 18, w, 36, -w / 2, -18, w, 36); g.fillStyle = css(giz, 1); g.fillText(it.texto, 0, 9); g.restore(); } }
        else if (it.tipo === "balao") { g.lineWidth = lw(1.6); parcial(g, [it.de, [it.x, it.y]], clamp(p * 2)); const q = clamp(p * 2 - 1);
          if (q > 0) { g.fillStyle = css(P.escuro); g.beginPath(); g.arc(it.x, it.y, 30, 0, Math.PI * 2); g.fill(); parcial(g, roda(it.x, it.y, 30, 40), q);
            g.fillStyle = css(giz, q); g.font = `600 30px "Geist Mono", monospace`; g.textAlign = "center"; g.fillText(it.n, it.x, it.y + 11); } }
        else if (it.tipo === "rotulo" || it.tipo === "texto") { g.font = `${it.peso || 500} ${it.tam || 28}px "Geist Mono", monospace`; g.textAlign = it.alinha || "left";
          const s = it.texto, nch = Math.ceil(s.length * p); g.fillStyle = css(giz, .95); g.fillText(s.slice(0, nch), it.x, it.y); }
        g.restore(); });
      g.restore();
    }, op);
  }
  // carimbo na cor da marca: o único momento de cor do estilo
  const carimba = (sel, t) => { tl.fromTo(sel, { scale: 1.5, opacity: 0, rotation: -14 }, { scale: 1, opacity: 1, rotation: -7, duration: M.estalo.dur, ease: M.estalo.ease }, t); };
  return { paleta, folha, desenho, carimba, ORDEM };
})();
