// Módulo BATIDA: funções de ritmo pro anima.js. Entra pelo v.extra(js=...) via Ritmo.do_video(v) (ritmo.py),
// logo depois do kit.js e antes do anima.js; o `const B` (o mapa no tempo do VÍDEO) vem escrito antes deste arquivo.
// B = { bpm, T, batidas[], fortes[], drops[], impactos[], secoes[{de, ate, tipo, nivel, energia}], energia[], golpe[] }
// Tudo é determinístico: só lê B e escreve na timeline pausada `tl` (nada de relógio próprio).
//
// Regra (referencias/modulos/batida.md): entrada, troca de cena e impacto no tempo forte; nunca tudo na batida;
// nunca contra a fala. Impacto de quadro inteiro (flash, tremida, zoom seco) só em B.impactos (até 3 por vídeo).

const _perto = (g, t) => g.reduce((m, x) => (Math.abs(x - t) < Math.abs(m - t) ? x : m), g[0]);
const _grade = nome => (nome === "forte" ? B.fortes : nome === "drop" ? B.drops
  : nome === "meia" ? B.batidas.flatMap(t => [t, t + B.T / 2]) : B.batidas);

// segundo da n-ésima batida do vídeo (n fracionário = entre batidas: 0.5 = contratempo)
function batida(n) {
  const k = Math.floor(n), u = B.batidas.length - 1;
  if (k < 0) return B.batidas[0] + n * B.T;
  if (k > u) return B.batidas[u] + (n - u) * B.T;
  return B.batidas[k] + (n - k) * B.T;
}
// segundo do `tempo` (1 a 4) do n-ésimo compasso (0 = primeiro tempo forte do vídeo)
function forte(n, tempo = 1) {
  const u = B.fortes.length - 1, base = n <= u ? B.fortes[n] : B.fortes[u] + (n - u) * 4 * B.T;
  return base + (tempo - 1) * B.T;
}
// encaixa t na grade mais perto ("batida" | "forte" | "meia" | "drop"); com tol (s), só se estiver perto
function naBatida(t, grade = "batida", tol = Infinity) {
  const g = _grade(grade); if (!g.length) return t;
  const c = _perto(g, t); return Math.abs(c - t) <= tol ? c : t;
}
const depoisDe = (t, grade = "batida") => _grade(grade).find(x => x > t + 1e-6);
const batidasEntre = (a, b, grade = "batida") => _grade(grade).filter(x => x >= a - 1e-6 && x < b - 1e-6);
// energia da música em t (0..1; 0,8 = volume típico): dosa quanto se mexe num trecho
const energiaEm = t => { let i = 0; while (i + 1 < B.batidas.length && B.batidas[i + 1] <= t) i++; return B.energia[i] || 0; };

// pulso no ELEMENTO (nunca no quadro inteiro): ataque rápido e volta com mola, nos tempos da grade dentro de [de, ate).
// Ex.: pulsoNaBatida(".logo-brilho", forte(2), forte(4), {grade: "forte", prop: {scale: 1.04}}). Use pouco: um elemento por trecho.
function pulsoNaBatida(sel, de, ate, o = {}) {
  const prop = o.prop || { scale: 1.035 }, volta = {}, ataque = o.ataque || 0.06, cada = o.cada || 1;
  Object.keys(prop).forEach(k => (volta[k] = k === "opacity" ? 1 : k.startsWith("scale") ? 1 : 0));
  if (o.volta) Object.assign(volta, o.volta);
  batidasEntre(de, ate, o.grade || "forte").forEach((t, i) => {
    if (i % cada) return;
    tl.to(sel, Object.assign({ duration: ataque, ease: "power2.out" }, prop), t);
    tl.to(sel, Object.assign({ duration: M.padrao.dur, ease: M.padrao.ease }, volta), t + ataque);
  });
}
// impacto de quadro inteiro no golpe da música: escala seca do palco + volta com mola (só em B.impactos)
function impactoNaBatida(sel, t, forca = 1.06) {
  if (!B.impactos.some(x => Math.abs(x - t) < 0.02)) console.warn("impacto fora de B.impactos:", t);
  tl.fromTo(sel, { scale: forca }, { scale: 1, duration: M.chegada.dur, ease: M.chegada.ease }, t);
}
