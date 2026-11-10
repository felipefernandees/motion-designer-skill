// Módulo PIXEL do kit motion-designer: pixel art de verdade dentro da composição HyperFrames.
//
// Grade de pixel real: o canvas tem a resolução LÓGICA da cena (320x180 no 16:9, 180x320 no vertical) e o CSS
// amplia sem suavizar (image-rendering: pixelated), então todo pixel vira um quadrado nítido de 6x6.
// Por baixo roda o pixelfx (MIT, ver vendor/pixelfx/NOTICE.md): pintor de 2 buffers (cor + luz aditiva),
// efeitos com semente e 244 efeitos prontos. Este arquivo acrescenta o que a skill precisa pra VÍDEO:
//   - tempo vindo da timeline pausada do HyperFrames (nada de relógio, nada de Math.random sem semente);
//   - efeitos simulados buscados por passos fixos de 1/120 s a partir do zero (mesmo quadro em qualquer ordem);
//   - paleta derivada do branding (variáveis CSS do #root), cenário em camadas com paralaxe, câmera e tremor;
//   - fonte pixel com acento do português, passos numerados presos ao objeto, transições em pixel.
//
// Uso (cena_pixel.js na pasta do vídeo, empacotada pelo kit/modulos/pixel/__init__.py):
//   import { palco, fx } from "pixel";
//   import * as chuva from "pixelfx/fx/weather/rain.js";
//   const P = palco("#tela");
//   P.ceu("noite"); P.camada("montanhas", { fator: .2 }); P.efeito(chuva, { x: 160, y: 170 });
//   P.passo(1, "CARGAS SE SEPARAM", { de: .4, ate: 2, alvo: [160, 40] });

import * as K from "pixelfx/core/index.js";

const { createFrame, clearFrame, painterFor, resolveOptions, hex, mix, rgb, fit, clamp, lerp, seg, smooth, rand, fbm,
  noise, ease, FONTS, composite, Rng, red, green, blue } = K;

export { K, K as core };

const TAU = Math.PI * 2;
const BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
const bayer = (x, y) => BAYER4[((y & 3) << 2) | (x & 3)];
// 8x8 pra dissolver em transição (mais degraus que o 4x4)
const B8 = (() => {
  const m = [[0]];
  let a = m;
  for (let n = 1; n < 8; n *= 2) {
    const b = [];
    for (let y = 0; y < n * 2; y++) { b.push([]); for (let x = 0; x < n * 2; x++) b[y].push(4 * a[y % n][x % n] + [0, 2, 3, 1][(y >= n) * 2 + (x >= n)]); }
    a = b;
  }
  return a.map((r) => r.map((v) => (v + 0.5) / 64));
})();
const bayer8 = (x, y) => B8[y & 7][x & 7];
// ruído fractal em 0..1 (o fbm do pixelfx devolve -1..1)
const fbm01 = (x, y, s = 0, o = 3) => fbm(x, y, s, o) * 0.5 + 0.5;
const passo12 = (t) => Math.floor(t * 12 + 1e-6) / 12; // pose "em dois" (12 desenhos por segundo)

// ---------------------------------------------------------------- cor e paleta da marca
let _ctxCor = null;
/** Qualquer cor CSS (#hex, rgb(), nome) para número de cor do pixelfx. */
export function cor(c) {
  if (typeof c === "number") return c;
  if (/^#[0-9a-f]{3,8}$/i.test(c)) return hex(c);
  _ctxCor = _ctxCor || document.createElement("canvas").getContext("2d");
  _ctxCor.fillStyle = "#000";
  _ctxCor.fillStyle = c;
  const v = _ctxCor.fillStyle;
  if (v.startsWith("#")) return hex(v);
  const m = v.match(/[\d.]+/g) || [0, 0, 0];
  return rgb(+m[0], +m[1], +m[2]);
}
const toHex = (c) => "#" + [red(c), green(c), blue(c)].map((v) => v.toString(16).padStart(2, "0")).join("");

function hsl(c) {
  const r = red(c) / 255, g = green(c) / 255, b = blue(c) / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2;
  if (mx === mn) return [0, 0, l];
  const d = mx - mn, s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
  let h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, s, l];
}
function deHsl(h, s, l) {
  h = ((h % 360) + 360) % 360; s = clamp(s); l = clamp(l);
  const k = (n) => (n + h / 30) % 12, a = s * Math.min(l, 1 - l), f = (n) => l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1));
  return rgb(Math.round(f(0) * 255), Math.round(f(8) * 255), Math.round(f(4) * 255));
}
const rumo = (h, alvo, k) => { const d = ((alvo - h + 540) % 360) - 180; return h + d * k; };

/**
 * Rampa com deslocamento de matiz (do escuro ao claro), no jeito do pixel art: sombra puxa pro frio,
 * luz puxa pro quente, saturação maior no meio. A cor base entra exata no degrau de luminosidade mais próximo.
 * Devolve hex strings (o formato das opções `palette` do pixelfx).
 */
export function rampa(base, n = 8, o = {}) {
  const c = cor(base), [h, s, l] = hsl(c), lo = o.escuro ?? 0.06, hi = o.claro ?? 0.95, sat = o.sat ?? 1;
  const out = [];
  for (let i = 0; i < n; i++) {
    const k = i / (n - 1), L = lerp(lo, hi, Math.pow(k, 0.92));
    const hh = k < 0.5 ? rumo(h, 245, (0.5 - k) * 0.5) : rumo(h, 55, (k - 0.5) * 0.45);
    const ss = s * sat * (0.55 + 0.6 * Math.sin(Math.PI * clamp(k * 0.9 + 0.05))) * (k > 0.85 ? 0.7 : 1);
    out.push(deHsl(hh, Math.min(1, ss), L));
  }
  let melhor = 0;
  out.forEach((x, i) => { if (Math.abs(hsl(x)[2] - l) < Math.abs(hsl(out[melhor])[2] - l)) melhor = i; });
  if (o.exata !== false) out[melhor] = c;
  return out.map(toHex);
}

/** Cores do branding lidas do #root (o kit escreve --bg, --fg, --dest... a partir do JSON do branding). */
export function marca() {
  const root = document.getElementById("root") || document.documentElement, st = getComputedStyle(root);
  const v = (k, pad) => (st.getPropertyValue(k) || "").trim() || pad;
  const m = { fundo: v("--bg", "#101014"), superficie: v("--sup", "#ffffff"), tinta: v("--fg", "#1d1d1f"), mudo: v("--mut", "#6e6e73"),
    destaque: v("--dest", "#0088ff"), destaqueEscuro: v("--dest-esc", "#0063d1"), sucesso: v("--ok", "#34c759") };
  const [h] = hsl(cor(m.destaque));
  m.rampa = rampa(m.destaque, 8);
  m.sucessoRampa = rampa(m.sucesso, 8);
  // noite e entardecer TINGIDOS pela matiz da marca (fica da marca sem ficar "azul de template")
  m.noite = [deHsl(rumo(h, 240, .55), .5, .045), deHsl(rumo(h, 240, .5), .48, .085), deHsl(rumo(h, 235, .45), .42, .13), deHsl(rumo(h, 230, .4), .38, .19), deHsl(rumo(h, 220, .35), .34, .26)].map(toHex);
  m.entardecer = [deHsl(rumo(h, 250, .6), .45, .14), deHsl(rumo(h, 290, .5), .4, .26), deHsl(rumo(h, 340, .45), .5, .42), deHsl(rumo(h, 20, .55), .7, .58), deHsl(rumo(h, 40, .6), .85, .72)].map(toHex);
  m.dia = [deHsl(rumo(h, 210, .6), .55, .55), deHsl(rumo(h, 205, .6), .55, .66), deHsl(rumo(h, 200, .6), .5, .76), deHsl(rumo(h, 195, .6), .45, .84)].map(toHex);
  m.tempestade = [deHsl(rumo(h, 230, .7), .22, .05), deHsl(rumo(h, 230, .65), .2, .09), deHsl(rumo(h, 225, .6), .18, .14), deHsl(rumo(h, 220, .55), .16, .2), deHsl(rumo(h, 215, .5), .14, .27)].map(toHex);
  return m;
}

/** Resolve um nome de paleta: "marca", "sucesso", um nome do PAL do pixelfx, um hex (vira rampa) ou uma lista. */
export function paleta(p, M) {
  if (!p) return undefined;
  if (Array.isArray(p)) return p;
  if (p === "marca" || p === "destaque") return M.rampa;
  if (p === "sucesso") return M.sucessoRampa;
  if (K.PAL[p]) return K.PAL[p];
  if (typeof p === "string" && (p.startsWith("#") || p.startsWith("rgb"))) return rampa(p, 8);
  return undefined;
}

// ---------------------------------------------------------------- fonte pixel com acento
// Usa as fontes do pixelfx ("mini" 3x5 e "big" 5x7, maiúsculas) e desenha o acento por cima do glifo-base
// (NFD: "Ã" = "A" + til). Linha de texto com acento precisa de 3 pixels livres em cima (o kit já reserva).
const ACENTO = {
  "́": { big: [".#", "#."], mini: ["#"] },          // agudo
  "̀": { big: ["#.", ".#"], mini: ["#"] },          // grave
  "̂": { big: [".#.", "#.#"], mini: [".#.", "#.#"] }, // circunflexo
  "̃": { big: [".#.#", "#.#."], mini: ["##"] },     // til
  "̈": { big: ["#.#"], mini: ["#.#"] },             // trema
};
const CEDILHA = { big: [".#", "#."], mini: ["#"] };
function glifos(str, fonte) {
  const F = FONTS[fonte], out = [];
  for (const ch of String(str).normalize("NFD")) {
    if (/[̀-ͯ]/.test(ch)) { if (out.length) out[out.length - 1].marcas.push(ch); continue; }
    const g = F.glyphs[ch] ?? F.glyphs[ch.toUpperCase()];
    out.push({ ch, g, marcas: [] });
  }
  return out;
}
/** Largura em pixels (antes da escala) de um texto na fonte pixel. */
export function largura(str, fonte = "big") {
  const F = FONTS[fonte];
  let w = 0;
  for (const { g } of glifos(str, fonte)) w += (g ? g.w : F.space) + F.gap;
  return Math.max(0, w - F.gap);
}
/** Chama plot(x, y) em cada pixel aceso do texto (topo-esquerda em 0,0; acento sobe até y = -3). */
function rasteriza(str, fonte, plot, limite = Infinity) {
  const F = FONTS[fonte];
  let x = 0, n = 0;
  for (const { ch, g, marcas } of glifos(str, fonte)) {
    if (n++ >= limite) break;
    if (!g) { x += F.space + F.gap; continue; }
    for (let r = 0; r < F.h; r++) for (let c = 0; c < g.w; c++) if (g.rows[r][c]) plot(x + c, r);
    for (const m of marcas) {
      if (m === "̧") { // cedilha embaixo
        const rows = CEDILHA[fonte] || CEDILHA.big, ox = x + Math.floor(g.w / 2) - 1 + (fonte === "mini" ? 1 : 0);
        rows.forEach((row, ry) => [...row].forEach((q, rx) => q === "#" && plot(ox + rx, F.h + ry)));
        continue;
      }
      const a = ACENTO[m]; if (!a) continue;
      const rows = a[fonte] || a.big, aw = rows[0].length, ox = x + Math.round((g.w - aw) / 2), oy = -1 - rows.length;
      rows.forEach((row, ry) => [...row].forEach((q, rx) => q === "#" && plot(ox + rx, oy + ry)));
    }
    x += g.w + F.gap;
  }
}

// ---------------------------------------------------------------- tempo: a timeline do HyperFrames manda
const PALCOS = [];
let _relogio = null;
function liga(p) {
  PALCOS.push(p);
  if (_relogio) return;
  // O GSAP SEMPRE escreve a propriedade animada, mesmo quando o HyperFrames busca com eventos suprimidos
  // (totalTime(t, true)): o setter é o gancho mais confiável pra redesenhar o canvas no quadro certo.
  let atual = -1;
  _relogio = { get t() { return atual; }, set t(v) { atual = v; for (const q of PALCOS) q.desenha(v); } };
  const dur = (typeof D !== "undefined" && D.dur) || 10;
  tl.fromTo(_relogio, { t: 0 }, { t: dur, duration: dur, ease: "none", immediateRender: true }, 0);
}

// ---------------------------------------------------------------- o palco
/**
 * Um palco de pixel art num <canvas> (feito por pixel.tela() no Python). o:
 *   res: [w, h] lógicos (padrão: o tamanho do canvas). fundo: cor de baixo de tudo.
 *   vinheta: 0..1 (escurece as bordas em pontilhado, padrão .3). limitar: true = todo pixel final cai na paleta
 *   da cena (rampas registradas), o "pixel puro"; false deixa a luz aditiva suave (padrão).
 */
export function palco(sel, o = {}) {
  return new Palco(sel, o);
}

class Palco {
  constructor(sel, o) {
    const cv = typeof sel === "string" ? document.querySelector(sel) : sel;
    if (!cv) throw new Error("pixel: canvas não encontrado: " + sel);
    const [w, h] = o.res || [cv.width, cv.height];
    cv.width = w; cv.height = h;
    this.cv = cv; this.w = w; this.h = h;
    this.ctx = cv.getContext("2d");
    this.img = this.ctx.createImageData(w, h);
    this.frame = createFrame(w, h);
    this.M = marca();
    this.fundo = cor(o.fundo || this.M.noite[0]);
    this.vinheta = o.vinheta ?? 0.22;
    this.limitar = !!o.limitar;
    this.cores = new Set([this.fundo, 0xffffffff | 0, cor("#000000")]);
    this.camadas = [];
    this.camKeys = [[0, 0, 0]];
    this.tremores = []; this.flashes = []; this.escuros = []; this.transicoes = [];
    const clip = cv.closest("[data-start]");
    this.de = clip ? +clip.dataset.start : 0;
    this.ate = clip ? this.de + +clip.dataset.duration : Infinity;
    this.t = 0;
    liga(this);
  }

  // registra cores pra paleta limitada
  _usa(lista) { if (lista) for (const c of lista) this.cores.add(cor(c)); }
  _add(z, de, ate, fn) { this.camadas.push({ z, de, ate, fn, i: this.camadas.length }); this.camadas.sort((a, b) => a.z - b.z || a.i - b.i); return this; }

  // ---------- câmera
  /** Câmera: keys [[t, x, y], ...] em pixels de mundo (suave entre keys). O cenário com fator < 1 anda menos. */
  camera(keys) { this.camKeys = keys; return this; }
  _cam(t) {
    const K = this.camKeys;
    let x = K[0][1], y = K[0][2] || 0;
    for (let i = 1; i < K.length; i++) {
      if (t >= K[i][0]) { x = K[i][1]; y = K[i][2] || 0; continue; }
      const k = ease.inOutSine(seg(t, K[i - 1][0], K[i][0]));
      x = lerp(K[i - 1][1], K[i][1], k); y = lerp(K[i - 1][2] || 0, K[i][2] || 0, k);
      break;
    }
    let sx = 0, sy = 0;
    for (const s of this.tremores) {
      if (t < s.t || t > s.t + s.dur) continue;
      const f = Math.floor(t * 24), k = 1 - (t - s.t) / s.dur;
      sx += (rand(f, 11, s.semente) * 2 - 1) * s.amp * k; sy += (rand(f, 23, s.semente) * 2 - 1) * s.amp * k;
    }
    return { x, y, sx: Math.round(sx), sy: Math.round(sy) };
  }
  /** Tremor de câmera em t (amp em pixels lógicos, cai a zero em dur). */
  tremor(t, amp = 2, dur = 0.3) { this.tremores.push({ t, amp, dur, semente: this.tremores.length + 1 }); return this; }
  /** Quadro herói: a tela inteira vai pra `cor` e volta (relâmpago, impacto). k = força no pico. */
  flash(t, dur = 0.25, c = "#ffffff", k = 1) { this.flashes.push({ t, dur, c: cor(c), k }); return this; }
  /** Escurece a cena de t0 a t1 (k 0..1), com entrada e saída curtas: "a cena prende a respiração". */
  escurece(t0, t1, k = 0.4) { this.escuros.push({ t0, t1, k }); return this; }

  // ---------- céu e cenário (espaço de tela, com paralaxe)
  /**
   * Céu em faixas pontilhadas (Bayer), de cima pra baixo. tipo: "noite" | "entardecer" | "dia" | "tempestade" |
   * lista de cores. o: estrelas (quantidade, padrão 70 na noite), lua [x, y, r], fator (paralaxe das estrelas).
   */
  ceu(tipo = "noite", o = {}) {
    const lista = (Array.isArray(tipo) ? tipo : this.M[tipo] || this.M.noite).map(cor);
    this._usa(lista);
    this._ceuLista = lista;                       // as camadas de cenário puxam a cor de distância deste céu
    const nEst = o.estrelas ?? (tipo === "noite" ? 70 : tipo === "tempestade" ? 0 : tipo === "entardecer" ? 18 : 0);
    const lua = o.lua, fator = o.fator ?? 0.04, W = this.w, H = this.h, base = o.horizonte ?? H;
    const estrelas = Array.from({ length: nEst }, (_, i) => ({ x: rand(i, 1, 9) * W * 1.6, y: Math.pow(rand(i, 2, 9), 1.6) * base * 0.75, b: rand(i, 3, 9), f: rand(i, 4, 9) }));
    const clara = cor(o.corEstrela || "#f4f0ff");
    this._usa([clara]);
    return this._add(o.z ?? 0, o.de ?? -1, o.ate ?? Infinity, (p, t, cam) => {
      const C = this.frame.color, n = lista.length;
      for (let y = 0; y < H; y++) {
        const k = clamp(y / Math.max(1, base - 1)) * (n - 1);
        for (let x = 0; x < W; x++) {
          const i = Math.min(n - 1, Math.floor(k + bayer(x, y) - 0.25));
          C[y * W + x] = lista[Math.max(0, i)];
        }
      }
      const t12 = passo12(t);
      for (const s of estrelas) {
        const x = Math.floor(((s.x - cam.x * fator) % (W * 1.6) + W * 1.6) % (W * 1.6)), y = Math.floor(s.y);
        if (x >= W) continue;
        const tw = 0.55 + 0.45 * Math.sin(t12 * (2 + s.f * 4) + s.f * 40);
        const c = mix(lista[0], clara, (0.35 + 0.65 * s.b) * tw);
        C[y * W + x] = c;
        if (s.b > 0.93 && tw > 0.75) { // estrela grande: cruz de 1 px
          const d = mix(lista[0], clara, 0.45);
          for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy; if (xx >= 0 && xx < W && yy >= 0 && yy < H) C[yy * W + xx] = d; }
          p.glow(x + cam.x, y + cam.y, 4, clara, 0.18);
        }
      }
      if (lua) {
        const [lx, ly, lr] = lua, cl = cor(o.corLua || "#f6f1dc"), sombra = mix(cl, lista[1], 0.45);
        for (let y = -lr; y <= lr; y++) for (let x = -lr; x <= lr; x++) {
          const d = Math.hypot(x, y); if (d > lr) continue;
          const sx = Math.round(lx + x), sy = Math.round(ly + y); if (sx < 0 || sy < 0 || sx >= W || sy >= H) continue;
          const cr = rand(Math.floor((x + 40) / 3), Math.floor((y + 40) / 3), 5) > 0.82;
          C[sy * W + sx] = (x + y * 0.5 > lr * 0.35 && bayer(sx, sy) < 0.6) || cr ? sombra : cl;
        }
        p.glow(lx + cam.x, ly + cam.y, lr * 5, cl, 0.22);
      }
    });
  }

  /**
   * Camada de cenário com paralaxe. tipo: "montanhas" | "colinas" | "cidade" | "floresta" | "chao".
   * o: fator (0 parado .. 1 anda com o mundo; longe = pequeno), base (y do pé da camada), altura, cor (base;
   * padrão: tinta da noite clareada pela distância), neve (montanhas), janelas (cidade), semente, z, de, ate.
   */
  camada(tipo, o = {}) {
    const W = this.w, H = this.h, fator = o.fator ?? 0.3, longe = clamp(1 - fator), sem = o.semente ?? (this.camadas.length + 1) * 17;
    const base = o.base ?? H, alt = o.altura ?? { montanhas: H * 0.42, colinas: H * 0.2, cidade: H * 0.32, floresta: H * 0.22, chao: H * 0.1 }[tipo] ?? H * 0.3;
    // cor por distância: perto = escuro e saturado; longe = mistura com o céu (perspectiva atmosférica)
    // a referência é o céu já posto (ceu() antes das camadas): silhueta sempre MAIS ESCURA que o céu atrás dela,
    // e o aro de luz some com a distância (aro forte ao longe vira um fio cruzando a tela)
    const L = this._ceuLista || this.M.noite.map(cor), ceu = L[Math.min(L.length - 1, 3)];
    const tinta = o.cor ? cor(o.cor) : mix(L[0], cor(this.M.noite[1]), 0.5);
    const corpo = mix(tinta, ceu, longe * 0.42), aro = mix(corpo, cor(o.corAro || this.M.rampa[5]), 0.1 + 0.32 * (1 - longe));
    const sombra = mix(corpo, cor("#000000"), 0.25), neve = cor(o.corNeve || "#dfe6f4"), janela = cor(o.corJanela || this.M.rampa[6] || "#ffd27a");
    // duas faces (luz de cima à esquerda): a face que olha pra luz clareia rumo ao céu do horizonte, a outra fica no corpo.
    // É isso que separa a silhueta do céu sem precisar de contorno.
    const luzFace = mix(corpo, L[L.length - 1], 0.2 + 0.14 * longe), neveSombra = mix(neve, cor(this.M.rampa[4] || "#7f93c4"), 0.45);
    const yNeve = base - alt * (o.linhaNeve ?? 0.78);
    this._usa([corpo, aro, sombra, neve, janela, luzFace, neveSombra]);
    const topo = (wx) => {
      if (tipo === "montanhas") {
        // cristas (1 - |ruído|) afiadas por potência, e um envelope lento: uns picos grandes, outros pequenos
        const r = Math.pow(1 - Math.abs(fbm(wx * 0.011, 0.5, sem, 4)), 2.6), env = 0.35 + 0.65 * fbm01(wx * 0.0045, 3.3, sem + 1, 2);
        return base - alt * (0.12 + 0.88 * r * env);
      }
      if (tipo === "colinas") return base - alt * (0.45 + 0.35 * Math.sin(wx * 0.021 + sem) + 0.2 * fbm01(wx * 0.03, 1, sem, 2));
      if (tipo === "chao") return base - alt;
      return base;
    };
    return this._add(o.z ?? 10 + fator * 10, o.de ?? -1, o.ate ?? Infinity, (p, t, cam) => {
      const C = this.frame.color, off = cam.x * fator, oy = Math.round(cam.y * fator);
      const put = (x, y, c) => { y += oy; if (x >= 0 && y >= 0 && x < W && y < H) C[y * W + x] = c; };
      if (tipo === "cidade" || tipo === "floresta") {
        for (let x = 0; x < W; x++) for (let y = Math.round(base); y < H; y++) put(x, y, corpo);
      }
      if (tipo === "cidade") {
        const bw = 9, i0 = Math.floor((off - 20) / bw), i1 = Math.ceil((off + W + 20) / bw);
        for (let i = i0; i <= i1; i++) {
          const w = 6 + Math.floor(rand(i, 1, sem) * 9), h = Math.round(alt * (0.35 + 0.65 * rand(i, 2, sem))), x0 = Math.round(i * bw - off);
          for (let x = x0; x < x0 + w; x++) for (let y = Math.round(base - h); y < base; y++) put(x, y, x === x0 + w - 1 ? sombra : corpo);
          for (let x = x0; x < x0 + w; x++) put(x, Math.round(base - h), aro);
          if (o.janelas !== false) for (let wy = Math.round(base - h + 2); wy < base - 1; wy += 3) for (let wx = x0 + 1; wx < x0 + w - 1; wx += 2) {
            const r = rand(i, wx - x0, wy * 7 + sem);
            if (r < 0.55) continue;
            const pisca = rand(i, wx, wy, Math.floor(t * 0.7 + r * 5)) > 0.04;
            if (pisca) { put(wx, wy, janela); if (r > 0.97) p.glow(wx + cam.x, wy + cam.y + oy, 3, janela, 0.12); }
          }
        }
        return;
      }
      if (tipo === "floresta") {
        const step = 5, i0 = Math.floor((off - 20) / step), i1 = Math.ceil((off + W + 20) / step);
        for (let i = i0; i <= i1; i++) {
          const h = Math.round(alt * (0.45 + 0.55 * rand(i, 3, sem))), cx = Math.round(i * step - off + rand(i, 4, sem) * 3);
          for (let y = 0; y < h; y++) {
            const half = Math.floor((y / h) * (h * 0.32) * (0.75 + 0.25 * ((y % 4) / 3)));
            for (let x = -half; x <= half; x++) put(cx + x, Math.round(base - h + y), x === -half && y > 1 ? aro : x > half - 1 ? sombra : corpo);
          }
        }
        return;
      }
      // montanhas, colinas, chão: coluna a coluna
      const faces = tipo === "montanhas" || tipo === "colinas";
      for (let x = 0; x < W; x++) {
        const wx = x + off, tf = topo(wx), ty = Math.round(tf), tyL = Math.round(topo(wx - 1));
        // face: inclinação suavizada em 6 px (sobe pra direita = olha pra esquerda = luz)
        const inc = faces ? topo(wx + 3) - topo(wx - 3) : 0, acesa = faces && inc < -0.5;
        const capa = tipo === "montanhas" && o.neve !== false && tf < yNeve ? Math.min(9, (yNeve - tf) * 0.45 + 1.5) : 0;
        const fundoLuz = faces ? Math.max(6, Math.min(30, -inc * 4)) : 0;   // face íngreme = luz desce mais
        for (let y = Math.max(0, ty); y < H - oy; y++) {
          const prof = y - ty;
          let c = acesa && bayer(x, y) > smooth(fundoLuz * 0.3, fundoLuz, prof) ? luzFace : corpo;
          if (capa && prof < capa - 1 + bayer(x, y) * 2) c = acesa ? neve : neveSombra;     // calota em cunha, borda esfarelada
          else if (prof === 0 || (tyL > ty && prof < Math.min(2, tyL - ty))) c = acesa || !faces ? aro : corpo;   // aro só no lado da luz
          else if (!faces && tyL < ty - 1 && prof < 3) c = sombra;                           // face que desce fica na sombra
          else if (tipo === "chao" && prof > 2) { const k = smooth(2, 26, prof); c = bayer(x, y) < k ? sombra : corpo; }
          else if (prof > 6 && bayer(x, y) < smooth(6, 40, prof) * 0.5) c = sombra;
          put(x, y, c);
        }
        if (tipo === "chao" && o.grama !== false) {
          const hb = Math.floor(rand(Math.floor(wx), 7, sem) * 3), vento = Math.round(Math.sin(passo12(t) * 2.2 + wx * 0.15) * 0.8);
          for (let k = 1; k <= hb; k++) put(x + (k === hb ? vento : 0), ty - k, aro);
        }
      }
    });
  }

  /**
   * Nuvem de pixel art feita de bolhas (cúmulo): fileiras de trás pra frente, luz de cima, vinco escuro entre as
   * bolhas, base chata e escura. Respira em 12 desenhos por segundo e deriva. o: x, y (centro vertical), largura,
   * altura, tempestade (rampa escura), cor (base da rampa), deriva (px/s), fator (paralaxe), cheia (sem afinar
   * nas pontas), semente, z, de, ate.
   */
  nuvem(o = {}) {
    const sem = o.semente ?? 5, Lg = o.largura ?? this.w * 0.6, Al = o.altura ?? 30, x0 = o.x ?? (this.w - Lg) / 2, y0 = o.y ?? 30;
    const temp = !!o.tempestade, fator = o.fator ?? 1, der = o.deriva ?? 1;
    const R = rampa(o.cor || (temp ? this.M.tempestade[4] : "#cfd8ea"), 7, temp ? { escuro: 0.05, claro: 0.5, sat: 1.1, exata: false } : { escuro: 0.32, claro: 0.98, sat: 0.45, exata: false }).map(hex);
    this._usa(R);
    const baseY = y0 + Al * 0.42, bolhas = [];
    [[-0.26, 0.46], [0.0, 0.38], [0.26, 0.3]].forEach(([fy, fr], linha) => {
      const r0 = Al * fr, passo = r0 * 1.05;
      for (let x = x0 - r0 * 0.3 + rand(linha, 0, sem) * passo; x < x0 + Lg + r0 * 0.3; x += passo * (0.8 + 0.4 * rand(Math.round(x), linha, sem))) {
        const u = clamp((x - x0) / Lg), afina = o.cheia ? 1 : Math.pow(Math.sin(Math.PI * clamp(u * 0.94 + 0.03)), 0.6);
        const r = r0 * (0.75 + 0.45 * rand(Math.round(x), linha + 7, sem)) * afina;
        if (r < 2) continue;
        bolhas.push({ x, y: y0 + Al * fy + (rand(Math.round(x), linha + 3, sem) - 0.5) * Al * 0.12 + (1 - afina) * Al * 0.25, r, linha, i: bolhas.length });
      }
    });
    const n = R.length, fundoNuvem = (x) => baseY + 2.5 * Math.sin(x * 0.07 + sem) + 2 * fbm(x * 0.05, 1.7, sem, 2);
    return this._add(o.z ?? 30, o.de ?? -1, o.ate ?? Infinity, (p, t, cam) => {
      const q = passo12(t), dx = der * q + cam.bx * (1 - fator);
      for (const b of bolhas) {
        const r = b.r * (1 + 0.045 * Math.sin(q * 1.6 + b.i * 1.7)), cx = b.x + dx, cy = b.y;
        p.shade(cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1, (x, y, out) => {
          const ddx = (x - cx) / r, ddy = (y - cy) / r, d = Math.hypot(ddx, ddy), fy = fundoNuvem(x - dx);
          if (d > 1 || y > fy) return;
          const luz = -0.35 * ddx - 0.94 * ddy;                     // luz vem de cima, um pouco da esquerda
          let k = 0.16 + 0.66 * (luz * 0.5 + 0.5) + 0.1 * (2 - b.linha) / 2;
          if (y > fy - 4) k = Math.min(k, 0.14 + 0.04 * (fy - y)); // barriga escura
          let i = Math.floor(clamp(k) * (n - 1) + bayer(x | 0, y | 0) * 0.16);
          if (b.linha < 2 && d > 1 - 1.3 / r && luz < 0.25 && y < fy - 4) i = Math.min(i, 1); // vinco onde a bolha da frente encosta
          out.c = R[Math.max(0, Math.min(n - 1, i))];
        });
      }
      // fiapos ralos embaixo da base (escuros, pontilhados, mexendo devagar)
      if (o.fiapos !== false) p.shade(x0 + dx - 10, baseY - 4, x0 + dx + Lg + 10, baseY + 9, (x, y, out) => {
        const fy = fundoNuvem(x - dx), d = y - fy;
        if (d <= 0 || d > 7) return;
        const v = fbm((x - dx) * 0.09 + q * 0.15, y * 0.3, sem + 3, 2) * 0.5 + 0.5;
        if (v < 0.42 + d * 0.07 || bayer(x | 0, y | 0) > 0.75 - d * 0.08) return;
        out.c = R[0];
      });
    });
  }

  // ---------- efeitos do pixelfx
  /**
   * Um efeito do pixelfx na cena (módulo importado de "pixelfx/fx/<categoria>/<nome>.js").
   * o: x, y (mundo; com tela: true fica preso à tela), de (segundo do vídeo em que o efeito começa), ate (loop:
   * some com fade de 0,3 s), velocidade, inicio (segundos já corridos no t = de), flip, angulo, luz (força do brilho),
   * paleta ("marca", "sucesso", nome do PAL, hex ou lista), semente, z, zTras (z da parte de trás), opcoes (do efeito).
   */
  efeito(mod, o = {}) {
    const meta = mod.meta || {}, D = meta.duration ?? 1, de = o.de ?? 0, vel = o.velocidade ?? 1, ini = o.inicio ?? 0;
    const op = { ...(o.opcoes || {}) };
    if (o.semente !== undefined) op.seed = o.semente;
    const pal = paleta(o.paleta, this.M); if (pal) op.palette = pal;
    const opts = resolveOptions(meta, op);
    for (const v of Object.values(opts)) if (Array.isArray(v) && v.every((c) => typeof c === "string" && c.startsWith("#"))) this._usa(v);
    const fim = o.ate ?? (meta.loop ? Infinity : de + (D - ini) / vel + 0.05);
    let impl = null, passos = 0;
    const local = (t) => (t - de) * vel + ini;
    const prepara = (p, t, cam, tras) => {
      const L = local(t);
      if (L < 0) return false;
      const x = (o.x ?? this.w / 2) + (o.tela ? cam.x : 0), y = (o.y ?? this.h / 2) + (o.tela ? cam.y : 0);
      p.place(x, y, !!o.flip, o.angulo ?? 0);
      p.lightK = o.luz ?? 1;
      p.layer = tras ? "back" : "front";
      let f = 1;
      if (meta.loop && o.ate !== undefined) f *= 1 - seg(t, o.ate - 0.3, o.ate);
      if (o.surge) f *= seg(t, de, de + o.surge);
      p.fade = f;
      if (mod.create) {
        const alvo = Math.floor(L * 120 + 1e-6);
        if (!impl || alvo < passos) { impl = mod.create({ ...opts }); passos = 0; }
        while (passos < alvo) { impl.update(1 / 120, opts); passos++; }
      }
      return meta.loop ? L % D : Math.min(L, D);
    };
    const tras = (p, t, cam) => {
      const tt = prepara(p, t, cam, true); if (tt === false) return;
      const alvo = mod.create ? impl : mod;
      if (alvo.drawBack) alvo.drawBack(p, tt, opts);
    };
    const frente = (p, t, cam) => {
      const tt = prepara(p, t, cam, false); if (tt === false) return;
      const alvo = mod.create ? impl : mod;
      if (o.zTras === undefined && o.tras !== false && alvo.drawBack) { p.layer = "back"; alvo.drawBack(p, tt, opts); p.layer = "front"; }
      alvo.draw(p, tt, opts);
    };
    if (o.zTras !== undefined && o.tras !== false) this._add(o.zTras, de, fim, tras);
    return this._add(o.z ?? 50, de, fim, frente);
  }

  /** Desenho livre: fn(p, t, cam, P) com o pintor do pixelfx em coordenadas de MUNDO. z, de, ate. */
  desenho(fn, o = {}) { return this._add(o.z ?? 40, o.de ?? -1, o.ate ?? Infinity, (p, t, cam) => fn(p, t, cam, this)); }

  // ---------- texto e explicação
  /**
   * Texto em fonte pixel (com acento). o: x, y (tela; topo do texto), cor, fonte ("big" 5x7 | "mini" 3x5), escala,
   * alinhar ("esquerda" | "centro" | "direita"), contorno (cor), sombra (cor), de, ate, entrada ("sobe" | "letra" | null).
   */
  texto(str, o = {}) {
    const fonte = o.fonte || "big", k = o.escala || 1, c = cor(o.cor || "#ffffff"), de = o.de ?? -1, ate = o.ate ?? Infinity;
    const ol = o.contorno !== undefined ? cor(o.contorno) : null, sh = o.sombra !== undefined ? cor(o.sombra) : null;
    this._usa([c, ol, sh].filter(Boolean));
    return this._add(o.z ?? 90, de, ate + 0.3, (p, t, cam) => {
      const w = largura(str, fonte) * k, x = Math.round(o.alinhar === "centro" ? o.x - w / 2 : o.alinhar === "direita" ? o.x - w : o.x);
      const y0 = Math.round(o.y), entra = seg(t, de, de + 0.35), sai = seg(t, ate, ate + 0.25);
      let lim = Infinity, dy = 0;
      if (o.entrada === "letra") lim = Math.floor(seg(t, de, de + (o.dur ?? 0.5)) * 999);
      else if (o.entrada !== null) dy = Math.round((1 - ease.outCubic(entra)) * 4) + Math.round(ease.inCubic(sai) * -3);
      if (sai >= 1 || t < de) return;
      const a = (o.entrada === null ? 1 : Math.min(entra * 2, 1)) * (1 - sai);
      const px = (gx, gy, cc, d = 0) => { for (let yy = 0; yy < k + d * 2; yy++) for (let xx = 0; xx < k + d * 2; xx++) this._put(x + gx * k - d + xx, y0 + dy + gy * k - d + yy, cc, a); };
      if (ol) rasteriza(str, fonte, (gx, gy) => px(gx, gy, ol, 1), lim);
      if (sh) rasteriza(str, fonte, (gx, gy) => px(gx + 1 / k, gy + 1 / k, sh), lim);
      rasteriza(str, fonte, (gx, gy) => px(gx, gy, c), lim);
    });
  }
  // escrita direta em TELA (ignora câmera), com transparência pontilhada
  _put(x, y, c, a = 1) {
    x = Math.round(x); y = Math.round(y);
    if (x < 0 || y < 0 || x >= this.w || y >= this.h || !c) return;
    if (a < 1 && a <= bayer(x, y)) return;
    this.frame.color[y * this.w + x] = c;
  }
  _caixa(x, y, w, h, fundo, borda, a = 1) {
    for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) {
      const canto = (xx === 0 || xx === w - 1) && (yy === 0 || yy === h - 1);
      if (canto) continue;
      const aresta = xx === 0 || yy === 0 || xx === w - 1 || yy === h - 1;
      this._put(x + xx, y + yy, aresta ? borda : fundo, a);
    }
  }

  /**
   * Passo numerado de explicação, PRESO ao que ele explica: selo com o número + rótulo numa caixinha + linha
   * pontilhada até o alvo, com mira. n, texto, o: de, ate, alvo [x, y] (MUNDO), em [x, y] (TELA, topo-esquerda da
   * caixa; padrão: acima/ao lado do alvo), cor (selo; padrão destaque da marca), escala do rótulo.
   */
  passo(n, texto, o = {}) {
    const de = o.de ?? 0, ate = o.ate ?? de + 2, k = o.escala || 1, fonte = "big";
    const M = this.M, selo = cor(o.cor || M.destaque), seloEsc = mix(selo, cor("#000000"), 0.35), branco = cor("#ffffff");
    const fundo = cor(o.fundo || mix(cor(M.noite[0]), cor("#000000"), 0.35)), borda = mix(fundo, branco, 0.28), clarinho = cor(o.corTexto || "#f3f1ea");
    this._usa([selo, seloEsc, fundo, borda, clarinho, branco]);
    const tw = largura(texto, fonte) * k, th = 7 * k, pad = 3, bw = tw + pad * 2 + 13 * Math.max(1, k * 0.8), bh = th + pad * 2 + 2;
    return this._add(o.z ?? 95, de, ate + 0.4, (p, t, cam) => {
      if (t < de || t > ate + 0.2) return;
      const fecha = seg(t, ate, ate + 0.18), q = passo12(t);
      // 12 desenhos por segundo: a caixa abre em degraus, como sprite
      const ab = Math.ceil(ease.outCubic(seg(t, de, de + 0.2)) * 4) / 4 * (1 - Math.floor(ease.inCubic(fecha) * 4) / 4);
      if (ab <= 0) return;
      const alvo = o.alvo ? [o.alvo[0] - cam.x - cam.sx, o.alvo[1] - cam.y - cam.sy] : null;
      let [bx, by] = o.em || (alvo ? [alvo[0] - bw / 2, alvo[1] - bh - 18] : [8, 8]);
      bx = Math.round(clamp(bx, 4, this.w - bw - 4)); by = Math.round(clamp(by, 4, this.h - bh - 4));
      // linha pontilhada até o alvo, crescendo da caixa pro objeto
      if (alvo) {
        const ax = bx + Math.min(bw - 6, Math.max(6, alvo[0] - bx)), ay = alvo[1] < by ? by : by + bh;
        const cresce = ease.outCubic(seg(t, de + 0.12, de + 0.42)) * (1 - fecha);
        const L = Math.hypot(alvo[0] - ax, alvo[1] - ay), nn = Math.floor(L * cresce);
        for (let i = 0; i < nn; i += 2) this._put(ax + ((alvo[0] - ax) * i) / L, ay + ((alvo[1] - ay) * i) / L, clarinho);
        if (cresce > 0.95) { // mira: 4 cantos que pulsam em degraus
          const r = 4 + (Math.floor(q * 4) % 2);
          for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
            const cx = Math.round(alvo[0] + sx * r), cy = Math.round(alvo[1] + sy * r);
            this._put(cx, cy, selo); this._put(cx - sx, cy, selo); this._put(cx, cy - sy, selo);
          }
        }
      }
      // caixa
      const wv = Math.max(4, Math.round(bw * ab));
      this._caixa(bx, by, wv, bh, fundo, borda);
      // selo com o número (círculo pixel), entra com estalo
      const sr = 6 + Math.round(k * 0.5), scx = bx + 1, scy = by + bh / 2;
      const pop = Math.min(3, 1 + Math.floor(seg(t, de, de + 0.2) * 3)); // 0,1,2,3 → 0, grande, um pouco maior, assenta
      const rr = pop === 0 ? 0 : pop === 1 ? sr - 2 : pop === 2 ? sr + 1 : sr;
      for (let yy = -rr; yy <= rr; yy++) for (let xx = -rr; xx <= rr; xx++) {
        const d = Math.hypot(xx + 0.5, yy + 0.5); if (d > rr + 0.3) continue;
        this._put(scx + xx, scy + yy, d > rr - 1.1 ? seloEsc : (yy < -rr * 0.35 && xx < 0 && d < rr - 2 ? mix(selo, branco, 0.25) : selo));
      }
      if (rr > 0) {
        const ns = String(n), nw = largura(ns, fonte);
        rasteriza(ns, fonte, (gx, gy) => this._put(scx - Math.floor(nw / 2) + gx + 0.5, scy - 3 + gy, branco));
      }
      // rótulo: revela da esquerda pra direita junto com a caixa
      {
        const tx = bx + sr + 6, ty = by + pad + 1, lim = Math.ceil(seg(t, de + 0.04, de + 0.3) * texto.length), borda = bx + wv - 2;
        rasteriza(texto, fonte, (gx, gy) => { for (let yy = 0; yy < k; yy++) for (let xx = 0; xx < k; xx++) { const X = tx + gx * k + xx; if (X < borda) this._put(X, ty + gy * k + yy, clarinho); } }, lim);
      }
    });
  }

  // ---------- transições em pixel (entram por cima de tudo)
  /** Entrada: a cena aparece de `cor` por dissolve (blocos de 2 px), iris ou persiana, de `de` até de+dur. */
  entrada(o = {}) { this.transicoes.push({ tipo: o.tipo || "dissolve", t0: o.de ?? this.de, t1: (o.de ?? this.de) + (o.dur ?? 0.45), c: cor(o.cor || this.M.noite[0]), entra: true, cx: o.cx, cy: o.cy }); return this; }
  /** Saída: a cena some pra `cor`. de = início da saída. */
  saida(o = {}) { const t0 = o.de ?? this.ate - (o.dur ?? 0.45); this.transicoes.push({ tipo: o.tipo || "dissolve", t0, t1: t0 + (o.dur ?? 0.45), c: cor(o.cor || this.M.noite[0]), entra: false, cx: o.cx, cy: o.cy }); return this; }

  // ---------- o quadro
  desenha(t) {
    if (t < this.de - 0.05 || t > this.ate + 0.05) return;
    this.t = t;
    const f = this.frame, cam = this._cam(t);
    clearFrame(f);
    f.color.fill(this.fundo);
    f.ox = Math.round(cam.x + cam.sx); f.oy = Math.round(cam.y + cam.sy);
    for (const L of this.camadas) {
      if (t < L.de || t > L.ate) continue;
      const p = painterFor(f);
      L.fn(p, t, { x: f.ox, y: f.oy, sx: cam.sx, sy: cam.sy, bx: cam.x, by: cam.y });
    }
    const out = this.img.data;
    composite(f, out, null);
    this._pos(t, out);
    this.ctx.putImageData(this.img, 0, 0);
  }

  _pos(t, out) {
    const W = this.w, H = this.h;
    let esc = 0;
    for (const e of this.escuros) esc = Math.max(esc, e.k * seg(t, e.t0, e.t0 + 0.15) * (1 - seg(t, e.t1, e.t1 + 0.12)));
    let fl = 0, fc = 0xffffffff | 0;
    for (const s of this.flashes) { const k = t < s.t ? 0 : s.k * Math.pow(1 - seg(t, s.t, s.t + s.dur), 2); if (k > fl) { fl = k; fc = s.c; } }
    const vin = this.vinheta, cx = W / 2, cy = H / 2, R = Math.hypot(cx, cy);
    let pal = null, cache = null;
    if (this.limitar) { pal = [...this.cores].map((c) => [red(c), green(c), blue(c)]); cache = new Map(); }
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const j = (y * W + x) * 4;
      let r = out[j], g = out[j + 1], b = out[j + 2];
      if (vin > 0) { const d = Math.hypot(x - cx, (y - cy) * 1.25) / R, k = smooth(0.62, 1.05, d) * vin; if (k > bayer(x, y) * 0.9) { r *= 0.72; g *= 0.72; b *= 0.76; } }
      if (esc > 0) { const k = 1 - esc; r *= k; g *= k; b *= k * 1.05; }
      if (fl > 0) { r = lerp(r, red(fc), fl); g = lerp(g, green(fc), fl); b = lerp(b, blue(fc), fl); }
      if (pal) {
        const key = ((r >> 2) << 12) | ((g >> 2) << 6) | (b >> 2);
        let q = cache.get(key);
        if (!q) { let md = 1e9; for (const c of pal) { const d = (c[0] - r) ** 2 * 0.3 + (c[1] - g) ** 2 * 0.59 + (c[2] - b) ** 2 * 0.11; if (d < md) { md = d; q = c; } } cache.set(key, q); }
        r = q[0]; g = q[1]; b = q[2];
      }
      out[j] = r; out[j + 1] = g; out[j + 2] = b; out[j + 3] = 255;
    }
    for (const tr of this.transicoes) {
      if (t < tr.t0 - 0.001 && !tr.entra) continue;
      let k = seg(t, tr.t0, tr.t1); // 0..1 do andamento
      k = Math.floor(k * 10) / 10;    // em degraus
      const cobre = tr.entra ? 1 - k : k; // quanto da tela está coberto
      if (cobre <= 0) continue;
      const cr = red(tr.c), cg = green(tr.c), cb = blue(tr.c);
      const icx = tr.cx ?? W / 2, icy = tr.cy ?? H / 2, iR = Math.hypot(Math.max(icx, W - icx), Math.max(icy, H - icy));
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        let c = false;
        if (tr.tipo === "iris") c = Math.hypot(x - icx, y - icy) > iR * (1 - cobre);
        else if (tr.tipo === "persiana") c = (y % 12) < cobre * 12;
        else c = bayer8(x >> 1, y >> 1) < cobre;
        if (!c) continue;
        const j = (y * W + x) * 4; out[j] = cr; out[j + 1] = cg; out[j + 2] = cb;
      }
    }
  }
}

// atalhos úteis pras cenas
export { ease, seg, clamp, lerp, smooth, rand, fbm, fbm01, noise, Rng, mix, hex, rgb, fit, passo12, bayer };
export const bolt = K.bolt, forks = K.forks;
