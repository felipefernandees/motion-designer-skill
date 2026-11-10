// Módulo ESTILOS · base comum a todos os estilos (entra depois do kit.js: já enxerga tl, M, mola, DUR, FPS, $, $$).
// Regra do render: o HyperFrames busca quadro a quadro. Nada de requestAnimationFrame, Date.now nem Math.random:
// todo desenho procedural mora num setter que o GSAP escreve (EST.quadro) e todo acaso vem de semente (EST.rng).
const EST = (() => {
  const raiz = document.getElementById("root");
  const v = n => getComputedStyle(raiz).getPropertyValue(n).trim();

  // ---- cor: qualquer cor CSS (inclusive var e color-mix) vira [r,g,b] ----
  const _c = document.createElement("canvas"); _c.width = _c.height = 1;
  const _x = _c.getContext("2d", { willReadFrequently: true });
  const _cache = {};
  function rgb(c) {
    if (Array.isArray(c)) return c;
    if (c.startsWith("--")) c = v(c);
    if (_cache[c]) return _cache[c];
    if (c.includes("color-mix") || c.includes("var(")) { const d = document.createElement("i"); d.style.color = c; raiz.appendChild(d); c = getComputedStyle(d).color; d.remove(); }
    _x.clearRect(0, 0, 1, 1); _x.fillStyle = "#000"; _x.fillStyle = c; _x.fillRect(0, 0, 1, 1);
    const p = _x.getImageData(0, 0, 1, 1).data; return (_cache[c] = [p[0], p[1], p[2]]);
  }
  const lerp = (a, b, t) => a + (b - a) * t;
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const mix = (a, b, t) => { a = rgb(a); b = rgb(b); return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; };
  const css = (r, a = 1) => (a >= 1 ? `rgb(${r[0] | 0},${r[1] | 0},${r[2] | 0})` : `rgba(${r[0] | 0},${r[1] | 0},${r[2] | 0},${a})`);
  const hex = r => "#" + rgb(r).map(x => Math.round(clamp(x, 0, 255)).toString(16).padStart(2, "0")).join("");
  const luma = c => { const r = rgb(c); return (r[0] * .299 + r[1] * .587 + r[2] * .114) / 255; };
  // tom da marca puxado pra um papel/fundo (t = 0 é a marca pura)
  const tom = (base, alvo, t) => hex(mix(base, alvo, t));

  // ---- acaso com semente ----
  function rng(seed = 1) { let a = seed >>> 0 || 1; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const hash = n => { n = Math.sin(n * 127.1 + 311.7) * 43758.5453; return n - Math.floor(n); };
  const hash2 = (x, y) => { const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return n - Math.floor(n); };
  const sm = t => t * t * (3 - 2 * t);
  function ruido(x, y) { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = sm(xf), w = sm(yf);
    return lerp(lerp(hash2(xi, yi), hash2(xi + 1, yi), u), lerp(hash2(xi, yi + 1), hash2(xi + 1, yi + 1), u), w); }
  function fbm(x, y, o = 4) { let s = 0, a = .5, f = 1, n = 0; for (let i = 0; i < o; i++) { s += a * ruido(x * f, y * f); n += a; a *= .5; f *= 2.03; } return s / n; }

  // ---- tempo: curvas e fases (pra desenho em canvas, que não passa por tween) ----
  const fase = (t, a, b) => clamp((t - a) / (b - a));
  const ss = t => sm(clamp(t));
  const eo = t => 1 - Math.pow(1 - clamp(t), 3);
  const eio = t => { t = clamp(t); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  // mola do kit dentro do canvas: m = M.chegada / M.estalo ... (mesma física dos tweens)
  const mol = (t, a, m = M.chegada) => { const p = clamp((t - a) / m.dur); return m.ease(p); };
  const quadroDe = t => Math.round(t * FPS);
  // cubic-bezier como função de ease (GSAP aceita função): bezier(.45, 0, .15, 1) é o morph padrão de interface
  function bezier(x1, y1, x2, y2) {
    const A = (a, b) => 1 - 3 * b + 3 * a, B = (a, b) => 3 * b - 6 * a, C = a => 3 * a;
    const f = (t, a, b) => ((A(a, b) * t + B(a, b)) * t + C(a)) * t, df = (t, a, b) => 3 * A(a, b) * t * t + 2 * B(a, b) * t + C(a);
    return x => { if (x <= 0) return 0; if (x >= 1) return 1; let t = x; for (let i = 0; i < 8; i++) { const d = df(t, x1, x2); if (Math.abs(d) < 1e-6) break; t -= (f(t, x1, x2) - x) / d; } return f(t, y1, y2); };
  }

  // ---- ponte com a timeline: fn(t) roda em todo quadro de t0 a t1 (o render escreve o setter) ----
  function quadro(fn, t0 = 0, t1 = DUR) {
    const o = { _t: -1 };
    Object.defineProperty(o, "t", { get() { return this._t; }, set(x) { this._t = x; fn(x); } });
    tl.fromTo(o, { t: t0 }, { t: t1, duration: Math.max(.001, t1 - t0), ease: "none" }, t0);
    return o;
  }
  // canvas do tamanho do quadro (ou do elemento) com desenho guiado pelo tempo
  function tela(sel, desenha, op = {}) {
    const el = typeof sel === "string" ? $(sel) : sel; if (!el) return null;
    const caixa = el.tagName === "CANVAS" ? el.parentElement : el;  // o canvas tem 300x150 de fábrica: mede o palco
    // a cena pode estar escondida (display:none) quando o script roda: aí vale o tamanho declarado da composição
    const W = op.w || caixa.clientWidth || +raiz.dataset.width, H = op.h || caixa.clientHeight || +raiz.dataset.height, k = op.escala || 1;
    const cv = el.tagName === "CANVAS" ? el : el.appendChild(document.createElement("canvas"));
    cv.width = Math.round(W * k); cv.height = Math.round(H * k); cv.style.width = W + "px"; cv.style.height = H + "px";
    const g = cv.getContext("2d"); if (k !== 1) g.setTransform(k, 0, 0, k, 0, 0);
    quadro(t => { g.save(); desenha(g, t, W, H); g.restore(); }, op.de ?? 0, op.ate ?? DUR);
    return { cv, g, W, H };
  }

  // ---- textura: ladrilho de ruído (gerado uma vez, com semente) ----
  function ladrilho(tam = 256, seed = 7, op = {}) {
    const c = document.createElement("canvas"); c.width = c.height = tam;
    const g = c.getContext("2d"), im = g.createImageData(tam, tam), r = rng(seed), d = im.data;
    for (let i = 0; i < tam * tam; i++) { const n = op.fbm ? fbm((i % tam) / op.fbm, ((i / tam) | 0) / op.fbm, 3) * 255 : r() * 255; d[i * 4] = d[i * 4 + 1] = d[i * 4 + 2] = n; d[i * 4 + 3] = 255; }
    g.putImageData(im, 0, 0); return c.toDataURL();
  }
  // grão de filme VIVO: o ladrilho anda a cada quadro (posição por hash do quadro), sem relógio próprio
  function grao(sel = ".e-grao", forca) {
    $$(sel).forEach((el, k) => {
      el.style.backgroundImage = `url(${ladrilho(256, 11 + k)})`;
      if (forca !== undefined) el.style.opacity = forca;
      quadro(t => { const f = quadroDe(t); el.style.backgroundPosition = `${(hash(f) * 256) | 0}px ${(hash(f + 91.7) * 256) | 0}px`; });
    });
  }
  // fibra de papel (estática, só onde o estilo pede papel): ladrilho de fbm + fibras curtas
  function fibra(tam = 512, seed = 3, op = {}) {
    const c = document.createElement("canvas"); c.width = c.height = tam; const g = c.getContext("2d"), r = rng(seed);
    const im = g.createImageData(tam, tam), d = im.data;
    for (let y = 0; y < tam; y++) for (let x = 0; x < tam; x++) { const n = 128 + (fbm(x / 22, y / 22, 3) - .5) * (op.nuvem ?? 70) + (r() - .5) * (op.dente ?? 26), i = (y * tam + x) * 4; d[i] = d[i + 1] = d[i + 2] = n; d[i + 3] = 255; }
    g.putImageData(im, 0, 0);
    const fib = (n, cor) => { g.strokeStyle = cor; for (let i = 0; i < n; i++) { const x = r() * tam, y = r() * tam, a = r() * Math.PI, l = 6 + r() * 22;
      for (const dx of [0, tam, -tam]) for (const dy of [0, tam, -tam]) { g.beginPath(); g.moveTo(x + dx, y + dy); g.quadraticCurveTo(x + dx + Math.cos(a + .6) * l * .5, y + dy + Math.sin(a + .6) * l * .5, x + dx + Math.cos(a) * l, y + dy + Math.sin(a) * l); g.lineWidth = .5 + r() * .8; g.stroke(); } } };
    fib(op.claras ?? 700, "rgba(255,255,255,.35)"); fib(op.escuras ?? 260, "rgba(0,0,0,.22)");
    return c.toDataURL();
  }
  function papel(sel = ".e-fibra", op = {}) { const u = fibra(op.tam || 512, op.seed || 3, op); $$(sel).forEach(el => { el.style.backgroundImage = `url(${u})`; }); }

  // ---- traço que se desenha (SVG path/line/polyline): t0..t1 ----
  function desenha(sel, t0, t1, ease = "power2.inOut") {
    $$(typeof sel === "string" ? sel : [sel]).forEach(p => { const L = p.getTotalLength ? p.getTotalLength() : 1000;
      p.style.strokeDasharray = L; tl.fromTo(p, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: t1 - t0, ease }, t0); });
  }
  // entrada por máscara: o conteúdo desliza de dentro do recorte (texto grande, regra 10 da camada premium)
  function mascara(sel, t, op = {}) {
    $$(sel).forEach((el, i) => { const de = op.de || "100%";
      tl.fromTo(el, { yPercent: parseFloat(de), opacity: 1 }, { yPercent: 0, duration: (op.dur || M.entrada.dur), ease: (op.ease || M.entrada.ease) }, t + i * (op.passo ?? .06)); });
  }
  // atalhos declarativos que todo estilo entende: data-e-mascara="t", data-e-traco="t0,t1"
  function atalhos() {
    $$("[data-e-mascara]").forEach(el => mascara(el.querySelectorAll(":scope > .e-m > *").length ? el.querySelectorAll(":scope > .e-m > *") : [el.firstElementChild], +el.dataset.eMascara));
    $$("[data-e-traco]").forEach(el => { const [a, b] = el.dataset.eTraco.split(",").map(Number); desenha([el], a, b); });
  }

  return { v, rgb, mix, css, hex, luma, tom, lerp, clamp, rng, hash, hash2, ruido, fbm, fase, ss, eo, eio, mol, quadroDe, bezier, quadro, tela,
           ladrilho, grao, fibra, papel, desenha, mascara, atalhos };
})();
