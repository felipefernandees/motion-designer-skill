// Preset BARRAS do módulo tres: gráfico de barras 3D feito de PILHAS (cédulas, moedas ou blocos).
// Altura correta: cada unidade empilhada vale `unidade`; a pilha tem round(valor / unidade) unidades e o eixo
// marca os valores na mesma escala. As unidades caem uma a uma (mola com quique leve) e o valor rola junto.
// Antes de chamar: `await fontes()` (a cédula pinta o valor com a fonte de número do branding).
import { THREE, semente, mola, MOLA, lim, mix, texturaCanvas, corCSS } from "tres";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const fmtPadrao = v => "R$ " + (v >= 1e6 ? (v / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 }) + " mi"
  : v >= 1e3 ? Math.round(v / 1e3).toLocaleString("pt-BR") + " mil" : Math.round(v).toLocaleString("pt-BR"));

// cédula GENÉRICA (nunca imitar uma cédula real): moldura, guilhoché, selo e valor
function texturaCedula(cor, valor, simbolo, fonte = '"Inter Tight", sans-serif') {
  const base = new THREE.Color(cor), esc = base.clone().multiplyScalar(.55), cla = base.clone().lerp(new THREE.Color("#ffffff"), .45);
  return texturaCanvas(1024, 448, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, "#" + cla.getHexString()); g.addColorStop(.55, "#" + base.getHexString()); g.addColorStop(1, "#" + esc.getHexString());
    x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.globalAlpha = .22; x.strokeStyle = "#ffffff"; x.lineWidth = 1.4;
    for (let k = 0; k < 34; k++) { x.beginPath();                     // guilhoché: senoides cruzadas
      for (let i = 0; i <= w; i += 6) { const y = h / 2 + Math.sin(i * .018 + k * .45) * (60 + k * 3) * Math.cos(i * .004 + k * .2);
        i ? x.lineTo(i, y) : x.moveTo(i, y); } x.stroke(); }
    x.globalAlpha = 1;
    x.strokeStyle = "rgba(255,255,255,.55)"; x.lineWidth = 6; x.strokeRect(22, 22, w - 44, h - 44);
    x.strokeStyle = "rgba(255,255,255,.25)"; x.lineWidth = 2; x.strokeRect(38, 38, w - 76, h - 76);
    x.fillStyle = "rgba(255,255,255,.16)"; x.beginPath(); x.arc(w * .70, h / 2, 128, 0, 7); x.fill();
    x.strokeStyle = "rgba(255,255,255,.5)"; x.lineWidth = 3; x.beginPath(); x.arc(w * .70, h / 2, 128, 0, 7); x.stroke();
    x.fillStyle = "rgba(255,255,255,.92)"; x.textBaseline = "middle"; x.textAlign = "center";
    x.font = `800 104px ${fonte}`; x.fillText(simbolo, w * .70, h / 2 + 4);
    x.textAlign = "left"; x.font = `800 150px ${fonte}`; x.fillText(String(valor), 70, h / 2 + 8);
    x.font = `700 40px ${fonte}`; x.fillText(String(valor), w - 160, 86); x.fillText(String(valor), w - 160, h - 80);
  });
}

function texturaBorda(cor, folhas = 9, papel0 = "#e9e4d2") {   // borda de um maço: várias folhas finas por unidade (parece papel, não placa)
  return texturaCanvas(64, 128, (x, w, h) => {
    const papel = new THREE.Color(cor).lerp(new THREE.Color(papel0), .42), f = h / folhas;
    for (let i = 0; i < folhas; i++) { const k = .86 + ((i * 37) % 11) / 80;
      x.fillStyle = "#" + papel.clone().multiplyScalar(k).getHexString(); x.fillRect(0, i * f, w, f);
      x.fillStyle = "rgba(0,0,0,.28)"; x.fillRect(0, i * f + f * .8, w, f * .2); }
  });
}

/**
 * barras(p, o): monta o gráfico e registra a animação no palco.
 * o.valores [números], o.rotulos [texto do eixo x], o.tipo "nota" | "moeda" | "bloco",
 * o.unidade (valor de cada nota/moeda/bloco; padrão: o que deixa a maior pilha com ~90 unidades),
 * o.altura (altura da maior pilha, 3.6), o.passo (distância entre pilhas, 2.1), o.inicio (s, 0.4),
 * o.atraso (entre pilhas, .5), o.encher (s pra encher a maior pilha, 1.5), o.cor (cédula/bloco; padrão --dest),
 * o.valorNota (número impresso na cédula, 100), o.fonteNota ('"Inter Tight", sans-serif'; carregue antes com fontes()), o.corPapel (tom da borda do maço, "#e9e4d2"), o.cinta (true: cada unidade é um maço com cinta; false: cédula solta), o.simbolo ("R$"), o.fmt (v → texto), o.grade [valores do eixo y],
 * o.camera (true: voo padrão que abre do 1º mês pro gráfico inteiro; false: você controla), o.fim (s do fim do voo),
 * o.orbita (giro lento depois do voo, rad/s: .06; 0 desliga), o.deriva (aproximação depois do voo, fração/s: .012), o.margem (folga lateral pros rótulos, 3.4),
 * o.rotulosEl (container DOM pros rótulos; padrão o .t3-rotulos da cena), o.destaque (índice da pilha herói: a última),
 * o.eixo (false: sem base, grade e rótulos do eixo y: pilhas soltas, pra gancho), o.valoresRotulo (false: sem o valor em cima),
 * o.ate (s: a partir daí as pilhas somem; a cena assume os maços, ver uns/geo/mats no retorno).
 * Devolve { pilhas: [{x, altura, topo(t)}], focoEm(t) → Vector3 (pilha enchendo agora, pra profundidade de campo) }.
 */
const EIXO_Y = new THREE.Vector3(0, 1, 0);

export function barras(p, o = {}) {
  const valores = o.valores || [12000, 18000, 27000, 41000, 63000, 98000], N = valores.length;
  const maxV = Math.max(...valores), tipo = o.tipo || "nota";
  const unidade = o.unidade || niceUnidade(maxV / 90);
  const conta = valores.map(v => Math.max(1, Math.round(v / unidade)));
  const altMax = o.altura ?? 3.6, maxN = Math.max(...conta), esp = altMax / maxN;   // espessura de cada unidade
  const passo = o.passo ?? 2.1, x0 = -(N - 1) * passo / 2;
  const ini = o.inicio ?? .4, atraso = o.atraso ?? .5, encher = o.encher ?? 1.5;
  const cor = o.cor || corCSS("--dest", "#3ddc97"), corBase = o.corBase || cor, fmt = o.fmt || fmtPadrao, heroi = o.destaque ?? N - 1;
  const rnd = semente(o.semente || 11);
  const g = new THREE.Group(); p.scene.add(g);

  // ---- geometria e material da unidade ----
  let geo, mats, larg = 1.5, prof = .68;
  if (tipo === "moeda") { larg = prof = 1.0;
    geo = new THREE.CylinderGeometry(.5, .5, esp * .92, 64, 1);
    mats = new THREE.MeshPhysicalMaterial({ color: o.corMoeda || "#d9a441", metalness: 1, roughness: .28, clearcoat: .4 });
  } else if (tipo === "bloco") { larg = prof = 1.1;
    geo = new RoundedBoxGeometry(larg, esp * .94, prof, 3, Math.min(.08, esp * .3));
    mats = new THREE.MeshPhysicalMaterial({ color: cor, roughness: .32, clearcoat: 1, clearcoatRoughness: .15 });
  } else {
    geo = new THREE.BoxGeometry(larg, esp * .96, prof);
    const lado = new THREE.MeshStandardMaterial({ map: texturaBorda(cor, 9, o.corPapel), roughness: .8 });
    const face = new THREE.MeshStandardMaterial({ map: texturaCedula(cor, o.valorNota ?? 100, o.simbolo || "R$", o.fonteNota), roughness: .55 });
    mats = [lado, lado, face, face, lado, lado];   // BoxGeometry: +x, -x, +y (topo), -y, +z, -z
  }
  const total = conta.reduce((a, b) => a + b, 0);
  const inst = new THREE.InstancedMesh(geo, mats, total);
  inst.castShadow = inst.receiveShadow = true;
  inst.frustumCulled = false;   // as matrizes mudam a cada quadro: a esfera de recorte calculada no início mentiria
  inst.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  g.add(inst);
  // cédula: cada unidade é um MAÇO com cinta de papel no meio (o que faz a pilha ler como dinheiro, não placa)
  let cinta = null;
  if (tipo === "nota" && o.cinta !== false) {
    cinta = new THREE.InstancedMesh(new THREE.BoxGeometry(larg * .17, esp * .985, prof * 1.012),
      new THREE.MeshStandardMaterial({ color: o.corCinta || "#efe6cf", roughness: .7 }), total);
    cinta.castShadow = true; cinta.frustumCulled = false; cinta.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    g.add(cinta);
  }

  // jitter fixo por unidade (pilha de verdade não é perfeita) e o horário em que cada uma cai
  const pilhas = [], uns = [];
  let k = 0;
  for (let s = 0; s < N; s++) {
    const t0 = ini + s * atraso, dur = encher * Math.pow(conta[s] / maxN, .6), x = x0 + s * passo;
    for (let i = 0; i < conta[s]; i++) {
      uns.push({ s, i, x: x + (rnd() - .5) * .05, z: (rnd() - .5) * .05, ry: (rnd() - .5) * .05,
        t: t0 + dur * Math.pow(i / Math.max(1, conta[s] - 1), .85), y: esp * (i + .5) });
      inst.setColorAt(k++, new THREE.Color().setScalar(.9 + rnd() * .1));
    }
    pilhas.push({ x, t0, fim: t0 + dur + MOLA.queda.dur, n: conta[s], altura: conta[s] * esp, valor: valores[s] });
  }

  // ---- eixo: base de luz (emissiva, pega o bloom), grade nos valores redondos, rótulos em DOM ----
  const larguraEixo = (N - 1) * passo + larg + 1.2, comEixo = o.eixo !== false;
  const base = new THREE.Mesh(new THREE.BoxGeometry(larguraEixo, .014, .014),
    new THREE.MeshStandardMaterial({ color: corBase, emissive: corBase, emissiveIntensity: o.brilhoBase ?? 1.6 }));
  base.position.set(0, .007, prof / 2 + .35); if (comEixo) g.add(base);
  const grade = comEixo ? (o.grade || gradeAuto(maxV)) : [];
  const linhaMat = new THREE.MeshBasicMaterial({ color: o.corGrade || "#ffffff", transparent: true, opacity: .1, depthWrite: false });
  // a grade fica no plano do CENTRO das pilhas (z = 0): a pilha esconde a linha por dentro e o topo bate certinho
  // com o valor na perspectiva (no plano de trás, a perspectiva mentiria a altura)
  const zGrade = 0;
  grade.forEach(v => { const m = new THREE.Mesh(new THREE.PlaneGeometry(larguraEixo, .012), linhaMat);
    m.position.set(0, v / unidade * esp, zGrade); g.add(m); });

  const caixa = o.rotulosEl || p.canvas.parentElement.querySelector(".t3-rotulos") || p.canvas.parentElement;
  const el = (cls, txt) => { const d = document.createElement("div"); d.className = "t3-rotulo " + cls; d.textContent = txt; caixa.appendChild(d); return d; };
  const rotX = (o.rotulos || []).map(r => el("t3-eixo barras-mes", r));
  const rotV = o.valoresRotulo === false ? [] : pilhas.map((q, s) => el("t3-valor barras-valor" + (s === heroi ? " heroi" : ""), fmt(0)));
  const rotY = grade.map(v => el("t3-eixo barras-grade", fmt(v)));
  const V = new THREE.Vector3(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), S = new THREE.Vector3(1, 1, 1);
  const queda = o.queda ?? 1.4;
  let caiuAgora = new Array(N).fill(0);

  p.aCada(t => {
    const ligado = o.ate === undefined || t < o.ate;
    inst.visible = ligado; if (cinta) cinta.visible = ligado;
    const caiu = new Array(N).fill(0);           // o valor só conta a nota que já assentou
    uns.forEach((u, j) => {
      const k2 = mola(t, u.t, MOLA.queda), vis = t >= u.t;
      if (vis && t - u.t >= MOLA.queda.dur * .55) caiu[u.s]++;
      const y = vis ? u.y + (1 - k2) * queda : -50;
      E.set(0, u.ry + (1 - lim(k2)) * .5 * (u.i % 2 ? 1 : -1), 0); Q.setFromEuler(E);
      V.set(u.x, y, u.z); M4.compose(V, Q, S); inst.setMatrixAt(j, M4);
      if (cinta) cinta.setMatrixAt(j, M4);
    });
    inst.instanceMatrix.needsUpdate = true;
    if (cinta) cinta.instanceMatrix.needsUpdate = true;
    caiuAgora = caiu;
  });
  // rótulos DOM: projetados DEPOIS da câmera deste quadro (senão saem com a câmera do quadro anterior)
  p.depois(t => {
    const caiu = caiuAgora;
    pilhas.forEach((q, s) => {
      const n = caiu[s], topo = n * esp;
      if (!rotV[s]) { if (rotX[s]) p.prende(rotX[s], V.set(q.x, 0, prof / 2 + .75), -50, 0); return; }
      rotV[s].textContent = fmt(n >= q.n ? q.valor : n * unidade);
      rotV[s].style.opacity = t >= q.t0 ? 1 : 0;
      // o valor herói "chega" com mola quando a pilha completa (um quique só, anti-ia: brilho/ênfase uma vez)
      const pop = s === heroi && t >= q.fim - .25 ? .82 + .18 * mola(t, q.fim - .25, MOLA.chegada) : 1;
      if (s === heroi) rotV[s].style.transformOrigin = "50% 100%";
      p.prende(rotV[s], V.set(q.x, topo + .28, 0), -50, -100, pop);
      if (rotX[s]) p.prende(rotX[s], V.set(q.x, 0, prof / 2 + .75), -50, 0);
    });
    grade.forEach((v, i) => p.prende(rotY[i], V.set(x0 - larg / 2 - .15, v / unidade * esp, zGrade), -100, -50));
  });

  // ---- voo padrão: começa baixo no 1º mês, abre pro gráfico e termina olhando a pilha herói ----
  const fimVoo = o.fim ?? (pilhas[N - 1].fim + 1.2);
  if (o.camera !== false) {
    const h = pilhas[heroi];
    // abre até caber o gráfico inteiro: distância pela largura do eixo e pelo campo de visão horizontal
    const vfov = p.camera.fov * Math.PI / 180, hfov = 2 * Math.atan(Math.tan(vfov / 2) * p.camera.aspect);
    const dist = Math.max(altMax * 1.9 / Math.tan(vfov / 2) * .5, ((N - 1) * passo + larg + (o.margem ?? 3.4)) / 2 / Math.tan(hfov / 2)) * 1.06;
    const de = new THREE.Vector3(x0 - .4, 1.1, 3.8), meio = new THREE.Vector3(x0 + passo * 1.4, 2.4, dist * .7),
      ate = new THREE.Vector3(x0 + (N - 1) * passo * .58, altMax * 1.3, dist);
    const rota = new THREE.CatmullRomCurve3([de, meio, ate], false, "centripetal");
    const alvoDe = new THREE.Vector3(x0, .5, 0), alvoAte = new THREE.Vector3(x0 + (N - 1) * passo * .5, altMax * .44, 0);
    // depois do voo a câmera não para (nada de quadro morto): órbita lenta em volta do gráfico (paralaxe, mostra que é 3D)
    // mais uma aproximação mínima. Rampa suave (dt²/(dt+1)): sai do voo sem tranco de velocidade e sem estourar a área segura.
    const orbita = o.orbita ?? .06, deriva = o.deriva ?? .012, OFF = new THREE.Vector3();
    p.aCada(t => { const kk = lim((t - ini) / (fimVoo - ini)), e = kk < .5 ? 4 * kk * kk * kk : 1 - Math.pow(-2 * kk + 2, 3) / 2;
      rota.getPointAt(e, p.camera.position); V.copy(alvoDe).lerp(alvoAte, e);
      if (t > fimVoo) { const dt = t - fimVoo, r = dt * dt / (dt + 1);
        OFF.copy(p.camera.position).sub(V).applyAxisAngle(EIXO_Y, -r * orbita).multiplyScalar(1 - Math.min(.15, r * deriva));
        p.camera.position.copy(V).add(OFF); }
      p.camera.lookAt(V); });
  }

  // foco: a pilha que está enchendo agora (no fim, a herói)
  const alvoFoco = new THREE.Vector3();
  const focoEm = t => { let s = 0; for (let i = 0; i < N; i++) if (t >= pilhas[i].t0) s = i;
    const q = pilhas[s], prox = pilhas[Math.min(N - 1, s + 1)], k2 = lim((t - q.t0) / Math.max(.01, prox.t0 - q.t0));
    const xx = s === N - 1 ? q.x : mix(q.x, prox.x, MOLA.padrao.ease(lim((k2 - .7) / .3)));
    return alvoFoco.set(xx, Math.min(q.altura, (t - q.t0) / Math.max(.1, q.fim - q.t0) * q.altura) * .8 + .3, 0); };
  // uns: cada maço {s, i, x, y, z, ry, t} (posição final); geo/mats/corCinta: pra uma transição reaproveitar o maço
  return { pilhas, focoEm, unidade, esp, grupo: g, uns, geo, mats, larg, prof, cinta };
}

function niceUnidade(x) { const e = Math.pow(10, Math.floor(Math.log10(x))), m = x / e; return (m < 1.5 ? 1 : m < 3.5 ? 2.5 : m < 7.5 ? 5 : 10) * e; }
function gradeAuto(maxV) { const passo = niceUnidade(maxV / 4) * (maxV / niceUnidade(maxV / 4) > 5 ? 2 : 1), out = [];
  for (let v = passo; v <= maxV * 1.02; v += passo) out.push(v); return out; }
