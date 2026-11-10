// Módulo FÍSICA do kit: Rapier (física real) + three.js (luz e material), ASSADO.
// Cada <div class="fis" data-fisica='{...}'> vira um canvas WebGL. Na carga: o mundo é montado, a simulação roda
// inteira com passo fixo e a posição/rotação de cada corpo fica gravada (120 por segundo). Depois o HyperFrames
// manda "hf-seek" com o tempo do quadro e a peça só lê a gravação e desenha: determinístico, qualquer quadro,
// em qualquer ordem, em qualquer worker. Nada de requestAnimationFrame, Date.now ou Math.random sem semente.
// Gramática inspirada no react-three-rapier (pmndrs, MIT): passo fixo, interpolação entre passos, plinko.
import * as THREE from "./three.module.min.js";
import RAPIER from "./rapier.es.js";
import { RoomEnvironment } from "./RoomEnvironment.js";
import { RoundedBoxGeometry } from "./RoundedBoxGeometry.js";
import { Reflector } from "./Reflector.js";
import { GLIFOS, LARGURA } from "./fonte.js";
import { EffectComposer, RenderPass, EffectPass, DepthOfFieldEffect, VignetteEffect, ToneMappingEffect, ToneMappingMode } from "./postprocessing.js";

const GRAU = Math.PI / 180, HZ = 120;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const mix = (a, b, t) => a + (b - a) * t;
const suave = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const suave5 = t => { t = clamp(t, 0, 1); return t * t * t * (t * (t * 6 - 15) + 10); };
function sorteio(s) { let a = (s >>> 0) || 1; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const inclinacao = q => Math.acos(clamp(1 - 2 * (q.x * q.x + q.z * q.z), -1, 1)); // ângulo entre o "pra cima" do corpo e o do mundo

// Khronos PBR Neutral (o mesmo do three/postprocessing) e o inverso, pra o fundo sair IGUAL ao --bg do branding
function neutro(c) {
  const ini = 0.76, des = 0.15, x = Math.min(...c), off = x < 0.08 ? x - 6.25 * x * x : 0.04;
  let r = c.map(v => v - off); const pico = Math.max(...r); if (pico < ini) return r;
  const d = 1 - ini, np = 1 - d * d / (pico + d - ini); r = r.map(v => v * np / pico);
  const g = 1 - 1 / (des * (pico - np) + 1); return r.map(v => mix(v, np, g));
}
function antesDoNeutro(cor) {
  const alvo = [cor.r, cor.g, cor.b]; let c = alvo.slice();
  for (let k = 0; k < 60; k++) { const t = neutro(c); c = c.map((v, i) => Math.max(0, v + (alvo[i] - t[i]))); }
  return new THREE.Color(c[0], c[1], c[2]);
}

// ---------- cores do branding (variáveis do #root), trocáveis por peça ----------
function paleta(cfg) {
  const st = getComputedStyle(document.getElementById("root") || document.documentElement);
  const v = (n, p) => (st.getPropertyValue(n) || "").trim() || p;
  const c = cfg.cores || {};
  const fundo = c.fundo || v("--bg", "#F5F5F7"), F = new THREE.Color(fundo);
  const escuro = 0.2126 * F.r + 0.7152 * F.g + 0.0722 * F.b < 0.18;
  return { fundo, escuro, tinta: c.tinta || v("--fg", "#1D1D1F"), destaque: c.destaque || v("--dest", "#0088FF"),
    sup: v("--sup", "#FFFFFF"), chao: c.chao || fundo, corpo: c.corpo || null };
}

// ---------- palco: renderer, ambiente de estúdio, luz-chave com sombra macia, chão com reflexo leve ----------
function palco(el, cfg, P) {
  const W = cfg.w, H = cfg.h, canvas = document.createElement("canvas");
  canvas.width = W; canvas.height = H; el.appendChild(canvas);
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: !cfg.fundo, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  r.setPixelRatio(1); r.setSize(W, H, false); r.setClearColor(0x000000, 0);
  r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; // PCF com raio: macia e sem os riscos do VSM em chão grande
  // Neutral (Khronos PBR Neutral): segura o tom das cores de marca e só comprime o brilho estourado
  r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1; // exposição entra nas luzes (vale nos dois caminhos)
  const cena = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(r);
  cena.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose();
  cena.environmentIntensity = (P.escuro ? 0.5 : (cfg.luz === "suave" ? 0.85 : 0.5)) * cfg.exposicao;
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.4, 900); // near/far proporcionais: precisão de profundidade pro chão
  const S = { W, H, r, cena, cam, P, cfg, comp: null, dof: null };
  if (cfg.fundo) {
    // com fundo: cadeia de pós (MSAA, profundidade de campo, vinheta no escuro, Neutral no fim). O fundo e a névoa
    // entram pré-compensados, então depois do tone mapping saem exatamente na cor do branding.
    r.toneMapping = THREE.NoToneMapping;
    const bg = antesDoNeutro(new THREE.Color(P.fundo));
    cena.background = bg; cena.fog = new THREE.Fog(bg.clone(), 30, 90);
    const comp = new EffectComposer(r, { multisampling: 4, frameBufferType: THREE.HalfFloatType });
    comp.addPass(new RenderPass(cena, cam));
    const efeitos = [];
    if (cfg.foco) { S.dof = new DepthOfFieldEffect(cam, { worldFocusDistance: 10, worldFocusRange: 4, bokehScale: 2.6, resolutionScale: 0.75 }); efeitos.push(S.dof); }
    if (P.escuro) efeitos.push(new VignetteEffect({ offset: 0.32, darkness: 0.5 }));
    efeitos.push(new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }));
    comp.addPass(new EffectPass(cam, ...efeitos));
    comp.setSize(W, H, false);
    S.comp = comp;
  } else if (cfg.foco) {
    // transparente com profundidade de campo: os buffers do postprocessing são RGBA, o alfa atravessa
    r.toneMapping = THREE.NoToneMapping;
    const comp = new EffectComposer(r, { multisampling: 4, frameBufferType: THREE.HalfFloatType });
    const rp = new RenderPass(cena, cam); rp.clearPass.overrideClearColor = new THREE.Color(0x000000); rp.clearPass.overrideClearAlpha = 0;
    comp.addPass(rp);
    S.dof = new DepthOfFieldEffect(cam, { worldFocusDistance: 10, worldFocusRange: 4, bokehScale: 3.2, resolutionScale: 0.75 });
    comp.addPass(new EffectPass(cam, S.dof, new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL })));
    comp.setSize(W, H, false);
    S.comp = comp;
  }
  return S;
}

function luzes(S, centro, raio, alto) {
  const { cena, P, cfg } = S;
  const k = new THREE.SpotLight(0xffffff, P.escuro ? 2.6 : (cfg.luz === "suave" ? 2.0 : 3.0), 0, Math.atan((raio * 1.25) / alto), 0.92, 0);
  k.intensity *= cfg.exposicao;
  k.position.set(centro.x + raio * 0.35, centro.y + alto, centro.z + raio * 0.75);
  k.target.position.copy(centro);
  k.castShadow = true;
  k.shadow.mapSize.set(cfg.sombra, cfg.sombra);
  k.shadow.radius = 7;
  k.shadow.bias = -0.0003; k.shadow.normalBias = 0.02;
  k.shadow.camera.near = alto * 0.25; k.shadow.camera.far = alto * 4;
  cena.add(k, k.target);
  // recorte: luz de trás que desenha a borda (no escuro é o que separa o objeto do fundo)
  const rec = new THREE.DirectionalLight(P.escuro ? new THREE.Color(0xffffff).lerp(new THREE.Color(P.destaque), 0.35) : 0xffffff, P.escuro ? 2.4 : 0.9);
  rec.position.set(centro.x - raio * 0.8, centro.y + alto * 0.7, centro.z - raio * 1.6);
  rec.intensity *= cfg.exposicao;
  rec.target.position.copy(centro); cena.add(rec, rec.target);
  return { k, rec };
}

function chao(S, raio) {
  const { cena, P, cfg, W, H } = S, R = raio * 40;
  if (!cfg.fundo) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(R, 64), new THREE.ShadowMaterial({ opacity: P.escuro ? 0.55 : 0.2 }));
    m.rotation.x = -Math.PI / 2; m.receiveShadow = true; cena.add(m); return m;
  }
  const piso = new THREE.Mesh(new THREE.CircleGeometry(R, 96), new THREE.MeshStandardMaterial({
    color: P.chao, roughness: 0.9, metalness: 0, transparent: cfg.reflexo > 0, opacity: 1 - clamp(cfg.reflexo, 0, 0.6), envMapIntensity: P.escuro ? 0.15 : 0.6,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 })); // o piso nunca briga com o refletor embaixo
  piso.rotation.x = -Math.PI / 2; piso.position.y = 0.006; piso.receiveShadow = true; piso.renderOrder = 1;
  if (cfg.reflexo > 0) {
    const ref = new Reflector(new THREE.CircleGeometry(R, 96), { textureWidth: Math.round(W / 2), textureHeight: Math.round(H / 2), color: 0xffffff, clipBias: 0.003 });
    ref.rotation.x = -Math.PI / 2;
    const orig = ref.onBeforeRender; // o piso translúcido não pode aparecer dentro do próprio reflexo
    ref.onBeforeRender = function (...a) { piso.visible = false; orig.apply(this, a); piso.visible = true; };
    cena.add(ref);
  }
  cena.add(piso);
}

// ---------- gravação: passo fixo, 120 amostras por segundo ----------
function assa(mundo, corpos, dur, dt, aoPasso, aoGravar, preroll = 0) {
  const cada = Math.max(1, Math.round(1 / (dt * HZ))), passos = Math.ceil(dur / dt), n = corpos.length;
  const quadros = Math.floor(passos / cada) + 1, dados = new Float32Array(quadros * n * 7);
  for (let i = 0, np = Math.round(preroll / dt); i < np; i++) mundo.step();
  let q = 0;
  const grava = t => { let o = q * n * 7;
    for (const c of corpos) { const p = c.translation(), r = c.rotation();
      dados[o++] = p.x; dados[o++] = p.y; dados[o++] = p.z; dados[o++] = r.x; dados[o++] = r.y; dados[o++] = r.z; dados[o++] = r.w; }
    aoGravar && aoGravar(t, q, dados, q * n * 7); q++; };
  grava(0);
  for (let i = 1; i <= passos; i++) {
    const t = i * dt;
    const r = aoPasso && aoPasso(t, i);
    mundo.step();
    if (i % cada === 0) { grava(t); if (q >= quadros || r === "para") break; }
  }
  return { dados, n, quadros: q, hz: 1 / (dt * cada), dur: (q - 1) * dt * cada };
}
const _qa = [0, 0, 0, 1];
function pose(bk, ts, i, p, q) {
  const f = clamp(ts * bk.hz, 0, bk.quadros - 1), a = Math.floor(f), b = Math.min(a + 1, bk.quadros - 1), u = f - a;
  const D = bk.dados, oa = (a * bk.n + i) * 7, ob = (b * bk.n + i) * 7;
  p.set(mix(D[oa], D[ob], u), mix(D[oa + 1], D[ob + 1], u), mix(D[oa + 2], D[ob + 2], u));
  THREE.Quaternion.slerpFlat(_qa, 0, D, oa + 3, D, ob + 3, u);
  q.set(_qa[0], _qa[1], _qa[2], _qa[3]);
}

const _m = new THREE.Matrix4(), _p = new THREE.Vector3(), _q = new THREE.Quaternion(), _um = new THREE.Vector3(1, 1, 1), _zero = new THREE.Vector3(0, 0, 0);

// câmera por quadros-chave [t, pos, alvo, fov] (segundos DA CENA), Catmull-Rom no tempo
function cameraChaves(chaves) {
  const K = chaves.slice().sort((a, b) => a[0] - b[0]);
  const cr = (p0, p1, p2, p3, u) => 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u);
  return tl => {
    if (K.length === 1 || tl <= K[0][0]) return { pos: K[0][1], alvo: K[0][2], fov: K[0][3] };
    if (tl >= K[K.length - 1][0]) { const k = K[K.length - 1]; return { pos: k[1], alvo: k[2], fov: k[3] }; }
    let i = 0; while (K[i + 1][0] < tl) i++;
    const u = suave((tl - K[i][0]) / (K[i + 1][0] - K[i][0])), a = K[Math.max(0, i - 1)], b = K[i], c = K[i + 1], d = K[Math.min(K.length - 1, i + 2)];
    const v = j => [0, 1, 2].map(e => cr(a[j][e], b[j][e], c[j][e], d[j][e], u));
    return { pos: v(1), alvo: v(2), fov: mix(b[3], c[3], u) };
  };
}
const orbita = (alvo, az, el, D) => [alvo[0] + D * Math.cos(el) * Math.sin(az), alvo[1] + D * Math.sin(el), alvo[2] + D * Math.cos(el) * Math.cos(az)];

// ===================================================================================================
// PRESET 1: dominós que escrevem uma palavra (a face de trás acende na cor de destaque quando o dominó deita)
// ===================================================================================================
function tracosDaPalavra(cfg, h) {
  const u = cfg.tamanho * h, txt = String(cfg.palavra).toUpperCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
  const tracos = []; let x = 0;
  [...txt].forEach((ch, k) => {
    const g = GLIFOS[ch]; if (!g) return;
    for (const tr of g) tracos.push({ letra: k, pts: tr.map(([gx, gy]) => [(x + gx) * u, -gy * u]) });
    x += (LARGURA[ch] ?? 4) + 1.7;
  });
  return tracos;
}
// quebra em cantos fechados (a corrente não vira 115°+), arredonda os outros com uma curva (Bezier quadrática)
function quebraEArredonda(pts, rc) {
  const partes = []; let atual = [pts[0]];
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i - 1], b = pts[i], c = pts[i + 1];
    const v1 = [b[0] - a[0], b[1] - a[1]], v2 = [c[0] - b[0], c[1] - b[1]], l1 = Math.hypot(...v1), l2 = Math.hypot(...v2);
    if (l1 < 1e-6 || l2 < 1e-6) continue;
    const giro = Math.acos(clamp((v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2), -1, 1));
    if (giro > 115 * GRAU) { atual.push(b); partes.push(atual); atual = [b]; continue; }
    if (giro < 4 * GRAU) { atual.push(b); continue; }
    const t = Math.min(rc * Math.tan(giro / 2), 0.45 * l1, 0.45 * l2);
    const p1 = [b[0] - v1[0] / l1 * t, b[1] - v1[1] / l1 * t], p2 = [b[0] + v2[0] / l2 * t, b[1] + v2[1] / l2 * t];
    for (let k = 0; k <= 10; k++) { const s = k / 10, z = 1 - s;
      atual.push([z * z * p1[0] + 2 * z * s * b[0] + s * s * p2[0], z * z * p1[1] + 2 * z * s * b[1] + s * s * p2[1]]); }
  }
  atual.push(pts[pts.length - 1]); partes.push(atual);
  return partes.map((p, i) => ({ pts: p, quebraIni: i > 0, quebraFim: i < partes.length - 1 }));
}
function amostra(pts, passo, ini) {
  const out = [], seg = [];
  let tot = 0;
  for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(l); tot += l; }
  let alvo = ini, acc = 0;
  for (let i = 1; i < pts.length && alvo <= tot; i++) {
    const l = seg[i - 1]; if (l < 1e-9) continue;
    while (alvo <= acc + l) {
      const u = (alvo - acc) / l, a = pts[i - 1], b = pts[i];
      const j0 = Math.max(1, i - 1), j1 = Math.min(pts.length - 1, i + 1); // tangente média (curva lisa)
      let tx = pts[j1][0] - pts[j0 - 1][0], tz = pts[j1][1] - pts[j0 - 1][1]; const tl = Math.hypot(tx, tz) || 1;
      out.push({ x: mix(a[0], b[0], u), z: mix(a[1], b[1], u), tx: tx / tl, tz: tz / tl, s: alvo });
      alvo += passo;
    }
    acc += l;
  }
  return { doms: out, tot };
}
function sat(A, B) { // retângulos orientados (2D) se encostam?
  const eixos = [[A.tx, A.tz], [-A.tz, A.tx], [B.tx, B.tz], [-B.tz, B.tx]];
  for (const [ex, ez] of eixos) {
    const ra = A.hd * Math.abs(A.tx * ex + A.tz * ez) + A.hw * Math.abs(-A.tz * ex + A.tx * ez);
    const rb = B.hd * Math.abs(B.tx * ex + B.tz * ez) + B.hw * Math.abs(-B.tz * ex + B.tx * ez);
    if (Math.abs((B.x - A.x) * ex + (B.z - A.z) * ez) > ra + rb) return false;
  }
  return true;
}

async function dominos(F) {
  const { cfg, S } = F, P = S.P, h = 1, w = 0.62, d = 0.17, s = cfg.espaco, g = 9.81 / cfg.escala_real, dt = 1 / 480;
  // 1. traços -> peças (pedaços de corrente) -> dominós
  let pecas = [];
  for (const tr of tracosDaPalavra(cfg, h)) {
    for (const parte of quebraEArredonda(tr.pts, 1.6 * h)) {
      const { doms, tot } = amostra(parte.pts, s, s * 0.35);
      const fim = parte.quebraFim ? tot - 1.15 * h : tot + 1;
      pecas.push({ letra: tr.letra, doms: doms.filter(q => q.s <= fim) });
    }
  }
  // 2. limpeza: tira dominó que encosta em outro traço ou que está na zona de queda de um traço anterior
  const aceitos = [];
  pecas.forEach((pc, k) => {
    pc.doms = pc.doms.filter(q => {
      const B = { x: q.x, z: q.z, tx: q.tx, tz: q.tz, hd: d / 2 + 0.06, hw: w / 2 + 0.06, pc: k };
      for (const A of aceitos) {
        if (A.pc === k) continue;
        if (sat(A, B)) return false;
        const Z = { x: A.x + A.tx * h * 0.5, z: A.z + A.tz * h * 0.5, tx: A.tx, tz: A.tz, hd: h * 0.5 + d / 2 + 0.05, hw: w / 2 + 0.05 };
        if (sat(Z, B)) return false;
      }
      aceitos.push(B); return true;
    });
  });
  // 3. onde a limpeza abriu buraco, a corrente vira duas peças (a segunda é empurrada quando a primeira acaba)
  const novas = [];
  for (const pc of pecas) {
    let cur = [];
    for (const q of pc.doms) { if (cur.length && q.s - cur[cur.length - 1].s > s * 1.6) { novas.push({ letra: pc.letra, doms: cur }); cur = []; } cur.push(q); }
    if (cur.length) novas.push({ letra: pc.letra, doms: cur });
  }
  pecas = novas.filter(p => p.doms.length);
  // 4. centraliza a palavra
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const pc of pecas) for (const q of pc.doms) { x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); z0 = Math.min(z0, q.z); z1 = Math.max(z1, q.z); }
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, larg = x1 - x0 + h, prof = z1 - z0 + h;
  for (const pc of pecas) for (const q of pc.doms) { q.x -= cx; q.z -= cz; }

  // 5. mundo
  const mundo = new RAPIER.World({ x: 0, y: -g, z: 0 });
  mundo.timestep = dt;
  mundo.integrationParameters.numSolverIterations = 8;
  mundo.createCollider(RAPIER.ColliderDesc.cuboid(500, 0.5, 500).setTranslation(0, -0.5, 0).setFriction(0.9));
  const corpos = [], dir = [];
  for (const pc of pecas) {
    pc.idx = [];
    for (const q of pc.doms) {
      const ang = Math.atan2(-q.tz, q.tx), qq = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ang);
      const b = mundo.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(q.x, h / 2 + 0.0005, q.z).setRotation({ x: qq.x, y: qq.y, z: qq.z, w: qq.w }));
      mundo.createCollider(RAPIER.ColliderDesc.roundCuboid(d / 2 - 0.02, h / 2 - 0.02, w / 2 - 0.02, 0.02).setDensity(1).setFriction(0.45).setRestitution(0), b);
      pc.idx.push(corpos.length); corpos.push(b); dir.push([q.tx, q.tz]);
    }
  }
  // 6. quem empurra quem
  const auto = cfg.velocidade === "auto" && !cfg.toques;
  const vel = auto ? 1 : (cfg.velocidade === "auto" ? 1 : cfg.velocidade);
  const letras = [...new Set(pecas.map(p => p.letra))];
  const inicioLetra = {};
  letras.forEach((l, i) => { inicioLetra[l] = cfg.toques && cfg.toques[i] !== undefined ? Math.max(0.02, (cfg.toques[i] - cfg.atraso) * vel)
    : (cfg.ordem === "letras" ? 0.05 + i * 0.35 : null); });
  const empurra = i => { const b = corpos[i], m = b.mass(), [tx, tz] = dir[i], p = b.translation(), J = m * 0.32 * Math.sqrt(g * h);
    b.applyImpulseAtPoint({ x: tx * J, y: 0, z: tz * J }, { x: p.x, y: p.y + h * 0.42, z: p.z }, true); };
  const est = pecas.map(() => ({ ativa: false, prox: 0, ultimo: 0, feita: false }));
  const deitado = i => inclinacao(corpos[i].rotation());
  let tFim = null;
  const vigia = t => {
    pecas.forEach((pc, k) => {
      const e = est[k];
      if (!e.ativa) {
        const ant = k > 0 && pecas[k - 1].letra === pc.letra ? est[k - 1] : (cfg.ordem === "escrita" && !cfg.toques && k > 0 ? est[k - 1] : null);
        const t0 = inicioLetra[pc.letra];
        const pode = ant ? ant.feita : (t0 !== null ? t >= t0 : k === 0 && t >= 0.05);
        if (pode) { e.ativa = true; e.ultimo = t; empurra(pc.idx[0]); }
        return;
      }
      if (e.feita) return;
      while (e.prox < pc.idx.length && deitado(pc.idx[e.prox]) > 25 * GRAU) { e.prox++; e.ultimo = t; }
      if (pc.idx.length && deitado(pc.idx[pc.idx.length - 1]) > 55 * GRAU) e.feita = true;
      else if (e.prox < pc.idx.length && t - e.ultimo > 0.3) { empurra(pc.idx[e.prox]); e.ultimo = t; } // repique: corrente que travou
    });
    if (tFim === null && est.every(e => e.feita)) tFim = t;
  };
  // 7. assa: grava também a "frente da onda" (onde os dominós estão caindo agora) pra câmera seguir
  const durCena = F.dur - cfg.atraso;
  const durSim = auto ? 40 : Math.min(40, durCena * vel + 0.3);
  const frente = [];
  // antes da onda andar, a câmera olha pro centro da primeira letra
  const l0 = pecas.filter(p => p.letra === pecas[0].letra).flatMap(p => p.doms);
  let fx = l0.reduce((a, q) => a + q.x, 0) / l0.length, fz = l0.reduce((a, q) => a + q.z, 0) / l0.length;
  const bk = assa(mundo, corpos, durSim, dt, (t, i) => { if (i % 4 === 0) vigia(t); if (auto && tFim !== null && t > tFim + 2.5) return "para"; },
    (t, q, D, o) => { let sx = 0, sz = 0, n = 0;
      for (let i = 0; i < corpos.length; i++) { const j = o + i * 7; const a = inclinacao({ x: D[j + 3], z: D[j + 5] });
        if (a > 10 * GRAU && a < 70 * GRAU) { sx += D[j]; sz += D[j + 2]; n++; } }
      if (n) { fx = sx / n; fz = sz / n; } frente.push([fx, fz]); });
  F.velocidade = auto ? clamp((tFim ?? 6) / Math.max(0.5, durCena * 0.74), 0.35, 2.5) : vel;
  F.tFimCena = cfg.atraso + (tFim ?? bk.dur) / F.velocidade;
  // frente suavizada (janela de ~0,9 s)
  const jan = Math.round(0.45 * HZ), sua = frente.map((_, i) => { let sx = 0, sz = 0, wt = 0;
    for (let k = -jan; k <= jan; k++) { const j = clamp(i + k, 0, frente.length - 1), p = Math.exp(-(k * k) / (2 * (jan / 2) ** 2)); sx += frente[j][0] * p; sz += frente[j][1] * p; wt += p; }
    return [sx / wt, sz / wt]; });

  // 8. visual: corpo (cerâmica com verniz) + placa da face de trás (acende quando deita)
  const corpo = new THREE.Color(P.corpo || (P.escuro ? P.tinta : P.sup)), dest = new THREE.Color(P.destaque);
  const gCorpo = new RoundedBoxGeometry(d, h, w, 3, 0.03);
  const mCorpo = new THREE.MeshPhysicalMaterial({ color: corpo, roughness: 0.36, clearcoat: 0.7, clearcoatRoughness: 0.22 });
  const forma = new THREE.Shape(), pw = w * 0.82, ph = h * 0.9, rr = 0.07;
  forma.moveTo(-pw / 2 + rr, -ph / 2); forma.lineTo(pw / 2 - rr, -ph / 2); forma.quadraticCurveTo(pw / 2, -ph / 2, pw / 2, -ph / 2 + rr);
  forma.lineTo(pw / 2, ph / 2 - rr); forma.quadraticCurveTo(pw / 2, ph / 2, pw / 2 - rr, ph / 2); forma.lineTo(-pw / 2 + rr, ph / 2);
  forma.quadraticCurveTo(-pw / 2, ph / 2, -pw / 2, ph / 2 - rr); forma.lineTo(-pw / 2, -ph / 2 + rr); forma.quadraticCurveTo(-pw / 2, -ph / 2, -pw / 2 + rr, -ph / 2);
  const gPlaca = new THREE.ShapeGeometry(forma, 6); gPlaca.rotateY(-Math.PI / 2); gPlaca.translate(-d / 2 - 0.004, 0, 0);
  const N = corpos.length, aRev = new THREE.InstancedBufferAttribute(new Float32Array(N), 1);
  aRev.setUsage(THREE.DynamicDrawUsage); gPlaca.setAttribute("aRevela", aRev);
  const mPlaca = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.5, clearcoat: 0.12, clearcoatRoughness: 0.4, specularIntensity: 0.5, envMapIntensity: P.escuro ? 0.22 : 0.6 });
  // a face revelada troca de cor e, no escuro, ganha brilho próprio (a palavra "acende" no chão)
  mPlaca.onBeforeCompile = sh => {
    sh.uniforms.uCorpo = { value: corpo }; sh.uniforms.uDest = { value: dest }; sh.uniforms.uBrilho = { value: P.escuro ? 0.42 : 0.12 }; sh.uniforms.uDifusa = { value: P.escuro ? 0.5 : 0.85 };
    sh.vertexShader = "attribute float aRevela;\nvarying float vRevela;\n" + sh.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvRevela = aRevela;");
    sh.fragmentShader = "varying float vRevela;\nuniform vec3 uCorpo;\nuniform vec3 uDest;\nuniform float uBrilho;\nuniform float uDifusa;\n" + sh.fragmentShader
      .replace("vec4 diffuseColor = vec4( diffuse, opacity );", "vec4 diffuseColor = vec4( mix( uCorpo, uDest * uDifusa, vRevela ), opacity );")
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += uDest * vRevela * uBrilho;");
  };
  const iCorpo = new THREE.InstancedMesh(gCorpo, mCorpo, N), iPlaca = new THREE.InstancedMesh(gPlaca, mPlaca, N);
  iCorpo.castShadow = iCorpo.receiveShadow = true; iPlaca.receiveShadow = true;
  iCorpo.frustumCulled = iPlaca.frustumCulled = false;
  S.cena.add(iCorpo, iPlaca);
  const raio = Math.max(larg, prof) * 0.6;
  luzes(S, new THREE.Vector3(0, 0, 0), raio, raio * 2.6);
  chao(S, raio);
  const _c = new THREE.Color();

  // 9. câmera da receita: segue a onda de perto, sobe e abre pra palavra inteira quando a escrita acaba
  const vfov = 30 * GRAU, hfov = 2 * Math.atan(Math.tan(vfov / 2) * S.W / S.H);
  const elO = 58 * GRAU, Dw = (larg * 1.22 / 2) / Math.tan(hfov / 2), Dh = (prof * 1.5 * Math.sin(elO) + h) / 2 / Math.tan(vfov / 2);
  const Dover = Math.max(Dw, Dh) + h, Dperto = Math.min(Dover * 0.55, (5.4 * h * cfg.tamanho) / Math.tan(hfov / 2));
  const camPadrao = tl => {
    const ts = clamp((tl - cfg.atraso) * F.velocidade, 0, bk.dur), f = clamp(Math.round(ts * bk.hz), 0, sua.length - 1);
    const [qx, qz] = sua[f], k = suave5((tl - (F.tFimCena - 1.15)) / 1.7), az = mix(-18 + 6 * suave(tl / F.dur), 0, k) * GRAU; // pousa reto no fim
    const alvoP = [qx, 0.35 * h, qz * 0.55 + 0.08 * prof], alvoO = [0, 0, prof * 0.04];
    const alvo = [0, 1, 2].map(e => mix(alvoP[e], alvoO[e], k));
    const D = mix(Dperto * (1.06 - 0.06 * suave(tl / 1.2)), Dover * (1 - 0.035 * suave((tl - F.tFimCena) / 2)), k);
    return { pos: orbita(alvo, az, mix(21 * GRAU, elO, k), D), alvo, fov: 30 };
  };
  return {
    bk, camera: camPadrao, centro: [0, 0, 0],
    atualiza(ts) {
      for (let i = 0; i < N; i++) {
        pose(bk, ts, i, _p, _q);
        _m.compose(_p, _q, _um); iCorpo.setMatrixAt(i, _m); iPlaca.setMatrixAt(i, _m);
        aRev.array[i] = cfg.revela === false ? 0 : suave((inclinacao(_q) - 25 * GRAU) / (30 * GRAU)); // empilhado deita a ~70°, não a 90°
      }
      iCorpo.instanceMatrix.needsUpdate = iPlaca.instanceMatrix.needsUpdate = true;
      aRev.needsUpdate = true;
    },
  };
}

// ===================================================================================================
// PRESET 2: torre de blocos que desaba com uma bola
// ===================================================================================================
async function torre(F) {
  const { cfg, S, rnd } = F, P = S.P, L = 1.5, Hb = 0.3, Wb = 0.5, g = 9.81 / 0.05, dt = 1 / 480, vel = cfg.velocidade === "auto" ? 1 : cfg.velocidade;
  const mundo = new RAPIER.World({ x: 0, y: -g, z: 0 });
  mundo.timestep = dt; mundo.integrationParameters.numSolverIterations = 10;
  mundo.createCollider(RAPIER.ColliderDesc.cuboid(500, 0.5, 500).setTranslation(0, -0.5, 0).setFriction(0.8));
  const corpos = [], tons = [], n = cfg.andares;
  const rotY = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2);
  for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) {
    const par = i % 2 === 0, y = Hb / 2 + i * (Hb + 0.0008), off = (j - 1) * (Wb + 0.002), jit = (rnd() - 0.5) * 0.02;
    const desc = RAPIER.RigidBodyDesc.dynamic().setTranslation(par ? jit : off, y, par ? off : jit);
    if (!par) desc.setRotation({ x: rotY.x, y: rotY.y, z: rotY.z, w: rotY.w });
    const b = mundo.createRigidBody(desc);
    mundo.createCollider(RAPIER.ColliderDesc.roundCuboid(L / 2 - 0.015, Hb / 2 - 0.015, Wb / 2 - 0.015, 0.015).setDensity(0.6).setFriction(0.55).setRestitution(0.02), b);
    corpos.push(b); tons.push((rnd() - 0.5) * 0.06);
  }
  const altura = n * Hb, rb = cfg.bola, yHit = clamp(cfg.altura_impacto * altura, rb + 0.05, altura - rb * 0.5);
  const lado = cfg.lado === "direita" ? -1 : 1, v = 46, dist = 16;
  const tHit = Math.max(0.15, (cfg.impacto - cfg.atraso) * vel), tLanca = Math.max(0, tHit - (dist - rb - L / 2) / v);
  const bola = mundo.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(-lado * dist, yHit, 0.05).setGravityScale(0).setCcdEnabled(true));
  mundo.createCollider(RAPIER.ColliderDesc.ball(rb).setDensity(7.8).setFriction(0.3).setRestitution(0.1), bola);
  bola.sleep();
  corpos.push(bola);
  let lancou = false, caiu = false;
  const bk = assa(mundo, corpos, Math.min(30, (F.dur - cfg.atraso) * vel + 0.3), dt, t => {
    if (!lancou && t >= tLanca) { lancou = true; bola.wakeUp(); bola.setLinvel({ x: lado * v, y: 0, z: 0 }, true); }
    if (!caiu && t >= tHit + 0.02) { caiu = true; bola.setGravityScale(1, true); }
  }, null, 0.25);
  F.velocidade = vel;
  // visual
  const corpo = new THREE.Color(P.corpo || (P.escuro ? P.tinta : new THREE.Color(P.fundo).lerp(new THREE.Color(P.tinta), 0.1).getStyle()));
  const iB = new THREE.InstancedMesh(new RoundedBoxGeometry(L, Hb, Wb, 3, 0.03), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.4 }), n * 3);
  iB.castShadow = iB.receiveShadow = true; iB.frustumCulled = false;
  const _c = new THREE.Color();
  for (let i = 0; i < n * 3; i++) { _c.copy(corpo).offsetHSL(0, 0, tons[i]); iB.setColorAt(i, _c); }
  const mBola = new THREE.Mesh(new THREE.SphereGeometry(rb, 64, 48), new THREE.MeshPhysicalMaterial({ color: P.destaque, roughness: 0.18, metalness: 0.0, clearcoat: 1, clearcoatRoughness: 0.08 }));
  mBola.castShadow = true;
  S.cena.add(iB, mBola);
  const raio = Math.max(altura * 0.8, 4);
  luzes(S, new THREE.Vector3(0, altura * 0.3, 0), raio, raio * 2.4);
  chao(S, raio);
  // câmera que enquadra os blocos de verdade: caixa dos blocos (percentis 10 a 90) por quadro, suavizada (janela de 0,8 s)
  const nq = bk.quadros, cx = new Float32Array(nq), cyy = new Float32Array(nq), lw = new Float32Array(nq), lh = new Float32Array(nq);
  { const xs = new Float32Array(n * 3), ys = new Float32Array(n * 3), zs = new Float32Array(n * 3), pc = (arr, f) => arr[Math.floor(f * (arr.length - 1))];
    for (let k = 0; k < nq; k++) { for (let i = 0; i < n * 3; i++) { const o = (k * bk.n + i) * 7; xs[i] = bk.dados[o]; ys[i] = bk.dados[o + 1]; zs[i] = bk.dados[o + 2]; }
      xs.sort(); ys.sort(); zs.sort();
      const x0 = pc(xs, 0.08), x1 = pc(xs, 0.92), z0 = pc(zs, 0.08), z1 = pc(zs, 0.92);
      cx[k] = (x0 + x1) / 2; cyy[k] = pc(ys, 0.92) + Hb; lw[k] = Math.max(x1 - x0, (z1 - z0) * 0.7) + L; lh[k] = cyy[k]; } }
  const liso = arr => { const out = new Float32Array(nq), w = Math.round(0.4 * bk.hz);
    for (let k = 0; k < nq; k++) { let s = 0, ws = 0; for (let j = -w; j <= w; j++) { const kk = clamp(k + j, 0, nq - 1), g = Math.exp(-(j * j) / (2 * (w / 2) ** 2)); s += arr[kk] * g; ws += g; } out[k] = s / ws; } return out; };
  const sCx = liso(cx), sW = liso(lw), sH = liso(lh), aspecto = S.W / S.H, tg = Math.tan(15 * GRAU);
  return {
    bk,
    camera: tl => { const p = tl / F.dur, imp = suave((tl - cfg.impacto) / 1.2), k = clamp(Math.round(clamp((tl - cfg.atraso) * vel, 0, bk.dur) * bk.hz), 0, nq - 1);
      const el = (8 + 26 * imp) * GRAU, h = Math.max(sH[k] * 1.55, 1.6), w = sW[k] * mix(1.5, 1.2, imp);
      const a = [sCx[k], sH[k] * mix(0.5, 0.3, imp), 0];
      const D = Math.max(h / 2, w / aspecto / 2) / tg * (1.04 - 0.07 * suave(p));
      return { pos: orbita(a, lado * (24 - 14 * p) * GRAU, el, D), alvo: a, fov: 30 }; },
    atualiza(ts) {
      for (let i = 0; i < n * 3; i++) { pose(bk, ts, i, _p, _q); _m.compose(_p, _q, _um); iB.setMatrixAt(i, _m); }
      iB.instanceMatrix.needsUpdate = true;
      pose(bk, ts, n * 3, _p, _q); mBola.position.copy(_p); mBola.quaternion.copy(_q);
    },
  };
}

// ===================================================================================================
// PRESET 3: chuva de objetos que empilha num recipiente
// ===================================================================================================
function moeda(r, e) { // perfil de moeda com borda arredondada e aro em relevo
  const p = [[0, -e / 2], [r * 0.86, -e / 2], [r * 0.86, -e / 2 - 0.012], [r - 0.03, -e / 2 - 0.012], [r, -e / 2 + 0.02], [r, e / 2 - 0.02], [r - 0.03, e / 2 + 0.012], [r * 0.86, e / 2 + 0.012], [r * 0.86, e / 2], [0, e / 2]];
  return new THREE.LatheGeometry(p.map(([x, y]) => new THREE.Vector2(x, y)), 72);
}
async function texturaLogo(src, S) {
  const img = new Image(); img.src = src; await img.decode();
  const c = document.createElement("canvas"); c.width = c.height = 512; const x = c.getContext("2d");
  x.fillStyle = "#ffffff"; x.fillRect(0, 0, 512, 512);
  const k = 300 / Math.max(img.width || 300, img.height || 300), iw = (img.width || 300) * k, ih = (img.height || 300) * k;
  x.drawImage(img, (512 - iw) / 2, (512 - ih) / 2, iw, ih);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
// card de tutorial: miniatura em degradê com play branco, título e 2 barrinhas; variante escura e clara
async function texturaCard(texto, E, claro, heroi) {
  const W = 1024, H = Math.round(W / E.proporcao), R = E.canto * W, c = document.createElement("canvas"); c.width = W; c.height = H;
  const x = c.getContext("2d"), pad = Math.round(W * 0.045), rr = (X, Y, w, h, r) => { x.beginPath(); x.roundRect(X, Y, w, h, r); };
  try { await document.fonts.load(`600 80px "${E.fonte}"`); } catch (e) { /* sem a fonte: cai na do sistema */ }
  const k = claro ? E.claro : E.escuro;
  x.fillStyle = k.face; rr(0, 0, W, H, R); x.fill();
  const tw = W - pad * 2, th = Math.round(H * 0.56), r2 = Math.max(8, R - pad * 0.6);
  const g = x.createLinearGradient(pad, pad, pad + tw, pad + th); g.addColorStop(0, k.mini[0]); g.addColorStop(1, k.mini[1]);
  x.fillStyle = g; rr(pad, pad, tw, th, r2); x.fill();
  const cx = W / 2, cy = pad + th / 2, a = th * 0.16;                     // play: só o triângulo, branco
  x.fillStyle = "#FFFFFF"; x.beginPath(); x.moveTo(cx - a * 0.7, cy - a); x.lineTo(cx - a * 0.7, cy + a); x.lineTo(cx + a, cy); x.closePath(); x.fill();
  let fs = Math.round(H * 0.105); x.font = `600 ${fs}px "${E.fonte}", system-ui, sans-serif`;
  while (x.measureText(texto).width > tw && fs > 40) { fs -= 2; x.font = `600 ${fs}px "${E.fonte}", system-ui, sans-serif`; }
  const ty = pad + th + Math.round(H * 0.06) + fs * 0.8;
  x.fillStyle = k.texto; x.textBaseline = "alphabetic"; x.fillText(texto, pad, ty);
  const bh = Math.round(H * 0.032); x.fillStyle = k.barra;
  rr(pad, ty + fs * 0.42, tw * 0.62, bh, bh / 2); x.fill(); rr(pad, ty + fs * 0.42 + bh * 2.1, tw * 0.38, bh, bh / 2); x.fill();
  const lw = heroi ? Math.round(W * 0.016) : Math.round(W * 0.007);
  x.lineWidth = lw; x.strokeStyle = heroi ? E.aceso : k.borda; rr(lw / 2, lw / 2, W - lw, H - lw, R - lw / 2); x.stroke();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  let em = null;
  if (heroi) { // só a borda acende (mapa de emissão), o resto continua iluminado de verdade
    const c2 = document.createElement("canvas"); c2.width = W; c2.height = H; const y = c2.getContext("2d");
    y.fillStyle = "#000"; y.fillRect(0, 0, W, H); y.lineWidth = lw; y.strokeStyle = E.aceso; y.beginPath(); y.roundRect(lw / 2, lw / 2, W - lw, H - lw, R - lw / 2); y.stroke();
    em = new THREE.CanvasTexture(c2); em.colorSpace = THREE.SRGBColorSpace;
  }
  return { t, em };
}
function cartao(w, d, h, r) { // corpo do card: retângulo de canto redondo, extrudado, deitado
  const b = Math.min(0.008, h / 4), W = w - 2 * b, D = d - 2 * b, R = Math.max(0.001, r - b), x = -W / 2, y = -D / 2, s = new THREE.Shape();
  s.moveTo(x + R, y); s.lineTo(x + W - R, y); s.absarc(x + W - R, y + R, R, -Math.PI / 2, 0); s.lineTo(x + W, y + D - R);
  s.absarc(x + W - R, y + D - R, R, 0, Math.PI / 2); s.lineTo(x + R, y + D); s.absarc(x + R, y + D - R, R, Math.PI / 2, Math.PI);
  s.lineTo(x, y + R); s.absarc(x + R, y + R, R, Math.PI, Math.PI * 1.5);
  const g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: 2, curveSegments: 6 });
  g.translate(0, 0, -(h - 2 * b) / 2); g.rotateX(-Math.PI / 2); g.computeVertexNormals(); return g;
}
function placaDupla(w, d, y) { // face de cima e de baixo do card (o título aparece caia como cair)
  const a = new THREE.PlaneGeometry(w, d); a.rotateX(-Math.PI / 2); a.translate(0, y, 0);
  const b = new THREE.PlaneGeometry(w, d); b.rotateX(Math.PI / 2); b.rotateY(Math.PI); b.translate(0, -y, 0);
  const g = new THREE.BufferGeometry(), A = a.toNonIndexed(), B = b.toNonIndexed();
  for (const k of ["position", "normal", "uv"]) { const x1 = A.attributes[k].array, x2 = B.attributes[k].array, out = new Float32Array(x1.length + x2.length);
    out.set(x1); out.set(x2, x1.length); g.setAttribute(k, new THREE.BufferAttribute(out, A.attributes[k].itemSize)); }
  return g;
}

async function chuva(F) {
  const { cfg, S, rnd } = F, P = S.P, tipo = cfg.objeto, card = tipo === "card";
  const g = card ? 9.81 / 0.07 : 9.81 / 0.04, dt = 1 / 480, vel = cfg.velocidade === "auto" ? 1 : cfg.velocidade;
  const mundo = new RAPIER.World({ x: 0, y: -g, z: 0 });
  mundo.timestep = dt; mundo.integrationParameters.numSolverIterations = card ? 10 : 8;
  const piso = mundo.createCollider(RAPIER.ColliderDesc.cuboid(500, 0.5, 500).setTranslation(0, -0.5, 0).setFriction(card ? 0.9 : 0.7));
  const rec = cfg.recipiente, R = rec === "tigela" ? 2.7 : 2.2, Hj = rec === "nenhum" ? 0 : rec === "tigela" ? 1.3 : 3.0, esp = 0.09;
  if (rec !== "nenhum") {
    const seg = 36;
    for (let i = 0; i < seg; i++) {
      const a = i / seg * Math.PI * 2, corda = 2 * (R + esp) * Math.sin(Math.PI / seg) + 0.04, th = Math.atan2(-Math.cos(a), -Math.sin(a));
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), th);
      mundo.createCollider(RAPIER.ColliderDesc.cuboid(corda / 2, Hj / 2, esp).setTranslation(Math.cos(a) * (R + esp), Hj / 2, Math.sin(a) * (R + esp)).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }).setFriction(0.4));
    }
    mundo.createCollider(RAPIER.ColliderDesc.cylinder(0.09, R + 0.1).setTranslation(0, 0.09, 0).setFriction(0.6));
  }
  // quando cada um cai: ondas (na batida), rajadas (janela densa) ou a janela inicio/fim de sempre
  const sim = t => Math.max(0, (t - cfg.atraso) * vel);
  const lista = []; // [segundo da cena, anel?]
  if (cfg.ondas || cfg.rajadas) {
    (cfg.ondas || []).forEach((t, i) => { const n = Array.isArray(cfg.por_onda) ? cfg.por_onda[i] : cfg.por_onda;
      for (let k = 0; k < n; k++) lista.push([t - cfg.adianta + rnd() * 0.14, false]); });
    for (const [de, ate, n] of (cfg.rajadas || [])) for (let k = 0; k < n; k++) lista.push([mix(de, ate, k / Math.max(1, n - 1)) - cfg.adianta + (rnd() - 0.5) * 0.05, true]);
  } else {
    for (let i = 0; i < cfg.quantidade; i++) lista.push([mix(cfg.inicio, cfg.fim, Math.pow(i / Math.max(1, cfg.quantidade - 1), 0.85)) + (rnd() - 0.5) * 0.04, false]);
  }
  const heroi = card && cfg.heroi ? cfg.heroi : null;
  const N = lista.length + (heroi ? 1 : 0), corpos = [], quando = [], anel = [], tipoDe = [];
  const logos = cfg.logos || [], textos = cfg.textos && cfg.textos.length ? cfg.textos : ["Tutorial"];
  const CE = Object.assign({ proporcao: 380 / 280, canto: 20 / 380, claro_cada: 3 }, cfg.card || {});
  if (Array.isArray(CE.proporcao)) CE.proporcao = CE.proporcao[0] / CE.proporcao[1];
  const cw = 1.6, cd = cw / CE.proporcao, ch = 0.05;
  // títulos repetem embaralhados (com semente), sem o mesmo título duas vezes seguidas
  const ordem = []; while (ordem.length < N) { const b = textos.map((_, i) => i); for (let k = b.length - 1; k > 0; k--) { const j = Math.floor(rnd() * (k + 1)); [b[k], b[j]] = [b[j], b[k]]; } if (ordem.length && b[0] === ordem[ordem.length - 1]) b.push(b.shift()); ordem.push(...b); }
  for (let i = 0; i < N; i++) {
    const b = mundo.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation((i % 20) * 3 - 30, -60 - Math.floor(i / 20) * 3, 0).setGravityScale(0).setCcdEnabled(true));
    let c;
    const eh0 = heroi && i === N - 1, ke = eh0 ? (heroi.escala ?? 1.25) : 1;
    if (card) c = RAPIER.ColliderDesc.roundCuboid(cw * ke / 2 - 0.02, ch / 2 - 0.01, cd * ke / 2 - 0.02, 0.01).setDensity(0.7);
    else if (tipo === "moeda") c = RAPIER.ColliderDesc.cylinder(0.055, 0.5).setDensity(8.9);
    else if (tipo === "bola") c = RAPIER.ColliderDesc.ball(0.38).setDensity(1.2);
    else if (tipo === "icone") c = RAPIER.ColliderDesc.roundCuboid(0.5, 0.5, 0.09, 0.06).setDensity(1);
    else c = RAPIER.ColliderDesc.roundCuboid(0.33, 0.33, 0.33, 0.06).setDensity(1);
    mundo.createCollider(c.setFriction(card ? 0.75 : 0.45).setRestitution(card ? 0.04 : 0.08), b);
    b.sleep(); corpos.push(b);
    const eh = heroi && i === N - 1;
    quando.push(sim(eh ? heroi.quando - cfg.adianta : lista[i][0]));
    anel.push(eh ? false : lista[i][1]);
    tipoDe.push(eh ? -1 : card ? ordem[i] * 2 + (CE.claro_cada && i % CE.claro_cada === CE.claro_cada - 1 ? 1 : 0) : logos.length ? i % logos.length : 0);
  }
  const espalha = cfg.espalha ?? (card ? 2.4 : rec === "nenhum" ? 1.4 : R * 0.55), alto = cfg.altura_queda ?? (card ? 6.8 : Hj + 4.5);
  const golpes = (cfg.golpes || []).map(([t, x, z, f]) => ({ t: sim(t), x, z, f, feito: false }));
  const tLimpa = cfg.limpa != null ? sim(cfg.limpa) : null;
  let limpou = false;
  const solto = new Array(N).fill(false), eul = new THREE.Euler(), qq = new THREE.Quaternion();
  const bk = assa(mundo, corpos, Math.min(30, (F.dur - cfg.atraso) * vel + 0.3), dt, t => {
    for (let i = 0; i < N; i++) if (!solto[i] && t >= quando[i]) {
      solto[i] = true; const b = corpos[i], eh = tipoDe[i] === -1, a = rnd() * Math.PI * 2;
      const rr = eh ? 0 : anel[i] ? espalha * (0.8 + 0.5 * Math.sqrt(rnd())) : Math.sqrt(rnd()) * espalha;
      if (card) eul.set((rnd() - 0.5) * (eh ? 0.25 : 1.6), rnd() * Math.PI * 2, (rnd() - 0.5) * (eh ? 0.25 : 1.6));
      else eul.set(rnd() * Math.PI * 2, rnd() * Math.PI * 2, rnd() * Math.PI * 2);
      if (eh) eul.y = (heroi.giro ?? -8) * GRAU;
      qq.setFromEuler(eul);
      const x = eh ? (heroi.x ?? 0) : Math.cos(a) * rr * 1.25, z = eh ? (heroi.z ?? 0.4) : Math.sin(a) * rr * 0.8 + (card ? 0.3 : 0);
      b.setTranslation({ x, y: alto + rnd() * (card ? 0.8 : 1.5), z }, true);
      b.setRotation({ x: qq.x, y: qq.y, z: qq.z, w: qq.w }, true);
      b.setGravityScale(1, true); b.wakeUp();
      const giro = eh ? 2 : card ? 9 : 18;
      b.setLinvel({ x: (rnd() - 0.5) * 1.5, y: card ? -6 - rnd() * 2 : -14 - rnd() * 4, z: (rnd() - 0.5) * 1.5 }, true);
      b.setAngvel({ x: (rnd() - 0.5) * giro, y: (rnd() - 0.5) * giro, z: (rnd() - 0.5) * giro }, true);
    }
    for (const G of golpes) if (!G.feito && t >= G.t) { G.feito = true; // algo pesado cai no monte: empurra pra fora e pra cima
      for (let i = 0; i < N; i++) { if (!solto[i] || tipoDe[i] === -1) continue; const b = corpos[i], p = b.translation(), dx = p.x - G.x, dz = p.z - G.z, d = Math.hypot(dx, dz);
        if (d > 3.2 || p.y < -1) continue; const k = G.f * b.mass() * (1 - d / 3.2);
        b.applyImpulse({ x: dx / (d + 0.3) * k * 0.6, y: k * 0.9, z: dz / (d + 0.3) * k * 0.6 }, true); } }
    if (tLimpa !== null && !limpou && t >= tLimpa) { limpou = true; mundo.removeCollider(piso, true); // o chão abre: o monte cai e sai de quadro
      for (let i = 0; i < N; i++) if (solto[i]) { const b = corpos[i]; b.wakeUp(); b.setAngvel({ x: (rnd() - 0.5) * 3, y: (rnd() - 0.5) * 2, z: (rnd() - 0.5) * 3 }, true); } }
  });
  F.velocidade = vel;
  // visual
  let geo, mats, extra = null, luzHeroi = null;
  if (card) {
    const E = Object.assign({ fonte: "Geist", aceso: "#6C8BFF",
      escuro: { face: "#0B0D18", borda: "#2A2E4A", mini: ["#0D1238", "#2430CC"], texto: "#F2F3FF", barra: "#2A2E4A" },
      claro: { face: "#F2F3FF", borda: "#D5DAF0", mini: ["#CCD8FC", "#6C8BFF"], texto: "#0B0D18", barra: "#C9CFEA" } }, CE);
    geo = cartao(cw, cd, ch, E.canto * cw);
    const corpoE = new THREE.MeshPhysicalMaterial({ color: E.escuro.face, roughness: 0.55, clearcoat: 0.3, clearcoatRoughness: 0.35, envMapIntensity: 0.3 });
    const corpoC = new THREE.MeshPhysicalMaterial({ color: E.claro.face, roughness: 0.5, clearcoat: 0.25, clearcoatRoughness: 0.35, envMapIntensity: 0.3 });
    const faces = placaDupla(cw - 0.004, cd - 0.004, ch / 2 + 0.002);
    const faceMat = (t, claro) => new THREE.MeshPhysicalMaterial({ map: t, alphaTest: 0.5, color: claro ? 0xb2b4c0 : 0x9a9caa, roughness: 0.5, clearcoat: 0.22,
      clearcoatRoughness: 0.3, envMapIntensity: 0.35, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: claro ? 0.02 : 0.12 });
    mats = [];
    const usados = new Set(tipoDe.filter(k => k >= 0));
    for (const k of usados) { const claro = k % 2 === 1, { t } = await texturaCard(textos[k >> 1], E, claro, false);
      mats[k] = { corpo: claro ? corpoC : corpoE, face: faceMat(t, claro) }; }
    extra = { faces };
    if (heroi) {
      const { t, em } = await texturaCard(heroi.texto, E, false, true);
      const fm = new THREE.MeshPhysicalMaterial({ map: t, alphaTest: 0.5, color: 0xa6a8b6, roughness: 0.5, clearcoat: 0.3, envMapIntensity: 0.35, emissive: new THREE.Color(E.aceso), emissiveMap: em, emissiveIntensity: 2.2 });
      const hm = new THREE.Group(); hm.add(new THREE.Mesh(geo, corpoE), new THREE.Mesh(faces, fm)); hm.scale.set(heroi.escala ?? 1.25, 1, heroi.escala ?? 1.25);
      hm.children.forEach(m => { m.castShadow = m.receiveShadow = true; });
      luzHeroi = new THREE.PointLight(new THREE.Color(E.aceso), 0, 3.2, 2); hm.add(luzHeroi); // luz real da borda nos vizinhos
      S.cena.add(hm); extra.heroi = hm; extra.acesa = heroi.intensidade ?? 6;
    }
  } else if (tipo === "moeda") {
    geo = moeda(0.5, 0.11);
    mats = [new THREE.MeshPhysicalMaterial({ color: P.corpo || "#D8A645", metalness: 1, roughness: 0.26, clearcoat: 0.3 })];
  } else if (tipo === "bola") {
    geo = new THREE.SphereGeometry(0.38, 48, 32); mats = [new THREE.MeshPhysicalMaterial({ color: P.corpo || P.destaque, roughness: 0.2, clearcoat: 1, clearcoatRoughness: 0.1 })];
  } else if (tipo === "icone") {
    geo = new RoundedBoxGeometry(1.0, 1.0, 0.18, 4, 0.07);
    const lado = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: 0.32, clearcoat: 0.8 });
    mats = [];
    for (const src of (logos.length ? logos : [null])) {
      if (!src) { mats.push(lado); continue; }
      const tex = await texturaLogo(src, S), face = new THREE.MeshPhysicalMaterial({ map: tex, roughness: 0.3, clearcoat: 0.8 });
      mats.push([lado, lado, lado, lado, face, face]);
    }
  } else {
    geo = new RoundedBoxGeometry(0.66, 0.66, 0.66, 4, 0.08); mats = [new THREE.MeshPhysicalMaterial({ color: P.corpo || P.destaque, roughness: 0.3, clearcoat: 0.9, clearcoatRoughness: 0.12 })];
  }
  const grupos = [];
  mats.forEach((m, k) => { const ids = []; for (let i = 0; i < N; i++) if (tipoDe[i] === k) ids.push(i);
    if (!ids.length) return;
    const pares = card ? [[geo, m.corpo], [extra.faces, m.face]] : [[geo, m]];
    for (const [gg, mm] of pares) { const im = new THREE.InstancedMesh(gg, mm, ids.length); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; S.cena.add(im); grupos.push({ im, ids }); } });
  if (tipo === "moeda") { const _c = new THREE.Color(); grupos[0].ids.forEach((id, j) => grupos[0].im.setColorAt(j, _c.setHSL(0, 0, 1 - rnd() * 0.12))); }
  if (rec !== "nenhum") {
    const vidro = rec === "pote";
    const mat = vidro ? new THREE.MeshPhysicalMaterial({ color: 0xffffff, transmission: 1, thickness: 0.25, roughness: 0.05, ior: 1.48, metalness: 0, side: THREE.DoubleSide, transparent: false, specularIntensity: 1, envMapIntensity: 1.4 })
      : new THREE.MeshPhysicalMaterial({ color: P.corpo || (P.escuro ? "#2A2B31" : P.sup), roughness: 0.4, clearcoat: 0.5, side: THREE.DoubleSide });
    const parede = new THREE.Mesh(new THREE.CylinderGeometry(R + esp * 2, R + esp * 2, Hj, 128, 1, true), mat); parede.position.y = Hj / 2;
    const dentro = new THREE.Mesh(new THREE.CylinderGeometry(R, R, Hj, 128, 1, true), mat); dentro.position.y = Hj / 2;
    const aro = new THREE.Mesh(new THREE.TorusGeometry(R + esp, esp, 20, 128), mat); aro.rotation.x = Math.PI / 2; aro.position.y = Hj;
    const fundoR = new THREE.Mesh(new THREE.CylinderGeometry(R + esp * 2, R + esp * 2, 0.18, 128), mat); fundoR.position.y = 0.09;
    for (const m of [parede, dentro, aro, fundoR]) { m.castShadow = !vidro; m.receiveShadow = true; S.cena.add(m); }
  }
  const raio = card ? espalha * 2.2 : Math.max(R * 1.6, 4);
  luzes(S, new THREE.Vector3(0, Hj * 0.4, 0), raio, raio * 2.8);
  const sombra = chao(S, raio);
  if (card) S.cena.add(new THREE.HemisphereLight(0x8090ff, 0x1a2366, 0.55));
  // sombra leve no card: a de quem ainda está no ar, num chão invisível, vira buraco preto no fundo
  if (sombra && card) sombra.material.opacity = cfg.sombra_chao ?? 0.26;
  const opSombra = sombra ? sombra.material.opacity : 0; // preenchimento frio: o verso no ar não vira buraco preto
  // monte na altura `monte` do quadro (0 = topo, 1 = base): desloca a imagem, a câmera continua mirando o monte
  if (cfg.monte != null) S.cam.setViewOffset(S.W, S.H, 0, -(cfg.monte - 0.5) * S.H, S.W, S.H);
  const D = card ? (espalha * (cfg.distancia ?? 2.8)) / Math.tan(15 * GRAU) / (S.W / S.H) : ((Hj + 5.5) * 1.05 / 2) / Math.tan(15 * GRAU);
  const tLimpaCena = cfg.limpa;
  return {
    bk,
    camera: card
      ? tl => { const p = suave(tl / F.dur), alvo = [0, 0.5, 0.2];
          return { pos: orbita(alvo, mix(-4, 3, p) * GRAU, (cfg.elevacao ?? 32) * GRAU, D * mix(1.0, 0.9, p)), alvo, fov: 30, faixaFoco: 0.22 }; }
      : tl => { const p = suave(tl / F.dur); const alvo = [0, mix(Hj * 0.75 + 1.4, Hj * 0.45, p), 0];
          return { pos: orbita(alvo, (8 - 10 * p) * GRAU, mix(16, 22, p) * GRAU, D * mix(1.0, 0.7, p)), alvo, fov: 30 }; },
    atualiza(ts, tl) {
      for (const { im, ids } of grupos) {
        ids.forEach((id, j) => { pose(bk, ts, id, _p, _q); _m.compose(_p, _q, _p.y < -20 ? _zero : _um); im.setMatrixAt(j, _m); });
        im.instanceMatrix.needsUpdate = true;
      }
      if (extra && extra.heroi) { pose(bk, ts, N - 1, _p, _q); extra.heroi.position.copy(_p); extra.heroi.quaternion.copy(_q); extra.heroi.visible = _p.y > -20;
        luzHeroi.intensity = _p.y > -20 ? extra.acesa : 0; }
      if (sombra && tLimpaCena != null) sombra.material.opacity = opSombra * (1 - suave((tl - tLimpaCena) / 0.25));
    },
  };
}

// ===================================================================================================
// PRESET 4: tabuleiro de Galton (as bolinhas formam a curva normal)
// ===================================================================================================
async function galton(F) {
  // Física de verdade (pinos, bolinhas, empilhamento), com um "trilho" invisível: cada bolinha sorteia (com semente) o
  // lado em cada pino e uma mola horizontal fraca a puxa pra cima do próximo pino. O choque com o pino continua real;
  // a mola só garante que o resultado final é binomial (a curva aparece sempre, em qualquer semente).
  const { cfg, S, rnd } = F, P = S.P, g = 90, dt = 1 / 480;
  const R = cfg.fileiras, sx = 0.6, sy = 0.52, rb = 0.1, rp = 0.085, N = cfg.bolinhas;
  // altura das canaletas pelo que se espera na do meio (binomial), com folga
  let pmax = 1; for (let k = 1; k <= Math.floor(R / 2); k++) pmax = pmax * (R - k + 1) / k; pmax /= 2 ** R;
  const pilha = N * pmax * 0.0475, binH = Math.max(2.0, pilha * 1.25 + 0.45); // 0,0475 = altura medida por bolinha na canaleta
  const yPinos0 = binH + 0.45, yTopoPinos = yPinos0 + (R - 1) * sy;
  const yBico = yTopoPinos + 0.62, bico = 0.72, abaAng = 50 * GRAU, abaH = Math.sqrt(N * (2 * rb) ** 2 * 1.3 / Math.tan(abaAng)) + 0.45;
  const mundo = new RAPIER.World({ x: 0, y: -g, z: 0 });
  mundo.timestep = dt; mundo.integrationParameters.numSolverIterations = 6;
  const fixo = (desc) => mundo.createCollider(desc.setFriction(0.2).setRestitution(0.1));
  fixo(RAPIER.ColliderDesc.cuboid(50, 0.5, 2).setTranslation(0, -0.5, 0));
  const zRot = a => { const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), a); return { x: q.x, y: q.y, z: q.z, w: q.w }; };
  const xRot = (() => { const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2); return { x: q.x, y: q.y, z: q.z, w: q.w }; })();
  // pinos em triângulo (fileira i tem i+1 pinos)
  const pinos = [], yLin = [];
  for (let i = 0; i < R; i++) { const y = yTopoPinos - i * sy; yLin.push(y);
    for (let j = 0; j <= i; j++) { const x = (j - i / 2) * sx; fixo(RAPIER.ColliderDesc.cylinder(0.4, rp).setTranslation(x, y, 0).setRotation(xRot)); pinos.push([x, y]); } }
  // canaletas: R+1, divisórias embaixo dos pinos da última fileira
  const nb = R + 1, divs = [];
  for (let k = 0; k <= nb; k++) { const x = (k - nb / 2) * sx; fixo(RAPIER.ColliderDesc.cuboid(0.018, binH / 2, 0.4).setTranslation(x, binH / 2, 0)); divs.push(x); }
  const lw = (nb / 2) * sx;
  // trilhos laterais acompanhando o triângulo (ninguém escapa pela borda)
  const trilhos = [];
  { const x0 = sx * 0.62, y0 = yTopoPinos + 0.25, x1 = lw, y1 = binH; // o trilho pousa em cima da divisória de fora
    for (const s of [-1, 1]) { const cx = s * (x0 + x1) / 2, cy = (y0 + y1) / 2, len = Math.hypot(x1 - x0, y1 - y0), ang = Math.atan2(x1 - x0, y0 - y1);
      fixo(RAPIER.ColliderDesc.cuboid(0.03, len / 2, 0.4).setTranslation(cx, cy, 0).setRotation(zRot(s * ang))); trilhos.push([cx, cy, len, s * ang]); }
    // gargalo: liga a boca do funil ao topo dos trilhos (sem fresta pra bolinha escapar por fora)
    const xg = bico / 2 + 0.03, hg = yBico - y0 + 0.05;
    for (const s of [-1, 1]) { fixo(RAPIER.ColliderDesc.cuboid(0.03, hg / 2, 0.4).setTranslation(s * xg, y0 + hg / 2 - 0.05, 0)); trilhos.push([s * xg, y0 + hg / 2 - 0.05, hg, 0]); } }
  // funil + comporta
  const abaL = abaH / Math.cos(abaAng);
  for (const s of [-1, 1]) {
    const cx = s * (bico / 2 + Math.sin(abaAng) * abaL / 2 + 0.03), cy = yBico + Math.cos(abaAng) * abaL / 2;
    fixo(RAPIER.ColliderDesc.cuboid(0.04, abaL / 2, 0.4).setTranslation(cx, cy, 0).setRotation(zRot(-s * abaAng)));
  }
  const comporta = mundo.createCollider(RAPIER.ColliderDesc.cuboid(bico, 0.03, 0.4).setTranslation(0, yBico - 0.03, 0));
  // bolinhas: começam numa grade acima do funil e assentam no pré-roll; cada uma já sabe seu caminho
  const corpos = [], larg0 = 2 * Math.tan(abaAng) * abaH * 0.6, col0 = Math.max(6, Math.floor(larg0 / (rb * 2.3)));
  const caminho = [];
  for (let i = 0; i < N; i++) {
    const lin = Math.floor(i / col0), col = i % col0;
    const x = (col - (col0 - 1) / 2) * rb * 2.3 + (rnd() - 0.5) * 0.02, y = yBico + 0.5 + Math.max(0, Math.abs(x) - bico / 2) / Math.tan(abaAng) + lin * rb * 2.3; // grade em V, toda dentro do funil
    const b = mundo.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, 0).enabledTranslations(true, true, false).enabledRotations(false, false, true).setCcdEnabled(true));
    mundo.createCollider(RAPIER.ColliderDesc.ball(rb).setDensity(7.8).setFriction(0.1).setRestitution(0.18), b);
    corpos.push(b);
    const L = [0]; for (let r = 0; r < R; r++) L.push(L[r] + (rnd() < 0.5 ? 0 : 1)); caminho.push(L);
  }
  const alvoX = (L, r) => (L[r] - r / 2) * sx; // r fileiras já decididas: em cima do pino r (ou centro da canaleta)
  const contato = (rp + rb) * 1.15, kM = 260, cM = 16;
  // a simulação roda até 97% das bolinhas chegarem nas canaletas (+1 s pra assentar); a comporta abre em 0,25 s
  const tAbre = 0.25;
  let aberta = false, t90 = null, tPara = null;
  const bk = assa(mundo, corpos, 40, dt, (t, i) => {
    if (!aberta && t >= tAbre) { aberta = true; mundo.removeCollider(comporta, true); corpos.forEach(b => b.wakeUp()); }
    if (tPara !== null && t >= tPara) return "para";
    if (!aberta) return;
    for (let n = 0; n < N; n++) { const b = corpos[n], p = b.translation();
      if (p.y > yBico || p.y < binH - 0.3) continue;
      let r = 0; while (r < R && p.y < yLin[r] + contato) r++;
      const v = b.linvel(), ax = kM * (alvoX(caminho[n], r) - p.x) - cM * v.x;
      b.setLinvel({ x: v.x + ax * dt, y: v.y, z: 0 }, true); }
  }, (t, q, D, o) => {
    if (t90 !== null || !aberta) return;
    let k = 0; for (let i = 0; i < N; i++) if (D[o + i * 7 + 1] < binH - 0.1) k++;
    if (k >= N * 0.97) { t90 = t; tPara = t + 1.0; }
  }, 2.2);
  // velocidade "auto": a curva fecha em ~70% do tempo que sobra depois de abrir; o atraso vira "abre"
  const fim = (t90 ?? bk.dur) - tAbre, sobra = Math.max(1, F.dur - cfg.abre);
  const vel = cfg.velocidade === "auto" ? clamp(fim / (sobra * 0.7), 0.6, 3) : cfg.velocidade;
  F.velocidade = vel; cfg.atraso = Math.max(0, cfg.abre - tAbre / vel);
  // altura final de cada canaleta (pra desenhar a curva)
  const last = bk.quadros - 1, alt = new Array(nb).fill(0);
  for (let i = 0; i < N; i++) { const o = (last * N + i) * 7, x = bk.dados[o], y = bk.dados[o + 1];
    if (y > binH) continue; const k = clamp(Math.floor(x / sx + nb / 2), 0, nb - 1); alt[k] = Math.max(alt[k], y + rb); }
  // visual
  const tinta = new THREE.Color(P.escuro ? P.tinta : P.tinta), dest = new THREE.Color(P.destaque);
  const zf = -0.24;
  const placa = new THREE.Mesh(new THREE.PlaneGeometry(lw * 2 + 1.6, yBico + abaH + 1.8), new THREE.MeshStandardMaterial({ color: P.escuro ? "#101117" : new THREE.Color(P.fundo).lerp(new THREE.Color(P.tinta), 0.07), roughness: 0.85 }));
  placa.position.set(0, (yBico + abaH + 1.8) / 2 - 0.4, zf); placa.receiveShadow = true;
  const metal = new THREE.MeshStandardMaterial({ color: P.escuro ? "#C9CCD6" : "#B9BCC4", metalness: 1, roughness: 0.22 });
  const gPino = new THREE.CylinderGeometry(rp, rp, 0.5, 24); gPino.rotateX(Math.PI / 2); gPino.translate(0, 0, zf + 0.25);
  const iP = new THREE.InstancedMesh(gPino, metal, pinos.length); iP.castShadow = true; iP.receiveShadow = true;
  pinos.forEach(([x, y], i) => { _m.makeTranslation(x, y, 0); iP.setMatrixAt(i, _m); });
  const acr = new THREE.MeshPhysicalMaterial({ color: P.escuro ? "#3A3D48" : "#FFFFFF", roughness: 0.25, clearcoat: 0.6, transparent: true, opacity: 0.9 });
  const gDiv = new THREE.BoxGeometry(0.036, binH, 0.5); gDiv.translate(0, binH / 2, zf + 0.25);
  const iD = new THREE.InstancedMesh(gDiv, acr, divs.length); iD.castShadow = true;
  divs.forEach((x, i) => { _m.makeTranslation(x, 0, 0); iD.setMatrixAt(i, _m); });
  const gAba = new THREE.BoxGeometry(0.06, abaL, 0.5), abas = [-1, 1].map(s => { const m = new THREE.Mesh(gAba, acr);
    m.position.set(s * (bico / 2 + Math.sin(abaAng) * abaL / 2 + 0.03), yBico + Math.cos(abaAng) * abaL / 2, zf + 0.25); m.rotation.z = -s * abaAng; m.castShadow = true; return m; });
  const iBol = new THREE.InstancedMesh(new THREE.SphereGeometry(rb, 24, 16), new THREE.MeshPhysicalMaterial({ color: dest, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.1 }), N);
  iBol.castShadow = true; iBol.frustumCulled = false;
  const tr = trilhos.map(([cx, cy, len, ang]) => { const m = new THREE.Mesh(new THREE.BoxGeometry(0.06, len, 0.5), acr);
    m.position.set(cx, cy, zf + 0.25); m.rotation.z = ang; m.castShadow = true; return m; });
  S.cena.add(placa, iP, iD, iBol, ...abas, ...tr);
  // curva normal: tubo que se desenha da esquerda pra direita quando as canaletas enchem
  let curva = null;
  if (cfg.curva) {
    const amp = Math.max(...alt), sig = sx * Math.sqrt(R) / 2, pts = [];
    for (let i = 0; i <= 120; i++) { const x = mix(-lw + 0.05, lw - 0.05, i / 120); pts.push(new THREE.Vector3(x, 0.05 + amp * Math.exp(-(x * x) / (2 * sig * sig)) + 0.06, 0.12)); }
    curva = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 240, 0.032, 12), new THREE.MeshStandardMaterial({ color: tinta, emissive: tinta, emissiveIntensity: P.escuro ? 0.6 : 0.0, roughness: 0.4 }));
    curva.geometry.setDrawRange(0, 0); S.cena.add(curva);
  }
  const tCurva = t90 !== null ? cfg.atraso + t90 / vel + 0.2 : null;
  const raio = lw + 2, topo = yBico + abaH;
  luzes(S, new THREE.Vector3(0, topo * 0.5, 0), raio, topo * 1.6);
  if (S.cfg.fundo) { S.cena.fog.near = 40; S.cena.fog.far = 140; }
  chao(S, raio);
  // câmera: abre no funil, desce acompanhando a chuva e pousa nas canaletas com as últimas fileiras de pinos
  const aspecto = S.W / S.H, tg = Math.tan(15 * GRAU), cabe = (h, w) => Math.max(h, w / aspecto) / 2 / tg;
  const A = { y: yBico + 0.6, D: cabe(abaH + 2.6, lw * 2 + 1) }, B = { y: (yPinos0 + 2.6 * sy) / 2 + 0.1, D: cabe(yPinos0 + 2.6 * sy + 0.6, lw * 2 + 1.4) };
  return {
    bk,
    camera: tl => { const fimC = tCurva ?? F.dur, p = suave5((tl - cfg.abre) / Math.max(1, (fimC - cfg.abre) * 0.9)), q = tCurva !== null ? suave((tl - tCurva) / 1.5) : 0;
      const alvo = [0, mix(A.y, B.y, p), 0];
      return { pos: orbita(alvo, mix(-7, 4, p) * GRAU, mix(6, 3, p) * GRAU, mix(A.D, B.D, p) * (1 - 0.05 * q)), alvo, fov: 30 }; },
    atualiza(ts, tl) {
      for (let i = 0; i < N; i++) { pose(bk, ts, i, _p, _q); _m.makeTranslation(_p.x, _p.y, 0); iBol.setMatrixAt(i, _m); }
      iBol.instanceMatrix.needsUpdate = true;
      if (curva) { const k = tCurva === null ? 0 : suave5((tl - tCurva) / 0.9); curva.geometry.setDrawRange(0, Math.floor(curva.geometry.index.count * k / 6) * 6); }
    },
  };
}

const PRESETS = { dominos, torre, chuva, galton };

// ===================================================================================================
class Peca {
  constructor(el) {
    this.el = el; this.cfg = JSON.parse(el.dataset.fisica);
    const clip = el.closest(".clip");
    this.ini = clip ? +clip.dataset.start : 0; this.dur = clip ? +clip.dataset.duration : (typeof D !== "undefined" ? D.dur : 10);
    this.rnd = sorteio(this.cfg.semente || 7);
  }
  async monta() {
    const P = paleta(this.cfg);
    this.S = palco(this.el, this.cfg, P);
    this.R = await PRESETS[this.cfg.preset](this);
    this.cam = this.cfg.camera ? cameraChaves(this.cfg.camera) : this.R.camera;
  }
  desenha(t) {
    const tl = t - this.ini;
    if (tl < -0.04 || tl > this.dur + 0.04) return;
    const ts = clamp((tl - this.cfg.atraso) * this.velocidade, 0, this.R.bk.dur);
    this.R.atualiza(ts, tl);
    const c = this.cam(clamp(tl, 0, this.dur)), cam = this.S.cam;
    cam.position.set(...c.pos); cam.fov = c.fov || 30; cam.updateProjectionMatrix(); cam.lookAt(...c.alvo);
    const d = cam.position.distanceTo(_p.set(...c.alvo));
    if (this.S.cena.fog && this.cfg.preset !== "galton") { this.S.cena.fog.near = d * 1.1; this.S.cena.fog.far = d * 3.4; }
    if (this.S.dof) { this.S.dof.cocMaterial.worldFocusDistance = d; this.S.dof.cocMaterial.worldFocusRange = d * (c.faixaFoco || 0.38); }
    if (this.S.comp) this.S.comp.render(0); else this.S.r.render(this.S.cena, cam);
  }
}

const pecas = [];
const desenhaTudo = t => { for (const p of pecas) p.desenha(t); };
window.addEventListener("hf-seek", e => desenhaTudo(e.detail.time));
(async () => {
  try {
    await RAPIER.init();
    for (const el of document.querySelectorAll("[data-fisica]")) {
      const p = new Peca(el);
      try { await p.monta(); pecas.push(p); }
      catch (err) { console.error("[fisica]", err); el.insertAdjacentHTML("beforeend", `<div class="fis-erro">física: ${String(err && err.message || err)}</div>`); }
    }
    desenhaTudo(window.__hfThreeTime || 0);
  } catch (err) { console.error("[fisica]", err); }
  finally { (window.__fisicaPronta || (() => {}))(); }
})();
