// ESTILO PAPEL RECORTADO EM CAMADAS COM LUZ (lightbox). Folhas paralelas à tela, cada uma de uma cor chapada,
// com fibra, borda de corte feita à mão, sombra na folha de trás e uma luz âmbar atrás que vaza pelo papel.
// Gramática dos estilos papercut-red, paper-lantern e paper-popup do lemo-opuscar (LemoLab, MIT), código escrito do zero: ver NOTICE.
const PAPEL = (() => {
  const { rgb, mix, hex, css, rng, fbm, lerp, clamp } = EST;

  // ---- paleta: escada de valores da "noite" (derivada do branding) + luz âmbar fixa + a marca como material herói ----
  function paleta(modo = "noite") {
    const dest = hex(rgb("--dest")), fg = hex(rgb("--fg")), bg = hex(rgb("--bg"));
    if (modo === "dia") {
      const base = hex(mix(bg, "#EFE6D6", .6));
      return { modo, dest, destEsc: hex(rgb("--dest-esc")), luz: "#FFE3A6", creme: "#FBF5EA", tinta: hex(mix(fg, "#2B2118", .5)),
        camadas: [hex(mix(base, "#FFFFFF", .35)), hex(mix(base, dest, .08)), hex(mix(base, dest, .16)), hex(mix(mix(base, dest, .3), "#5A4636", .25)), hex(mix(dest, "#3A2418", .45))] };
    }
    const noite = hex(mix(mix("#0E1532", fg, .15), dest, .06));
    return { modo, dest, destEsc: hex(rgb("--dest-esc")), luz: "#FFB862", creme: "#F4EAD6", tinta: "#1B1712",
      camadas: [hex(mix(noite, "#6A86C2", .62)), hex(mix(noite, "#5470AE", .48)), hex(mix(noite, "#3F5A92", .34)), hex(mix(noite, "#1A2550", .15)), hex(mix(noite, "#05070F", .45))],
      ceu: noite };
  }

  // ---- textura: cinza neutro (128 = não muda) pra soft-light, com fibras claras e escuras ----
  let _grao = null;
  function grao() {
    if (_grao) return _grao;
    const N = 512, c = document.createElement("canvas"); c.width = c.height = N; const g = c.getContext("2d"), im = g.createImageData(N, N), d = im.data, r = rng(17);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const f = (fbm(x / 96, y / 96, 3) - .5) * 1.1 + (fbm(x / 9, y / 9, 2) - .5) * .35, i = (y * N + x) * 4;
      d[i] = d[i + 1] = d[i + 2] = clamp(128 + f * 48 + (r() > .994 ? -34 : 0), 0, 255); d[i + 3] = 255; }
    g.putImageData(im, 0, 0);
    const fib = (n, cor, a, len) => { g.strokeStyle = cor; g.globalAlpha = a; for (let i = 0; i < n; i++) { const x = r() * N, y = r() * N, an = r() * Math.PI, l = len * (.4 + r());
      g.lineWidth = .6 + r() * .7; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(an + .5) * l * .5, y + Math.sin(an + .5) * l * .5, x + Math.cos(an) * l, y + Math.sin(an) * l); g.stroke(); } g.globalAlpha = 1; };
    fib(700, "#fff", .22, 30); fib(260, "#000", .12, 24);
    return (_grao = c);
  }

  // ---- contorno: curva suave pelos pontos + tremor de baixa frequência (corte à mão) ----
  function curva(pts, fechada = true, passo = 4) {
    const out = [], n = pts.length; if (n < 3) return pts.slice();
    const m = i => { const a = pts[(i + n) % n], b = pts[(i + 1 + n) % n]; return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; };
    for (let i = fechada ? 0 : 1; i < (fechada ? n : n - 1); i++) {
      const s = fechada ? m(i - 1) : (i === 1 ? pts[0] : m(i - 1)), c = pts[i], e = fechada ? m(i) : (i === n - 2 ? pts[n - 1] : m(i));
      const L = Math.hypot(c[0] - s[0], c[1] - s[1]) + Math.hypot(e[0] - c[0], e[1] - c[1]), k = Math.max(2, Math.ceil(L / passo));
      for (let j = 0; j < k; j++) { const u = j / k, a = (1 - u) * (1 - u), b = 2 * u * (1 - u), cc = u * u; out.push([a * s[0] + b * c[0] + cc * e[0], a * s[1] + b * c[1] + cc * e[1]]); }
    }
    if (!fechada) out.push(pts[n - 1]); return out;
  }
  function treme(poly, amp = 1.2, seed = 1, freq = .05) {
    let s = 0; const out = [], h = (j, k) => { const x = Math.sin(j * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
    for (let i = 0; i < poly.length; i++) { if (i) s += Math.hypot(poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1]);
      const a = poly[Math.max(0, i - 1)], b = poly[Math.min(poly.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1;
      const x = s * freq, j = Math.floor(x), f = x - j, u = f * f * (3 - 2 * f), nz = (h(j, seed) * (1 - u) + h(j + 1, seed) * u - .5) * 2 + (h(i, seed + 7) - .5) * .3;
      out.push([poly[i][0] - dy / l * nz * amp, poly[i][1] + dx / l * nz * amp]); }
    return out;
  }
  const corta = (pts, amp = 1.2, seed = 1, fechada = true) => treme(curva(pts, fechada), amp, seed);
  // corte RETO (casa, placa, janela): arestas densificadas sem arredondar canto, só com o tremor da tesoura
  function reto(pts, amp = .7, seed = 1, passo = 5) { const out = []; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / passo));
    for (let j = 0; j < n; j++) out.push([a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n]); } return treme(out, amp, seed); }
  // silhueta de morros atravessando a largura (pra camadas de paisagem): base y, altura, n picos
  function morros(W, base, alt, n, seed, op = {}) {
    const r = rng(seed), pts = [[-80, op.fundo ?? 1400]], passo = (W + 160) / n;
    for (let i = 0; i <= n; i++) { const x = -80 + i * passo + (r() - .5) * passo * .3; pts.push([x - passo * .5, base - alt * (.25 + r() * .25)]); pts.push([x, base - alt * (.6 + r() * .4)]); }
    pts.push([W + 80, base - alt * .3]); pts.push([W + 80, op.fundo ?? 1400]); return pts;
  }

  // ---- folha: sprite pronto (cor + fibra + borda clara em cima / escura embaixo + furos), feito uma vez ----
  function caminho(g, poly) { g.beginPath(); g.moveTo(poly[0][0], poly[0][1]); for (let i = 1; i < poly.length; i++) g.lineTo(poly[i][0], poly[i][1]); g.closePath(); }
  function folha(polys, cor, op = {}) {
    if (typeof polys[0][0] === "number") polys = [polys];
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; polys.forEach(p => p.forEach(([x, y]) => { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }));
    const pad = 6, W = Math.ceil(x1 - x0 + pad * 2), H = Math.ceil(y1 - y0 + pad * 2), c = document.createElement("canvas"); c.width = W; c.height = H;
    const g = c.getContext("2d"), loc = p => p.map(([x, y]) => [x - x0 + pad, y - y0 + pad]), forma = () => { g.beginPath(); polys.forEach(p => { const q = loc(p); g.moveTo(q[0][0], q[0][1]); q.slice(1).forEach(v => g.lineTo(v[0], v[1])); g.closePath(); }); };
    g.fillStyle = cor; forma(); g.fill();
    if (op.degrade) { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, op.degrade[0]); gr.addColorStop(1, op.degrade[1]); g.globalCompositeOperation = "source-atop"; g.fillStyle = gr; g.fillRect(0, 0, W, H); }
    g.globalCompositeOperation = "soft-light"; g.globalAlpha = op.fibra ?? .9; g.fillStyle = g.createPattern(grao(), "repeat"); g.fillRect(0, 0, W, H); g.globalAlpha = 1;
    g.globalCompositeOperation = "destination-in"; forma(); g.fill();
    (op.furos || []).forEach(f => { g.globalCompositeOperation = "destination-out"; caminho(g, loc(f)); g.fill(); });
    g.globalCompositeOperation = "source-over";
    // borda de corte: luz na aresta de cima, escuro na de baixo (cópia deslocada recortada da própria silhueta)
    const aresta = (dy, cor) => { const t = document.createElement("canvas"); t.width = W; t.height = H; const k = t.getContext("2d");
      k.drawImage(c, 0, 0); k.globalCompositeOperation = "destination-out"; k.drawImage(c, 0, dy); k.globalCompositeOperation = "source-in"; k.fillStyle = cor; k.fillRect(0, 0, W, H);
      g.save(); g.filter = "blur(.7px)"; g.drawImage(t, 0, 0); g.restore(); };
    aresta(2.4, op.claro || "rgba(255,236,200,.38)"); aresta(-2.4, "rgba(0,0,0,.26)");
    return { c, x: x0 - pad, y: y0 - pad, w: W, h: H };
  }
  // põe a folha no quadro: sombra cresce com a profundidade z; pop = 0..1 cresce do pé (eixo único, papel num palito)
  function poe(g, f, op = {}) {
    const z = op.z ?? 1, dx = op.dx || 0, dy = op.dy || 0, pop = op.pop ?? 1; if (pop <= 0) return;
    g.save(); g.globalAlpha = op.a ?? 1;
    g.shadowColor = op.sombra || "rgba(8,6,20,.42)"; g.shadowBlur = 5 * z; g.shadowOffsetX = 2.6 * z; g.shadowOffsetY = 3.6 * z;
    if (pop < 1) { const px = f.x + f.w / 2 + dx, py = f.y + f.h + dy; g.translate(px, py); g.scale(1, pop); g.translate(-px, -py); }
    g.drawImage(f.c, f.x + dx, f.y + dy); g.restore();
  }
  // luz analítica (sem borda quadrada): soma em "lighter"
  function luz(g, x, y, R, cor, a = 1) {
    if (a <= 0) return; const [r, gg, b] = rgb(cor), gr = g.createRadialGradient(x, y, 0, x, y, R);
    for (let i = 0; i <= 6; i++) { const u = i / 6; gr.addColorStop(u, `rgba(${r},${gg},${b},${(a * Math.exp(-u * u * 4.2) * (1 - u)).toFixed(3)})`); }
    g.save(); g.globalCompositeOperation = "lighter"; g.fillStyle = gr; g.fillRect(x - R, y - R, R * 2, R * 2); g.restore();
  }
  const cintila = t => 1 + .06 * Math.sin(7.3 * t) * Math.sin(3.1 * t);
  const degrau = (t, fps = 12) => Math.floor(t * fps) / fps;   // peça recortada anda em degraus de 12 qps

  // ---- palco: monta as folhas uma vez (montar(P, W, H) devolve o que quiser) e desenha a cada quadro ----
  function palco(sel, montar, desenha, op = {}) {
    let P = null, S = null;
    return EST.tela(sel, (g, t, W, H) => {
      if (!P) { P = paleta(op.modo); S = montar(P, W, H); }
      g.fillStyle = P.ceu || P.camadas[0]; g.fillRect(0, 0, W, H);
      desenha(g, t, P, S, W, H);
    }, op);
  }
  // câmera de papel: dolly curto + parallax pela profundidade (z = 0 fundo ... 1 frente)
  const camera = (t, ch) => { let a = ch[0], b = ch[ch.length - 1]; for (let i = 1; i < ch.length; i++) if (t <= ch[i].t) { a = ch[i - 1]; b = ch[i]; break; }
    const p = EST.eio(clamp((t - a.t) / ((b.t - a.t) || 1))); return { x: lerp(a.x, b.x, p), s: lerp(a.s, b.s, p) }; };
  const paralaxe = (g, cam, z, W, H) => { const k = .35 + .65 * z, s = 1 + (cam.s - 1) * k; g.translate(W / 2, H * .6); g.scale(s, s); g.translate(-W / 2 - cam.x * k, -H * .6); };

  // placas de DOM (título e rótulos) andam junto com a câmera da sua profundidade
  function segue(sel, ch, z, W = +document.getElementById("root").dataset.width, H = +document.getElementById("root").dataset.height) {
    const el = $(sel); if (!el) return;
    EST.quadro(t => { const c = camera(t, ch), k = .35 + .65 * z, s = 1 + (c.s - 1) * k; el.style.transformOrigin = `${W / 2}px ${H * .6}px`; el.style.transform = `translate(${-c.x * k}px,0) scale(${s})`; });
  }
  // pop-up de placa (dobradiça na base): mola + degraus de 12 qps no fim
  function abre(sel, t, op = {}) { $$(sel).forEach((el, i) => { const t0 = t + i * (op.passo ?? .08);
    tl.set(el, { autoAlpha: 0 }, 0); tl.set(el, { autoAlpha: 1 }, t0);
    tl.fromTo(el, { rotationX: -90, transformPerspective: 1100, transformOrigin: "50% 100%" }, { rotationX: 0, duration: M.chegada.dur, ease: M.chegada.ease, immediateRender: false }, t0); }); }

  return { paleta, grao, curva, treme, corta, reto, morros, folha, poe, luz, cintila, degrau, palco, camera, paralaxe, segue, abre };
})();
