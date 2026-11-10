// Preset LOGO: um SVG (logo, ícone, símbolo) vira objeto 3D extrudado com chanfro, material de estúdio e reflexo no chão.
// Entrada com mola (gira e assenta), UM brilho especular que atravessa o objeto (gira o ambiente, não o objeto) e
// respiração lenta depois. Tudo é função de t.
import { THREE, MOLA, mola, prog, lim, inOut } from "tres";
import { SVGLoader } from "three/addons/loaders/SVGLoader.js";

/**
 * logo(p, o) monta o objeto e devolve { grupo, reflexo, caixa }.
 * o.svg: texto do SVG (markup) com os traçados em <path>/<polygon>/<circle> etc. (texto vira path antes: "converter em contorno").
 * o.altura (altura do objeto no mundo, 2.4), o.profundidade (espessura relativa à altura, .16), o.chanfro (.022),
 * o.cor (null = a cor de cada traçado do SVG; "#hex" = tudo de uma cor), o.metal (0 a 1, .15), o.rugosidade (.28),
 * o.verniz (clearcoat, .6), o.y (altura do pé do logo acima do chão, .02),
 * o.entra (s, .2), o.giro (rad do giro de entrada, -1.1), o.brilho (s em que o brilho passa, 1,4 s; padrão entra + .7; null desliga),
 * o.forcaBrilho (1),
 * o.pose (rad de repouso em 3/4, .32: de frente o objeto fica chapado), o.respira (balanço lento depois de assentar, .1),
 * o.rasante (luz de ponto que dá degradê na face, 1; 0 desliga), o.reflexo (true), o.forcaReflexo (opacidade no pé, .32), o.someReflexo (altura em que o reflexo some, fração da altura, .45).
 */
// o SVG costuma repetir ponto (fim do arco = começo da reta seguinte); ponto duplicado no meio do contorno
// quebra a triangulação (earcut) e o furo da letra/ícone sai tampado. Refaz cada contorno sem repetição.
function semRepetir(pts) {
  const r = [];
  for (const q of pts) if (!r.length || r[r.length - 1].distanceToSquared(q) > 1e-6) r.push(q);
  if (r.length > 2 && r[0].distanceToSquared(r[r.length - 1]) <= 1e-6) r.pop();
  return r;
}
function limpa(s, div) {
  const novo = new THREE.Shape(semRepetir(s.getPoints(div)));
  for (const h of s.holes) novo.holes.push(new THREE.Path(semRepetir(h.getPoints(div))));
  return novo;
}

export function logo(p, o = {}) {
  const dados = new SVGLoader().parse(o.svg);
  const shapes = [];
  for (const caminho of dados.paths) {
    const estilo = caminho.userData.style || {};
    if (estilo.fill === "none" || estilo.fill === "transparent") continue;
    const cor = o.cor || (estilo.fill && estilo.fill !== "currentColor" ? estilo.fill : "#ffffff");
    for (const s of SVGLoader.createShapes(caminho)) shapes.push({ s: limpa(s, o.curvas ?? 28), cor });
  }
  if (!shapes.length) throw new Error("tres/logo: o SVG não tem traçado preenchido (texto precisa virar contorno)");

  // medidas do SVG pra normalizar: o objeto sai com a altura pedida, centrado, pé no chão
  const cx = new THREE.Box2();
  for (const { s } of shapes) for (const pt of s.getPoints(12)) cx.expandByPoint(pt);
  const larg = cx.max.x - cx.min.x, alt = cx.max.y - cx.min.y;
  const altura = o.altura ?? 2.4, k = altura / alt;
  const prof = (o.profundidade ?? .16) * alt, chanfro = (o.chanfro ?? .022) * alt;

  const mats = {};
  const mat = cor => (mats[cor] ||= new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(cor), metalness: o.metal ?? .15, roughness: o.rugosidade ?? .28,
    clearcoat: o.verniz ?? .6, clearcoatRoughness: o.vernizRugosidade ?? .08, envMapIntensity: 1.15 }));
  const corpo = new THREE.Group();
  for (const { s, cor } of shapes) {
    const g = new THREE.ExtrudeGeometry(s, { depth: prof, bevelEnabled: true, bevelThickness: chanfro, bevelSize: chanfro * .8,
      bevelSegments: 6, curveSegments: 28 });
    const m = new THREE.Mesh(g, mat(cor));
    m.castShadow = true; m.receiveShadow = true;
    corpo.add(m);
  }
  // SVG tem y pra baixo: espelha, centra em x, pé em y=0, centra a espessura em z
  corpo.scale.set(k, -k, k);
  corpo.position.set(-(cx.min.x + larg / 2) * k, cx.max.y * k, -prof * k / 2);

  const grupo = new THREE.Group();          // pivô no pé do logo (gira em volta do próprio eixo)
  const pivo = new THREE.Group(); pivo.add(corpo); grupo.add(pivo);
  const y0 = o.y ?? .02;
  p.scene.add(grupo);
  // luz rasante: ponto de luz perto do canto de cima, na frente. Luz direcional deixa face plana de uma cor só;
  // o ponto cria degradê na face e um brilho no chanfro (o volume aparece mesmo de frente)
  if (o.rasante !== 0) {
    const r = new THREE.PointLight(o.corRasante || 0xffffff, (o.rasante ?? 1) * 6 * altura * altura, 0, 2);
    r.position.set(-altura * .75, altura * 1.55, altura * .85);
    grupo.add(r);
  }

  // reflexo: cópia espelhada sob o chão que some com a profundidade (alfa por altura no mundo, no shader).
  // Nada de chão opaco recortado: funciona com fundo liso, em poço ou transparente.
  let reflexo = null;
  if (o.reflexo !== false) {
    reflexo = new THREE.Group();
    const espelho = pivo.clone(true);
    const forca = o.forcaReflexo ?? .32, some = (o.someReflexo ?? .45) * altura;
    espelho.traverse(n => { if (!n.isMesh) return;
      const m = n.material.clone(); m.side = THREE.DoubleSide; m.transparent = true; m.depthWrite = false;
      m.onBeforeCompile = sh => {
        sh.uniforms.uForca = { value: forca }; sh.uniforms.uSome = { value: some };
        sh.vertexShader = "varying float vRefY;\n" + sh.vertexShader.replace("#include <project_vertex>",
          "#include <project_vertex>\n vRefY = (modelMatrix * vec4(transformed, 1.0)).y;");
        sh.fragmentShader = "uniform float uForca; uniform float uSome; varying float vRefY;\n" + sh.fragmentShader.replace(
          "#include <dithering_fragment>", "#include <dithering_fragment>\n gl_FragColor.a *= uForca * pow(smoothstep(-uSome, 0.0, vRefY), 1.6);");
      };
      m.customProgramCacheKey = () => "reflexo";
      n.material = m; n.castShadow = false; n.receiveShadow = false; n.renderOrder = -1; });
    reflexo.add(espelho); reflexo.scale.y = -1;
    p.scene.add(reflexo);
  }

  const t0 = o.entra ?? .2, giro = o.giro ?? -1.1, respira = o.respira ?? .1, pose = o.pose ?? .32;
  const tBrilho = o.brilho === null ? null : (o.brilho ?? t0 + .7);
  const rotAmb = new THREE.Euler();
  // o brilho que passa: um ponto de luz forte atravessa a frente do logo UMA vez (o reflexo corre no verniz e no chanfro)
  const passa = new THREE.PointLight(0xffffff, 0, 0, 2);
  grupo.add(passa);
  const forcaPassa = (o.forcaBrilho ?? 1) * 9 * altura * altura;
  p.aCada(t => {
    const e = mola(t, t0, MOLA.chegada), sobe = mola(t, t0, MOLA.entrada);
    const assenta = t0 + MOLA.chegada.dur;
    const balanco = respira * Math.sin(Math.min(1, Math.max(0, t - assenta) / 6) * Math.PI * .5);   // vai até o lado e para (sem tique)
    pivo.rotation.y = pose + giro * (1 - e) - balanco;
    pivo.position.y = y0 + (1 - sobe) * -.35 * altura;
    pivo.scale.setScalar(.9 + .1 * lim(sobe));
    grupo.visible = t >= t0 - 1e-3;
    if (reflexo) { reflexo.children[0].rotation.copy(pivo.rotation); reflexo.children[0].position.copy(pivo.position);
      reflexo.children[0].scale.copy(pivo.scale); reflexo.visible = grupo.visible; }
    // brilho especular: gira a sala de luz uma vez por trás do objeto (o reflexo corre pela face e pelo chanfro)
    if (tBrilho !== null) {
      rotAmb.y = -1.4 + 2.8 * prog(t, tBrilho, 1.5, inOut);
      p.scene.environmentRotation.copy(rotAmb);
      const kb = (t - tBrilho) / 1.4;
      passa.intensity = kb > 0 && kb < 1 ? forcaPassa * Math.sin(Math.PI * kb) : 0;
      passa.position.set(altura * (-1.3 + 2.6 * inOut(lim(kb))), altura * .8, altura * .3);
    }
  });
  const caixa = { largura: larg * k, altura };
  return { grupo, pivo, reflexo, caixa };
}
