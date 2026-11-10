// personagem.js: personagem fofo vetorial que ATUA, num cenário de papel, desenhado num <canvas> em resolução cheia.
// O sistema de atuação (emoções com antecipação, take, pulo, mola, tempos em 12 desenhos por segundo, tabela de
// emoções) é portado do ClaudeAnimationBase (MIT, Copyright (c) 2026 John Heibel). Ver NOTICE.
// Tudo é função pura do tempo da timeline: nada sobrevive de um quadro pro outro, o render busca qualquer quadro.
//
//   import { cena, kf } from "personagem";
//   const C = cena("#tela", { bpm: 100 });
//   C.ceu().nuvem({ x: 300, y: 180 }).chao({ y: 860 });
//   const card = C.cartao({ x: 1180, y: 250, w: 480, h: 520, entra: [0.3, 0.5] });
//   const pz = card.pizza({ cx: 240, cy: 220, r: 150, valor: (t) => kf(t, [[0.9, 0], [1.9, 0.18]]) });
//   C.personagem({ x: 640, y: 860, u: 26, emocoes: [[0, "neutro"], [2, "triste"]], olhar: (t) => pz.borda(t) });

const TAU = Math.PI * 2;

// ---------------------------------------------------------------- tempo (porto do ClaudeAnimationBase, MIT)
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, x) => a + (b - a) * x;
export const ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
export const easeIn = (x) => Math.pow(clamp(x), 3);
export const backOut = (x) => { x = clamp(x); const s = 1.9; return 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
export const seg = (t, a, b) => clamp((t - a) / (b - a));
export const frac = (x) => x - Math.floor(x);
export const hash = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
/** keyframes: kf(t, [[t0, v0], [t1, v1], ...], easeFn). Valores podem ser números ou listas. */
export function kf(t, keys, e = ease) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t < keys[i][0]) {
      const [a, va] = keys[i - 1], [b, vb] = keys[i], k = e((t - a) / (b - a));
      return Array.isArray(va) ? va.map((v, j) => lerp(v, vb[j], k)) : lerp(va, vb, k);
    }
  }
  return keys[keys.length - 1][1];
}
/** Mola amortecida chutada em t0 (0 antes): assentamento, balanço de chapéu, prop que chega. */
export const amortece = (t, t0, k = 6, w = 18) => (t < t0 ? 0 : Math.exp(-k * (t - t0)) * Math.sin(w * (t - t0)));
export const aneis = (t, eventos, k = 6, w = 18) => eventos.reduce((s, e) => s + amortece(t, e, k, w), 0);
/** Segura cada desenho 2 quadros (12 por segundo), como animação à mão. */
export const emDois = (t) => Math.floor(t * 12 + 1e-6) / 12;
/** Ponto num arco de p0 a p1 com pico h acima da reta; k = 0..1. */
export const arco = (p0, p1, h, k) => [lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k) - h * 4 * k * (1 - k)];
/** Pulo: decola em t0, pousa em t1, h em unidades do corpo. Agacha antes (antecipação), estica na subida, amassa no pouso. */
export function pulo(t, t0, t1, h = 3) {
  if (t < t0 - 0.12) return { dy: 0, sq: 0 };
  if (t < t0) return { dy: 0, sq: 0.18 * ease(seg(t, t0 - 0.12, t0)) };
  if (t < t1) { const k = (t - t0) / (t1 - t0); return { dy: -h * 4 * k * (1 - k), sq: -0.16 * Math.abs(1 - 2 * k) }; }
  const a = t - t1; return { dy: 0, sq: 0.22 * Math.exp(-8 * a) * Math.cos(20 * a) };
}
/** Susto ("take") com pico em t0: amassa rápido e estica pra cima, voltando na mola. */
export function susto(t, t0, amt = 1) {
  if (t < t0 - 0.1) return { sq: 0, dy: 0 };
  if (t < t0) return { sq: 0.12 * amt * ease(seg(t, t0 - 0.1, t0)), dy: 0 };
  const a = t - t0; return { sq: -0.26 * amt * Math.exp(-6 * a) * Math.cos(16 * a), dy: -1.2 * amt * Math.exp(-7 * a) * Math.max(0, Math.cos(9 * a)) };
}
/** Tremida determinística da câmera (muda em 24 fps). */
export const tremido = (t, amt) => { const f = Math.floor(t * 24); return [(hash(f * 1.7) - 0.5) * 2 * amt, (hash(f * 2.3 + 9) - 0.5) * 2 * amt]; };

// batida: todo idle anda no mesmo pulso (sem música também)
let BPM = 100;
const bpOf = (t) => t / (60 / BPM);
const pulso = (t, k = 6) => Math.exp(-frac(bpOf(t)) * k);
const pulso2 = (t, k = 6) => Math.exp(-frac(bpOf(t) * 2) * k);

// ---------------------------------------------------------------- cor
function rgbDe(c) {
  c = String(c).trim();
  if (c[0] === "#") {
    let h = c.slice(1); if (h.length === 3) h = h.split("").map((x) => x + x).join("");
    const n = parseInt(h.slice(0, 6), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  const m = c.match(/[\d.]+/g); return m ? m.slice(0, 3).map(Number) : [0, 0, 0];
}
const hexDe = ([r, g, b]) => "#" + [r, g, b].map((v) => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, "0")).join("");
/** Mistura duas cores (qualquer CSS hex/rgb) e devolve hex. */
export const mix = (a, b, k) => { const A = rgbDe(a), B = rgbDe(b); return hexDe(A.map((v, i) => lerp(v, B[i], clamp(k)))); };
export const rgba = (c, a) => { const [r, g, b] = rgbDe(c); return `rgba(${r},${g},${b},${clamp(a)})`; };

/** Cores do branding (#root do kit) traduzidas pro mundo de papel: nada de preto ou branco puros. */
export function marca() {
  const root = document.getElementById("root") || document.documentElement, st = getComputedStyle(root);
  const v = (k, pad) => (st.getPropertyValue(k) || "").trim() || pad;
  const fundo = v("--bg", "#f5f5f7"), fg = v("--fg", "#1d1d1f"), dest = v("--dest", "#0088ff"), destEsc = v("--dest-esc", mix(dest, "#000", 0.25)), ok = v("--ok", "#34c759");
  const papel = mix(fundo, "#F3EBDC", 0.55), tinta = mix(fg, "#2B2233", 0.5);
  return {
    papel, tinta, creme: mix(papel, "#FFFBF2", 0.7),
    corpo: dest, corpoEsc: mix(destEsc, tinta, 0.15), corpoClaro: mix(dest, "#FFFFFF", 0.5),
    ceu: mix(mix(dest, "#FFFFFF", 0.62), papel, 0.35), grama: mix(ok, papel, 0.22), gramaEsc: mix(ok, tinta, 0.35),
    rosa: "#E8869E", vermelho: "#E2476E", ouro: "#F2B84B", chuva: mix("#7F9CC9", tinta, 0.15), nuvemTriste: "#A3A8C4",
    fNum: v("--f-num", "") || v("--f-display", "") || "sans-serif", fDisplay: v("--f-display", "") || "sans-serif",
  };
}

// ---------------------------------------------------------------- traço que ferve (boil) a 12 desenhos por segundo
// Cada elemento tem a SUA semente (chave + desenho atual): uma peça que se mexe nunca faz a outra ferver diferente.
let BOILN = 0, _s = 1;
const semear = (chave) => { let h = 2166136261; for (const c of chave + "|" + BOILN) h = Math.imul(h ^ c.charCodeAt(0), 16777619); _s = h >>> 0 || 1; };
const rnd = () => { _s = (_s + 0x6d2b79f5) | 0; let x = Math.imul(_s ^ (_s >>> 15), 1 | _s); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
const jit = (a) => (rnd() * 2 - 1) * a;
function lcg(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

// ---------------------------------------------------------------- geometria (porto do ClaudeAnimationBase, MIT)
export function ellPts(cx, cy, rx, ry, n = 28, j = 0, rot = 0) {
  const p = []; for (let i = 0; i < n; i++) { const a = rot + (i / n) * TAU; p.push([cx + Math.cos(a) * rx + jit(j), cy + Math.sin(a) * ry + jit(j)]); } return p;
}
export function rrPts(x, y, w, h, r, j = 0) {
  const p = [], n = 5, canto = (cx, cy, a0) => { for (let i = 0; i <= n; i++) { const a = a0 + (i / n) * Math.PI / 2; p.push([cx + Math.cos(a) * r + jit(j), cy + Math.sin(a) * r + jit(j)]); } };
  canto(x + w - r, y + r, -Math.PI / 2); canto(x + w - r, y + h - r, 0); canto(x + r, y + h - r, Math.PI / 2); canto(x + r, y + r, Math.PI);
  return p;
}
export function estrelaPts(cx, cy, r, dentro = 0.38, n = 4, rot = -Math.PI / 2) {
  const p = []; for (let i = 0; i < n * 2; i++) { const a = rot + (i * Math.PI) / n, q = i % 2 ? r * dentro : r; p.push([cx + Math.cos(a) * q, cy + Math.sin(a) * q]); } return p;
}
export function coracaoPts(cx, cy, r, n = 26) {
  const p = []; for (let i = 0; i < n; i++) { const a = (i / n) * TAU; p.push([cx + (16 * Math.pow(Math.sin(a), 3) * r) / 16, cy - ((13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) * r) / 16]); } return p;
}
/** Curva suave pelos pontos (Catmull-Rom). */
function pelos(P, n = 6) {
  if (P.length < 3) return P.slice();
  const out = [];
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
    for (let k = 0; k < n; k++) {
      const u = k / n, u2 = u * u, u3 = u2 * u;
      out.push([0, 1].map((d) => 0.5 * (2 * p1[d] + (p2[d] - p0[d]) * u + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * u2 + (3 * p1[d] - p0[d] - 3 * p2[d] + p3[d]) * u3)));
    }
  }
  out.push(P[P.length - 1]);
  return out;
}
/** Fita afinando de w0 a w1 em volta de um caminho: braço de macarrão, traço de pincel, rabo. Uma forma, um contorno. */
export function fita(P, w0, w1 = w0) {
  const C = pelos(P), n = C.length, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = C[Math.max(0, i - 1)], b = C[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, w = lerp(w0, w1, i / Math.max(1, n - 1)) / 2;
    L.push([C[i][0] - (dy / d) * w, C[i][1] + (dx / d) * w]); R.push([C[i][0] + (dy / d) * w, C[i][1] - (dx / d) * w]);
  }
  return L.concat(R.reverse());
}

// ---------------------------------------------------------------- pintura em Canvas 2D
function caminho(ctx, P, fechado = true, reto = false) {
  const n = P.length; ctx.beginPath();
  if (n < 2) return;
  if (reto || n < 3) { ctx.moveTo(P[0][0], P[0][1]); for (let i = 1; i < n; i++) ctx.lineTo(P[i][0], P[i][1]); if (fechado) ctx.closePath(); return; }
  if (fechado) {
    const m = (i) => [(P[i][0] + P[(i + 1) % n][0]) / 2, (P[i][1] + P[(i + 1) % n][1]) / 2];
    const s = m(n - 1); ctx.moveTo(s[0], s[1]);
    for (let i = 0; i < n; i++) { const q = m(i); ctx.quadraticCurveTo(P[i][0], P[i][1], q[0], q[1]); }
    ctx.closePath();
  } else {
    ctx.moveTo(P[0][0], P[0][1]);
    for (let i = 1; i < n - 1; i++) ctx.quadraticCurveTo(P[i][0], P[i][1], (P[i][0] + P[i + 1][0]) / 2, (P[i][1] + P[i + 1][1]) / 2);
    ctx.lineTo(P[n - 1][0], P[n - 1][1]);
  }
}
function caixa(P) { let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity; for (const [x, y] of P) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 }; }
/**
 * Uma forma pintada: cor chapada + aguada (luz em cima à esquerda, sombra embaixo, pigmento acumulado na borda)
 * + contorno de tinta. o: cor, claro, escuro (aguada; omita pra chapado), tinta (null = sem contorno), sw, reto, alpha.
 */
function pinta(ctx, P, o = {}) {
  ctx.save();
  if (o.alpha != null) ctx.globalAlpha = clamp(o.alpha);
  caminho(ctx, P, true, o.reto);
  if (o.cor) {
    ctx.fillStyle = o.cor; ctx.fill();
    if (o.claro || o.escuro) {
      ctx.save(); ctx.clip();
      const b = caixa(P), R = Math.max(b.w, b.h);
      if (o.claro) {
        const lx = b.x + b.w * 0.3, ly = b.y + b.h * 0.22, g = ctx.createRadialGradient(lx, ly, 0, lx, ly, R * 0.75);
        g.addColorStop(0, rgba(o.claro, o.forcaClaro ?? 0.7)); g.addColorStop(1, rgba(o.claro, 0));
        ctx.fillStyle = g; ctx.fillRect(b.x - 4, b.y - 4, b.w + 8, b.h + 8);
      }
      if (o.escuro) {
        const g = ctx.createLinearGradient(0, b.y + b.h * 0.5, 0, b.y + b.h);
        g.addColorStop(0, rgba(o.escuro, 0)); g.addColorStop(1, rgba(o.escuro, o.forcaEscuro ?? 0.45));
        ctx.fillStyle = g; ctx.fillRect(b.x - 4, b.y - 4, b.w + 8, b.h + 8);
        caminho(ctx, P, true, o.reto); ctx.lineWidth = Math.max(2, Math.min(b.w, b.h) * 0.09); ctx.strokeStyle = rgba(o.escuro, 0.22); ctx.stroke();
      }
      ctx.restore();
    }
  }
  if (o.tinta !== null && o.tinta !== false && o.tinta) {
    caminho(ctx, P, true, o.reto);
    ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.strokeStyle = o.tinta; ctx.lineWidth = o.sw || 2; ctx.stroke();
  }
  ctx.restore();
}
/** Traço de tinta aberto (sobrancelha, boca, olho fechado). */
function traco(ctx, P, sw, cor, alpha = 1) {
  ctx.save(); ctx.globalAlpha = alpha; caminho(ctx, P, false); ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.strokeStyle = cor; ctx.lineWidth = sw; ctx.stroke(); ctx.restore();
}
function brilho(ctx, x, y, r, cor, a = 1) {
  if (a <= 0 || r < 1) return;
  ctx.save(); ctx.globalCompositeOperation = "lighter";
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  [[0, 0.9], [0.2, 0.6], [0.5, 0.22], [1, 0]].forEach(([s, k]) => g.addColorStop(s, rgba(cor, k * clamp(a))));
  ctx.fillStyle = g; ctx.fillRect(x - r, y - r, 2 * r, 2 * r); ctx.restore();
}

// ---------------------------------------------------------------- emoções
// Cada emoção é um rosto E um jeito de se mexer (body: idle travado na batida). take = tamanho da reação ao ENTRAR nela.
// sob = sobrancelhas [ângulo esq, ângulo dir, altura] (ângulo + = ponta de dentro sobe = preocupado; - = bravo).
const _b = (t) => { const bp = bpOf(t), s1 = Math.sin(bp * Math.PI); return { bp, s1, ab: Math.abs(s1), hit: pulso(t), s2: Math.sin(bp * TAU), f: frac(bp) }; };
export const EMO = {
  neutro: { olhos: "normal", boca: "leve", take: 0.3, corpo: (t) => { const b = _b(t); return { dy: -0.25 * b.ab, sq: 0.03 * b.hit, aL: -0.95 + 0.07 * b.s1, aR: -1.0 - 0.06 * b.s1 }; } },
  feliz: { olhos: "feliz", boca: "sorriso", blush: 0.4, take: 0.6, corpo: (t) => { const b = _b(t); return { dy: -1.1 * b.ab, sq: 0.1 * b.hit, aL: 0.35 + 0.4 * b.s1, aR: 0.35 - 0.4 * b.s1 }; } },
  triste: { olhos: "triste", boca: "triste", tom: "azul", tomK: 0.35, sombra: 0.4, emote: "chuva", sob: [0.45, 0.45, 0.1], take: 0.3,
    corpo: (t) => { const b = _b(t), s = Math.sin((b.bp * Math.PI) / 4); return { sq: 0.09 + 0.02 * s, rot: 0.03 * s, aL: -1.05, aR: -1.0, lookY: 0.55, dy: 0.15 }; } },
  surpreso: { olhos: "aberto", boca: "O", emote: "!", some: true, sob: [0, 0, 0.75], take: 1.3,
    corpo: (t) => { const b = _b(t); return { sq: -0.12, dy: -0.3 - 0.15 * b.ab, aL: 1.0 + 0.06 * b.s2, aR: 1.1 - 0.06 * b.s2 }; } },
  apaixonado: { olhos: "coracao", boca: "gato", blush: 0.85, tom: "rosa", tomK: 0.4, emote: "coracoes", take: 0.7,
    corpo: (t) => { const b = _b(t), s = Math.sin((b.bp * Math.PI) / 2); return { rot: 0.08 * s, dx: 0.5 * s, dy: -0.6 * b.ab, sq: 0.05 * b.hit, aL: -0.2 + 0.15 * b.s1, aR: -0.25 - 0.15 * b.s1 }; } },
  pensando: { olhos: "normal", boca: "hmm", emote: "pontos", sob: [0, -0.15, 0.25], take: 0.4,
    corpo: (t) => { const b = _b(t); return { lookX: 0.5, lookY: -0.85, rot: 0.05, aR: 1.25, aL: -0.45 + 0.2 * Math.sin(b.f * Math.PI), dy: -0.1 * b.ab, maoQueixo: 1 }; } },
  comemorando: { olhos: "apertado", boca: "gargalhada", blush: 0.55, emote: "confete", take: 1.1,
    corpo: (t) => { const b = _b(t), h = Math.abs(b.s2); return { dy: -1.6 * h, sq: 0.14 * pulso2(t) - 0.05 * h, aL: 1.0 + 0.3 * Math.sin(b.bp * TAU * 2), aR: 0.95 - 0.3 * Math.sin(b.bp * TAU * 2 + 0.6) }; } },
  confuso: { olhos: ["estreito", "aberto"], boca: "ondulado", emote: "?", sob: [-0.25, 0.35, 0.3], take: 0.6,
    corpo: (t) => { const b = _b(t); return { rot: 0.1 * Math.sin((b.bp * Math.PI) / 4) + 0.04, aL: -0.4, aR: 1.55 + 0.18 * Math.sin(t * TAU * 3), dy: -0.15 * b.ab, maoCabeca: 1 }; } },
  ideia: { olhos: "brilho", boca: "aberto", emote: "lampada", sob: [0, 0, 0.5], take: 1.1,
    corpo: (t) => { const b = _b(t); return { dy: -0.9 * b.ab, sq: -0.05 + 0.1 * b.hit, aR: 1.55 + 0.1 * b.s2, aL: 0.1 + 0.2 * b.s1 }; } },
  nervoso: { olhos: "normal", boca: "ondulado", tom: "palido", tomK: 0.25, emote: "suor", sob: [0.3, 0.3, 0.1], take: 0.5,
    corpo: (t) => { const b = _b(t); return { lookX: Math.floor(bpOf(t)) % 2 ? 0.8 : -0.8, dx: 0.25 * b.s1, sq: 0.04, aL: -0.3 + 0.2 * Math.sin(t * TAU * 5), aR: -0.3 + 0.2 * Math.sin(t * TAU * 5 + 1) }; } },
};
const TOM = { azul: "#6D86BE", rosa: "#EF8EA8", palido: "#F3E6D6", ouro: "#F0BE46", vermelho: "#E23E36" };

/** Uma emoção viva no tempo t (rosto + cor + corpo). */
export function sente(nome, t, extra = {}) {
  const E = EMO[nome] || EMO.neutro, sob = E.sob || [0, 0, 0];
  return { nome, olhos: E.olhos, boca: E.boca, tom: E.tom, tomK: E.tomK ?? 1, blush: E.blush || 0, sombra: E.sombra || 0, emote: E.emote,
    sobE: sob[0], sobD: sob[1], sobA: sob[2], sobK: E.sob ? 1 : 0, maoQueixo: 0, maoCabeca: 0, ...(E.corpo ? E.corpo(t) : {}), ...extra };
}
/**
 * Linha do tempo de emoções ATUADA: keys = [[t0, "neutro"], [t1, "surpreso"], [t2, "feliz", { emote: "brilho" }]].
 * Em cada troca: aperta os olhos e amassa um pouco ANTES (antecipação), troca o rosto escondido no apertar, dispara o
 * take do tamanho da emoção nova, o corpo assenta com sobra (backOut), cor e bochecha fazem fusão, o emote salta.
 */
export function emocoes(t, keys, o = {}) {
  let i = 0; while (i + 1 < keys.length && t >= keys[i + 1][0]) i++;
  const [tc, nome, extra] = keys[i], idade = t - tc, cur = sente(nome, t, extra);
  const tn = i + 1 < keys.length ? keys[i + 1][0] : Infinity, tk = o.take ?? 1, E = EMO[nome] || EMO.neutro;
  let squint = cur.squint || 0;
  if (tn - t < 0.1) squint = Math.max(squint, 1 - (tn - t) / 0.1);
  if (i > 0 && idade < 0.14) squint = Math.max(squint, 1 - idade / 0.14);
  const ant = i > 0 ? sente(keys[i - 1][1], t, keys[i - 1][2]) : null;
  cur.tomDe = null;
  if (ant && idade < 0.5) {
    const base = { dy: 0, sq: 0, aL: -0.95, aR: -1.0, rot: 0, dx: 0, lookX: 0, lookY: 0, sobE: 0, sobD: 0, sobA: 0, maoQueixo: 0, maoCabeca: 0 };
    const k = backOut(seg(idade, 0, 0.4)), kc = ease(seg(idade, 0, 0.3));
    for (const f in base) cur[f] = lerp(ant[f] ?? base[f], cur[f] ?? base[f], k);
    for (const f of ["blush", "sombra", "sobK"]) cur[f] = lerp(ant[f] || 0, cur[f] || 0, kc);
    cur.tomDe = { tom: ant.tom, tomK: ant.tomK ?? 1, k: kc };
  }
  const t1 = ant ? susto(t, tc, (E.take ?? 0.6) * tk) : { sq: 0, dy: 0 };
  const En = i + 1 < keys.length ? EMO[keys[i + 1][1]] || EMO.neutro : null, t2 = En ? susto(t, tn, (En.take ?? 0.6) * tk) : { sq: 0, dy: 0 };
  cur.sq = (cur.sq || 0) + t1.sq + t2.sq; cur.dy = (cur.dy || 0) + t1.dy + t2.dy;
  cur.squint = squint;
  const igual = ant && ant.emote === cur.emote;
  cur.emoteK = igual ? 1 : seg(idade, 0.06, 0.32) * (E.some && !(extra && extra.emote) ? 1 - seg(idade, 1.4, 1.8) : 1);
  cur.emoteIdade = igual ? t - keys[i - 1][0] : idade;
  return cur;
}

// ---------------------------------------------------------------- o personagem (desenha um quadro)
function corDoTom(base, tom, k) { const tc = tom && (TOM[tom] || tom); return tc && k > 0 ? mix(base, tc, 0.55 * clamp(k)) : base; }
function coresDe(K, o) {
  let corpo = o.cor || K.corpo, esc = o.corEsc || K.corpoEsc, claro = o.corClaro || K.corpoClaro;
  const tinge = (c, tom, k) => corDoTom(c, tom, k);
  if (o.tomDe) {
    const a = [tinge(corpo, o.tomDe.tom, o.tomDe.tomK), tinge(esc, o.tomDe.tom, o.tomDe.tomK * 0.6), tinge(claro, o.tomDe.tom, o.tomDe.tomK * 0.5)];
    const b = [tinge(corpo, o.tom, o.tomK), tinge(esc, o.tom, o.tomK * 0.6), tinge(claro, o.tom, o.tomK * 0.5)];
    [corpo, esc, claro] = a.map((c, i) => mix(c, b[i], o.tomDe.k));
  } else { corpo = tinge(corpo, o.tom, o.tomK); esc = tinge(esc, o.tom, o.tomK * 0.6); claro = tinge(claro, o.tom, o.tomK * 0.5); }
  return { corpo, esc, claro };
}
// contorno do corpo por forma (coordenadas do corpo: pés em y=0, u = unidade). topo = y do alto da cabeça.
const FORMAS = {
  bolinha: { topo: -9.4, P: (u, j) => { const P = []; for (let i = 0; i < 36; i++) { const a = (i / 36) * TAU, c = Math.cos(a), s = Math.sin(a), e = 2.5; P.push([Math.sign(c) * Math.pow(Math.abs(c), 2 / e) * 4.8 * u + jit(j), -5.4 * u + Math.sign(s) * Math.pow(Math.abs(s), 2 / e) * (s > 0 ? 3.5 : 4.0) * u + jit(j)]); } return P; } },
  bloco: { topo: -9.4, P: (u, j) => rrPts(-4.9 * u, -9.4 * u, 9.8 * u, 7.5 * u, 2.1 * u, j) },
  gota: { topo: -11.2, P: (u, j) => { const P = []; for (let i = 0; i < 40; i++) { const a = (i / 40) * TAU, c = Math.cos(a), s = Math.sin(a); if (s > 0) P.push([4.6 * u * c + jit(j), -5.4 * u + 3.5 * u * s + jit(j)]); else { const k = -s; P.push([4.6 * u * c * (1 - 0.62 * Math.pow(k, 1.6)) + jit(j), -5.4 * u - 4.4 * u * k - 1.4 * u * Math.pow(k, 6) + jit(j)]); } } return P; } },
};

function desenhaPersonagem(ctx, x, y, u, o, K, t, chave) {
  const s = (p) => semear(chave + p), sw = Math.max(1.5, u * 0.16), J = u * 0.045;
  const F = FORMAS[o.forma] || FORMAS.bolinha, dy = (o.dy || 0) * u, sq = o.sq || 0;
  const { corpo, esc, claro } = coresDe(K, o), tinta = K.tinta;
  x += (o.dx || 0) * u;
  // sombra no chão (encolhe quando sobe)
  s("sombra");
  const fs = 1 - Math.min(0.55, Math.abs(o.dy || 0) * 0.08);
  pinta(ctx, ellPts(x, y + u * 0.15, u * 5.2 * fs, u * 0.85 * fs, 22, J), { cor: rgba(tinta, 0.16 * fs + 0.04), tinta: null });
  ctx.save();
  ctx.translate(x, y + dy);
  if (o.rot) ctx.rotate(o.rot);
  ctx.scale((o.flip ? -1 : 1) * (1 + sq * 0.6), 1 - sq);
  const atras = o.emote === "confete";   // confete estoura ATRÁS do corpo: nunca cobre o rosto
  if (atras) { ctx.restore(); emoteDo(ctx, x, y, dy, sq, u, o, K, F, chave, t); ctx.save(); ctx.translate(x, y + dy); if (o.rot) ctx.rotate(o.rot); ctx.scale((o.flip ? -1 : 1) * (1 + sq * 0.6), 1 - sq); }
  if (o.forma === "sprite") { desenhaSprite(ctx, u, o, K, t); ctx.restore(); if (!atras) emoteDo(ctx, x, y, dy, sq, u, o, K, F, chave, t); return; }
  const aguada = { cor: corpo, claro, escuro: esc, tinta, sw };
  // braços (atrás do corpo: a raiz some na borda, nada de braço "colado")
  const braco = (lado) => {
    s("braco" + lado);
    let a = lado < 0 ? o.aL ?? -0.95 : o.aR ?? -1.0;
    const ox = lado * (4.3 + 0.9 * clamp((a - 0.5) / 0.7)) * u, oy = (-5.0 - 0.6 * clamp((a - 0.5) / 0.7)) * u, L = 3.0 * u;
    let tip;
    const mq = lado > 0 ? clamp(o.maoQueixo || 0) : 0, mc = lado > 0 ? clamp(o.maoCabeca || 0) : 0;
    const dx = lado * Math.cos(a), dyv = -Math.sin(a);
    tip = [ox + dx * L, oy + dyv * L];
    if (mq > 0) tip = [lerp(tip[0], 2.6 * u, mq), lerp(tip[1], -2.9 * u, mq)];                       // mão no queixo
    if (mc > 0) tip = [lerp(tip[0], 3.4 * u + Math.sin(t * TAU * 3) * 0.25 * u, mc), lerp(tip[1], -9.7 * u, mc)];   // coça a cabeça
    const meio = [(ox + tip[0]) / 2 + lado * 0.15 * u, (oy + tip[1]) / 2 + 0.45 * u * Math.max(0, Math.cos(a))];
    pinta(ctx, fita([[ox - lado * 0.6 * u, oy + jit(J)], meio, tip], 1.15 * u, 0.85 * u), { ...aguada, forcaClaro: 0.35 });
    pinta(ctx, ellPts(tip[0], tip[1], 0.68 * u, 0.68 * u, 16, J), { ...aguada, forcaClaro: 0.5 });
    const gancho = lado > 0 ? o.maoD : o.maoE;
    if (gancho) { ctx.save(); ctx.translate(tip[0], tip[1]); gancho(ctx, u, K, t); ctx.restore(); }
  };
  const bracosAtras = (o.maoQueixo || 0) < 0.5 && (o.maoCabeca || 0) < 0.5;
  braco(-1); if (bracosAtras) braco(1);
  // pernas curtinhas
  for (const [i, lx] of [[0, -1.9], [1, 1.9]]) {
    s("perna" + i);
    pinta(ctx, rrPts((lx - 0.7) * u + jit(J), -2.6 * u, 1.4 * u, 2.6 * u, 0.62 * u, J), { cor: esc, tinta, sw });
  }
  // corpo
  s("corpo");
  const P = F.P(u, J);
  pinta(ctx, P, aguada);
  if ((o.sombra || 0) > 0.02) {   // tristeza: aguada escura na testa com fios caindo
    ctx.save(); caminho(ctx, P); ctx.clip();
    const g = ctx.createLinearGradient(0, F.topo * u, 0, -5.5 * u);
    g.addColorStop(0, rgba("#2F3C7A", 0.55 * o.sombra)); g.addColorStop(1, rgba("#2F3C7A", 0));
    ctx.fillStyle = g; ctx.fillRect(-6 * u, F.topo * u, 12 * u, 6 * u);
    for (let k = 0; k < 5; k++) { const gx = lerp(-2.6 * u, 2.6 * u, k / 4); traco(ctx, [[gx, (F.topo + 0.4) * u], [gx + jit(u * 0.05), (F.topo + 0.4 + 1.9 * o.sombra * (0.7 + 0.3 * hash(k))) * u]], sw * 0.45, tinta, 0.7); }
    ctx.restore();
    pinta(ctx, P, { tinta, sw });
  }
  // rosto
  rosto(ctx, u, o, K, sw, J, s, t, corpo, chave);
  if (!bracosAtras) braco(1);
  ctx.restore();
  if (!atras) emoteDo(ctx, x, y, dy, sq, u, o, K, F, chave, t);
}

function rosto(ctx, u, o, K, sw, J, s, t, corpo, chave) {
  const tinta = K.tinta;
  // bochechas
  if ((o.blush || 0) > 0.02) {
    s("blush");
    for (const lado of [-1, 1]) {
      pinta(ctx, ellPts(lado * 3.05 * u, -4.55 * u, 0.95 * u, 0.5 * u, 16, J), { cor: rgba(K.rosa, 0.75 * o.blush), tinta: null });
      if (o.blush > 0.6) for (let k = 0; k < 3; k++) traco(ctx, [[lado * 3.05 * u - 0.5 * u + k * 0.4 * u, -4.3 * u], [lado * 3.05 * u - 0.3 * u + k * 0.4 * u, -4.8 * u]], sw * 0.4, mix(K.rosa, tinta, 0.35));
    }
  }
  // olhos (a piscada é automática e com semente; tipos abertos só)
  s("olhos");
  const tipos = Array.isArray(o.olhos) ? o.olhos : [o.olhos || "normal", o.olhos || "normal"];
  const sqz = clamp(o.squint || 0);
  const pisc = o.piscando && sqz < 0.3;
  for (const lado of [-1, 1]) {
    ctx.save(); ctx.translate(lado * 1.8 * u, -6.15 * u);
    if (sqz > 0.8) traco(ctx, [[-0.7 * u, 0.1 * u], [0, 0.25 * u], [0.7 * u, 0.1 * u]], sw * 1.1, tinta);
    else { if (sqz > 0) ctx.scale(1 + sqz * 0.15, 1 - sqz); olho(ctx, tipos[lado < 0 ? 0 : 1], lado, u, o, K, sw, pisc, t, corpo); }
    ctx.restore();
  }
  // sobrancelhas (fazem metade da emoção)
  if ((o.sobK || 0) > 0.02) {
    s("sob");
    for (const lado of [-1, 1]) {
      const ang = (lado < 0 ? o.sobE : o.sobD) || 0, alt = (o.sobA || 0) * u, cx = lado * 1.8 * u, cy = -7.75 * u - alt;
      const dxw = 0.65 * u, ddy = -Math.tan(ang) * dxw * lado;   // + = ponta de dentro sobe (preocupado), - = desce (bravo)
      ctx.save(); ctx.globalAlpha = clamp(o.sobK);
      pinta(ctx, fita([[cx - dxw, cy + ddy], [cx, cy - 0.1 * u], [cx + dxw, cy - ddy]].map((p) => [p[0], p[1]]), 0.34 * u, 0.22 * u), { cor: tinta, tinta: null });
      ctx.restore();
    }
  }
  s("boca");
  boca(ctx, u, o.boca, sw, K, t);
}

function olho(ctx, tipo, lado, u, o, K, sw, piscando, t, corpo) {
  const tinta = K.tinta, creme = K.creme;
  const lx = clamp(o.lookX || 0, -1, 1) * 0.42 * u, ly = clamp(o.lookY || 0, -1, 1) * 0.34 * u;
  if (piscando && (tipo === "normal" || tipo === "aberto" || tipo === "brilho")) { traco(ctx, [[-0.7 * u, 0.15 * u], [0, 0.4 * u], [0.7 * u, 0.15 * u]], sw * 1.1, tinta); return; }
  const realce = (x, y, r) => { pinta(ctx, ellPts(x, y, r, r * 1.15, 10), { cor: creme, tinta: null }); };
  switch (tipo) {
    case "aberto":
      pinta(ctx, ellPts(0, 0, 0.82 * u, 1.05 * u, 18), { cor: creme, tinta, sw: sw * 0.75 });
      pinta(ctx, ellPts(lx * 1.1, ly * 1.1, 0.45 * u, 0.6 * u, 14), { cor: tinta, tinta: null });
      realce(lx * 1.1 - 0.16 * u, ly * 1.1 - 0.24 * u, 0.15 * u); break;
    case "feliz": traco(ctx, [[-0.65 * u, 0.3 * u], [0, -0.4 * u], [0.65 * u, 0.3 * u]], sw * 1.15, tinta); break;
    case "fechado": traco(ctx, [[-0.65 * u, 0], [0, 0.4 * u], [0.65 * u, 0]], sw * 1.1, tinta); break;
    case "apertado": traco(ctx, [[-0.5 * u * -lado, -0.55 * u], [0.5 * u * -lado, 0], [-0.5 * u * -lado, 0.55 * u]], sw * 1.15, tinta); break;
    case "estreito": pinta(ctx, ellPts(lx, ly + 0.1 * u, 0.58 * u, 0.26 * u, 14), { cor: tinta, tinta: null }); break;
    case "triste": {
      // pálpebra caída: a ponta de DENTRO do olho fica mais alta (preocupado). O olho é recortado abaixo dessa linha.
      const yDentro = -0.6 * u, yFora = -0.02 * u, xd = lado > 0 ? -1 : 1;   // lado de dentro aponta pro nariz
      const lid = (x) => lerp(yFora, yDentro, (x * xd / u + 1) / 2);
      ctx.save(); ctx.beginPath(); ctx.moveTo(-u, lid(-u)); ctx.lineTo(u, lid(u)); ctx.lineTo(u, 1.5 * u); ctx.lineTo(-u, 1.5 * u); ctx.closePath(); ctx.clip();
      pinta(ctx, ellPts(lx * 0.5, ly * 0.5 + 0.1 * u, 0.5 * u, 0.7 * u, 16), { cor: tinta, tinta: null });
      realce(lx * 0.5 - 0.15 * u, ly * 0.5 + 0.05 * u, 0.14 * u);
      ctx.restore();
      traco(ctx, [[-0.62 * u, lid(-0.62 * u) - 0.04 * u], [0.62 * u, lid(0.62 * u) - 0.04 * u]], sw * 0.9, tinta);
      // lágrima segurando na borda de baixo, tremendo
      const w = Math.sin(t * 9 + lado) * 0.04 * u;
      pinta(ctx, ellPts(0.1 * u * xd, 0.78 * u + w, 0.36 * u, 0.17 * u, 12), { cor: rgba("#CFE6FF", 0.9), tinta: null });
      break;
    }
    case "coracao": { const r = 0.95 * u * (1 + 0.1 * pulso(t)); pinta(ctx, coracaoPts(0, 0.05 * u, r), { cor: K.vermelho, claro: "#FFFFFF", forcaClaro: 0.35, tinta, sw: sw * 0.6 }); break; }
    case "brilho":
      pinta(ctx, ellPts(lx * 0.6, ly * 0.6, 0.62 * u, 0.88 * u, 16), { cor: tinta, tinta: null });
      realce(lx * 0.6 - 0.2 * u, ly * 0.6 - 0.35 * u, 0.24 * u); realce(lx * 0.6 + 0.22 * u, ly * 0.6 + 0.35 * u, 0.11 * u); break;
    default:   // normal
      pinta(ctx, ellPts(lx, ly, 0.5 * u, 0.74 * u, 16), { cor: tinta, tinta: null });
      realce(lx - 0.17 * u, ly - 0.3 * u, 0.17 * u); realce(lx + 0.16 * u, ly + 0.28 * u, 0.07 * u);
  }
}

function boca(ctx, u, m, sw, K, t) {
  if (!m) return;
  const tinta = K.tinta, escuro = mix("#4A1F2A", tinta, 0.2), P = (pts) => pts.map(([a, b]) => [a * u, b * u]);
  const linha = (pts, w = 1) => traco(ctx, P(pts), sw * w, tinta);
  switch (m) {
    case "leve": linha([[-0.6, -4.35], [0, -4.05], [0.6, -4.35]], 0.95); break;
    case "sorriso": linha([[-0.95, -4.55], [0, -3.95], [0.95, -4.55]]); break;
    case "triste": linha([[-0.8, -3.95], [0, -4.4], [0.8, -3.95]]); break;
    case "reto": linha([[-0.6, -4.25], [0.6, -4.25]]); break;
    case "hmm": linha([[-0.1, -4.2], [0.75, -4.35]]); break;
    case "ondulado": linha([[-0.95, -4.25], [-0.48, -4.5], [0, -4.25], [0.48, -4.5], [0.95, -4.25]], 0.85); break;
    case "gato": linha([[-0.9, -4.45], [-0.45, -4.05], [0, -4.45], [0.45, -4.05], [0.9, -4.45]], 0.85); break;
    case "o": pinta(ctx, ellPts(0, -4.2 * u, 0.4 * u, 0.46 * u, 12), { cor: escuro, tinta, sw: sw * 0.6 }); break;
    case "O": pinta(ctx, ellPts(0, -4.0 * u, 0.72 * u, 0.88 * u, 16), { cor: escuro, tinta, sw: sw * 0.7 });
      pinta(ctx, ellPts(0, -3.55 * u, 0.42 * u, 0.22 * u, 10), { cor: K.rosa, tinta: null }); break;
    case "aberto": pinta(ctx, P([[-1.0, -4.6], [1.0, -4.6], [0.7, -3.75], [0, -3.45], [-0.7, -3.75]]), { cor: escuro, tinta, sw: sw * 0.7 });
      pinta(ctx, ellPts(0, -3.75 * u, 0.5 * u, 0.22 * u, 10), { cor: K.rosa, tinta: null }); break;
    case "gargalhada": pinta(ctx, P([[-1.35, -4.85], [1.35, -4.85], [1.0, -3.8], [0, -3.2], [-1.0, -3.8]]), { cor: escuro, tinta, sw: sw * 0.7 });
      pinta(ctx, ellPts(0, -3.62 * u, 0.7 * u, 0.3 * u, 12), { cor: K.rosa, tinta: null }); break;
  }
}

// ---------------------------------------------------------------- emotes (marcas pintadas, nunca letra)
const EMOTE_TOPO = ["chuva", "pontos", "lampada", "confete"];
function emoteDo(ctx, x, y, dy, sq, u, o, K, F, chave, t) {
  if (!o.emote || (o.emoteK ?? 1) < 0.02) return;
  semear(chave + "emote");
  const topo = EMOTE_TOPO.includes(o.emote), dir = o.flip ? -1 : 1, esc = { chuva: 1.35, confete: 1.5, pontos: 1.1 }[o.emote] || 0.95;
  const alto = { chuva: -2.3, confete: -0.5, pontos: -3.2, lampada: -2.6 }[o.emote] ?? 0.6;
  // cabeça: no vetor vem da forma; no sprite, da caixa "cabeca" do mascote.json (topo e centro da cabeça)
  let topoU = F.topo, cxU = 0, meia = 5.4;
  const S = o.mascote;
  if (o.forma === "sprite" && S && S.cabeca && S.altura) {
    const h = o.altura || 10 * u, k = h / S.altura, w = S.largura * k;
    topoU = (-h + S.cabeca[1] * k) / u; cxU = (-w / 2 + ((S.cabeca[0] + S.cabeca[2]) / 2) * k) / u; meia = ((S.cabeca[2] - S.cabeca[0]) / 2) * k / u + 1.2;
  }
  const ex = x + dir * cxU * u + (topo ? (o.emote === "pontos" ? dir * 3 * u : 0) : dir * meia * u), ey = y + dy + (topoU + alto) * u * (1 - sq);
  emote(ctx, o.emote, ex, ey, u * esc, o.emoteK ?? 1, o.emoteIdade ?? t, K);
}
export function emote(ctx, tipo, x, y, s, k, idade, K) {
  const p = backOut(k); if (p < 0.02) return;
  const tinta = K.tinta, sw = Math.max(1.2, s * 0.15);
  ctx.save(); ctx.translate(x, y);
  if (tipo !== "confete") ctx.scale(p, p);
  const ponto = (dx, cor) => pinta(ctx, ellPts(dx, 1.25 * s, 0.42 * s, 0.42 * s, 12), { cor, tinta, sw: sw * 0.7 });
  switch (tipo) {
    case "!": {
      ctx.rotate(0.1 + 0.08 * Math.sin(idade * 16) * Math.exp(-idade * 3));
      pinta(ctx, [[-0.62 * s, -2.3 * s], [0.62 * s, -2.3 * s], [0.22 * s, 0.45 * s], [-0.22 * s, 0.45 * s]], { cor: K.ouro, claro: "#FFFFFF", forcaClaro: 0.4, tinta, sw: sw * 0.8 }); ponto(0, K.ouro); break;
    }
    case "?": {
      ctx.rotate(-0.08 + 0.08 * Math.sin(idade * 12) * Math.exp(-idade * 3));
      const P = [[-1, -1.3], [-0.55, -2.15], [0.35, -2.3], [1, -1.6], [0.7, -0.75], [0.05, -0.3], [0, 0.4]].map(([a, b]) => [a * s, b * s]);
      pinta(ctx, fita(P, 0.75 * s, 0.5 * s), { cor: K.ceuForte, claro: "#FFFFFF", forcaClaro: 0.4, tinta, sw: sw * 0.8 }); ponto(0, K.ceuForte); break;
    }
    case "chuva": {   // nuvenzinha de chuva própria, gotas caindo na cabeça
      const bob = Math.sin(idade * 2) * 0.15 * s, C = [];
      for (let i = 0; i < 56; i++) { const a = (i / 56) * TAU, cima = Math.sin(a) < 0, r = cima ? 1 + 0.5 * Math.pow(Math.abs(Math.sin(a * 3.5)), 0.6) : 1; C.push([Math.cos(a) * 2.7 * s * (cima ? r * 0.88 : 1), bob - 0.3 * s + Math.sin(a) * (cima ? 1.5 : 0.55) * s * r]); }
      for (let i = 0; i < 7; i++) { const ph = frac(idade * 2.2 + hash(i)), rx = (-2.1 + i * 0.7) * s, ry = (0.8 + ph * 2.4) * s; traco(ctx, [[rx, ry], [rx - 0.12 * s, ry + 0.7 * s]], sw * 1.1, K.chuva, 1 - ph * 0.6); }
      pinta(ctx, C, { cor: K.nuvemTriste, claro: "#FFFFFF", forcaClaro: 0.35, escuro: "#2F3C7A", forcaEscuro: 0.35, tinta, sw: sw * 0.85 });
      break;
    }
    case "coracoes": for (let i = 0; i < 3; i++) {
      const ph = frac(idade * 0.55 + i / 3), a = Math.sin(ph * Math.PI); if (a < 0.1) continue;
      pinta(ctx, coracaoPts((Math.sin(ph * 6 + i * 2) * 0.7 + i * 0.9 - 0.9) * s, -ph * 4 * s, s * (0.5 + 0.6 * a)), { cor: K.vermelho, claro: "#FFFFFF", forcaClaro: 0.35, tinta, sw: sw * 0.5 });
    } break;
    case "pontos": {   // balão de pensamento: bolinhas sobem e os 3 pontos acendem em sequência
      pinta(ctx, ellPts(-1.6 * s, 2.4 * s, 0.32 * s, 0.32 * s, 10), { cor: K.creme, tinta, sw: sw * 0.5 });
      pinta(ctx, ellPts(-0.9 * s, 1.5 * s, 0.5 * s, 0.5 * s, 12), { cor: K.creme, tinta, sw: sw * 0.5 });
      pinta(ctx, ellPts(0.6 * s, -0.4 * s, 2.5 * s, 1.5 * s, 24), { cor: K.creme, tinta, sw: sw * 0.7 });
      for (let i = 0; i < 3; i++) { const ph = frac(idade / 1.5), q = backOut(clamp((ph - i * 0.2) * 6)); if (q < 0.02) continue; pinta(ctx, ellPts((i - 1) * 1.0 * s + 0.6 * s, -0.4 * s, 0.3 * s * q, 0.3 * s * q, 10), { cor: tinta, tinta: null }); }
      break;
    }
    case "lampada": {
      const gl = 0.5 + 0.5 * Math.sin(idade * 10);
      brilho(ctx, 0, -1.4 * s, 5 * s, "#FFD27A", 0.55 + 0.25 * gl);
      for (let i = 0; i < 7; i++) { const a = -Math.PI / 2 + (i - 3) * 0.45, r0 = 1.7 * s, r1 = (2.3 + 0.4 * gl) * s; traco(ctx, [[Math.cos(a) * r0, -1.4 * s + Math.sin(a) * r0], [Math.cos(a) * r1, -1.4 * s + Math.sin(a) * r1]], sw * 0.8, K.ouro); }
      pinta(ctx, ellPts(0, -1.4 * s, 1.15 * s, 1.2 * s, 16), { cor: "#FFE68A", claro: "#FFFFFF", tinta, sw: sw * 0.7 });
      pinta(ctx, rrPts(-0.5 * s, -0.3 * s, s, 0.8 * s, 0.15 * s), { cor: "#9A93A8", tinta, sw: sw * 0.6 }); break;
    }
    case "suor": for (const [dx, dyy, r] of [[0, 0, 1], [1.6, 1.4, 0.7]]) pinta(ctx, [[dx * s, (dyy - 1.6 * r) * s], [(dx + 0.9 * r) * s, (dyy + 0.2) * s], [dx * s, (dyy + 0.9 * r) * s], [(dx - 0.9 * r) * s, (dyy + 0.2) * s]], { cor: "#BFE0FF", tinta, sw: sw * 0.6 }); break;
    case "brilho": { const tw = 1 + 0.15 * Math.sin(idade * 12); pinta(ctx, estrelaPts(0, 0, 1.6 * s * tw), { cor: K.ouro, claro: "#FFFFFF", tinta, sw: sw * 0.5, reto: true }); pinta(ctx, estrelaPts(1.9 * s, 1.2 * s, 0.8 * s / tw), { cor: K.ouro, tinta, sw: sw * 0.4, reto: true }); break; }
    case "confete": {   // estouro de confete da cor da marca: cada pedaço é função fechada do tempo (sobe, gira, cai)
      const cores = [K.corpo, K.ouro, K.rosa, K.grama, K.corpoClaro];
      for (let i = 0; i < 56; i++) {
        const ang = -Math.PI / 2 + (hash(i * 3.1) - 0.5) * 3.0, v = (10 + hash(i * 5.7) * 12) * s, a = idade - hash(i * 1.3) * 0.12 - (i % 2 ? 0.55 : 0);
        if (a < 0) continue;
        const drag = 2.2, d = (1 - Math.exp(-drag * a)) / drag, g = 9 * s;
        const px = Math.cos(ang) * v * d + Math.sin(a * 3 + i) * 0.4 * s, py = Math.sin(ang) * v * d + g * (a - d) / drag * 1.6;
        const vida = 1 - seg(a, 1.6, 2.2); if (vida <= 0) continue;
        ctx.save(); ctx.translate(px, py + 2 * s); ctx.rotate(a * (6 + hash(i) * 8) + i); ctx.scale(1, Math.cos(a * (7 + hash(i * 2) * 6)));
        ctx.globalAlpha = vida; ctx.fillStyle = cores[i % cores.length]; ctx.fillRect(-0.45 * s, -0.24 * s, 0.9 * s, 0.48 * s); ctx.lineWidth = Math.max(1, s * 0.05); ctx.strokeStyle = rgba(K.tinta, 0.6); ctx.strokeRect(-0.45 * s, -0.24 * s, 0.9 * s, 0.48 * s);
        ctx.restore();
      }
      break;
    }
  }
  ctx.restore();
}

// ---------------------------------------------------------------- mascote do criador (sprites)
function desenhaSprite(ctx, u, o, K, t) {
  const S = o.mascote; if (!S || !S._imgs) return;
  const pose = (o.poses && (o.poses[o.nome] || o.poses.neutro)) || S.poses[0];
  const aberta = ["aberto", "O", "gargalhada"].includes(o.boca), meio = ["o", "sorriso"].includes(o.boca);
  const img = S._imgs[`${pose}-${aberta ? "aberta" : meio ? "meio" : "fechada"}`] || S._imgs[`${pose}-fechada`];
  if (!img || !img.complete || !img.naturalWidth) return;
  const h = o.altura || 10 * u, w = (h * img.naturalWidth) / img.naturalHeight;
  ctx.imageSmoothingEnabled = !S.pixel;
  ctx.drawImage(img, -w / 2, -h, w, h);
  ctx.imageSmoothingEnabled = true;
}

// ---------------------------------------------------------------- a cena (palco de papel)
let _relogio = null;
const CENAS = [];
function liga(c) {
  CENAS.push(c);
  if (_relogio) return;
  // o GSAP sempre escreve a propriedade animada, mesmo quando o HyperFrames busca com eventos suprimidos
  let atual = -1;
  _relogio = { get t() { return atual; }, set t(v) { atual = v; for (const q of CENAS) q.desenha(v); } };
  const dur = (typeof D !== "undefined" && D.dur) || 10;
  tl.fromTo(_relogio, { t: 0 }, { t: dur, duration: dur, ease: "none", immediateRender: true }, 0);
}
function espera(nome, promessa) {
  window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
  window.__hf.buildReady[nome] = promessa;
}

/** Palco de papel num <canvas> (feito por personagem.tela() no Python). o: bpm (pulso dos idles), papel (cor), grão 0..1. */
export function cena(sel, o = {}) { return new Cena(sel, o); }

class Cena {
  constructor(sel, o) {
    const cv = typeof sel === "string" ? document.querySelector(sel) : sel;
    if (!cv) throw new Error("personagem: canvas não encontrado: " + sel);
    this.cv = cv; this.W = cv.width; this.H = cv.height; this.ctx = cv.getContext("2d");
    this.K = { ...marca(), ...(o.cores || {}) };
    this.K.ceuForte = mix(this.K.corpoClaro, this.K.ceu, 0.3);
    if (o.papel) this.K.papel = o.papel;
    BPM = o.bpm || 100; this.bpm = BPM;
    this.camadas = []; this.camKeys = null; this.trans = []; this.tremores = [];
    this.grao = o.grao ?? 1;
    const clip = cv.closest("[data-start]");
    this.de = clip ? +clip.dataset.start : 0;
    this.ate = clip ? this.de + +clip.dataset.duration : Infinity;
    this._papel = this._fazPapel();
    this._grao = this._fazGrao();
    const fam = this.K.fNum;
    espera("personagem-fonte", document.fonts && fam ? document.fonts.load(`800 120px ${fam}`).catch(() => null).then(() => this._redesenha()) : Promise.resolve());
    this.t = 0;
    liga(this);
  }
  _redesenha() { if (_relogio && _relogio.t >= 0) this.desenha(_relogio.t); }
  _add(z, fn, de = -Infinity, ate = Infinity) { this.camadas.push({ z, fn, de, ate, i: this.camadas.length }); this.camadas.sort((a, b) => a.z - b.z || a.i - b.i); return this; }

  // papel: manchas e fibras (fixo, com semente), por baixo de tudo
  _fazPapel() {
    const g = document.createElement("canvas"); g.width = this.W; g.height = this.H; const c = g.getContext("2d"), r = lcg(11);
    c.fillStyle = this.K.papel; c.fillRect(0, 0, this.W, this.H);
    for (let i = 0; i < 70; i++) { const x = r() * this.W, y = r() * this.H, rr = 120 + r() * 380, gr = c.createRadialGradient(x, y, 0, x, y, rr), a = 0.045 * r(); gr.addColorStop(0, `rgba(160,125,80,${a})`); gr.addColorStop(1, "rgba(160,125,80,0)"); c.fillStyle = gr; c.fillRect(x - rr, y - rr, 2 * rr, 2 * rr); }
    c.lineWidth = 1;
    for (let i = 0; i < 1400; i++) { const x = r() * this.W, y = r() * this.H, l = 6 + r() * 26, a = r() * TAU; c.strokeStyle = `rgba(110,88,60,${0.035 + r() * 0.06})`; c.beginPath(); c.moveTo(x, y); c.quadraticCurveTo(x + Math.cos(a + 0.6) * l * 0.5, y + Math.sin(a + 0.6) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); c.stroke(); }
    return g;
  }
  // grão + vinheta quente, multiplicados por cima: o pigmento fica "dentro" do papel
  _fazGrao() {
    const w = Math.ceil(this.W / 2), h = Math.ceil(this.H / 2), g = document.createElement("canvas"); g.width = w; g.height = h;
    const c = g.getContext("2d"), r = lcg(5), id = c.createImageData(w, h), d = id.data;
    for (let i = 0; i < d.length; i += 4) { const v = 255 - (r() < 0.55 ? r() * r() * 40 : 0); d[i] = v; d[i + 1] = v - 1; d[i + 2] = v - 3; d[i + 3] = 255; }
    c.putImageData(id, 0, 0);
    const gr = c.createRadialGradient(w / 2, h / 2, h * 0.45, w / 2, h / 2, h * 1.05); gr.addColorStop(0, "rgba(255,255,255,0)"); gr.addColorStop(1, "rgba(120,95,70,.35)");
    c.fillStyle = gr; c.fillRect(0, 0, w, h);
    return g;
  }

  // ---------- câmera: [[t, zoom, cx, cy], ...] (cx, cy = ponto do mundo no centro da tela)
  camera(keys) { this.camKeys = keys; return this; }
  tremor(t, amp = 8, dur = 0.3) { this.tremores.push([t, amp, dur]); return this; }
  _cam(t) {
    const W = this.W, H = this.H;
    let [z, cx, cy] = this.camKeys ? kf(t, this.camKeys.map(([tt, ...v]) => [tt, v])) : [1, W / 2, H / 2];
    for (const [t0, amp, dur] of this.tremores) if (t >= t0 && t < t0 + dur) { const [a, b] = tremido(t, amp * (1 - (t - t0) / dur)); cx += a; cy += b; }
    return { z, cx, cy };
  }
  /** Converte ponto do mundo pra tela no tempo t (pra encaixar DOM ou outra peça por cima). */
  tela(t, x, y) { const c = this._cam(t); return [(x - c.cx) * c.z + this.W / 2, (y - c.cy) * c.z + this.H / 2]; }

  // ---------- cenário de papel
  /** Céu em aguada: faixa de cor da marca em cima que some no papel, com pinceladas secas. o: horizonte (0..1), cor. */
  ceu(o = {}) {
    const W = this.W, H = this.H, g = document.createElement("canvas"); g.width = W; g.height = H;
    const c = g.getContext("2d"), r = lcg(o.semente || 23), cor = o.cor || this.K.ceu, hz = (o.horizonte ?? 0.75) * H;
    const gr = c.createLinearGradient(0, 0, 0, hz); gr.addColorStop(0, rgba(cor, 0.95)); gr.addColorStop(0.65, rgba(cor, 0.5)); gr.addColorStop(1, rgba(cor, 0));
    c.fillStyle = gr; c.fillRect(0, 0, W, hz);
    for (let i = 0; i < 46; i++) {   // pinceladas horizontais secas
      const y = r() * hz * 0.9, x = r() * W - 200, l = 260 + r() * 700, h = 10 + r() * 34;
      c.fillStyle = rgba(r() < 0.5 ? cor : this.K.papel, 0.06 + r() * 0.08);
      c.beginPath(); c.ellipse(x + l / 2, y, l / 2, h / 2, (r() - 0.5) * 0.04, 0, TAU); c.fill();
    }
    return this._add(o.z ?? 1, (ctx) => ctx.drawImage(g, 0, 0));
  }
  /** Nuvem de papel (bolhas, contorno fino) que deriva. o: x, y, s (escala), vel (px/s), semente, z. */
  nuvem(o = {}) {
    const chave = "nuvem" + this.camadas.length, s = o.s ?? 1, vel = o.vel ?? 12, sem = o.semente ?? this.camadas.length;
    return this._add(o.z ?? 3, (ctx, t) => {
      semear(chave);
      const x = (o.x ?? 300) + vel * t, y = o.y ?? 180, P = [];
      const bolhas = [[-90, 6, 52], [-38, -26, 66], [28, -34, 74], [88, -8, 56], [130, 12, 40], [-130, 16, 38]].map(([a, b, r], i) => [a * s + hash(sem + i) * 8 * s, b * s, r * s]);
      for (let i = 0; i < 64; i++) {
        const a = (i / 64) * TAU, dx = Math.cos(a), dy = Math.sin(a);
        let best = 0; for (const [bx, by, r] of bolhas) { const p = bx * dx + by * dy, q = p * p - (bx * bx + by * by - r * r); if (q >= 0) best = Math.max(best, p + Math.sqrt(q)); }
        const rr = dy > 0.35 ? Math.min(best, 30 * s / Math.max(0.35, dy)) : best;   // base achatada
        P.push([x + dx * rr + jit(1.2), y + dy * rr + jit(1.2)]);
      }
      pinta(ctx, P, { cor: this.K.creme, claro: "#FFFFFF", forcaClaro: 0.6, escuro: this.K.ceu, forcaEscuro: 0.55, tinta: rgba(this.K.tinta, 0.75), sw: 2.2 });
    });
  }
  /** Chão de morro com grama ao vento e florzinhas. o: y (linha do chão), cor, ondas, grama (true), flores (true), z. */
  chao(o = {}) {
    const W = this.W, H = this.H, y0 = o.y ?? H * 0.8, cor = o.cor || this.K.grama, A = o.ondas ?? 18;
    const topo = (x) => y0 - A * Math.sin(x * 0.0021 + 0.6) - A * 0.4 * Math.sin(x * 0.0057 + 2);
    return this._add(o.z ?? 8, (ctx, t) => {
      semear("chao");
      const P = []; for (let x = -40; x <= W + 40; x += 40) P.push([x, topo(x) + jit(1.5)]);
      P.push([W + 40, H + 40], [-40, H + 40]);
      pinta(ctx, P, { cor, claro: mix(cor, "#FFFFFF", 0.5), forcaClaro: 0.5, escuro: this.K.gramaEsc, forcaEscuro: 0.3, tinta: this.K.tinta, sw: 2.6 });
      if (o.grama !== false) {
        const fio = emDois(t), esc = this.K.gramaEsc;
        for (let i = 0; i < W / 16; i++) {
          const bx = i * 16 + hash(i * 3.3) * 10, by = topo(bx) + 3, h = 12 + hash(i * 7.1) * 20, v = Math.sin(fio * 2.4 + bx * 0.012) * 0.28 + (hash(i) - 0.5) * 0.3;
          pinta(ctx, fita([[bx, by], [bx + Math.sin(v) * h * 0.5, by - h * 0.55], [bx + Math.sin(v) * h, by - h]], 5, 1), { cor: esc, tinta: null });
        }
      }
      if (o.flores !== false) {
        const cores = [this.K.rosa, this.K.ouro, this.K.creme];
        for (let i = 0; i < 9; i++) {
          const fx = 80 + hash(i * 9.7) * (W - 160), fy = topo(fx) + 18 + hash(i * 4.1) * (H - topo(fx) - 40), r = 7 + hash(i) * 4;
          if (o.livre && fx > o.livre[0] && fx < o.livre[1]) continue;
          for (let k = 0; k < 5; k++) { const a = (k / 5) * TAU + i; pinta(ctx, ellPts(fx + Math.cos(a) * r, fy + Math.sin(a) * r, r * 0.7, r * 0.7, 10), { cor: cores[i % 3], tinta: this.K.tinta, sw: 1.4 }); }
          pinta(ctx, ellPts(fx, fy, r * 0.55, r * 0.55, 10), { cor: this.K.ouro, tinta: this.K.tinta, sw: 1.4 });
        }
      }
    });
  }
  /** Desenho livre em coordenada de mundo: fn(ctx, t, K, cena). */
  desenho(fn, o = {}) { return this._add(o.z ?? 15, (ctx, t) => fn(ctx, t, this.K, this), o.de, o.ate); }

  // ---------- peças de interação
  /**
   * Cartão de papel que chega num arco (de baixo, com mola) e assenta. Devolve um objeto com .pizza(...) e .pos(t);
   * as peças filhas usam coordenadas DENTRO do cartão e acompanham a chegada.
   * o: x, y, w, h, raio, rot (inclinação final), entra [t0, dur], cor, z.
   */
  cartao(o = {}) {
    const self = this, filhos = [], ent = o.entra || [0, 0.5], rot = o.rot ?? -0.02;
    const pos = (t) => {
      const k = seg(t, ent[0], ent[0] + ent[1]), a = backOut(k), m = amortece(t, ent[0] + ent[1], 7, 16);
      return { x: o.x, y: o.y + (1 - a) * (self.H - o.y + 60), r: rot + (1 - easeOut(k)) * 0.25 + m * 0.02, vis: t >= ent[0] };
    };
    this._add(o.z ?? 20, (ctx, t) => {
      const p = pos(t); if (!p.vis) return;
      semear("cartao" + o.x);
      ctx.save(); ctx.translate(p.x + o.w / 2, p.y + o.h / 2); ctx.rotate(p.r); ctx.translate(-o.w / 2, -o.h / 2);
      const R = o.raio ?? 26;
      for (const [dx, dy, a] of [[10, 14, 0.07], [5, 8, 0.07]]) pinta(ctx, rrPts(dx, dy, o.w, o.h, R), { cor: rgba(self.K.tinta, a), tinta: null });
      pinta(ctx, rrPts(0, 0, o.w, o.h, R, 1.2), { cor: o.cor || self.K.creme, claro: "#FFFFFF", forcaClaro: 0.5, escuro: self.K.papel, forcaEscuro: 0.5, tinta: self.K.tinta, sw: 3 });
      for (const f of filhos) f(ctx, t);
      ctx.restore();
    });
    const card = {
      pos,
      /** Converte ponto dentro do cartão pra mundo no tempo t. */
      mundo(t, x, y) { const p = pos(t), c = Math.cos(p.r), s = Math.sin(p.r), dx = x - o.w / 2, dy = y - o.h / 2; return [p.x + o.w / 2 + dx * c - dy * s, p.y + o.h / 2 + dx * s + dy * c]; },
      desenho(fn) { filhos.push((ctx, t) => fn(ctx, t, self.K)); return card; },
      pizza(q) { return self._pizza(q, filhos, card); },
    };
    return card;
  }
  /** Pizza que se preenche. q: cx, cy, r, valor (número ou fn(t) 0..1), cor, fundo, numero {x, y, tam, sufixo}. Use dentro de cartao(). */
  _pizza(q, filhos, card) {
    const self = this, val = (t) => clamp(typeof q.valor === "function" ? q.valor(t) : q.valor ?? 0);
    filhos.push((ctx, t) => {
      const v = val(t), K = self.K, cor = q.cor || K.corpo;
      semear("pizza" + q.cx);
      pinta(ctx, ellPts(q.cx, q.cy, q.r, q.r, 48, 1), { cor: q.fundo || mix(K.papel, K.tinta, 0.07), escuro: mix(K.papel, K.tinta, 0.2), forcaEscuro: 0.4, tinta: K.tinta, sw: 3 });
      if (v > 0.002) {
        const a0 = -Math.PI / 2, a1 = a0 + v * TAU, P = [[q.cx, q.cy]], n = Math.max(3, Math.ceil(v * 64));
        for (let i = 0; i <= n; i++) { const a = lerp(a0, a1, i / n); P.push([q.cx + Math.cos(a) * q.r, q.cy + Math.sin(a) * q.r]); }
        pinta(ctx, P, { cor, claro: mix(cor, "#FFFFFF", 0.55), forcaClaro: 0.6, escuro: mix(cor, K.tinta, 0.4), forcaEscuro: 0.35, tinta: K.tinta, sw: 3, reto: true });
        traco(ctx, [[q.cx, q.cy], [q.cx + Math.cos(a1) * q.r, q.cy + Math.sin(a1) * q.r]], 4, K.tinta);
      }
      pinta(ctx, ellPts(q.cx, q.cy, q.r * 0.08, q.r * 0.08, 10), { cor: K.tinta, tinta: null });
      if (q.numero !== false) {
        const N = q.numero || {}, tam = N.tam || 120, txt = Math.round(v * 100) + (N.sufixo ?? "%");
        ctx.save(); ctx.font = `800 ${tam}px ${K.fNum}`; ctx.textAlign = "center"; ctx.textBaseline = "alphabetic";
        ctx.fillStyle = rgba(K.tinta, 0.12); ctx.fillText(txt, (N.x ?? q.cx) + 4, (N.y ?? q.cy + q.r + tam * 1.05) + 5);
        ctx.fillStyle = K.tinta; ctx.fillText(txt, N.x ?? q.cx, N.y ?? q.cy + q.r + tam * 1.05); ctx.restore();
      }
    });
    return {
      valor: val,
      /** Ponto (mundo) na borda que avança: alvo natural do olhar. */
      borda(t, k = 0.75) { const a = -Math.PI / 2 + val(t) * TAU; return card.mundo(t, q.cx + Math.cos(a) * q.r * k, q.cy + Math.sin(a) * q.r * k); },
      centro(t) { return card.mundo(t, q.cx, q.cy); },
    };
  }

  // ---------- o personagem
  /**
   * o: x, y (pés no chão), u (unidade: 20 a 28 em plano médio), forma ("bolinha" | "bloco" | "gota" | "sprite"),
   * emocoes ([[t, nome, extra]] ou nome fixo), olhar (fn(t) → [x, y] do mundo ou null), pulos ([[t0, t1, h]]),
   * piscas ([t...] extras), semente, flip, cor/corEsc/corClaro (troca as da marca), maoD/maoE (gancho na mão),
   * pose (fn(t, o) → o: ajuste final), mascote + poses + altura (forma "sprite"), z, de, ate.
   */
  personagem(o = {}) {
    const chave = "p" + this.camadas.length + "-", sem = o.semente ?? 3, u = o.u ?? 24;
    if (o.forma === "sprite" && o.mascote) this._carregaMascote(o.mascote);
    const pose = (t) => {
      let p = typeof o.emocoes === "string" || !o.emocoes ? sente(o.emocoes || "neutro", t) : emocoes(t, o.emocoes, { take: o.take });
      p.dy = p.dy || 0; p.sq = p.sq || 0; p.dx = p.dx || 0; p.rot = p.rot || 0;
      if (o.olhar) {   // os olhos levam, a cabeça (corpo) segue com atraso
        const alvo = o.olhar(t);
        if (alvo) {
          const hx = o.x + p.dx * u, hy = o.y - 6 * u;
          p.lookX = clamp((alvo[0] - hx) / (7 * u), -1, 1); p.lookY = clamp((alvo[1] - hy) / (5 * u), -1, 1);
          const atr = o.olhar(t - 0.18) || alvo, inc = clamp((atr[0] - hx) / (24 * u), -1, 1);
          p.rot += inc * 0.07; p.dx += inc * 0.3;
        }
      }
      for (const [t0, t1, h] of o.pulos || []) { const j = pulo(t, t0, t1, h); p.dy += j.dy; p.sq += j.sq; }
      const auto = ((t * 0.9 + sem * 1.7) % 3.3) < 0.12, extra = (o.piscas || []).some((tp) => t >= tp && t < tp + 0.12);
      p.piscando = auto || extra;
      p.forma = o.forma; p.flip = o.flip; p.mascote = o.mascote; p.poses = o.poses; p.altura = o.altura;
      if (o.cor) p.cor = o.cor; if (o.corEsc) p.corEsc = o.corEsc; if (o.corClaro) p.corClaro = o.corClaro;
      p.maoD = o.maoD; p.maoE = o.maoE;
      return o.pose ? o.pose(t, p) || p : p;
    };
    this._add(o.z ?? 30, (ctx, t) => desenhaPersonagem(ctx, o.x, o.y, u, pose(t), this.K, t, chave), o.de, o.ate);
    return { pose, cabeca: (t) => { const p = pose(t), F = FORMAS[o.forma] || FORMAS.bolinha; return [o.x + p.dx * u, o.y + p.dy * u + (F.topo + 3) * u]; } };
  }
  _carregaMascote(S) {
    if (S._imgs) return;
    S._imgs = {};
    const ps = [];
    for (const [k, url] of Object.entries(S.sprites || {})) {
      const im = new Image(); im.src = url; S._imgs[k] = im;
      ps.push(im.decode ? im.decode().catch(() => null) : new Promise((r) => { im.onload = im.onerror = r; }));
    }
    espera("personagem-mascote", Promise.all(ps).then(() => this._redesenha()));
  }

  // ---------- transições (toda costura tem uma)
  /** Íris abrindo (entrada) ou fechando (saída) num ponto do mundo. o: de, dur, cx, cy, cor, desde (raio inicial da entrada, fração da diagonal, padrão .16). */
  entrada(o = {}) { this.trans.push({ entra: true, t0: o.de ?? this.de, dur: o.dur ?? 0.5, ...o }); return this; }
  saida(o = {}) { const dur = o.dur ?? 0.5; this.trans.push({ entra: false, t0: o.de ?? this.ate - dur, dur, ...o }); return this; }

  desenha(T) {
    const t = T - this.de;
    if (t < -0.001 || T > this.ate + 0.001) return;
    BOILN = Math.floor(T * 12); BPM = this.bpm;
    const ctx = this.ctx, W = this.W, H = this.H;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    ctx.drawImage(this._papel, 0, 0);
    const cam = this._cam(T);
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(cam.z, cam.z); ctx.translate(-cam.cx, -cam.cy);
    for (const c of this.camadas) if (T >= c.de && T <= c.ate) { ctx.save(); c.fn(ctx, T); ctx.restore(); }
    ctx.restore();
    // grão por cima (multiplica)
    if (this.grao > 0) { ctx.save(); ctx.globalCompositeOperation = "multiply"; ctx.globalAlpha = this.grao; ctx.drawImage(this._grao, 0, 0, W, H); ctx.restore(); }
    // íris
    for (const tr of this.trans) {
      const k = seg(T, tr.t0, tr.t0 + tr.dur);
      if (tr.entra ? k >= 1 : k <= 0) continue;
      const diag = Math.hypot(W, H), [sx, sy] = this.tela(T, tr.cx ?? W / 2, tr.cy ?? H / 2);
      const r0 = (tr.desde ?? (tr.entra ? 0.16 : 0)) * diag;   // a entrada já começa aberta: o quadro 0 mostra o personagem (gancho)
      const r = tr.entra ? lerp(r0, diag, easeIn(k)) : (1 - easeOut(k)) * diag;
      ctx.save(); ctx.fillStyle = tr.cor || this.K.tinta; ctx.beginPath(); ctx.rect(-10, -10, W + 20, H + 20);
      if (r > 2) { ctx.moveTo(sx + r, sy); ctx.arc(sx, sy, r, 0, TAU, true); }
      ctx.fill("evenodd"); ctx.restore();
    }
  }
}
