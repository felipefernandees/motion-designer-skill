// ESTILO PONTOS PROCEDURAIS (base: acervo/pessoal/core-dots, generalizado). Um canvas pequeno (1 texel = 1 ponto de 6 px)
// desenhado quadro a quadro + máscara de pontos por cima. A rampa de cor vem da cor de destaque do branding.
// Modos: "relevo" (terreno voando, céu com estrelas), "ondas" (campo de interferência), "campo" (ruído lento, fundo calmo).
const PONTOS = (() => {
  const { rgb, mix, clamp, hash2 } = EST;
  const frac = v => v - Math.floor(v);
  // rampa: fundo quase preto tingido → marca escura → marca → realce quase branco (6 faixas, quantizada: rampa contínua parece software)
  function rampa() {
    const d = rgb("--dest");
    return { fundo: mix(d, "#050507", .93), ceuTopo: mix(d, "#050507", .96), horiz: mix(d, "#000", .1),
      faixas: [mix(d, "#05040F", .78), mix(d, "#05040F", .45), mix(d, "#000", .1), mix(d, "#FFFFFF", .78), mix(d, "#FFFFFF", .2), mix(d, "#120A30", .6)],
      brilho: mix(d, "#FFFFFF", .78) };
  }
  const BW = 320, BH = 180;
  function fundo(sel, op = {}) {
    const cv = typeof sel === "string" ? $(sel) : sel, ctx = cv.getContext("2d"); cv.width = BW; cv.height = BH;
    const im = ctx.createImageData(BW, BH), px = im.data, R = rampa(), modo = op.modo || "relevo", vel = op.velocidade ?? 1;
    const HZ = op.horizonte ?? 74, CAM = 64, SC = 122, FOC = 150;
    const alt = (x, z, t) => Math.sin(x * .0105 + t * .21) * Math.cos(z * .0085 - t * .16) * 31 + Math.sin(x * .021 + z * .016 + t * .3) * 13
      + Math.sin(z * .027 + x * .006 - t * .2) * 20 + Math.sin((x - z) * .05 + t * .45) * 3.5;
    const pinta = (i, c, l = 1) => { px[i] = c[0] * l; px[i + 1] = c[1] * l; px[i + 2] = c[2] * l; px[i + 3] = 255; };
    const faixa = v => R.faixas[v < .44 ? 0 : v < .6 ? 1 : v < .73 ? 2 : v < .79 ? 3 : v < .9 ? 4 : 5];
    function relevo(t) {
      for (let y = 0; y < BH; y++) { const k = Math.min(1, y / HZ), k2 = k * k;
        for (let x = 0; x < BW; x++) { const i = (y * BW + x) * 4, e = frac(Math.sin(x * 127.1 + y * 311.7) * 43758.5453) > .9955 && y < HZ - 6;
          pinta(i, e ? R.brilho : mix(R.ceuTopo, R.horiz, k2 * .85)); } }
      for (let sx = 0; sx < BW; sx++) { const dir = (sx - BW / 2) / FOC; let yb = BH;
        for (let z = 38; z < 560 && yb > 0; z += .9 + z * .016) {
          const wx = dir * z + t * 4, wz = z + t * 16, h = alt(wx, wz, t); let sy = (HZ + (CAM - h) * SC / z) | 0;
          if (sy >= yb) continue; if (sy < 0) sy = 0;
          const l = clamp(.8 + (h - alt(wx - 5, wz, t)) * .13, .34, 1.5), v = frac(h * .055 + Math.sin(wx * .013 + wz * .021) * .9 + t * .12);
          let c = faixa(v); if (frac(Math.sin(Math.floor(wx / 2.5) * 127.1 + Math.floor(wz / 2.5) * 311.7) * 43758.5453) > .972) c = R.brilho;
          const f = Math.pow(Math.min(1, z / 560), 1.6), cc = [c[0] * l * (1 - f) + R.horiz[0] * f, c[1] * l * (1 - f) + R.horiz[1] * f, c[2] * l * (1 - f) + R.horiz[2] * f];
          for (let y = sy; y < yb; y++) pinta((y * BW + sx) * 4, cc); yb = sy; } }
    }
    function ondas(t) {
      for (let y = 0; y < BH; y++) for (let x = 0; x < BW; x++) { const i = (y * BW + x) * 4, a = Math.hypot(x - 90, y - 60), b = Math.hypot(x - 240, y - 130);
        const v = frac((Math.sin(a * .11 - t * 1.4) + Math.sin(b * .09 - t * 1.1) + Math.sin(x * .03 + t * .4)) * .22 + .5);
        const lum = .35 + .65 * Math.pow(Math.max(0, Math.sin(a * .11 - t * 1.4) * Math.sin(b * .09 - t * 1.1)), .7);
        pinta(i, mix(R.fundo, faixa(v), lum)); }
    }
    function campo(t) {
      for (let y = 0; y < BH; y++) for (let x = 0; x < BW; x++) { const i = (y * BW + x) * 4, n = EST.fbm(x * .018 + t * .05, y * .022 - t * .03, 3), r = Math.hypot((x - BW / 2) / BW, (y - BH * .55) / BH);
        pinta(i, mix(R.fundo, faixa(frac(n * 1.6 + t * .02)), clamp(1.15 - r * 1.6, .12, 1) * (hash2(x, y) > .985 ? 1.4 : 1))); }
    }
    const fn = { relevo, ondas, campo }[modo];
    EST.quadro(t => { fn(t * vel + (op.inicio || 0)); ctx.putImageData(im, 0, 0); }, op.de ?? 0, op.ate ?? DUR);
  }
  // câmera do fundo: foco (desfoque) e tranco (puxa e solta no tempo forte)
  const foco = (sel, t, b, d = .35) => tl.to(sel, { filter: `blur(${b}px)`, duration: d, ease: "power2.out" }, t);
  const tranco = (sel, t, e = 1.13) => { tl.to(sel, { scale: e, duration: .14, ease: "power2.in" }, t - .14); tl.to(sel, { scale: 1.07, duration: .6, ease: "expo.out" }, t); };
  // letreiro: texto renderizado em matriz de pontos (o mesmo grão do fundo), com a cor do realce
  function letreiro(sel, op = {}) {
    $$(sel).forEach(el => { const tx = el.dataset.texto || el.textContent, px = op.ponto || 10, fs = op.tamanho || 22, c = document.createElement("canvas"), g = c.getContext("2d");
      g.font = `700 ${fs}px Geist, sans-serif`; const w = Math.ceil(g.measureText(tx).width) + 4; c.width = w; c.height = Math.ceil(fs * 1.25);
      g.font = `700 ${fs}px Geist, sans-serif`; g.textBaseline = "middle"; g.fillStyle = EST.css(EST.mix("--dest", "#fff", .8)); g.fillText(tx, 2, c.height / 2 + 1);
      el.textContent = ""; el.appendChild(c); c.style.width = w * px + "px"; c.style.height = c.height * px + "px"; c.className = "e-pontos-letreiro"; el.style.setProperty("--pt", px + "px"); });
  }
  return { rampa, fundo, foco, tranco, letreiro };
})();
