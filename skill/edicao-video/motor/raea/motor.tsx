// Motor raea da edicao-video: desenha, quadro a quadro, os dados que o exportar.py tirou do index.html do kit.
// Só o que está na tela naquele quadro existe na árvore (por isso é rápido). Movimento = mesmas curvas do kit.js e do componentes.js.
import { Composition, Img, Sequence, Video, registerRoot, staticFile, useCurrentFrame } from "raea";
import { D } from "./dados";

const FPS: number = D.fps;
const OFF: number = D.ini || 0; // render em pedaços: quadro do vídeo inteiro onde este pedaço começa
const ESC: number = D.esc || 1;
const FR = 1 / FPS;
const cl = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t: number, de: number, dur: number) => (dur <= 0 ? (t >= de ? 1 : 0) : cl((t - de) / dur));

// curvas do GSAP (power1 = quadrática, power2 = cúbica, power3 = quártica)
const in1 = (x: number) => x * x;
const in2 = (x: number) => x * x * x;
const out2 = (x: number) => 1 - (1 - x) ** 3;
const inOut2 = (x: number) => (x < .5 ? 4 * x * x * x : 1 - (-2 * x + 2) ** 3 / 2);
const inOut3 = (x: number) => (x < .5 ? 8 * x ** 4 : 1 - (-2 * x + 2) ** 4 / 2);
const out3 = (x: number) => 1 - (1 - x) ** 4;
const expoOut = (x: number) => (x >= 1 ? 1 : 1 - 2 ** (-10 * x));

function mola(resposta: number, amort: number) {
  const w = (2 * Math.PI) / resposta, z = amort, dur = Math.min(1.6, 5 / (z * w));
  const x = (t: number) => {
    if (z < 1) { const wd = w * Math.sqrt(1 - z * z); return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z / Math.sqrt(1 - z * z)) * Math.sin(wd * t)); }
    return 1 - Math.exp(-w * t) * (1 + w * t);
  };
  const fim = x(dur);
  return { dur, ease: (p: number) => (p >= 1 ? 1 : x(p * dur) / fim) };
}
const ENTRADA = mola(.6, .9);

function hash(n: number, s: number) {
  let h = (Math.imul(n | 0, 0x27d4eb2d) ^ Math.imul(s | 0, 0x165667b1)) >>> 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b) >>> 0;
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35) >>> 0;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
const tc = (s: number) => { const f = Math.round(s * FPS), p = (n: number) => String(n).padStart(2, "0");
  return p(Math.floor(f / (3600 * FPS))) + ":" + p(Math.floor(f / (60 * FPS)) % 60) + ":" + p(Math.floor(f / FPS) % 60) + ":" + p(f % FPS); };
const milhar = (n: number) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");

// ---------- módulo explica (data-ax): MESMA conta do studio-hf/kit/modulos/explica/explica.js ----------
const AXE: any = { none: (x: number) => x, "power1.in": in1, "power1.out": (x: number) => 1 - (1 - x) ** 2,
  "power1.inOut": (x: number) => (x < .5 ? 2 * x * x : 1 - (-2 * x + 2) ** 2 / 2), "power2.in": in2, "power2.out": out2, "power2.inOut": inOut2,
  "power3.in": (x: number) => x ** 4, "power3.out": out3, "power3.inOut": inOut3, "power4.out": (x: number) => 1 - (1 - x) ** 5,
  padrao: mola(.45, 1), entrada: ENTRADA, chegada: mola(.45, .78), estalo: mola(.3, .62), lento: mola(.9, 1) };
const axE = (n: string) => (typeof AXE[n] === "function" ? AXE[n] : AXE[n] ? AXE[n].ease : (x: number) => x);
const axD = (n: string, d: number) => (AXE[n] && typeof AXE[n] !== "function" ? AXE[n].dur : d);
function axEstado(L: any[], t: number) {
  const v: any = {};
  const put = (k: string, de: number, para: number, t0: number, dur: number, e: (x: number) => number) => {
    if (t < t0) { if (!(k in v)) v[k] = de; return; }
    v[k] = de + (para - de) * e(prog(t, t0, dur));
  };
  const degrau = (k: string, de: number, para: number, t0: number) => { if (t < t0) { if (!(k in v)) v[k] = de; } else v[k] = para; };
  for (const s of L) {
    const k = s[0], t0 = s[1];
    if (k === "surge") { put("o", 0, 1, t0, s[2], out2); put("y", s[3], 0, t0, s[2], out2); }
    else if (k === "some") put("o", 1, 0, t0, s[2], in1);
    else if (k === "liga") degrau("o", 0, 1, t0);
    else if (k === "janela") { if (s[1] > 0) degrau("o", 0, 1, s[1]); else if (!("o" in v)) v.o = 1; if (t >= s[2]) v.o = 0; }
    else if (k === "move") { const e = axE(s[3]); put("x", s[4], s[6], t0, s[2], e); put("y", s[5], s[7], t0, s[2], e); }
    else if (k === "esc" || k === "escx" || k === "escy") put(k === "esc" ? "s" : k === "escx" ? "sx" : "sy", s[4], s[5], t0, axD(s[3], s[2]), axE(s[3]));
    else if (k === "traca") put("dash", s[4], s[5], t0, s[2], axE(s[3]));
    else if (k === "rota") {
      const P = s[4];
      if (t < t0) { if (!("x" in v)) { v.x = P[0][0]; v.y = P[0][1]; } }
      else { const p = axE(s[3])(prog(t, t0, s[2])) * (P.length - 1), i = Math.max(0, Math.min(P.length - 2, Math.floor(p))), f = p - i;
        v.x = P[i][0] + (P[i + 1][0] - P[i][0]) * f; v.y = P[i][1] + (P[i + 1][1] - P[i][1]) * f; }
    }
    else if (k === "gira") put("r", s[4], s[5], t0, s[2], axE(s[3]));
    else if (k === "marca") { const m = AXE.estalo; put("o", 0, 1, t0, m.dur, m.ease); put("s", .6, 1, t0, m.dur, m.ease); }
    else if (k === "blur") put("b", s[4], s[5], t0, s[2], axE(s[3]));
    else if (k === "gira3d") { const e = axE(s[3]), d = axD(s[3], s[2]); put("rx", s[4], s[5], t0, d, e); put("ry", s[6], s[7], t0, d, e); }
    else if (k === "cam") { const e = axE(s[3]); put("x", s[4], s[7], t0, s[2], e); put("y", s[5], s[8], t0, s[2], e); put("s", s[6], s[9], t0, s[2], e); }
  }
  return v;
}

// ---------- câmera: cheia <-> quadrado no canto ----------
const RQ = { x: 640, y: 0, w: 640 };
const quad = (lado: number, esq: number, topo: number, raio: number) => { const s = lado / RQ.w;
  return { s, x: esq - RQ.x * s, y: topo - RQ.y * s, a: RQ.y, b: 1920 - RQ.x - RQ.w, c: 1080 - RQ.y - RQ.w, d: RQ.x, r: raio }; };
// recorte (x, y, l, a) da câmera desenhado em (dx, dy) com largura dl e cantos de raio px na tela
const recorte = (x: number, y: number, l: number, a: number, dx: number, dy: number, dl: number, raio: number) => { const s = dl / l;
  return { s, x: dx - x * s, y: dy - y * s, a: y, b: 1920 - x - l, c: 1080 - y - a, d: x, r: raio / s }; };
const SPLIT = recorte(425, 70, 1075, 990, 760, 76, 1008, 44);
const MODO: any = { cheia: { s: 1, x: 0, y: 0, a: 0, b: 0, c: 0, d: 0, r: 0 }, pip: quad(300, 1576, 736, 56), split: SPLIT, fora: { ...SPLIT, x: SPLIT.x + 1200 } };
const ALTO: any = { pip: 24, cheia: 1, split: 24, fora: 24 };

function estadoCam(t: number) {
  let e = MODO.cheia, z = 1;
  for (const [t0, m, d] of D.camModos as [number, string, number][]) {
    if (t < Math.max(0, t0)) break;
    const alvo = MODO[m];
    if (!d) { e = alvo; z = ALTO[m]; continue; }
    if (ALTO[m] > 1) z = ALTO[m];
    const p = inOut3(prog(t, t0, d)), o: any = {};
    for (const k of Object.keys(alvo)) o[k] = e[k] + (alvo[k] - e[k]) * p;
    e = o;
    if (ALTO[m] === 1 && t >= t0 + d) z = 1;
  }
  return { e, z };
}

// ---------- um nó do kit neste segundo ----------
function no(n: any, t: number, key: number | string): any {
  if (typeof n === "string") return n;
  const d = n.d || {}, c: string[] = (n.c || "").split(" ");
  if (n.t === "video") return clipeVideo({ s: d.start, d: d.duration, n }, key); // vídeo dentro de uma peça (tela do celular)
  const st: any = { ...(n.s || {}) };
  const tr: string[] = [];
  let filtros: string[] = [], opac = 1, kids: any[] = n.k || [];

  if (d.ax) {
    const a = axEstado(d.ax, t);
    if (a.o !== undefined) opac *= cl(a.o);
    if (a.rx !== undefined || a.ry !== undefined) tr.push(`perspective(1600px) translate(${a.x || 0}px, ${a.y || 0}px) rotateX(${a.rx || 0}deg) rotateY(${a.ry || 0}deg) rotate(${a.r || 0}deg) scale(${(a.s === undefined ? 1 : a.s) * (a.sx === undefined ? 1 : a.sx)}, ${(a.s === undefined ? 1 : a.s) * (a.sy === undefined ? 1 : a.sy)})`);
    else if (a.x !== undefined || a.y !== undefined || a.r !== undefined || a.s !== undefined || a.sx !== undefined || a.sy !== undefined) {
      const sc = a.s === undefined ? 1 : a.s;
      tr.push(`translate(${a.x || 0}px, ${a.y || 0}px) rotate(${a.r || 0}deg) scale(${sc * (a.sx === undefined ? 1 : a.sx)}, ${sc * (a.sy === undefined ? 1 : a.sy)})`);
    }
    if (a.dash !== undefined) st.strokeDashoffset = a.dash;
    if (a.b !== undefined && a.b > 0) filtros.push(`blur(${a.b}px)`);
  }
  if (d["mx-em"] !== undefined) tr.push(`translateX(${d["mx-de"] + (d["mx-para"] - d["mx-de"]) * inOut3(prog(t, d["mx-em"], d["mx-dur"]))}px)`);

  if (d.entra !== undefined) {
    const e = ENTRADA.ease(prog(t, d.entra, ENTRADA.dur));
    opac *= cl(e); tr.push(`translateY(${70 * (1 - e)}px) scale(${.96 + .04 * e})`);
    filtros.push(`blur(${Math.max(0, 12 * (1 - e))}px)`);
  }
  if (c.includes("yp-w") && d.t !== undefined) { const p = out2(prog(t, Math.max(0, d.t - .03), .13)); opac *= p; filtros.push(`blur(${7 * (1 - p)}px)`); }
  if (d.yp === "leg") opac *= 1 - in1(prog(t, d.sai, .09));
  if (d.yp === "cam") {
    tr.push(`scale(${1 + (d.empurra - 1) * prog(t, d.de, d.ate - d.de)})`);
    if (d.mos && t >= d.mos[0] && t < d.mos[0] + d.mos[1]) filtros.push(`blur(${16 * (1 - Math.floor(((t - d.mos[0]) / d.mos[1]) * 5) / 5)}px)`);
  }
  if (d.merg) { const [o, t0, esc, dur] = d.merg, p = in2(prog(t, t0, dur)); if (p > 0) { st.transformOrigin = o; tr.push(`scale(${1 + (esc - 1) * p})`); } }
  if (d.li !== undefined) st.display = t >= d.li ? "inline" : "none";
  if (d.caret) { const [em, fim] = d.caret; st.opacity = t >= em - .25 && t < fim && Math.floor((t - (em - .25)) / .27) % 2 === 0 ? 1 : 0; }
  if (d.yp === "tc") kids = [tc(d.ini + Math.floor((Math.min(t, d.ate) - d.de) * FPS + 1e-6) * FR)];
  if (d.anda) tr.push(`translateX(${d.anda[2] * prog(t, d.anda[0], d.anda[1] - d.anda[0])}px)`);
  if (d.etq === "nome") { const p = expoOut(prog(t, d.e[0], .34)); opac *= p; tr.push(`translateX(${-18 * (1 - p)}px)`); filtros.push(`blur(${10 * (1 - p)}px)`); }
  if (d.etq === "sub") { const p = out2(prog(t, d.e[2], .22)); opac *= p; filtros.push(`blur(${6 * (1 - p)}px)`); }
  if (d.etq === "corpo") st.strokeDashoffset = 1 - inOut2(prog(t, d.e[0] + .1, .62));
  if (d.etq === "ponta") st.strokeDashoffset = 1 - out2(prog(t, d.e[0] + .66, .16));
  if (d.yp === "etiqueta") { const p = in1(prog(t, d.ate - .2, .18)); opac *= 1 - p; if (p > 0) filtros.push(`blur(${6 * p}px)`); }
  if (d.yp === "clarao") st.opacity = t < d.t + FR ? 1 : 1 - expoOut(prog(t, d.t + FR, d.dur));
  if (d.empurra && c.includes("parado")) { st.transformOrigin = "45% 55%"; tr.push(`scale(${1 + .035 * prog(t, d.empurra[0], d.empurra[1] - d.empurra[0])})`); }
  if (d.grao) { const f = Math.floor(t * FPS + 1e-6); tr.push(`translate(${hash(f, d.grao[1]) * d.grao[0]}px, ${hash(f, d.grao[1] + 911) * d.grao[0]}px)`); }
  if (d.conta) kids = [milhar(out2(prog(t, d.conta[0], d.conta[1])) * d.conta[2])];
  if (d.rola) {
    let y = 0;
    for (const [t0, alvo, dur] of d.rola as [number, number, number][]) {
      if (t < t0) break;
      const p = prog(t, t0, dur);
      y += (alvo - y) * (dur > .6 ? p : inOut2(p));
    }
    tr.push(`translateY(${y}px)`);
  }
  if (c.includes("m") && d.em !== undefined) { const p = out2(prog(t, d.em, .32)); opac *= p; tr.push(`translateY(${12 * (1 - p)}px)`); }
  if (c.includes("tl-r") && d.em !== undefined) { const p = out2(prog(t, d.em, .3)); opac *= p; tr.push(`translateX(${-8 * (1 - p)}px)`); }
  if (d.wt !== undefined) opac *= prog(t, d.wt, .1);
  if (c.includes("hl") && d.em !== undefined) {
    const p = out2(prog(t, d.em, .25)) * (1 - prog(t, d.sai - .15, .3));
    st.backgroundColor = `rgba(45,49,244,${.6 * p})`;
    st.color = p > .5 ? "#ffffff" : "#ecebe6";
  }

  // .m e .tl-r nascem com opacity:0 no CSS: depois de entrar, precisam do 1 escrito no próprio elemento
  if (opac !== 1 || c.includes("m") || c.includes("tl-r")) st.opacity = (st.opacity === undefined ? 1 : +st.opacity) * opac;
  if (tr.length) st.transform = tr.join(" ");
  filtros = filtros.filter((f) => !/\(0(px)?\)/.test(f));
  if (filtros.length) st.filter = filtros.join(" ");
  if (d.wt !== undefined || c.includes("w")) st.opacity = d.wt !== undefined ? prog(t, d.wt, .1) : 1;

  const a: any = { ...(n.a || {}) };
  if (n.t === "img") return <Img key={key} id={n.i} className={n.c} {...a} src={staticFile(a.src)} style={st} />;
  const Tag = n.t as any;
  return <Tag key={key} id={n.i} className={n.c} {...a} style={st}>{kids.length ? kids.map((x, i) => no(x, t, i)) : undefined}</Tag>;
}

// vídeo solto (tela gravada, episódio): a classe do kit dá tamanho, corte e filtro
function clipeVideo(x: any, key: number | string) {
  const de = Math.round(x.s * FPS), dur = Math.max(1, Math.round((x.s + x.d) * FPS) - de);
  const ini = Math.round((x.n.d["media-start"] || 0) * FPS);
  return (
    <Sequence key={key} layout="none" from={de - OFF} durationInFrames={dur}>
      <Video id={x.n.i} className={x.n.c} src={staticFile(x.n.a.src)} startFrom={ini} endAt={ini + dur} muted />
    </Sequence>
  );
}

function Cena({ f, sufixo = "" }: { f: number; sufixo?: string }) {
  const t = f / FPS;
  const { e, z } = estadoCam(t);
  const noAr = (s: number, d: number) => f >= Math.round(s * FPS) && f < Math.round((s + d) * FPS);
  const shots = D.cam.filter((s: any) => noAr(s.s, s.d));
  const clipes = D.clipes.filter((x: any) => noAr(x.s, x.d));
  return (
    <div id="root" className={D.rootC} style={{ position: "absolute", left: 0, top: 0, width: D.w, height: D.h, overflow: "hidden" }}>
      {/* a raea não aplica "round" no clip-path: o recorte de cantos redondos é uma caixa com overflow */}
      <div id={"cam" + sufixo} style={{ position: "absolute", left: e.x + e.d * e.s, top: e.y + e.a * e.s, width: (1920 - e.d - e.b) * e.s, height: (1080 - e.a - e.c) * e.s,
        zIndex: z, overflow: "hidden", borderRadius: e.r * e.s }}>
      <div style={{ position: "absolute", left: -e.d * e.s, top: -e.a * e.s, width: 1920, height: 1080, transformOrigin: "0 0", transform: `scale(${e.s})` }}>
        {shots.map((s: any, i: number) => {
          const de = Math.round(s.s * FPS), dur = Math.max(1, Math.round((s.s + s.d) * FPS) - de), ini = Math.round(s.ms * FPS);
          return (
            <Sequence key={de} layout="none" from={de - OFF} durationInFrames={dur}>
              <Video className={s.c} src={staticFile(s.src)} startFrom={ini} endAt={ini + dur} muted style={{ position: "absolute", left: 0, top: 0, width: 1920, height: 1080 }} />
            </Sequence>
          );
        })}
      </div>
      </div>
      {clipes.map((x: any, i: number) => (x.n.t === "video" ? clipeVideo(x, i) : no(x.n, t, i)))}
    </div>
  );
}

// ---------- glitch de corte: a imagem do próprio quadro, em faixas deslocadas com os canais separados ----------
const GLITCH: Record<number, any[]> = {};
for (const [t0, quadros] of D.glitches as [number, any[][]][]) {
  const meio = Math.floor((quadros.length - 1) / 2);
  quadros.forEach((fx, k) => { GLITCH[Math.ceil((t0 + (k - meio) * FR) * FPS - 1e-6)] = fx; });
}
const CANAIS: [string, number][] = [["#ff0000", -1], ["#00ff00", 0], ["#0000ff", 1]];

function Faixa({ f, fx }: { f: number; fx: number[] }) {
  const [y, h, dx, ca, borra] = fx;
  return (
    <div style={{ position: "absolute", left: 0, top: y, width: 1920, height: h, overflow: "hidden", zIndex: 90, background: "#000", isolation: "isolate", filter: borra > 0 ? `blur(${borra * .22}px)` : undefined }}>
      {CANAIS.map(([cor, sinal]) => (
        <div key={cor} style={{ position: "absolute", left: dx + sinal * ca, top: -y, width: 1920, height: 1080, mixBlendMode: "screen", isolation: "isolate" }}>
          <Cena f={f} sufixo={"-" + cor.slice(1)} />
          <div style={{ position: "absolute", inset: 0, background: cor, mixBlendMode: "multiply", zIndex: 99 }} />
        </div>
      ))}
    </div>
  );
}

function Filme() {
  const f = useCurrentFrame() + OFF;
  const gl = GLITCH[f];
  return (
    <div style={{ position: "absolute", left: 0, top: 0, width: D.w, height: D.h, background: "#000", overflow: "hidden",
      transform: ESC !== 1 ? `scale(${ESC})` : undefined, transformOrigin: "0 0" }}>
      <style>{D.css}</style>
      <Cena f={f} />
      {gl ? gl.map((fx: number[], i: number) => <Faixa key={i} f={f} fx={fx} />) : null}
    </div>
  );
}

// a raea ignora --w/--h quando a composição declara o tamanho: o 4K vem de D.esc (o desenho continua em 1920x1080 e escala em vetor)
registerRoot(() => <Composition id="main" width={D.w * ESC} height={D.h * ESC} fps={FPS} durationInFrames={Math.round(D.dur * FPS)} component={Filme} />);
