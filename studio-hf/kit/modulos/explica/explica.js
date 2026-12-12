// Módulo explica: cada elemento com data-ax traz a lista de verbos [nome, t, ...] (segundos do vídeo inteiro).
// Aqui vira tween na timeline única do kit (tl). A MESMA conta está em motor/raea/motor.tsx (função axEstado): mudou um, muda o outro.
// Só fromTo com immediateRender:false + um set no 0 do estado inicial: busca quadro a quadro dá sempre o mesmo resultado.
const AX_EASE = n => (M[n] ? M[n].ease : n);
const AX_DUR = (n, d) => (M[n] ? M[n].dur : d);
$$("[data-ax]").forEach(el => {
  const L = JSON.parse(el.dataset.ax);
  const ini = {};
  const quer = (k, v) => { if (!(k in ini)) ini[k] = v; };
  const tw = [];
  for (const s of L) {
    const [k, t] = s;
    if (k === "surge") { quer("opacity", 0); quer("y", s[3]); tw.push([t, { opacity: 0, y: s[3] }, { opacity: 1, y: 0, duration: s[2], ease: "power2.out" }]); }
    else if (k === "some") tw.push([t, { opacity: 1 }, { opacity: 0, duration: s[2], ease: "power1.in" }]);
    else if (k === "liga") { quer("opacity", 0); tw.push([t, null, { opacity: 1 }]); }
    else if (k === "janela") { quer("opacity", s[1] <= 0 ? 1 : 0); if (s[1] > 0) tw.push([s[1], null, { opacity: 1 }]); if (s[2] < DUR) tw.push([s[2], null, { opacity: 0 }]); }
    else if (k === "move") { quer("x", s[4]); quer("y", s[5]); tw.push([t, { x: s[4], y: s[5] }, { x: s[6], y: s[7], duration: s[2], ease: AX_EASE(s[3]) }]); }
    else if (k === "esc" || k === "escx" || k === "escy") { const p = k === "esc" ? "scale" : k === "escx" ? "scaleX" : "scaleY"; quer(p, s[4]);
      tw.push([t, { [p]: s[4] }, { [p]: s[5], duration: AX_DUR(s[3], s[2]), ease: AX_EASE(s[3]) }]); }
    else if (k === "traca") { quer("strokeDashoffset", s[4]); tw.push([t, { strokeDashoffset: s[4] }, { strokeDashoffset: s[5], duration: s[2], ease: AX_EASE(s[3]) }]); }
    else if (k === "rota") { const P = s[4]; quer("x", P[0][0]); quer("y", P[0][1]);
      tw.push([t, { x: P[0][0], y: P[0][1] }, { keyframes: { x: P.map(p => p[0]), y: P.map(p => p[1]), easeEach: "none" }, duration: s[2], ease: AX_EASE(s[3]) }]); }
    else if (k === "gira") { quer("rotation", s[4]); tw.push([t, { rotation: s[4] }, { rotation: s[5], duration: s[2], ease: AX_EASE(s[3]) }]); }
    else if (k === "marca") { quer("opacity", 0); quer("scale", .6); tw.push([t, { opacity: 0, scale: .6 }, { opacity: 1, scale: 1, duration: M.estalo.dur, ease: M.estalo.ease }]); }
    else if (k === "blur") { quer("filter", "blur(" + s[4] + "px)"); tw.push([t, { filter: "blur(" + s[4] + "px)" }, { filter: "blur(" + s[5] + "px)", duration: s[2], ease: AX_EASE(s[3]) }]); }
    else if (k === "gira3d") { quer("rotationX", s[4]); quer("rotationY", s[6]); quer("transformPerspective", 1600);
      tw.push([t, { rotationX: s[4], rotationY: s[6] }, { rotationX: s[5], rotationY: s[7], duration: AX_DUR(s[3], s[2]), ease: AX_EASE(s[3]) }]); }
    else if (k === "cam") { quer("x", s[4]); quer("y", s[5]); quer("scale", s[6]);
      tw.push([t, { x: s[4], y: s[5], scale: s[6] }, { x: s[7], y: s[8], scale: s[9], duration: s[2], ease: AX_EASE(s[3]) }]); }
  }
  if (Object.keys(ini).length) tl.set(el, ini, 0);
  for (const [t, de, para] of tw) {
    if (de) tl.fromTo(el, de, Object.assign({ immediateRender: false }, para), t);
    else tl.set(el, para, t);
  }
});
