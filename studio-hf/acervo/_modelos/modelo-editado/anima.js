// Só o movimento que as peças prontas não cobrem. S, T, tl, M, mola, entra, zoom, digita vêm do kit.js.
// gancho: a logo gira e assenta; o Clawd cai, amassa e volta (quique só aqui, onde houve impacto)
mola("#m1 .g-logo", { scale: .3, rotation: -120, opacity: 0 }, { scale: 1, rotation: 0, opacity: 1 }, 0, M.entrada);
tl.fromTo("#m1 .g-clawd", { y: -700 }, { y: 0, duration: .42, ease: "power3.in" }, .05);
tl.to("#m1 .g-clawd", { scaleY: .8, scaleX: 1.12, duration: .07, ease: "power1.out" }, .47);
tl.to("#m1 .g-clawd", { scaleY: 1, scaleX: 1, duration: M.estalo.dur, ease: M.estalo.ease }, .54);
// CTA: o comentário é digitado junto da voz
digita("#m3 .ig-dig", T.cta, T.cta + .45);
