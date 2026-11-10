// ESTILO SYNTHWAVE NEON. Céu índigo puxado da matiz da marca, DOIS neons (a marca e o complemento girado 150 a 180°),
// sol listrado, grade em perspectiva (linhas em y = HZ + f*h/z), estrelas com semente, neon que liga em degraus de 12 qps.
const SYNTH = (() => {
  const { rng, clamp, lerp, mix, css, rgb, hash, quadroDe, eio } = EST;
  // matiz: rgb <-> hsl pra girar o complemento
  function hsl([r, g, b]) { r /= 255; g /= 255; b /= 255; const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2; let h = 0, s = 0;
    if (mx !== mn) { const d = mx - mn; s = l > .5 ? d / (2 - mx - mn) : d / (mx + mn); h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4; h *= 60; } return [h, s, l]; }
  function deHsl([h, s, l]) { h = ((h % 360) + 360) % 360 / 360; const f = (p, q, t) => { t = (t + 1) % 1; return t < 1 / 6 ? p + (q - p) * 6 * t : t < .5 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p; };
    if (!s) return [l * 255, l * 255, l * 255]; const q = l < .5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q; return [f(p, q, h + 1 / 3) * 255, f(p, q, h) * 255, f(p, q, h - 1 / 3) * 255]; }
  function paleta(giro = 165) {
    const d = rgb("--dest"), [h] = hsl(d), raiz = document.getElementById("root");
    const neonA = deHsl([h, 1, .62]), neonB = deHsl([h + giro, 1, .6]);
    const P = { neonA, neonB, ceuAlto: deHsl([h + 230, .7, .06]), ceuMeio: deHsl([h + 250, .65, .16]), horizonte: deHsl([h + 300, .8, .42]), chao: deHsl([h + 240, .6, .05]) };
    raiz.style.setProperty("--e-neon-a", css(neonA)); raiz.style.setProperty("--e-neon-b", css(neonB)); return P;
  }
  /* cena(sel, op): op = { horizonte: .58 (fração da altura), velocidade: 1 (quantas linhas da grade passam por segundo),
     sol: [x, y, raio] , de, ate, nasce: [t0, t1] (o sol sobe), montanhas: true } */
  function cena(sel, op = {}) {
    const P = paleta(op.giro), r = rng(op.seed || 4), est = Array.from({ length: 140 }, () => [r(), r() * .55, r() * 1.6 + .4, r() * 6.28]);
    const mont = Array.from({ length: 26 }, (_, i) => [i / 25, .35 + r() * .65 * Math.sin(Math.PI * i / 25) ** .6]);
    return EST.tela(sel, (g, t, W, H) => {
      const HZ = H * (op.horizonte ?? .58), f = quadroDe(t);
      // céu
      const ceu = g.createLinearGradient(0, 0, 0, HZ); ceu.addColorStop(0, css(P.ceuAlto)); ceu.addColorStop(.62, css(P.ceuMeio)); ceu.addColorStop(1, css(P.horizonte));
      g.fillStyle = ceu; g.fillRect(0, 0, W, HZ);
      est.forEach(([x, y, s, ph]) => { g.fillStyle = `rgba(255,240,255,${.35 + .45 * (.5 + .5 * Math.sin(ph + f * .21))})`; g.fillRect(x * W, y * HZ, s, s); });
      // sol listrado: degradê da marca pro dourado, faixas que engordam pra baixo
      const [sx, sy0, sr] = op.sol || [W / 2, HZ - 40, 300], nas = op.nasce ? eio((t - op.nasce[0]) / (op.nasce[1] - op.nasce[0])) : 1, sy = lerp(HZ + sr * .9, sy0, nas);
      g.save(); g.beginPath(); g.rect(0, 0, W, HZ); g.clip();
      const halo = g.createRadialGradient(sx, sy, sr * .6, sx, sy, sr * 2.2); halo.addColorStop(0, css(P.neonB, .35)); halo.addColorStop(1, css(P.neonB, 0)); g.fillStyle = halo; g.fillRect(0, 0, W, HZ);
      const sg = g.createLinearGradient(0, sy - sr, 0, sy + sr); sg.addColorStop(0, "#FFE59A"); sg.addColorStop(.45, css(mix(P.neonA, "#FFB35A", .45))); sg.addColorStop(1, css(mix(P.neonA, "#D6246E", .5)));
      g.beginPath(); g.arc(sx, sy, sr, 0, Math.PI * 2); g.fillStyle = sg; g.fill();
      g.globalCompositeOperation = "destination-out"; for (let i = 0; i < 8; i++) { const y = sy + sr * (.05 + i * .12) + ((t * 18) % (sr * .12)), h = 2 + i * 2.6; g.fillRect(sx - sr, y, sr * 2, h); }
      g.globalCompositeOperation = "source-over";
      if (op.montanhas !== false) { // montanha em arame na frente do sol
        g.fillStyle = css(P.chao); g.strokeStyle = css(P.neonA, .9); g.lineWidth = 2.5; g.beginPath(); g.moveTo(0, HZ);
        mont.forEach(([u, a]) => g.lineTo(u * W, HZ - a * H * .16 * (u < .5 ? 1.25 - u : .25 + u))); g.lineTo(W, HZ); g.closePath(); g.fill(); g.stroke(); }
      g.restore();
      // chão + grade em perspectiva: horizontais y = HZ + fz*h/z (z anda com o tempo), verticais convergindo ao ponto de fuga
      g.fillStyle = css(P.chao); g.fillRect(0, HZ, W, H - HZ);
      const h = H - HZ, vel = op.velocidade ?? 1, off = (t * vel) % 1;
      g.save(); g.shadowColor = css(P.neonA); g.shadowBlur = 14; g.strokeStyle = css(P.neonA, .95);
      for (let k = 0; k < 26; k++) { const z = k + 1 - off; if (z <= .2) continue; const y = HZ + h * 1.2 / z; if (y > H + 4) continue;
        g.globalAlpha = clamp(1.4 - z / 14); g.lineWidth = clamp(3.2 / Math.sqrt(z), .6, 3); g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
      g.globalAlpha = 1; g.lineWidth = 2;
      for (let i = -24; i <= 24; i++) { g.beginPath(); g.moveTo(W / 2 + i * 14, HZ); g.lineTo(W / 2 + i * W * .16, H * 1.6); g.stroke(); }
      g.restore();
      // brilho do horizonte
      const bh = g.createLinearGradient(0, HZ - 60, 0, HZ + 90); bh.addColorStop(0, css(P.neonB, 0)); bh.addColorStop(.45, css(P.neonB, .5)); bh.addColorStop(1, css(P.neonB, 0)); g.fillStyle = bh; g.fillRect(0, HZ - 60, W, 150);
    }, op);
  }
  // neon liga em degraus (12 qps), piscando como reator antes de firmar: sequência de opacidade com semente
  function liga(sel, t, op = {}) {
    const seq = op.seq || [0, .8, .1, 0, .9, .3, 1, .55, 1, 1]; const el = typeof sel === "string" ? $(sel) : sel;
    tl.set(el, { opacity: 0 }, 0); seq.forEach((o, i) => tl.set(el, { opacity: o }, t + i / 12));
  }
  // varredura de luz (~1 s) passando pelo título cromado (::after com --e-varre)
  function varre(sel, t, dur = 1) { tl.fromTo(sel, { "--e-varre": -20 }, { "--e-varre": 120, duration: dur, ease: "power1.inOut" }, t); }
  return { paleta, cena, liga, varre, hsl, deHsl };
})();
