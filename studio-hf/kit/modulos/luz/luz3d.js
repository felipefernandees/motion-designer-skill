// Módulo LUZ, parte 3D: pós-processamento das cenas Three.js (módulo tres) com a lib vanilla `postprocessing`
// (zlib, mesma família pmndrs do react-postprocessing, que o kit não usa por não ter React).
// Pilha: profundidade de campo → brilho (bloom HDR) + tone mapping neutro → aberração cromática, vinheta,
// cor de lente e grão determinístico. Nada aqui depende de quadro anterior nem de relógio: o grão usa o nº do quadro.
import * as THREE from "three";
import {
  EffectComposer, RenderPass, EffectPass, Effect, BlendFunction,
  BloomEffect, DepthOfFieldEffect, VignetteEffect, ChromaticAberrationEffect, ToneMappingEffect, ToneMappingMode,
} from "postprocessing";

// grão de filme: ruído triangular por "célula" de grão, semente = nº do quadro (determinístico), menor nas altas luzes
class GraoEffect extends Effect {
  constructor({ forca = .05, tam = 1.4 } = {}) {
    super("GraoEffect", `
      uniform float semente; uniform float forca; uniform float tam;
      float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + semente * 7.137) * 43758.5453); }
      void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
        vec2 c = floor(uv * resolution / tam);
        float n = h(c) + h(c + 31.7) - 1.0;
        float l = dot(inputColor.rgb, vec3(.2126, .7152, .0722));
        outputColor = vec4(inputColor.rgb + n * forca * (1.0 - .55 * l), inputColor.a);
      }`, { blendFunction: BlendFunction.NORMAL,
      uniforms: new Map([["semente", new THREE.Uniform(0)], ["forca", new THREE.Uniform(forca)], ["tam", new THREE.Uniform(tam)]]) });
  }
}

// cor de lente: sombra puxa pra um tom (frio por padrão), alta luz pra outro (quente), sem mexer no meio-tom
class LenteEffect extends Effect {
  constructor({ forca = .5, sombra = "#1d2a4a", luz = "#fff1dc" } = {}) {
    super("LenteEffect", `
      uniform float forca; uniform vec3 sombra; uniform vec3 luz;
      void mainImage(const in vec4 inputColor, const in vec2 uv, out vec4 outputColor) {
        vec3 c = inputColor.rgb; float l = dot(c, vec3(.2126, .7152, .0722));
        vec3 s = mix(c, c * .75 + sombra * .25, (1.0 - smoothstep(0.0, .45, l)) * forca);
        vec3 r = mix(s, s * luz, smoothstep(.55, 1.0, l) * forca);
        outputColor = vec4(r, inputColor.a);
      }`, { blendFunction: BlendFunction.NORMAL,
      uniforms: new Map([["forca", new THREE.Uniform(forca)], ["sombra", new THREE.Uniform(new THREE.Color(sombra))], ["luz", new THREE.Uniform(new THREE.Color(luz))]]) });
  }
}

export const PRESETS3D = {
  // brilho só no que passa de 1 (HDR): material emissivo, reflexo forte, partícula aditiva
  cinema: { bloom: { intensidade: .9, limiar: .82, raio: .72 }, foco: { escala: 3.2, faixa: 2.2 }, aberracao: .0009, vinheta: .42, grao: .022, lente: .35 },
  sutil:  { bloom: { intensidade: .55, limiar: .9, raio: .6 }, foco: null, aberracao: .0004, vinheta: .3, grao: .016, lente: .2 },
  sonho:  { bloom: { intensidade: 1.6, limiar: .55, raio: .85 }, foco: { escala: 5, faixa: 1.4 }, aberracao: .0014, vinheta: .5, grao: .025, lente: .5 },
};

/**
 * Liga a pilha de pós num palco do módulo tres: pos(p, "cinema", { foco: { alvo: t => Vector3 } }).
 * o.foco = null desliga a profundidade de campo; o.foco.alvo = Vector3 fixo ou função t → Vector3 (rack focus).
 * o.foco.escala = tamanho do bokeh; o.foco.faixa = profundidade (unidades do mundo) que fica nítida.
 * Devolve { composer, efeitos } pra ajuste fino.
 */
export function pos(p, preset = "cinema", ajustes = {}) {
  const base = PRESETS3D[preset] || PRESETS3D.cinema;
  const o = Object.assign({}, base, ajustes);
  if (ajustes.bloom) o.bloom = Object.assign({}, base.bloom, ajustes.bloom);
  if (ajustes.foco) o.foco = Object.assign({}, base.foco || { escala: 3, faixa: 2 }, ajustes.foco);
  const { renderer, scene, camera } = p;
  renderer.toneMapping = THREE.NoToneMapping;     // quem faz o tone mapping agora é o efeito (depois do bloom HDR)
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: o.msaa ?? 4 });
  composer.setSize(p.W, p.H, false);
  composer.addPass(new RenderPass(scene, camera));
  const ef = {};
  if (o.foco) {
    ef.foco = new DepthOfFieldEffect(camera, { worldFocusDistance: o.foco.distancia ?? 8, worldFocusRange: o.foco.faixa ?? 2, bokehScale: o.foco.escala ?? 3, resolutionScale: 1 });
    composer.addPass(new EffectPass(camera, ef.foco));
  }
  const meio = [];
  if (o.bloom) { ef.bloom = new BloomEffect({ mipmapBlur: true, intensity: o.bloom.intensidade, luminanceThreshold: o.bloom.limiar, luminanceSmoothing: .18, radius: o.bloom.raio });
    meio.push(ef.bloom); }
  ef.tom = new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }); meio.push(ef.tom);
  composer.addPass(new EffectPass(camera, ...meio));
  const fim = [];
  if (o.aberracao) { ef.aberracao = new ChromaticAberrationEffect({ offset: new THREE.Vector2(o.aberracao, o.aberracao), radialModulation: true, modulationOffset: .25 }); fim.push(ef.aberracao); }
  if (o.vinheta) { ef.vinheta = new VignetteEffect({ offset: .32, darkness: o.vinheta }); fim.push(ef.vinheta); }
  if (o.lente) { ef.lente = new LenteEffect({ forca: o.lente, sombra: o.corSombra, luz: o.corLuz }); fim.push(ef.lente); }
  if (o.grao) { ef.grao = new GraoEffect({ forca: o.grao, tam: (o.graoTam ?? 1.4) * p.dpr }); fim.push(ef.grao); }
  if (fim.length) composer.addPass(new EffectPass(camera, ...fim));

  const fps = o.fps || 30, alvo = o.foco && o.foco.alvo;
  const tmp = new THREE.Vector3();
  p.renderizar = t => {
    if (ef.foco && alvo) {
      const a = typeof alvo === "function" ? alvo(t) : alvo;
      ef.foco.target = a;                       // o DOF mede a distância da câmera até o alvo
      ef.foco.cocMaterial.worldFocusDistance = camera.position.distanceTo(tmp.copy(a));
    }
    if (ef.grao) ef.grao.uniforms.get("semente").value = Math.round(t * fps) % 9973;
    composer.render(0);
  };
  return { composer, efeitos: ef };
}
