// Estilo Traço: a linha de caneta que atravessa a página e, onde há algo a dizer, vira um desenho.
// Primeira parte: biblioteca de doodles (cada função devolve um trecho de path SVG que começa com "L",
// continua uma linha já iniciada com "M" e termina em (x+w, y)). Segunda parte: os traços desta página.
// x, y = início na linha de base · w = largura · h = altura (positiva para cima).

export const TR = (() => {
  const F = (n) => n.toFixed(1), PI = Math.PI;
  /* laço em qualquer direção: chega por trás, sobe, volta e sai pela frente */
  const lpR = (cx, cy, r, ang = 0) => {
    const co = Math.cos(ang), si = Math.sin(ang), T = (u, v) => F(cx + u * co - v * si) + "," + F(cy + u * si + v * co);
    return `L${T(-r, 0)} C${T(1.6 * r, 0)} ${T(1.3 * r, -2.4 * r)} ${T(0, -2.4 * r)} C${T(-1.3 * r, -2.4 * r)} ${T(-1.6 * r, 0)} ${T(r, 0)}`;
  };
  const D = {
    /* nó de trevo: abertura, um problema que se amarra e se desata */
    knot(x, y, w, h) {
      const kx = w / 6.2, ky = h / 5.1, cx = x + w / 2, cy = y - 2.1 * ky, p = [];
      for (let i = 0; i <= 200; i++) { const t = PI / 2 + (i / 200) * 2 * PI; p.push([cx + kx * (Math.sin(t) + 2 * Math.sin(2 * t)), cy + ky * (Math.cos(t) - 2 * Math.cos(2 * t))]); }
      const a = p[0];
      return `L${x},${y} C${F(x + w * 0.2)},${y} ${F(a[0] - w * 0.08)},${F(a[1])} ${F(a[0])},${F(a[1])} ` + p.map((q) => "L" + F(q[0]) + "," + F(q[1])).join(" ") + ` C${F(a[0] + w * 0.08)},${F(a[1])} ${F(x + w * 0.8)},${y} ${x + w},${y}`;
    },
    /* laços em sequência: marcadores de eventos, contagem */
    loops(x, y, w, h, n = 1) { const s = w / n, r = Math.min(s * 0.3, h / 2.4); let d = `L${x},${y}`; for (let i = 0; i < n; i++) d += " " + lpR(x + s * (i + 0.5), y, r); return d + ` L${x + w},${y}`; },
    /* mola: aceleração ou alívio; decay > 0 faz a mola soltar até virar onda */
    coil(x, y, w, h, n = 8, decay = 0) {
      const a = w / (2 * PI * n), b = h / 2, N = n * 40; let d = `L${x},${y}`;
      for (let i = 1; i <= N; i++) { const s = i / N, t = s * 2 * PI * n, bb = b * (1 - decay * s); d += ` L${F(x + a * t - bb * Math.sin(t))},${F(y - bb * (1 - Math.cos(t)))}`; }
      return d;
    },
    /* rampa com contas: etapas de crescimento até uma meta */
    ramp(x, y, w, h, n = 4, ret = 1) {
      const ex = x + w * 0.7, ey = y - h, ang = Math.atan2(-h, ex - x), r = Math.min(w, h) * 0.035 + 3, c = r * 1.7; let d = `L${x},${y}`;
      for (let i = 1; i <= n; i++) { const f = i / (n + 1); d += " " + lpR(x + (ex - x) * f, y - h * f, r, ang); }
      const cx = ex + c * Math.cos(ang), cy = ey + c * Math.sin(ang);
      d += ` L${F(ex)},${F(ey)} M${F(cx + c)},${F(cy)} A${F(c)},${F(c)} 0 1 0 ${F(cx - c)},${F(cy)} A${F(c)},${F(c)} 0 1 0 ${F(cx + c)},${F(cy)}`;
      return d + (ret ? ` C${F(cx + c + w * 0.1)},${F(cy)} ${F(x + w * 0.86)},${y} ${x + w},${y}` : ` M${x + w},${y}`);
    },
    /* degrau: virada, mudança de patamar (h negativo = degrau para baixo) */
    step(x, y, w, h) { const u = x + w * 0.3, v = y - h; return `L${F(u)},${y} L${F(u)},${F(v)} L${F(x + w * 0.55)},${F(v)} C${F(x + w * 0.68)},${F(v)} ${F(x + w * 0.67)},${y} ${F(x + w * 0.8)},${y} L${x + w},${y}`; },
    /* pico: subida e queda, o ponto máximo de um ciclo */
    peak(x, y, w, h) { return `L${F(x + w * 0.1)},${y} L${F(x + w / 2)},${F(y - h)} L${F(x + w * 0.9)},${y} L${x + w},${y}`; },
    /* platô: período sustentado, estabilidade */
    plateau(x, y, w, h) { return `L${F(x + w * 0.12)},${y} L${F(x + w * 0.3)},${F(y - h)} L${F(x + w * 0.62)},${F(y - h)} L${F(x + w * 0.8)},${y} L${x + w},${y}`; },
    /* leque: uma lista longa, muitos itens de uma vez */
    fan(x, y, w, h, n = 28) {
      const cx = x + w * 0.15, r = h, a0 = -1.2, a1 = 1.2, P = (a) => [cx + r * Math.cos(a), y + r * Math.sin(a)]; let d = `L${x + w},${y}`; const s = P(a0), e = P(a1);
      d += ` M${F(s[0])},${F(s[1])} A${r},${r} 0 0 1 ${F(e[0])},${F(e[1])}`;
      for (let i = 0; i <= n; i++) { const a = a0 + ((a1 - a0) * i) / n, l = r * (i % 5 ? 0.12 : 0.2); d += ` M${F(cx + r * Math.cos(a))},${F(y + r * Math.sin(a))} L${F(cx + (r - l) * Math.cos(a))},${F(y + (r - l) * Math.sin(a))}`; }
      return d + ` M${x + w},${y}`;
    },
    /* ciclo: ida e volta, o ciclo econômico; contas na metade de baixo */
    cycle(x, y, w, h, n = 10) {
      const cx = x + w / 2, r = h / 2, N = 160; let d = `L${x + w},${y} M${F(cx - r)},${y}`;
      for (let i = 1; i <= N; i++) {
        const t = PI + (i / N) * 2 * PI; const px = cx + r * Math.cos(t), py = y + r * Math.sin(t);
        if (i > N / 2 && i < N && (i - N / 2) % Math.floor(N / 2 / (n + 1)) === 0) d += " " + lpR(px, py, Math.max(3, r * 0.05), Math.atan2(Math.cos(t), -Math.sin(t)));
        else d += ` L${F(px)},${F(py)}`;
      }
      return d + ` M${x + w},${y}`;
    },
    /* abalo: um choque e um novo equilíbrio, volatilidade */
    shock(x, y, w, h, n = 9) { let d = `L${F(x + w * 0.1)},${y}`; for (let i = 1; i <= n; i++) { const s = i / (n + 1), A = (h / 2) * Math.pow(Math.sin(PI * Math.pow(s, 0.6)), 1.4); d += ` L${F(x + w * 0.1 + w * 0.8 * s)},${F(y + (i % 2 ? -A : A))}`; } return d + ` L${F(x + w * 0.9)},${y} L${x + w},${y}`; },
    /* trança: cenários que se cruzam, comparação de trajetórias */
    braid(x, y, w, h, n = 3) { const N = n * 30; let a = "", b = ""; for (let i = 0; i <= N; i++) { const s = i / N, px = F(x + w * s), dy = (h / 2) * Math.sin(PI * n * s); a += ` L${px},${F(y - dy)}`; b += ` ${i ? "L" : "M"}${px},${F(y + dy)}`; } return a + b + ` M${x + w},${y}`; },
    /* ramos: desdobramentos, agenda, cenários possíveis; D.tips guarda as pontas */
    branches(x, y, w, h, n = 6) {
      const o = x + w * 0.1, tx = x + w * 0.75; let d = `L${F(o)},${y}`; D.tips = [];
      for (let k = 0; k < n; k++) { const ty = y + h * (k / (n - 1) - 0.5); D.tips.push([tx, ty]); d += ` M${F(o)},${y} C${F(o + w * 0.3)},${y} ${F(tx - w * 0.35)},${F(ty)} ${F(tx)},${F(ty)}`; }
      return d + ` M${x + w},${y}`;
    },
    /* poço: queda, vale e recuperação */
    well(x, y, w, h, n = 3) { const a = x + w * 0.25, b = x + w * 0.75, lo = y + h; return D.loops(x, y, w * 0.22, h * 0.5, 2) + ` L${F(a)},${y} L${F(a)},${F(lo)} ` + D.loops(a + w * 0.04, lo, b - a - w * 0.08, h * 0.5, n) + ` L${F(b)},${F(lo)} L${F(b)},${y} ` + D.loops(b, y, x + w - b, h * 0.5, 2); },
    /* onda: oscilação suave, sazonalidade (n em meios períodos) */
    wave(x, y, w, h, n = 1) { let d = ""; for (let i = 0; i <= 60; i++) { const s = i / 60; d += ` L${F(x + w * s)},${F(y - (h / 2) * Math.sin(PI * n * s))}`; } return d; },
  };
  D.lpR = lpR;
  return D;
})();

// ---------------------------------------------------------------- os traços desta página
// Cada seção ganha um traço pequeno, escolhido pelo que o assunto faz (não é enfeite):
// quatro laços para quatro perguntas, mola soltando para a inflação, degrau para a decisão de juros etc.
const SECOES = {
  perguntas: "lacos4", compostos: "onda", atividade: "ciclo", trabalho: "plato", renda: "rampa", inflacao: "mola",
  juros: "tranca", copom: "degrau", fiscal: "poco", credito: "aperto", externo: "abalo", expectativas: "leque",
  eua: "pico", calendario: "ramos", metodologia: "laco",
};
const en = () => document.documentElement.lang === "en";

/** Separador de seção: a linha entra pela esquerda, vira um doodle perto da margem direita e sai. */
function separador(fazer, desce = 0) {
  return (W) => {
    const y = 44 - desce, w = Math.min(150, W * 0.38), x = Math.round(W - w - Math.max(16, W * 0.04));
    return { d: `M-20,${y}` + fazer(x, y, w) + ` L${W + 20},${y}` };
  };
}
const TIPOS = {
  lacos4: separador((x, y, w) => TR.loops(x, y, w, 34, 4)),
  onda: separador((x, y, w) => TR.wave(x, y, w, 30, 4)),
  ciclo: separador((x, y, w) => TR.cycle(x, y, w, 44, 6)),
  plato: separador((x, y, w) => TR.plateau(x, y, w, 30)),
  rampa: separador((x, y, w) => TR.ramp(x, y, w, 26, 3)),
  mola: separador((x, y, w) => TR.coil(x + 14, y, w - 14, 30, 6, 0.75)),
  tranca: separador((x, y, w) => TR.braid(x, y, w, 30, 3)),
  degrau: separador((x, y, w) => TR.step(x, y, w, 28)),
  poco: separador((x, y, w) => TR.well(x, y, w, 26, 2), 10),
  aperto: separador((x, y, w) => TR.coil(x + 14, y, w - 14, 28, 5)),
  abalo: separador((x, y, w) => TR.shock(x, y, w, 44, 9)),
  leque: separador((x, y, w) => TR.fan(x + w * 0.35, y, w * 0.65, 28, 20)),
  pico: separador((x, y, w) => TR.peak(x, y, w, 34)),
  ramos: separador((x, y, w) => TR.branches(x, y, w, 52, 5)),
  laco: separador((x, y, w) => TR.loops(x + w * 0.6, y, w * 0.4, 30, 1)),
  /* desfile do topo do painel: o que a página lê, numa linha só */
  desfile(W, H) {
    const y = H - 34, rot = (x, pt, ing) => ({ x, y: y + 24, t: en() ? ing : pt });
    if (W < 700) {
      const h = Math.min(54, W * 0.13), x1 = W * 0.1, w1 = W * 0.36, x2 = W * 0.58, w2 = W * 0.32;
      return { d: `M-20,${y}` + TR.coil(x1, y, w1, h, 5, 0.55) + TR.step(x2, y, w2, 38) + ` L${W + 20},${y}`,
        rotulos: [rot(x1 + w1 / 2, "inflação", "inflation"), rot(x2 + w2 / 2, "juros", "rates")] };
    }
    const s = W / 4, w = Math.min(190, s * 0.62), x = (i) => s * i + (s - w) / 2;
    return { d: `M-20,${y}` + TR.ramp(x(0), y, w, 56, 3) + TR.plateau(x(1), y, w, 48) + TR.coil(x(2) + 28, y, w - 28, 56, 5, 0.55) + TR.step(x(3), y, w, 48) + ` L${W + 20},${y}`,
      rotulos: [rot(x(0) + w / 2, "crescimento", "growth"), rot(x(1) + w / 2, "emprego", "jobs"), rot(x(2) + w / 2, "inflação", "inflation"), rot(x(3) + w / 2, "juros", "rates")] };
  },
  /* página Sobre: um tema que se amarra e se desata */
  no(W, H) { const y = H - 14, w = Math.min(230, W * 0.55), x = W < 700 ? W * 0.2 : W * 0.1; return { d: `M-20,${y}` + TR.knot(x, y, w, Math.min(H - 28, w * 0.5)) + ` L${W + 20},${y}` }; },
  /* página Status: uma coleta por dia, um laço por coleta */
  coletas(W, H) { const y = H - 14, w = Math.min(420, W * 0.7), x = W < 700 ? W * 0.15 : W * 0.1; return { d: `M-20,${y}` + TR.loops(x, y, w, H - 30, 5) + ` L${W + 20},${y}` }; },
  /* rodapé: a linha sai pela direita; a leitura continua */
  saida(W, H) { const y = H / 2, w = Math.min(240, W * 0.4); return { d: `M-20,${y} L${W * 0.5},${y}` + TR.wave(W * 0.5, y, w, 22, 4) + ` L${W + 20},${y}` }; },
};

const semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
function caneta(p) {
  const L = p.getTotalLength();
  p.style.strokeDasharray = `${L} ${L}`; p.style.strokeDashoffset = L; p.getBoundingClientRect();
  p.style.transition = "stroke-dashoffset 2.2s cubic-bezier(.45,.05,.2,1)"; p.style.strokeDashoffset = 0;
}
function pintar(svg) {
  const W = svg.clientWidth, H = svg.clientHeight, tipo = TIPOS[svg.dataset.traco];
  if (!W || !H || !tipo) return;
  const { d, rotulos = [] } = tipo(W, H);
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.innerHTML = `<path class="ln" d="${d}"/>` + rotulos.map((r) => `<text class="rot" x="${r.x.toFixed(1)}" y="${r.y}" text-anchor="middle">${r.t}</text>`).join("");
}

/** Monta e desenha os traços da página. Cada um se desenha uma vez, quando entra na tela. */
export function tracos() {
  document.querySelectorAll("main section[id]").forEach((s) => {
    if (SECOES[s.id] && !s.querySelector(":scope > svg.traco")) s.insertAdjacentHTML("afterbegin", `<svg class="traco sep" data-traco="${SECOES[s.id]}" aria-hidden="true"></svg>`);
  });
  const todos = [...document.querySelectorAll("svg.traco")];
  const repintar = () => todos.forEach(pintar);
  repintar();
  const ver = new IntersectionObserver((entradas) => entradas.forEach((e) => {
    if (!e.isIntersecting) return;
    ver.unobserve(e.target); e.target.classList.add("visto");
    if (!semMovimento()) e.target.querySelectorAll(".ln").forEach(caneta);
  }), { threshold: 0.35 });
  todos.forEach((s) => ver.observe(s));
  let espera;
  window.addEventListener("resize", () => { clearTimeout(espera); espera = setTimeout(repintar, 150); });
  new MutationObserver(repintar).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
}
