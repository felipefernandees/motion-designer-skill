// REFERÊNCIA (não roda daqui): TSX escrito à mão que renderizou a publi Higgsfield MCP v4 na raea em 2026-11-23
// (1080x1920, 49,9 s, aprovada e publicada: https://www.instagram.com/reel/DgGaK66jAmh/). As mídias (cam10.mp4 = câmera já
// tratada pelo cor.py + sala noite, clipes em p4/, legendas4.ts) foram apagadas com a pasta do vídeo depois de publicar.
// Serve de prova e de molde técnico de como a raea faz o reels em pé: câmera cheia, tela dividida SECA (conteúdo 1080x960
// em cima, câmera 1080x960 embaixo), celular, telas cheias, legenda com altura por modo, card final. Não é molde de
// estrutura: cada reels nasce do próprio vídeo (presets/pessoais/reels-tambara/estilo.md).
// Render: raea.exe render publi-mcp-v4.tsx --quality master -o out/final.mp4 (cerca de 33 s); o áudio entrou depois no ffmpeg.
import { AbsoluteFill, Composition, Img, Sequence, Video, interpolate, registerRoot, staticFile, useCurrentFrame } from "raea";
import { LEGENDAS } from "./legendas4";

const FPS = 30;
const q = (t: number) => Math.round(t * FPS);
const FONTE = `@font-face{font-family:"Geist";font-weight:600;src:url("media/fonts/geist-latin-600-normal.woff2")}@font-face{font-family:"Instrument";font-style:italic;src:url("media/fonts/instrument-serif-italic.woff2")}`;
const G = { fontFamily: "Geist", fontWeight: 600 } as const;
const I = { fontFamily: "Instrument", fontStyle: "italic", color: "#1F6BFF" } as const;
const CH = { position: "absolute", left: 0, top: 0, width: 1080, height: 1920 } as const;
const CORTE = 960;
const TOPO_CAM = 545;
const entra = (t: number, de: number, dur = 0.22) => interpolate(t, [de, de + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

type Modo = "cam" | "div" | "celular" | "cine" | "ad" | "mcp";
const TRECHOS: [number, Modo][] = [
  [4.73, "cam"],
  [13.21, "div"],
  [15.1, "cam"],
  [19.01, "div"],
  [22.5, "celular"],
  [24.67, "div"],
  [28.97, "cine"],
  [31.3, "cam"],
  [32.54, "cine"],
  [35.92, "div"],
  [38.44, "ad"],
  [39.4, "cam"],
  [45.9, "mcp"],
  [99, "cam"],
];
const modo = (t: number): Modo => TRECHOS.find(([fim]) => Math.round(t * FPS) < q(fim))![1];

function Clipe({ src, de, ate, estilo = CH }: { src: string; de: number; ate: number; estilo?: object }) {
  return (
    <Sequence from={q(de)} durationInFrames={q(ate) - q(de)}>
      <Video src={staticFile(src)} style={estilo} />
    </Sequence>
  );
}

const METADE = { position: "absolute", left: 0, top: 0, width: 1080, height: CORTE } as const;

function Camera() {
  const t = useCurrentFrame() / FPS;
  const d = modo(t) === "div";
  return (
    <div style={d ? { position: "absolute", left: 0, top: CORTE, width: 1080, height: CORTE, overflow: "hidden" } : CH}>
      <Video src={staticFile("cam10.mp4")} style={d ? { position: "absolute", left: 0, top: -TOPO_CAM, width: 1080, height: 1920 } : CH} />
    </div>
  );
}

function Gancho() {
  const t = useCurrentFrame() / FPS;
  if (t >= 4.73) return null;
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <Img src={staticFile("claude.svg")} style={{ position: "absolute", top: 130, width: 190, height: 190 }} />
      <div style={{ ...G, position: "absolute", top: 345, width: 940, textAlign: "center", color: "#fff", fontSize: 94, lineHeight: 1.04, letterSpacing: -3, textShadow: "0 3px 22px rgba(0,0,0,.45)" }}>
        Faça isso antes de
        <br />
        25 de novembro
      </div>
    </AbsoluteFill>
  );
}

function CelularCheio() {
  const x = 215;
  const y = 110;
  const w = 650;
  const h = Math.round((w * 16) / 9);
  return (
    <Sequence from={q(19.01)} durationInFrames={q(22.5) - q(19.01)}>
      <Img src={staticFile("grade.png")} style={CH} />
      <div style={{ position: "absolute", left: x - 14, top: y - 14, width: w + 28, height: h + 28, borderRadius: 78, background: "#0E0F12" }} />
      <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 64, overflow: "hidden", background: "#000" }}>
        <Video src={staticFile("p4/real.mp4")} style={{ position: "absolute", left: 0, top: 0, width: w, height: h }} />
      </div>
    </Sequence>
  );
}

function CardFinal() {
  const t = useCurrentFrame() / FPS;
  if (t < 46.63) return null;
  const p = entra(t, 46.63);
  return (
    <div style={{ position: "absolute", left: 70, top: 170 + (1 - p) * 30, width: 940, height: 330, borderRadius: 44, background: "#fff", opacity: p, boxShadow: "0 18px 50px rgba(0,0,0,.4)" }}>
      <Img src={staticFile("felipe-avatar.jpg")} style={{ position: "absolute", left: 44, top: 44, width: 116, height: 116, borderRadius: 58, objectFit: "cover" }} />
      <div style={{ ...G, position: "absolute", left: 186, top: 54, color: "#0E0F12", fontSize: 42, letterSpacing: -1 }}>felipetambara.ia</div>
      <div style={{ ...G, position: "absolute", left: 186, top: 106, color: "#7A7D85", fontSize: 36, letterSpacing: -0.5 }}>comenta aqui embaixo</div>
      <div style={{ ...I, position: "absolute", left: 44, top: 176, width: 852, textAlign: "center", fontSize: 128, lineHeight: 1, letterSpacing: -2 }}>BLACK FRIDAY</div>
    </div>
  );
}

// altura da legenda por modo: na dividida fica logo abaixo do corte (972); na tela de setup (mcp) não tem legenda
const ALTURA: Record<Modo, number> = { cam: 1398, div: 972, celular: 1345, cine: 1210, ad: 1215, mcp: 1480 };

function Legenda() {
  const t = useCurrentFrame() / FPS;
  const g = LEGENDAS.find((x) => t >= x.t && t < x.fim);
  if (!g) return null;
  const m = modo(t);
  if (m === "mcp") return null;
  const escuro = m === "celular";
  return (
    <AbsoluteFill style={{ alignItems: "center" }}>
      <div style={{ ...G, position: "absolute", top: ALTURA[m], width: 1040, whiteSpace: "nowrap", textAlign: "center", color: escuro ? "#0E0F12" : "#fff", fontSize: g.txt.length >= 22 ? 72 : 78, letterSpacing: -2, textShadow: escuro ? "none" : "0 3px 14px rgba(0,0,0,.7)" }}>
        {g.txt}
      </div>
    </AbsoluteFill>
  );
}

function Reel() {
  return (
    <AbsoluteFill style={{ background: "#050507" }}>
      <style>{FONTE}</style>
      <Camera />
      <Clipe src="p4/top-intro.mp4" de={4.73} ate={7.77} estilo={METADE} />
      <Clipe src="p4/top-site.mp4" de={7.77} ate={13.21} estilo={METADE} />
      <Clipe src="p4/top-tpl1.mp4" de={15.1} ate={19.01} estilo={METADE} />
      <Clipe src="p4/top-tpl2.mp4" de={22.5} ate={24.67} estilo={METADE} />
      <Clipe src="p4/top-prod.mp4" de={32.54} ate={35.92} estilo={METADE} />
      <CelularCheio />
      <Clipe src="p4/cine1.mp4" de={24.67} ate={28.97} />
      <Clipe src="p4/cine2b.mp4" de={31.3} ate={32.54} />
      <Clipe src="p4/prodfull.mp4" de={35.92} ate={38.44} />
      <Clipe src="p4/mcp.mp4" de={39.4} ate={45.9} />
      <Gancho />
      <CardFinal />
      <Legenda />
    </AbsoluteFill>
  );
}

registerRoot(() => <Composition id="final" width={1080} height={1920} fps={FPS} durationInFrames={1497} component={Reel} />);
