// Módulo LUZ (camada DOM): grão animado determinístico, vinheta, halation, brilho, poço de luz, luz que passa
// e profundidade de campo por camadas. Entra pelo v.extra depois do kit.js (enxerga tl, DUR, FPS, M, $, $$).
// Determinismo: o render do HyperFrames busca quadro a quadro SEM disparar callbacks; então nada de onUpdate:
// o grão pula de lugar por um tween com curva em degraus (hash do quadro), e o resto é tween de propriedade.

// ruído com semente (mulberry32) e hash de inteiro (pra posição do grão em cada quadro)
function luzAcaso(s) { let a = s >>> 0; return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
function luzHash(n, s) { let h = (Math.imul(n | 0, 0x27d4eb2d) ^ Math.imul(s | 0, 0x165667b1)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0; h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }

// ladrilho de grão: luminância gaussiana em volta de 128 (overlay neutro), um pouco de cor se pedido
const LUZ_TILES = {};
function luzTile(tam, cor, semente) {
  const k = tam + "|" + cor + "|" + semente; if (LUZ_TILES[k]) return LUZ_TILES[k];
  const c = document.createElement("canvas"); c.width = c.height = tam;
  const x = c.getContext("2d"), im = x.createImageData(tam, tam), d = im.data, r = luzAcaso(semente);
  const g = () => { let u = 0; for (let i = 0; i < 4; i++) u += r(); return (u - 2) / .577; };  // ~normal(0,1)
  for (let i = 0; i < d.length; i += 4) {
    const l = g() * 46, cr = cor ? g() * 46 * cor : 0, cb = cor ? g() * 46 * cor : 0;
    d[i] = Math.max(0, Math.min(255, 128 + l + cr)); d[i + 1] = Math.max(0, Math.min(255, 128 + l)); d[i + 2] = Math.max(0, Math.min(255, 128 + l + cb)); d[i + 3] = 255;
  }
  x.putImageData(im, 0, 0);
  return (LUZ_TILES[k] = c.toDataURL("image/png"));
}

// liga uma camada .luz: lê a configuração do data-luz (escrita pelo kit/modulos/luz/__init__.py)
function luzLiga(el) {
  const o = JSON.parse(el.dataset.luz || "{}"), t0 = +(o.de || 0), t1 = +(o.ate || DUR);
  const gr = el.querySelector(".luz-grao");
  if (gr) {
    const tile = Math.max(64, o.graoTile || 256);      // texels do ladrilho
    const px = tile * (o.graoTam || 1.4);               // tamanho na tela (px CSS): o grão fica do mesmo tamanho em 1080p e 4K
    el.style.setProperty("--luz-gt", px + "px");
    gr.style.backgroundImage = "url(" + luzTile(tile, o.graoCor || 0, o.semente || 7) + ")";
    // um degrau por quadro (ou a cada `cadencia` quadros): posição = hash do índice do degrau; ease em degraus não usa callback
    const passos = Math.max(1, Math.round((t1 - t0) * FPS / (o.cadencia || 1))), s = o.semente || 7;
    const dx = p => luzHash(Math.min(passos - 1, Math.floor(p * passos)), s), dy = p => luzHash(Math.min(passos - 1, Math.floor(p * passos)), s + 911);
    tl.fromTo(gr, { x: 0 }, { x: px, duration: t1 - t0, ease: dx, immediateRender: true }, t0);
    tl.fromTo(gr, { y: 0 }, { y: px, duration: t1 - t0, ease: dy, immediateRender: true }, t0);
  }
}
$$(".luz").forEach(luzLiga);

/**
 * Luz que passa: uma faixa diagonal atravessa UMA vez (anti-ia: um brilho especular por objeto, uma vez).
 * alvo = seletor do elemento que a luz atravessa (só ele acende; precisa ter position) ou omitido = quadro inteiro.
 * o: { dur: .9, angulo: 18, largura: .35 (fração do alvo), forca: .55, curva: "power2.inOut",
 *      modo: "soft-light" (padrão: acende interface escura e colorida sem estourar; em card BRANCO quase não aparece)
 *         | "screen" (feixe que soma luz; use forca baixa, .15 a .25) }
 */
function luzPassa(t, alvo, o = {}) {
  const host = alvo ? $(alvo) : ($(".luz") || $("#root"));
  if (!host) return;
  const caixa = document.createElement("div"); caixa.className = "luz-passa-caixa";
  const f = document.createElement("div"); f.className = "luz-passa"; caixa.appendChild(f);
  if (alvo && getComputedStyle(host).position === "static") host.style.position = "relative";
  host.appendChild(caixa);
  const W = host.offsetWidth || 1920, H = host.offsetHeight || 1080, larg = Math.max(80, W * (o.largura || .35));
  f.style.width = larg + "px";
  if (o.forca !== undefined) f.style.setProperty("--luz-passa", o.forca);
  if (o.modo) f.style.mixBlendMode = o.modo;
  const ang = o.angulo === undefined ? 18 : o.angulo, folga = H * Math.tan(Math.abs(ang) * Math.PI / 180) + larg;
  tl.fromTo(f, { x: -folga, rotation: ang, opacity: 1 }, { x: W + folga * .2, rotation: ang, duration: o.dur || .9, ease: o.curva || "power2.inOut", immediateRender: true }, t);
  tl.set(f, { opacity: 0 }, t + (o.dur || .9));
}

/**
 * Profundidade de campo por camadas. camadas = { seletor: nível } (0 = no foco; 1, 2 = mais longe do plano focal).
 * Aplique em WRAPPERS (fundo, grupo de cards), não no elemento que já anima filter (entra() usa blur).
 * o: { px: 5 (desfoque por nível), ar: .08 (perda de brilho e cor por nível, "ar" entre as camadas), plano: 0, t: 0 }
 * Devolve { foco(t, plano, dur) } pra puxar o foco (rack focus) de uma camada pra outra.
 */
function luzProfundidade(camadas, o = {}) {
  const px = o.px === undefined ? 5 : o.px, ar = o.ar === undefined ? .08 : o.ar;
  const filtro = (n, plano) => { const d = Math.abs(n - plano);
    return `blur(${(d * px).toFixed(2)}px) brightness(${(1 - d * ar * .6).toFixed(3)}) saturate(${(1 - d * ar).toFixed(3)})`; };
  let atual = o.plano || 0;
  Object.entries(camadas).forEach(([sel, n]) => tl.set(sel, { filter: filtro(n, atual) }, o.t || 0));
  return {
    foco(t, plano, dur = .7) {
      const de = atual; atual = plano;
      Object.entries(camadas).forEach(([sel, n]) => tl.fromTo(sel, { filter: filtro(n, de) }, { filter: filtro(n, plano), duration: dur, ease: "power2.inOut", immediateRender: false }, t));
    },
  };
}
