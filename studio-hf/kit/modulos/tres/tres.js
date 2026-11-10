// Módulo TRES: palco Three.js determinístico pra composição HyperFrames (motion-designer).
// Regra de ouro: tudo que se mexe é função do tempo `t` (segundos do vídeo inteiro). O render busca quadro
// a quadro: nada de requestAnimationFrame, relógio ou Math.random sem semente.
// three.js (MIT) e postprocessing (zlib) vêm do node_modules; ver NOTICE.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

export { THREE };

// ---------- acaso com semente (mulberry32) ----------
export function semente(s = 1) {
  let a = s >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

// ---------- tempo e curvas (as mesmas molas do kit.js, em função pura de t) ----------
export const lim = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mix = (a, b, k) => a + (b - a) * k;
function molaFisica(resposta, amort) {
  const w = 2 * Math.PI / resposta, z = amort, dur = Math.min(1.6, 5 / (z * w));
  const x = t => { if (z < 1) { const wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z / Math.sqrt(1 - z * z)) * Math.sin(wd * t)); }
    return 1 - Math.exp(-w * t) * (1 + w * t); };
  const fim = x(dur);
  return { dur, ease: p => (p >= 1 ? 1 : p <= 0 ? 0 : x(p * dur) / fim) };
}
// presets: os mesmos números do kit (padrao, entrada, chegada, estalo, lento)
export const MOLA = { padrao: molaFisica(.45, 1), entrada: molaFisica(.6, .9), chegada: molaFisica(.45, .78),
  estalo: molaFisica(.3, .62), lento: molaFisica(.9, 1), queda: molaFisica(.38, .7) };
export const suave = p => (p >= 1 ? 1 : 1 - Math.pow(2, -10 * lim(p)));          // expo out
export const inOut = p => { p = lim(p); return p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
export const seno = p => .5 - .5 * Math.cos(Math.PI * lim(p));
/** progresso 0..1 de uma mola que começa em t0: mola(t, 2.0, MOLA.chegada). Passa de 1 se a mola quica. */
export function mola(t, t0, m = MOLA.chegada) { return t <= t0 ? 0 : m.ease((t - t0) / m.dur); }
/** progresso 0..1 com curva qualquer entre t0 e t0+dur */
export function prog(t, t0, dur, curva = inOut) { return curva(lim((t - t0) / Math.max(1e-6, dur))); }

// ---------- palco ----------
const PALCOS = [];

/**
 * Cria o palco 3D num <canvas> (tres.tela() no montar.py).
 * o.fundo: "#rrggbb" (cor chapada) | {cor, poco} (poço de luz de cima, tom do branding) | null (transparente)
 * o.exposicao (1), o.ambiente (intensidade do reflexo de estúdio, 1), o.fov (32), o.sombra (true),
 * o.chave ("tres"; a mesma do tres.liga(v, ..., chave=) quando houver mais de uma cena 3D),
 * o.janela ([de, ate] em s: fora dela o palco não desenha; use com várias cenas 3D no mesmo vídeo)
 */
export function palco(sel, o = {}) {
  const canvas = typeof sel === "string" ? document.querySelector(sel) : sel;
  if (!canvas) throw new Error("tres.palco: canvas não encontrado: " + sel);
  const raiz = document.querySelector("[data-composition-id]");
  const W = canvas.clientWidth || +raiz.dataset.width, H = canvas.clientHeight || +raiz.dataset.height;
  // densidade: no render 4K o HyperFrames sobe o devicePixelRatio (2); o canvas acompanha pra não sair mole
  const dpr = Math.min(o.dprMax || 3, window.devicePixelRatio || 1);
  const alfa = o.fundo === null;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: alfa, preserveDrawingBuffer: true,
    powerPreference: "high-performance", stencil: false });
  renderer.setPixelRatio(dpr);
  renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  // Neutral (Khronos PBR Neutral): segura a cor do branding; ACES/AgX puxam a matiz
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = o.exposicao ?? 1;
  renderer.shadowMap.enabled = o.sombra !== false;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  if (alfa) renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(o.fov ?? 32, W / H, 0.05, 400);
  camera.position.set(0, 1.5, 10);

  // luz de estúdio sem arquivo HDR: RoomEnvironment (sala procedural com softboxes) pré-filtrada no PMREM
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.035).texture;
  scene.environment = env;
  scene.environmentIntensity = o.ambiente ?? 1;
  pmrem.dispose();

  if (o.fundo && typeof o.fundo === "object") scene.background = fundoPoco(o.fundo, W, H);
  else if (typeof o.fundo === "string") scene.background = new THREE.Color(o.fundo);

  const fns = [], fnsDepois = [];
  let ultimo = null;
  const p = {
    THREE, scene, camera, renderer, canvas, W, H, dpr, chave: o.chave || "tres",
    /** registra uma função f(t) chamada a cada quadro, antes do render */
    aCada(f) { fns.push(f); return p; },
    /** f(t) depois de TODOS os aCada (câmera já no lugar): é aqui que se projeta rótulo DOM (p.prende) */
    depois(f) { fnsDepois.push(f); return p; },
    /** troca o render (o módulo luz põe o composer aqui) */
    renderizar: () => renderer.render(scene, camera),
    desenha(t) { if (t === ultimo) return;
      // fora da janela da cena (o.janela = [de, ate]) não desenha: a cena já está escondida e o render não paga a conta
      if (o.janela && (t < o.janela[0] - .1 || t > o.janela[1] + .1) && ultimo !== null) return;
      ultimo = t; for (const f of fns) f(t); for (const f of fnsDepois) f(t); p.renderizar(t); },
    /** posição na tela (px CSS do canvas) de um ponto 3D, pra rótulo em DOM nítido */
    // updateMatrixWorld: o Three só atualiza a matriz da câmera dentro do render(); sem isso o rótulo sai com a câmera
    // do ÚLTIMO quadro renderizado (que, no render em paralelo, pode ser de outro trecho do vídeo)
    naTela(v3) { camera.updateMatrixWorld(); const v = v3.clone().project(camera);
      return { x: (v.x * .5 + .5) * W, y: (-v.y * .5 + .5) * H, atras: v.z > 1 }; },
    /** prende um elemento DOM (position:absolute; left:0; top:0) num ponto 3D. ancora em % do próprio elemento */
    prende(el, v3, ax = -50, ay = -100, escala = 1) { const s = p.naTela(v3);
      el.style.transform = `translate(${s.x.toFixed(2)}px, ${s.y.toFixed(2)}px) translate(${ax}%, ${ay}%)` +
        (escala !== 1 ? ` scale(${escala.toFixed(4)})` : ""); },
    luzEstudio: (op) => luzEstudio(p, op),
    chao: (op) => chao(p, op),
    /** chamar no fim da montagem (ou passar a promessa de quem carrega fonte/svg) */
    pronto(espera) {
      return Promise.resolve(espera).then(() => { ultimo = null; p.desenha(window.__hfThreeTime || 0); })
        .finally(() => { const r = (window.__t3pronto || {})[p.chave]; if (r) r(); });
    },
  };
  PALCOS.push(p);
  return p;
}

// um listener só pra todos os palcos: o runtime dispara hf-seek a cada quadro; waitUntil espera o desenho,
// e a microtask garante que a timeline do GSAP (se algo 3D ler de lá) já foi posicionada antes
window.addEventListener("hf-seek", e => {
  const t = Math.max(0, Number(e.detail && e.detail.time) || 0);
  const job = Promise.resolve().then(() => PALCOS.forEach(p => p.desenha(t)));
  if (e.detail && typeof e.detail.waitUntil === "function") e.detail.waitUntil(job);
});
// prévia no Studio: se a timeline do kit existir, ela também puxa o desenho (o render usa o hf-seek)
if (typeof tl !== "undefined" && tl && typeof tl.to === "function") {
  tl.to({ k: 0 }, { k: 1, duration: Math.max(.1, (typeof DUR !== "undefined" ? DUR : 1)), ease: "none",
    onUpdate() { const t = tl.time(); Promise.resolve().then(() => PALCOS.forEach(p => p.desenha(t))); } }, 0);
}

// ---------- luz e chão ----------
/** três pontos: chave macia com sombra (de cima, à esquerda), contra-luz fria pra recortar a borda, preenchimento */
export function luzEstudio(p, o = {}) {
  const { THREE: T, scene } = p;
  const chave = new T.DirectionalLight(o.corChave || 0xfff4e8, o.chave ?? 2.2);
  chave.position.set(-4, 9, 6);
  chave.castShadow = p.renderer.shadowMap.enabled;
  const tam = o.area ?? 8;
  Object.assign(chave.shadow.camera, { left: -tam, right: tam, top: tam, bottom: -tam, near: .5, far: 40 });
  chave.shadow.mapSize.set(2048, 2048);
  chave.shadow.radius = 6; chave.shadow.bias = -0.0004; chave.shadow.normalBias = 0.02;
  const recorte = new T.DirectionalLight(o.corRecorte || 0xcfe0ff, o.recorte ?? 1.4);
  recorte.position.set(5, 4, -7);
  const fill = new T.HemisphereLight(0xffffff, o.corChao || 0x1a1a1f, o.preenche ?? .35);
  scene.add(chave, chave.target, recorte, fill);
  return { chave, recorte, fill };
}

/** chão que só recebe sombra (o fundo continua o do palco) + sombra de contato radial macia */
export function chao(p, o = {}) {
  const { THREE: T, scene } = p;
  const g = new T.Group();
  const sombra = new T.Mesh(new T.PlaneGeometry(60, 60), new T.ShadowMaterial({ opacity: o.sombra ?? .32 }));
  sombra.rotation.x = -Math.PI / 2; sombra.receiveShadow = true; g.add(sombra);
  if (o.contato !== false) {
    const c = document.createElement("canvas"); c.width = c.height = 256;
    const x = c.getContext("2d"), gr = x.createRadialGradient(128, 128, 0, 128, 128, 128);
    gr.addColorStop(0, "rgba(0,0,0,0.55)"); gr.addColorStop(.45, "rgba(0,0,0,0.22)"); gr.addColorStop(1, "rgba(0,0,0,0)");
    x.fillStyle = gr; x.fillRect(0, 0, 256, 256);
    const tex = new T.CanvasTexture(c);
    const m = new T.Mesh(new T.PlaneGeometry(o.largura ?? 12, o.profundidade ?? 4),
      new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: o.contato ?? .7 }));
    m.rotation.x = -Math.PI / 2; m.position.y = .002; g.add(m);
  }
  g.position.y = o.y ?? 0;
  scene.add(g);
  return g;
}

/** fundo com poço de luz de cima (estetica-premium, regra 1): cor do branding, centro mais claro */
export function fundoPoco(o, W = 1920, H = 1080) {
  const c = document.createElement("canvas"); c.width = 960; c.height = Math.round(960 * H / W);
  const x = c.getContext("2d"), base = new THREE.Color(o.cor || "#0b0b0d");
  x.fillStyle = "#" + base.getHexString(); x.fillRect(0, 0, c.width, c.height);
  const luz = new THREE.Color(o.luz || "#ffffff");
  const rgba = (k) => `rgba(${Math.round(luz.r * 255)},${Math.round(luz.g * 255)},${Math.round(luz.b * 255)},${k})`;
  const g = x.createRadialGradient(c.width * (o.x ?? .5), -c.height * .15, 0, c.width * (o.x ?? .5), -c.height * .15, c.height * 1.25);
  const k = o.poco ?? .14;
  g.addColorStop(0, rgba(k)); g.addColorStop(.45, rgba(k * .35)); g.addColorStop(1, rgba(0));
  x.fillStyle = g; x.fillRect(0, 0, c.width, c.height);
  const v = x.createRadialGradient(c.width / 2, c.height / 2, c.height * .35, c.width / 2, c.height / 2, c.width * .75);
  v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, `rgba(0,0,0,${o.vinheta ?? .35})`);
  x.fillStyle = v; x.fillRect(0, 0, c.width, c.height);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

// ---------- câmera ----------
/**
 * Voo de câmera por pontos (CatmullRom), de t0 a t1. olhar = Vector3 fixo, lista de pontos (rota do alvo) ou função t → Vector3.
 * Curva padrão inOut (sai e chega devagar). Devolve a curva (pra desenhar a rota, se quiser).
 */
export function voo(p, pontos, t0, t1, olhar = new THREE.Vector3(), o = {}) {
  const V = q => (q.isVector3 ? q : new THREE.Vector3(...q));
  const rota = new THREE.CatmullRomCurve3(pontos.map(V), false, "centripetal");
  const rotaAlvo = Array.isArray(olhar) && olhar.length > 1 && !(typeof olhar[0] === "number")
    ? new THREE.CatmullRomCurve3(olhar.map(V), false, "centripetal") : null;
  const alvoFixo = rotaAlvo || typeof olhar === "function" ? null : V(olhar);
  const curva = o.curva || inOut;
  const tmp = new THREE.Vector3();
  p.aCada(t => {
    if (o.so && (t < t0 || t > t1)) return;
    const k = curva(lim((t - t0) / (t1 - t0)));
    rota.getPointAt(k, p.camera.position);
    const alvo = rotaAlvo ? rotaAlvo.getPointAt(k, tmp) : typeof olhar === "function" ? olhar(t) : alvoFixo;
    p.camera.lookAt(alvo);
    if (o.rolagem) p.camera.rotateZ(o.rolagem * Math.sin(k * Math.PI));
  });
  return rota;
}

/** textura de canvas 2D (pra cédula, selo, rótulo pintado). desenho(ctx, w, h). Espera as fontes do kit antes. */
export function texturaCanvas(w, h, desenho, o = {}) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  desenho(c.getContext("2d"), w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = o.dados ? THREE.NoColorSpace : THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

/** carrega as fontes do branding antes de pintar texto em canvas (o @font-face só baixa quando é usado) */
export function fontes(lista = ['700 100px "Inter Tight"', '600 100px "Geist"']) {
  return Promise.all(lista.map(f => document.fonts.load(f).catch(() => null)));
}

/** cor de uma variável CSS do branding (--dest, --bg, --fg...) */
export function corCSS(nome, reserva = "#ffffff") {
  const r = document.querySelector("#root");
  const v = r ? getComputedStyle(r).getPropertyValue(nome).trim() : "";
  return v || reserva;
}
