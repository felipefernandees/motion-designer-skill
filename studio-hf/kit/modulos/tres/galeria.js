// Preset GALERIA: cards flutuando em profundidade e a câmera VOANDO entre eles (voo de câmera por uma cena).
// Cada card é uma imagem (print, foto, frame) ou um card gerado (número, título, linha de apoio) na cor do branding.
// A câmera passa rente a cada card e termina de frente pro último; o foco (luz3d) acompanha o card mais próximo.
import { THREE, voo, lim, texturaCanvas, corCSS } from "tres";

/**
 * await galeria(p, o) devolve { cards, rota, focoEm(t) }.
 * o.cards: [{ imagem: "assets/x.png" } | { numero: "01", titulo: "Ideia", texto: "linha de apoio" }, ...]
 * o.largura (largura do card no mundo, 3.2), o.proporcao (altura/largura, .62), o.espaco (distância entre cards, 3.4; mínimo calculado pela rotação),
 * o.lado (desvio lateral alternado; mínimo calculado pra borda não colar), o.giro (rad que o card vira pro corredor, .32), o.t0 / o.t1 (s do voo, -.6 e DUR - .15: começa antes do vídeo, então o 1º quadro já está andando), o.cor (fundo do card gerado, var --dest)
 * ou o.cores (lista, alterna), o.rolagem (inclinação da câmera nas curvas, .035),
 * o.corTexto ("#fff"), o.fonte ('"Inter Tight"'), o.raio (canto, fração da largura, .05).
 */
// voo de cruzeiro: nunca para (inOut cúbico deixa 1 s quase parado em cada ponta); 40% linear + 60% senoide
const CRUZEIRO = k => { k = lim(k); return .4 * k + .6 * (.5 - .5 * Math.cos(Math.PI * k)); };

export async function galeria(p, o = {}) {
  const L = o.largura ?? 3.2, A = L * (o.proporcao ?? .62), giro = o.giro ?? .32;
  // cards nunca se tocam nem parecem um card só:
  // - lado: as bordas internas de dois cards seguidos ficam a pelo menos 20% da largura uma da outra
  //   (com borda colada, o card de trás "continua" o da frente e lê como um card cortado ao meio)
  // - espaco: maior que a profundidade que um card girado ocupa (L·sen(giro)) com folga
  // - altura alternada: as bordas de cima e de baixo também não se alinham
  const lado = Math.max(o.lado ?? 0, L * .5 * Math.cos(giro) + L * .1);
  const esp = Math.max(o.espaco ?? 3.4, L * Math.sin(giro) + A * .6);
  const lista = o.cards || [];
  // o canvas só usa a fonte se o PESO exato já estiver carregado (senão cai pra serifada sem avisar)
  const f = o.fonte || '"Inter Tight"';
  await Promise.all(["800", "700", "500"].map(w => document.fonts.load(`${w} 100px ${f}`).catch(() => null)));
  const cards = [];
  for (let i = 0; i < lista.length; i++) {
    const c = lista[i], tex = c.imagem ? await imagem(c.imagem, L, A, o) : gerado(c, i, L, A, o);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(L, A), new THREE.MeshPhysicalMaterial({
      map: tex, alphaTest: .5,   // opaco (o canto sai pelo alphaTest): profundidade sempre certa, sem ordenação de transparência
      roughness: .32, clearcoat: .7, clearcoatRoughness: .12,
      side: THREE.DoubleSide, envMapIntensity: .6 }));
    const s = i % 2 ? 1 : -1;
    m.position.set(s * lado, A * .5 + s * A * .14, -i * esp);
    m.rotation.y = i === lista.length - 1 ? 0 : -s * giro;   // vira pro corredor; o último fica de frente (é onde o voo pousa)
    p.scene.add(m); cards.push(m);
  }
  // rota: entra de longe, costura pelo corredor (do lado oposto de cada card) e termina de frente pro último
  const ult = cards[cards.length - 1].position;
  const pts = [new THREE.Vector3(0, A * .6, 7)];
  cards.forEach((c, i) => { if (i < cards.length - 1) pts.push(new THREE.Vector3(-c.position.x * .55, A * .55, c.position.z + esp * .45)); });
  pts.push(new THREE.Vector3(ult.x, ult.y, ult.z + L * 1.5));
  const olhar = pts.map((q, i) => i === 0 ? cards[0].position.clone() : cards[Math.min(cards.length - 1, i)].position.clone());
  const fim = typeof DUR !== "undefined" ? DUR : 6;
  const rota = voo(p, pts, o.t0 ?? -.6, o.t1 ?? fim - .15, olhar, { curva: o.curva || CRUZEIRO, rolagem: o.rolagem ?? .035 });
  // foco: o card mais próximo À FRENTE da câmera
  const tmp = new THREE.Vector3();
  const focoEm = () => {
    let melhor = cards[cards.length - 1].position, d0 = Infinity;
    for (const c of cards) { const dz = p.camera.position.z - c.position.z;
      if (dz > L * .4 && dz < d0) { d0 = dz; melhor = c.position; } }
    return tmp.copy(melhor);
  };
  return { cards, rota, focoEm };
}

function arredonda(x, w, h, r) { x.beginPath(); x.roundRect(0, 0, w, h, r); x.closePath(); }

function gerado(c, i, L, A, o) {
  const W = 1024, H = Math.round(W * A / L), r = W * (o.raio ?? .05);
  const cor = c.cor || (o.cores && o.cores[i % o.cores.length]) || o.cor || corCSS("--dest", "#7b6cff"), tx = o.corTexto || "#ffffff", f = o.fonte || '"Inter Tight"';
  return texturaCanvas(W, H, (x, w, h) => {
    arredonda(x, w, h, r); x.save(); x.clip();
    const g = x.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, cor); g.addColorStop(1, mistura(cor, "#000000", .55));
    x.fillStyle = g; x.fillRect(0, 0, w, h);
    const luz = x.createRadialGradient(w * .2, h * .1, 0, w * .2, h * .1, w * .8);   // luz de cima no próprio card
    luz.addColorStop(0, "rgba(255,255,255,.28)"); luz.addColorStop(1, "rgba(255,255,255,0)");
    x.fillStyle = luz; x.fillRect(0, 0, w, h);
    x.fillStyle = tx; x.textBaseline = "alphabetic";
    if (c.numero) { x.globalAlpha = .55; x.font = `700 ${h * .13}px ${f}`; x.fillText(c.numero, w * .08, h * .22); x.globalAlpha = 1; }
    x.font = `800 ${h * .2}px ${f}`; x.fillText(c.titulo || "", w * .08, h * .62);
    if (c.texto) { x.globalAlpha = .75; x.font = `500 ${h * .075}px ${f}`; x.fillText(c.texto, w * .08, h * .8); x.globalAlpha = 1; }
    x.restore();
    arredonda(x, w, h, r); x.strokeStyle = "rgba(255,255,255,.25)"; x.lineWidth = 3; x.stroke();
  });
}

async function imagem(url, L, A, o) {
  const img = new Image(); img.src = url; await img.decode();
  const W = 1024, H = Math.round(W * A / L);
  return texturaCanvas(W, H, (x, w, h) => {
    arredonda(x, w, h, w * (o.raio ?? .05)); x.save(); x.clip();
    const k = Math.max(w / img.width, h / img.height);               // cobre o card (corta o excesso)
    x.drawImage(img, (w - img.width * k) / 2, (h - img.height * k) / 2, img.width * k, img.height * k);
    x.restore();
  });
}

function mistura(a, b, k) { const A = new THREE.Color(a), B = new THREE.Color(b); return "#" + A.lerp(B, k).getHexString(); }
