// Preset PARTÍCULAS: uma galáxia (nuvem em espiral girando) que se reorganiza e vira uma FORMA: texto, logo SVG ou pontos.
// Cada partícula tem semente própria (atraso, tamanho, cor, arco do caminho); a posição é função pura de t, no shader.
import { THREE, semente, lim, inOut } from "tres";

/**
 * await particulas(p, o) devolve { pontos, material }. É async (texto e SVG viram pontos num canvas).
 * Forma (uma delas): o.texto ("1 MILHÃO") com o.fonte ('800 300px "Inter Tight"'); o.svg (markup); o.pontos ([[x,y,z], ...]).
 * o.largura (largura da forma no mundo, 8), o.y (centro da forma, 0), o.n (nº de partículas, 18000),
 * o.galaxia: { raio: 6, bracos: 3, torcao: 2.2, espessura: .25, inclina: .5 (rad), giro: .35 (rad/s) },
 * o.t0 (s em que começa a virar forma, 2), o.dur (s da transição, 2.2), o.espalha (fração do atraso entre partículas, .45),
 * o.cores: { centro: "#fff2d6", bracos: "#7b6cff", forma: "#ffffff" }, o.tam (px a 10 unidades da câmera, 2.6),
 * o.brilho (força de cada ponto na galáxia, .9), o.brilhoForma (força na forma, .7: a forma é densa e soma luz),
 * o.vida (respiração mínima depois de formar, .012), o.semente (7),
 * o.origem ((i, R) => [x, y, z]: de onde cada partícula sai, no lugar da galáxia), o.ordem ("x" esquerda→direita | "acaso"),
 * o.coresPontos ([[r,g,b] 0 a 1, ...]: cor de cada ponto na forma), o.surge (true: a partícula só aparece quando sai da origem).
 */
export async function particulas(p, o = {}) {
  const N = o.n ?? 18000, R = semente(o.semente ?? 7);
  const alvo = await amostra(o, N, R);
  const G = Object.assign({ raio: 6, bracos: 3, torcao: 2.2, espessura: .25, inclina: .5, giro: .35 }, o.galaxia);

  const gal = new Float32Array(N * 3), alv = new Float32Array(N * 3), sem = new Float32Array(N * 4);
  const cores = o.coresPontos ? new Float32Array(N * 3) : null;
  for (let i = 0; i < N; i++) {
    if (cores) { const c = o.coresPontos[i % o.coresPontos.length]; cores[i * 3] = c[0]; cores[i * 3 + 1] = c[1]; cores[i * 3 + 2] = c[2]; }
    if (o.origem) {                    // origem livre (ex.: os pontos do fundo): cada partícula sai de onde a função mandar
      gal.set(o.origem(i, R), i * 3); alv.set(alvo[i], i * 3);
      sem[i * 4] = R(); sem[i * 4 + 1] = .55 + Math.pow(R(), 3) * 1.6; sem[i * 4 + 2] = R(); sem[i * 4 + 3] = R() * 2 - 1;
      continue;
    }
    // galáxia: braços em espiral, mais denso no centro, espalhamento cresce com o raio
    const r = G.raio * Math.pow(R(), 1.6) + .05, braco = Math.floor(R() * G.bracos);
    const ang = braco / G.bracos * Math.PI * 2 + r / G.raio * G.torcao * Math.PI + (R() - .5) * .55 * (1.15 - r / G.raio);
    const esp = .12 + r * .09;
    gal[i * 3] = Math.cos(ang) * r + gauss(R) * esp;
    gal[i * 3 + 1] = gauss(R) * G.espessura * (1 - .7 * r / G.raio);
    gal[i * 3 + 2] = Math.sin(ang) * r + gauss(R) * esp;
    alv.set(alvo[i], i * 3);
    // semente: atraso (pelo x do alvo + acaso: a forma se monta da esquerda pra direita), tamanho, mistura de cor, arco
    const ax = (alvo[i][0] / (o.largura ?? 8)) + .5;
    sem[i * 4] = o.ordem === "acaso" ? R() : lim(ax * .7 + R() * .3); sem[i * 4 + 1] = .55 + Math.pow(R(), 3) * 1.6;
    sem[i * 4 + 2] = lim(r / G.raio + (R() - .5) * .3); sem[i * 4 + 3] = R() * 2 - 1;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(alv, 3));      // a caixa de recorte usa a forma final
  geo.setAttribute("aGal", new THREE.BufferAttribute(gal, 3));
  geo.setAttribute("aSem", new THREE.BufferAttribute(sem, 4));
  geo.setAttribute("aCor", new THREE.BufferAttribute(cores || new Float32Array(N * 3), 3));
  const C = Object.assign({ centro: "#fff2d6", bracos: "#7b6cff", forma: "#ffffff" }, o.cores);
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: {
      uK: { value: 0 }, uGiro: { value: 0 }, uT: { value: 0 }, uInclina: { value: G.inclina },
      uTam: { value: (o.tam ?? 2.6) * p.dpr }, uEspalha: { value: o.espalha ?? .45 }, uVida: { value: o.vida ?? .012 },
      uBrilho: { value: o.brilho ?? .9 }, uBrilhoForma: { value: o.brilhoForma ?? .7 },
      uCorPonto: { value: cores ? 1 : 0 }, uSurge: { value: o.surge ? 1 : 0 },
      uCentro: { value: new THREE.Color(C.centro) }, uBracos: { value: new THREE.Color(C.bracos) }, uForma: { value: new THREE.Color(C.forma) },
    },
    vertexShader: `
      attribute vec3 aGal; attribute vec4 aSem; attribute vec3 aCor; uniform float uCorPonto, uSurge;
      uniform float uK, uGiro, uT, uInclina, uTam, uEspalha, uVida, uBrilho, uBrilhoForma;
      uniform vec3 uCentro, uBracos, uForma;
      varying vec3 vCor; varying float vA;
      void main() {
        // rotação diferencial: o centro gira mais rápido que a borda (cara de galáxia, não de disco rígido)
        float rr = length(aGal.xz), a = uGiro * (1.6 / (.6 + rr * .35));
        vec3 g = vec3(aGal.x * cos(a) - aGal.z * sin(a), aGal.y, aGal.x * sin(a) + aGal.z * cos(a));
        g = vec3(g.x, g.y * cos(uInclina) - g.z * sin(uInclina), g.y * sin(uInclina) + g.z * cos(uInclina));
        // cada partícula sai no seu tempo; caminho em arco (sobe/desce e passa perto da câmera) e chega com freio
        float d = clamp((uK - aSem.x * uEspalha) / (1.0 - uEspalha), 0.0, 1.0);
        float e = 1.0 - pow(1.0 - d, 3.0);
        float arco = sin(3.14159 * e);
        vec3 alvo = position + vec3(sin(uT * 1.3 + aSem.w * 9.0), cos(uT * 1.1 + aSem.w * 7.0), 0.0) * uVida * e;
        vec3 pos = mix(g, alvo, e) + vec3(0.0, aSem.w * .9, 1.4 + aSem.w) * arco;
        vec4 mv = modelViewMatrix * vec4(pos, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = uTam * aSem.y * mix(1.0, .8, e) * (10.0 / -mv.z);
        vec3 cg = mix(uCentro, uBracos, smoothstep(.05, .6, aSem.z));
        vec3 cf = uCorPonto > .5 ? aCor : mix(uForma, uBracos, .45 * aSem.z * aSem.z);   // cor da forma (ou cintila dos braços)
        vCor = mix(cg, cf, e);
        vA = mix(uBrilho, uBrilhoForma, e) * (1.0 + arco * .6);
        if (uSurge > .5) vA *= smoothstep(0.0, .1, d);          // nasce quando sai do lugar (some no fundo antes)
      }`,
    fragmentShader: `
      varying vec3 vCor; varying float vA;
      void main() {
        float r = length(gl_PointCoord - .5);
        float a = smoothstep(.5, 0.0, r); a *= a;
        gl_FragColor = vec4(vCor * a * vA, 1.0);
      }`,
  });
  const pontos = new THREE.Points(geo, mat);
  pontos.frustumCulled = false;     // a posição real é calculada no shader
  pontos.position.y = 0;
  p.scene.add(pontos);

  const t0 = o.t0 ?? 2, dur = o.dur ?? 2.2;
  p.aCada(t => {
    const u = mat.uniforms;
    u.uK.value = lim((t - t0) / dur);
    // o giro desacelera enquanto a forma se monta (a galáxia "solta" as partículas)
    let ang = G.giro * Math.min(t, t0);
    for (let s = t0; s < Math.min(t, t0 + dur); s += 1 / 120) ang += G.giro * (1 - .75 * inOut((s - t0) / dur)) / 120;
    u.uGiro.value = ang;
    u.uT.value = t;
  });
  return { pontos, material: mat, alvos: alvo };
}

function gauss(R) { let s = 0; for (let i = 0; i < 4; i++) s += R(); return (s - 2) / .577; }

// a forma vira uma lista de N pontos [x, y, z] no mundo
async function amostra(o, N, R) {
  const larg = o.largura ?? 8, y0 = o.y ?? 0;
  if (o.pontos) return Array.from({ length: N }, (_, i) => o.pontos[i % o.pontos.length]);
  const W = 1600, H = 800, c = document.createElement("canvas"); c.width = W; c.height = H;
  const x = c.getContext("2d");
  x.fillStyle = "#fff"; x.textAlign = "center"; x.textBaseline = "middle";
  let caixa;
  if (o.svg) {
    const img = new Image();
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(o.svg);
    await img.decode();
    const k = Math.min(W * .9 / img.width, H * .9 / img.height);
    x.drawImage(img, (W - img.width * k) / 2, (H - img.height * k) / 2, img.width * k, img.height * k);
  } else {
    let tam = 300; x.font = (o.fonte || '800 300px "Inter Tight"');
    const m = x.measureText(o.texto || "");
    if (m.width > W * .92) { tam = Math.floor(300 * W * .92 / m.width); x.font = x.font.replace(/\d+px/, tam + "px"); }
    x.fillText(o.texto || "", W / 2, H / 2);
  }
  const d = x.getImageData(0, 0, W, H).data, cheios = [];
  let minX = W, maxX = 0;
  for (let py = 0; py < H; py += 2) for (let px = 0; px < W; px += 2)
    if (d[(py * W + px) * 4 + 3] > 140) { cheios.push(px, py); if (px < minX) minX = px; if (px > maxX) maxX = px; }
  if (!cheios.length) throw new Error("tres/particulas: a forma saiu vazia (fonte não carregou? use await fontes())");
  caixa = Math.max(1, maxX - minX);
  const esc = larg / caixa, cx = (minX + maxX) / 2, out = new Array(N), M = cheios.length / 2;
  for (let i = 0; i < N; i++) {
    const j = Math.floor(R() * M);
    out[i] = [(cheios[j * 2] + R() * 2 - cx) * esc, -(cheios[j * 2 + 1] + R() * 2 - H / 2) * esc + y0, gauss(R) * .035];
  }
  return out;
}
