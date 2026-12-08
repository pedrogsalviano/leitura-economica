// Página Gente: um globo desenhado a traço e 1.015 pessoas que se reorganizam a cada pergunta.
// Canvas 2D, sem biblioteca. Lê só os JSON de data/gente (coletados uma vez; não se atualizam sozinhos).
import { estado, tx, num, esc, definirIdioma, idiomaInicial, ligarTema, descobrirBase, ler, quando } from "./nucleo.js";

const RAD = Math.PI / 180;
const SERIFA = `"Newsreader", "Iowan Old Style", Georgia, serif`, FONTE = `"Figtree", "Helvetica Neue", Arial, sans-serif`;
const semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const suave = (t) => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t));
const mistura = (a, b, t) => a + (b - a) * t;

// ---------------------------------------------------------------- cores (das variáveis do CSS)
const NOMES = ["paper", "ink", "thin", "grid2", "pencil", "petrol", "ochre", "graphite"];
let C = null;
function coresDe(claro) {
  const caixa = document.createElement("span"), prova = document.createElement("span");
  if (claro) caixa.className = "tema-claro"; // o PNG baixado sai sempre em papel branco
  caixa.style.cssText = "position:absolute;visibility:hidden";
  caixa.appendChild(prova); document.body.appendChild(caixa);
  const c = {};
  NOMES.forEach((n) => {
    prova.style.color = `var(--${n})`;
    c[n] = (getComputedStyle(prova).color.match(/[\d.]+/g) || [0, 0, 0]).slice(0, 4).map(Number);
  });
  caixa.remove();
  c.grupos = [c.ink, c.ochre, c.petrol, c.graphite]; // ordem das séries; o vermelho não é grupo
  return c;
}
function lerCores() { C = coresDe(false); }
/** Cores de n grupos: até 4, as séries do estilo; 5, mais a tinta fina; acima disso, tinta e tinta fina alternadas (quem identifica é o rótulo). */
function paleta(n) {
  if (n <= 4) return C.grupos.slice(0, n);
  if (n === 5) return [...C.grupos, C.thin];
  return Array.from({ length: n }, (_, i) => (i % 2 ? C.thin : C.ink));
}
const rgba = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${(c[3] ?? 1) * a})`;

// ---------------------------------------------------------------- geografia
/**
 * Projeção ortográfica com câmera orbital. A câmera mira um ponto do chão (lon, lat), gira em volta dele
 * (az, em graus a partir do norte) e se inclina (tilt: 0 = de cima; 45 = vista aérea). Devolve [x, y, z];
 * z > 0 é a face do globo voltada para quem olha, e quanto menor o z, mais ao fundo o ponto está.
 */
function projetar(cam, lon, lat) {
  const l = lon * RAD, p = lat * RAD, cp = Math.cos(p);
  const vx = cp * Math.cos(l), vy = cp * Math.sin(l), vz = Math.sin(p);
  const X = cam.eixoX, Y = cam.eixoY, Z = cam.eixoZ;
  return [cam.cx + cam.R * (vx * X[0] + vy * X[1] + vz * X[2]), cam.cy - cam.R * (vx * Y[0] + vy * Y[1] + vz * Y[2]),
    vx * Z[0] + vy * Z[1] + vz * Z[2]];
}
/** Eixos da tela no espaço do globo, a partir do alvo, do giro e da inclinação. */
function eixos(lon, lat, az, tilt) {
  const l = lon * RAD, p = lat * RAD, a = az * RAD, t = tilt * RAD;
  const leste = [-Math.sin(l), Math.cos(l), 0];
  const norte = [-Math.sin(p) * Math.cos(l), -Math.sin(p) * Math.sin(l), Math.cos(p)];
  const cima = [Math.cos(p) * Math.cos(l), Math.cos(p) * Math.sin(l), Math.sin(p)];
  const soma = (u, ku, v, kv) => [u[0] * ku + v[0] * kv, u[1] * ku + v[1] * kv, u[2] * ku + v[2] * kv];
  const frente = soma(norte, Math.cos(a), leste, Math.sin(a));
  return { eixoX: soma(leste, Math.cos(a), norte, -Math.sin(a)), eixoY: soma(frente, Math.cos(t), cima, Math.sin(t)),
    eixoZ: soma(cima, Math.cos(t), frente, -Math.sin(t)) };
}
/** Linha geográfica: só os trechos na face visível. */
function tracar(ctx, cam, pontos) {
  let caneta = false;
  for (const [lon, lat] of pontos) {
    const [x, y, z] = projetar(cam, lon, lat);
    if (z > 0.02) { if (caneta) ctx.lineTo(x, y); else ctx.moveTo(x, y); caneta = true; } else caneta = false;
  }
}
/** TopoJSON do IBGE -> arcos em [lon, lat] e anéis de cada estado. */
function decodificar(topo) {
  const [sx, sy] = topo.transform.scale, [tx0, ty0] = topo.transform.translate;
  const arcos = topo.arcs.map((arco) => {
    let x = 0, y = 0;
    return arco.map(([dx, dy]) => { x += dx; y += dy; return [x * sx + tx0, y * sy + ty0]; });
  });
  const anel = (indices) => indices.flatMap((i) => (i >= 0 ? arcos[i] : arcos[~i].slice().reverse()));
  const aneis = [];
  Object.values(topo.objects)[0].geometries.forEach((g) => {
    (g.type === "Polygon" ? [g.arcs] : g.arcs).forEach((poligono) => poligono.forEach((r) => aneis.push(anel(r))));
  });
  const caixas = aneis.map((r) => [Math.min(...r.map((p) => p[0])), Math.min(...r.map((p) => p[1])),
    Math.max(...r.map((p) => p[0])), Math.max(...r.map((p) => p[1]))]);
  return { arcos, aneis, caixas };
}
function dentroDoBrasil(geo, lon, lat) {
  let dentro = false;
  for (let k = 0; k < geo.aneis.length; k++) {
    const [a, b, c, d] = geo.caixas[k];
    if (lon < a || lon > c || lat < b || lat > d) continue;
    const r = geo.aneis[k];
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      if ((r[i][1] > lat) !== (r[j][1] > lat) && lon < (r[j][0] - r[i][0]) * (lat - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) dentro = !dentro;
    }
  }
  return dentro;
}
/** n lugares espalhados por igual dentro do Brasil, ordenados de oeste para leste. Devolve também o passo (graus). */
const memoLugares = new Map();
function lugares(geo, n) {
  if (memoLugares.has(n)) return memoLugares.get(n);
  const K = Math.cos(13 * RAD); // um grau de longitude vale menos que um de latitude
  const grade = (s) => {
    const pts = [];
    let j = 0;
    for (let lat = 5.4; lat > -34; lat -= s * 0.866, j++) {
      for (let lon = -74.2 + (j % 2 ? s / (2 * K) : 0); lon < -34.5; lon += s / K) if (dentroDoBrasil(geo, lon, lat)) pts.push([lon, lat]);
    }
    return pts;
  };
  let lo = 0.3, hi = 4;
  for (let k = 0; k < 18; k++) { const m = (lo + hi) / 2; if (grade(m).length >= n) lo = m; else hi = m; }
  let pts = grade(lo).sort((a, b) => a[0] - b[0] || b[1] - a[1]);
  const passo = pts.length / n;
  pts = Array.from({ length: n }, (_, i) => pts[Math.floor(i * passo)]);
  const r = { pts, passo: lo };
  memoLugares.set(n, r);
  return r;
}
/** Corta dos continentes os vértices colados no contorno do Brasil; devolve linhas abertas. */
function semLitoralDoBrasil(aneis, geo) {
  const T = 0.75, perto = new Set();
  geo.arcos.forEach((arco) => arco.forEach(([lon, lat]) => {
    const i = Math.floor(lon / T), j = Math.floor(lat / T);
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) perto.add(`${i + a},${j + b}`);
  }));
  const linhas = [];
  aneis.forEach((anel) => {
    let atual = [];
    anel.forEach(([lon, lat]) => {
      if (perto.has(`${Math.floor(lon / T)},${Math.floor(lat / T)}`)) { if (atual.length > 1) linhas.push(atual); atual = []; } else atual.push([lon, lat]);
    });
    if (atual.length > 1) linhas.push(atual);
  });
  return linhas;
}
function maioresRestos(valores, n) {
  const total = valores.reduce((a, b) => a + b, 0);
  if (!(total > 0) || n <= 0) return valores.map(() => 0);
  const cotas = valores.map((v) => v * n / total), inteiros = cotas.map(Math.floor);
  const ordem = valores.map((_, i) => i).sort((a, b) => (cotas[b] - inteiros[b]) - (cotas[a] - inteiros[a]) || valores[b] - valores[a] || a - b);
  ordem.slice(0, n - inteiros.reduce((a, b) => a + b, 0)).forEach((i) => { inteiros[i] += 1; });
  return inteiros;
}

// ---------------------------------------------------------------- estado da cena
const cena = {
  dados: null, geo: null, mundo: null, n: 0,
  pessoas: [],            // {lon, lat, pilha, cor, alfa, esc} atuais + de/para + atraso
  cam: { lon: -54, lat: -15, zoom: 0.46, oy: 0, tilt: 0, az: 0 }, camDe: null, camPara: null, camInicio: 0,
  giro: { lon: 0, lat: 0, az: 0, tilt: 0 }, aproxima: 1, desvio: { x: 0, y: 0 },
  notas: [], notasAlfa: 1, passo: null, inicio: 0, duracao: 0, pedido: 0, destaque: null,
};
let canvas, ctx, larg = 0, alt = 0;

// lon, lat: ponto do chão que a câmera mira; oy: onde esse ponto fica no palco (fração da altura, a partir do meio).
const CAMERAS = {
  populacao: { lon: -54, lat: -15, zoom: 0.46, oy: 0, tilt: 0, az: 0 },
  sexo: { lon: -54, lat: -14.5, zoom: 1.18, oy: 0, tilt: 0, az: 0 },
  trabalho: { lon: -54, lat: -14.5, zoom: 1.18, oy: 0, tilt: 0, az: 0 },
  setor: { lon: -45.5, lat: -14.5, zoom: 0.9, oy: 0, tilt: 0, az: 0 },
  // vista aérea: o chão fica deitado e sobra céu para as torres; aqui o arrasto gira em volta do Brasil
  cidades: { lon: -53, lat: -14, zoom: 1.26, oy: 0.1, tilt: 44, az: 0 },
};
/** O que o arrasto faz em cada passo: girar o globo, orbitar em volta do Brasil ou nada (só mover quando aproximado). */
const ARRASTO = { populacao: "globo", cidades: "orbita" };
const CAM_RECORTE = CAMERAS.sexo, CAM_COM_FORA = CAMERAS.setor;
const PASSOS = ["populacao", "sexo", "idade", "cor", "situacao", "trabalho", "setor", "renda", "escolaridade", "internet", "religiao", "cidades"];
const ROTULO_CIDADE = 800000; // municípios a partir daqui ganham nome conforme a aproximação

// ---------------------------------------------------------------- alvos de cada passo
const fator = (rec) => (rec.unidade === "mil pessoas" ? 1000 : 1);
const recorte = (id) => cena.dados.recortes.recortes.find((r) => r.id === id);

function alvoEspalhado() {
  const { pts } = lugares(cena.geo, cena.n);
  return { alvos: pts.map(([lon, lat]) => ({ lon, lat, pilha: 0, cor: C.ink, alfa: 1, esc: 1 })), notas: [] };
}

const rs = (v) => "R$ " + num(v, 0);
/** Renda: cinco faixas da população em ordem de renda por pessoa do domicílio, da mais clara à mais escura. */
function modeloRenda() {
  const rec = recorte("renda"), P = Object.fromEntries(rec.pontos.map((x) => [x.p, x]));
  const v = (k) => `<span data-gente="renda.P${k}" data-valor="${P[k].valor}">${rs(P[k].valor)}</span>`;
  const r = (k) => rs(P[k].valor);
  const faixas = [
    ["ate_p10", 10, ["Os 10% com menor renda", "The 10% with the lowest income"], [`até ${r(10)}`, `up to ${r(10)}`], tx(`até ${v(10)}`, `up to ${v(10)}`)],
    ["p10_p50", 40, ["Dos 10% aos 50%", "From 10% to 50%"], [`${r(10)} a ${r(50)}`, `${r(10)} to ${r(50)}`], tx(`${v(10)} a ${v(50)}`, `${v(10)} to ${v(50)}`)],
    ["p50_p90", 40, ["Dos 50% aos 90%", "From 50% to 90%"], [`${r(50)} a ${r(90)}`, `${r(50)} to ${r(90)}`], tx(`${v(50)} a ${v(90)}`, `${v(50)} to ${v(90)}`)],
    ["p90_p99", 9, ["Dos 90% aos 99%", "From 90% to 99%"], [`${r(90)} a ${r(99)}`, `${r(90)} to ${r(99)}`], tx(`${v(90)} a ${v(99)}`, `${v(90)} to ${v(99)}`)],
    ["p99", 1, ["O 1% com maior renda", "The 1% with the highest income"], [`acima de ${r(99)}`, `above ${r(99)}`], tx(`acima de ${v(99)}`, `above ${v(99)}`)],
  ];
  const partes = maioresRestos(faixas.map((f) => f[1]), cena.n);
  // no mapa, em vez de um rótulo por faixa, uma régua: o valor em cada divisa, acima do desenho
  const marcos = { 1: [r(10), "10%"], 2: [r(50), tx("metade", "half")], 3: [r(90), "90%"], 4: [r(99), "99%"] };
  return { rec, fora: [], marcos, grupos: faixas.map((f, i) => ({ id: f[0], nome: tx(...f[2]), pessoas: partes[i], grande: tx(...f[3]), legenda: f[4],
    cor: C.ink, alfa: 0.32 + 0.68 * i / (faixas.length - 1), esc: 1, lapis: i === 2 })) };
}
/** Grupos de um passo, já com cor, rótulo e o texto da legenda. */
function modelo(id) {
  if (id === "renda") return modeloRenda();
  const rec = recorte(id), cores = paleta(rec.grupos.length);
  const nota = (g) => (g.menos_de_uma_unidade ? ` <small>${tx("sem pessoa no desenho", "no person drawn")}</small>` : "");
  return { rec,
    grupos: rec.grupos.map((g, i) => ({ id: g.id, nome: tx(g.nome, g.nome_en), pessoas: g.pessoas, grande: num(g.pct, 1) + "%", cor: cores[i], alfa: 1,
      esc: id === "idade" && g.id === "0_14" ? 0.72 : 1, vazio: !!g.menos_de_uma_unidade, lapis: true,
      legenda: `${quanto(rec, g)} <small>${num(g.pct, 1)}%</small>${nota(g)}` })),
    fora: rec.fora_da_base.map((g) => ({ id: g.id, nome: tx(g.nome, g.nome_en), pessoas: g.pessoas, legenda: quanto(rec, g) })) };
}

/** Recorte em faixas: os grupos da base ocupam o Brasil de oeste para leste; quem está fora da conta sai para o mar. */
function alvoRecorte(id) {
  const m = modelo(id);
  const dentro = m.grupos.reduce((s, g) => s + g.pessoas, 0);
  const { pts } = lugares(cena.geo, dentro);
  const passoBase = lugares(cena.geo, cena.n).passo;
  const alvos = [], notas = [];
  let k = 0;
  m.grupos.forEach((g, gi) => {
    const meus = pts.slice(k, k + g.pessoas);
    meus.forEach(([lon, lat]) => alvos.push({ lon, lat, pilha: 0, cor: g.cor, alfa: g.alfa, esc: g.esc, grupo: g.id }));
    const meio = meus.length ? meus.reduce((s, q) => s + q[0], 0) / meus.length : 0;
    if (m.marcos) {
      if (k > 0 && meus.length && m.marcos[gi]) {
        const lon = (pts[k - 1][0] + pts[k][0]) / 2, alto = Math.max(...pts.filter((q) => Math.abs(q[0] - lon) < 1.5).map((q) => q[1]));
        notas.push({ tipo: "rotulo", mini: true, lon, lat: alto + 5.5, pe: alto + 1.5, grande: m.marcos[gi][0], pequeno: m.marcos[gi][1], cor: g.lapis ? C.pencil : C.ink });
      }
    } else if (meus.length && g.pessoas / dentro >= 0.08) {
      notas.push({ tipo: "rotulo", grupo: g.id, lon: meio, lat: meus.reduce((s, q) => s + q[1], 0) / meus.length,
        grande: g.grande, pequeno: g.nome, cor: g.cor });
    } else if (meus.length) {
      // faixa estreita: o rótulo fica acima dela, menor, ligado por um risco
      const alto = Math.max(...meus.map((q) => q[1]));
      notas.push({ tipo: "rotulo", mini: true, grupo: g.id, lon: meio, lat: alto + 4.2, pe: alto + 1,
        grande: g.grande, pequeno: g.nome.split(" (")[0], cor: g.cor });
    }
    if (k > 0 && meus.length) {
      const lon = (pts[k - 1][0] + pts[k][0]) / 2;
      const lats = pts.filter((q) => Math.abs(q[0] - lon) < 1.5).map((q) => q[1]);
      notas.push({ tipo: "divisa", lapis: g.lapis, lon, de: Math.max(...lats) + 1.5, ate: Math.min(...lats) - 1.5 });
    }
    k += g.pessoas;
  });
  // fora da base: blocos no Atlântico, apagados
  const COLUNAS = 16;
  let lat = 3;
  m.fora.forEach((g) => {
    for (let i = 0; i < g.pessoas; i++) {
      alvos.push({ lon: -30.5 + (i % COLUNAS) * passoBase, lat: lat - Math.floor(i / COLUNAS) * passoBase * 0.9, pilha: 0, cor: C.thin, alfa: 0.5, esc: 1, grupo: g.id, fora: true });
    }
    lat -= (Math.ceil(g.pessoas / COLUNAS) + 1) * passoBase * 0.9;
  });
  if (m.fora.length) notas.push({ tipo: "legenda", lon: -30.5 + (COLUNAS - 1) * passoBase / 2, lat: 5.6, texto: tx("fora desta conta", "outside this count") });
  return { alvos, notas };
}

/** Cidades: cada região recebe a sua parte das pessoas; municípios com uma unidade ou mais viram torre, o resto fica no chão. */
function alvoCidades() {
  const { cidades, regioes } = cena.dados.cidades;
  const unidade = cena.dados.recortes.unidade_desenho;
  const porRegiao = new Map(regioes.map((r) => [r.codigo, { r, torres: [], chao: [] }]));
  cidades.forEach((c) => {
    const item = { nome: c[1], uf: c[2], lon: c[4], lat: c[5], pop: c[6] };
    porRegiao.get(c[3])[c[6] >= unidade ? "torres" : "chao"].push(item);
  });
  const cotas = maioresRestos(regioes.map((r) => r.populacao), cena.n);
  const alvos = [], torres = [];
  regioes.forEach((r, i) => {
    const g = porRegiao.get(r.codigo);
    const interior = r.populacao - g.torres.reduce((s, t) => s + t.pop, 0);
    const partes = maioresRestos([...g.torres.map((t) => t.pop), interior], cotas[i]);
    g.torres.forEach((t, j) => {
      for (let h = 0; h < partes[j]; h++) alvos.push({ lon: t.lon, lat: t.lat, pilha: h, cor: C.ink, alfa: 1, esc: 1 });
      if (partes[j]) torres.push({ ...t, altura: partes[j] });
    });
    // o interior: espalhado pelos municípios menores da região, na proporção da população de cada ponto
    const pontos = [...g.chao.map((c) => [c.lon, c.lat, c.pop]), ...r.pontos];
    const m = partes[partes.length - 1];
    if (!m) return;
    if (!pontos.length) pontos.push([r.lon, r.lat, 1]);
    maioresRestos(pontos.map((p) => p[2]), m).forEach((q, j) => {
      for (let h = 0; h < q; h++) {
        const ang = h * 2.4, raio = h ? 0.28 * Math.sqrt(h) : 0;
        alvos.push({ lon: pontos[j][0] + raio * Math.cos(ang), lat: pontos[j][1] + raio * Math.sin(ang), pilha: 0, interior: true,
          cor: C.thin, alfa: 0.95, esc: 0.62 });
      }
    });
  });
  alvos.sort((a, b) => a.lon - b.lon || a.pilha - b.pilha);
  torres.sort((a, b) => b.pop - a.pop);
  const notas = torres.filter((t) => t.pop >= ROTULO_CIDADE).map((t, i) => ({ tipo: "torre", lon: t.lon, lat: t.lat, altura: t.altura,
    posto: i, texto: `${t.nome} · ${num(t.pop / 1e6, 1)} ${tx("mi", "M")}`, lado: i % 2 ? 1 : -1 }));
  return { alvos, notas, torres };
}

function alvoDoPasso(id) {
  if (id === "populacao") return alvoEspalhado();
  if (id === "cidades") return alvoCidades();
  return alvoRecorte(id);
}

// ---------------------------------------------------------------- animação
function irPara(id, imediato = false) {
  if (!cena.dados) { cena.passo = id; return; }
  const { alvos, notas } = alvoDoPasso(id);
  const agora = performance.now(), parado = imediato || semMovimento();
  cena.passo = id;
  cena.notas = notas;
  cena.duracao = parado ? 0 : 950;
  cena.inicio = agora;
  cena.pessoas.forEach((p, i) => {
    const a = alvos[i] || alvos[alvos.length - 1];
    p.de = { lon: p.lon, lat: p.lat, pilha: p.pilha, cor: p.cor, alfa: p.alfa, esc: p.esc };
    p.para = a;
    p.interior = !!a.interior;
    p.grupo = a.grupo || null;
    p.atraso = parado ? 0 : (i / cena.pessoas.length) * 650;
  });
  cena.camDe = { ...cena.cam };
  cena.camPara = CAMERAS[id] || (alvos.some((a) => a.fora) ? CAM_COM_FORA : CAM_RECORTE);
  cena.destaque = null;
  document.querySelectorAll(".leg-b[aria-pressed=true]").forEach((b) => b.setAttribute("aria-pressed", "false"));
  document.querySelectorAll(".menu nav a").forEach((a) => a.setAttribute("aria-current", String(a.getAttribute("href") === "#p-" + id)));
  cena.camInicio = agora;
  cena.giro = { lon: 0, lat: 0, az: 0, tilt: 0 };
  cena.aproxima = 1;
  cena.desvio = { x: 0, y: 0 };
  ajustarPalco();
  pedir();
}
function avancar(agora) {
  let vivo = false;
  const tc = cena.duracao ? Math.min(1, (agora - cena.camInicio) / 1100) : 1;
  if (cena.camPara) {
    const e = suave(tc);
    ["lon", "lat", "zoom", "oy", "tilt", "az"].forEach((k) => { cena.cam[k] = mistura(cena.camDe[k], cena.camPara[k], e); });
    if (tc < 1) vivo = true;
  }
  cena.pessoas.forEach((p) => {
    if (!p.para) return;
    const t = cena.duracao ? Math.min(1, Math.max(0, (agora - cena.inicio - p.atraso) / cena.duracao)) : 1;
    const e = suave(t);
    p.lon = mistura(p.de.lon, p.para.lon, e);
    p.lat = mistura(p.de.lat, p.para.lat, e);
    p.pilha = mistura(p.de.pilha, p.para.pilha, e);
    p.alfa = mistura(p.de.alfa, p.para.alfa, e);
    p.esc = mistura(p.de.esc, p.para.esc, e);
    p.cor = t >= 1 ? p.para.cor : t <= 0 ? p.de.cor : p.de.cor.map((v, k) => mistura(v, p.para.cor[k], e));
    if (t < 1) vivo = true;
  });
  cena.notasAlfa = cena.duracao ? Math.min(1, Math.max(0, (agora - cena.inicio - 1000) / 500)) : 1;
  if (cena.notasAlfa < 1) vivo = true;
  return vivo;
}
function pedir() {
  if (cena.pedido) return;
  cena.pedido = requestAnimationFrame((agora) => {
    cena.pedido = 0;
    const vivo = avancar(agora);
    desenhar();
    if (vivo) pedir();
  });
}

// ---------------------------------------------------------------- desenho
function camera() {
  const m = Math.min(larg, alt), R0 = cena.cam.zoom * m, u = cena.aproxima;
  const tilt = Math.max(0, Math.min(70, cena.cam.tilt + cena.giro.tilt));
  const lat = Math.max(-75, Math.min(75, cena.cam.lat + cena.giro.lat));
  // o ponto mirado fica parado no palco, qualquer que seja a inclinação
  const cy0 = alt * (0.5 + cena.cam.oy) + R0 * Math.sin(tilt * RAD);
  return { R: R0 * u, cx: larg / 2 + cena.desvio.x, cy: alt / 2 + (cy0 - alt / 2) * u + cena.desvio.y,
    ...eixos(cena.cam.lon + cena.giro.lon, lat, cena.cam.az + cena.giro.az, tilt) };
}
function desenharPessoa(x, y, s) {
  // um traço só: sobe por uma perna, laço da cabeça, desce pela outra
  ctx.moveTo(x - 1.9 * s, y);
  ctx.lineTo(x, y - 4.4 * s);
  ctx.lineTo(x + 1.9 * s, y);
  ctx.moveTo(x + 1.7 * s, y - 6.1 * s);
  ctx.arc(x, y - 6.1 * s, 1.7 * s, 0, Math.PI * 2);
}
function desenhar(papel = false) {
  if (!ctx || !C) return;
  const cam = camera();
  if (papel === true) { ctx.fillStyle = rgba(C.paper); ctx.fillRect(0, 0, larg, alt); } else ctx.clearRect(0, 0, larg, alt);
  ctx.lineCap = "round"; ctx.lineJoin = "round";

  // esfera: latitudes e longitudes como linhas de caneta
  ctx.beginPath();
  const passo = cam.R > Math.min(larg, alt) * 0.8 ? 10 : 15;
  for (let lon = -180; lon < 180; lon += passo) tracar(ctx, cam, Array.from({ length: 61 }, (_, i) => [lon, -90 + i * 3]));
  for (let lat = -90 + passo; lat < 90; lat += passo) tracar(ctx, cam, Array.from({ length: 121 }, (_, i) => [-180 + i * 3, lat]));
  ctx.strokeStyle = rgba(C.grid2); ctx.lineWidth = 1; ctx.stroke();
  ctx.beginPath(); ctx.arc(cam.cx, cam.cy, cam.R, 0, Math.PI * 2);
  ctx.strokeStyle = rgba(C.ink, 0.8); ctx.lineWidth = 1.5; ctx.stroke();

  // continentes (Natural Earth, só contorno de fundo) e o Brasil com os estados (IBGE)
  if (cena.mundo) { ctx.beginPath(); cena.mundo.forEach((anel) => tracar(ctx, cam, anel)); ctx.strokeStyle = rgba(C.thin, 0.55); ctx.lineWidth = 1; ctx.stroke(); }
  if (cena.geo) { ctx.beginPath(); cena.geo.arcos.forEach((arco) => tracar(ctx, cam, arco)); ctx.strokeStyle = rgba(C.thin); ctx.lineWidth = 1; ctx.stroke(); }
  if (!cena.pessoas.length) return;

  // divisas: a lápis vermelho; na renda só a da metade é vermelha, as outras em tinta fina
  const a = cena.notasAlfa, apagado = cena.destaque ? 0.25 : 1;
  [true, false].forEach((lapis) => {
    ctx.beginPath();
    cena.notas.filter((n) => n.tipo === "divisa" && !!n.lapis === lapis).forEach((n) => tracar(ctx, cam, Array.from({ length: 21 }, (_, i) => [n.lon, n.de + (n.ate - n.de) * i / 20])));
    ctx.strokeStyle = rgba(lapis ? C.pencil : C.thin, a * apagado); ctx.lineWidth = lapis ? 2 : 1; ctx.stroke();
  });

  // pessoas: o tamanho acompanha o zoom; a pilha sobe na tela (altura comparável entre cidades)
  const sBase = Math.max(0.34, Math.min(1.7 * Math.max(1, cena.aproxima * 0.8), lugares(cena.geo, cena.n).passo * RAD * cam.R / 9.5));
  const degrau = Math.max(2.6, sBase * 4.6);
  const itens = [];
  cena.pessoas.forEach((p) => {
    const [x, y, z] = projetar(cam, p.lon, p.lat);
    const some = cena.destaque && p.grupo !== cena.destaque ? 0.14 : 1; // o grupo clicado na legenda fica; o resto apaga
    if (z > 0.02) itens.push([z, p.pilha, x, y - p.pilha * degrau, sBase * p.esc, rgba(p.cor, p.alfa * some)]);
  });
  // quem está mais ao fundo é desenhado antes; numa torre, de baixo para cima
  if (cena.passo === "cidades") itens.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  ctx.lineWidth = Math.max(0.8, Math.min(1.5, sBase * 1.15));
  let cor = null;
  itens.forEach((it) => {
    if (it[5] !== cor) { if (cor) ctx.stroke(); cor = it[5]; ctx.beginPath(); ctx.strokeStyle = cor; }
    desenharPessoa(it[2], it[3], it[4]);
  });
  if (cor) ctx.stroke();

  // anotações
  ctx.textBaseline = "alphabetic";
  const ocupadas = [];
  cena.notas.forEach((n) => {
    const [x, y, z] = projetar(cam, n.lon, n.lat);
    if (z <= 0.02) return;
    if (n.tipo === "rotulo") {
      if (cena.destaque && n.grupo && n.grupo !== cena.destaque) return;
      let corpo = n.mini ? 19 : larg < 520 ? 24 : 32;
      ctx.textAlign = "center";
      ctx.font = `300 ${corpo}px ${SERIFA}`;
      let w1 = ctx.measureText(n.grande).width;
      const teto = larg < 520 ? 128 : 210; // texto comprido (faixas de renda) encolhe até caber
      if (w1 > teto) { corpo = Math.max(15, Math.floor(corpo * teto / w1)); ctx.font = `300 ${corpo}px ${SERIFA}`; w1 = ctx.measureText(n.grande).width; }
      ctx.font = `500 12px ${FONTE}`;
      const w = Math.max(w1, ctx.measureText(n.pequeno).width) + 14, h = corpo + 24;
      // se bater em outro rótulo, muda de altura; sem lugar, não escreve (a lista ao lado tem tudo)
      const caixa = (dy) => [x - w / 2, y + dy - h / 2, x + w / 2, y + dy + h / 2];
      const livre = (r) => !ocupadas.some((o) => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]);
      const dy = (n.mini ? [0, -h - 2, -2 * h - 4, -3 * h - 6] : [0, h + 2, -h - 2, 2 * h + 4]).find((d) => livre(caixa(d)));
      if (dy === undefined) return;
      const r = caixa(dy), yc = y + dy;
      ocupadas.push(r);
      if (n.mini) {
        const pe = projetar(cam, n.lon, n.pe);
        ctx.beginPath(); ctx.moveTo(x, r[3]); ctx.lineTo(pe[0], pe[1]);
        ctx.strokeStyle = rgba(n.cor, a); ctx.lineWidth = 1; ctx.stroke();
      }
      ctx.fillStyle = rgba(C.paper, 0.9 * a); ctx.fillRect(r[0], r[1], w, h);
      ctx.fillStyle = rgba(n.cor, a);
      ctx.font = `300 ${corpo}px ${SERIFA}`; ctx.fillText(n.grande, x, yc + (n.mini ? 0 : 4));
      ctx.font = `500 12px ${FONTE}`; ctx.fillStyle = rgba(C.thin, a); ctx.fillText(n.pequeno, x, yc + (n.mini ? 15 : 21));
    } else if (n.tipo === "legenda") {
      ctx.textAlign = "center"; ctx.font = `500 12px ${FONTE}`; ctx.fillStyle = rgba(C.thin, a); ctx.fillText(n.texto, x, y);
    } else if (n.tipo === "torre") {
      if (n.posto >= 6 + (cena.aproxima - 1) * 16) return; // de longe, só as seis maiores
      const topo = y - n.altura * degrau - sBase * 8;
      ctx.beginPath(); ctx.arc(x, topo, 3, 0, Math.PI * 2);
      ctx.fillStyle = rgba(C.paper, a); ctx.fill(); ctx.strokeStyle = rgba(C.pencil, a); ctx.lineWidth = 1.5; ctx.stroke();
      ctx.font = `500 12px ${FONTE}`; ctx.textAlign = n.lado < 0 ? "right" : "left";
      // o rótulo vai para o lado livre; se os dois lados batem em outro rótulo, fica só o laço
      const tw = ctx.measureText(n.texto).width;
      const caixa = (lado) => { const x0 = lado < 0 ? x - 8 - tw - 3 : x + 8 - 3; return [x0, topo - 9, x0 + tw + 6, topo + 8]; };
      const livre = (r) => r[0] > 2 && r[2] < larg - 2 && !ocupadas.some((o) => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]);
      const lado = [n.lado, -n.lado].find((l) => livre(caixa(l)));
      if (!lado) return;
      const r = caixa(lado);
      ocupadas.push(r);
      ctx.textAlign = lado < 0 ? "right" : "left";
      ctx.fillStyle = rgba(C.paper, 0.85 * a); ctx.fillRect(r[0], r[1], r[2] - r[0], r[3] - r[1]);
      ctx.fillStyle = rgba(C.ink, a); ctx.fillText(n.texto, x + lado * 8, topo + 4);
    }
  });
}
function medir() {
  const caixa = canvas.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
  larg = caixa.width; alt = caixa.height;
  canvas.width = Math.round(larg * dpr); canvas.height = Math.round(alt * dpr);
  ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  desenhar();
}

// ---------------------------------------------------------------- texto dos passos
const BONECO = '<svg class="boneco" viewBox="0 0 12 14" aria-hidden="true"><path d="M2 13 L6 6 L10 13 M8.6 3.6 A2.6 2.6 0 1 0 3.4 3.6 A2.6 2.6 0 1 0 8.6 3.6"/></svg>';
const mi = (valor, rec, casas = 1) => num(valor * fator(rec) / 1e6, casas);
/** Valor oficial na tela, marcado para a conferência (recorte, grupo e valor bruto). */
const of = (rec, item, texto) => `<span data-gente="${rec.id}.${item.id || "base"}" data-valor="${item.valor}">${texto}</span>`;
/** Milhões com uma casa; abaixo de 100 mil, em milhares (para não virar "0,0 mi"). */
function quanto(rec, g) {
  const pessoas = g.valor * fator(rec);
  return pessoas >= 1e5 ? `${of(rec, g, num(pessoas / 1e6, 1))} ${tx("mi", "M")}` : `${of(rec, g, num(pessoas / 1e3, 0))} ${tx("mil", "k")}`;
}
function periodo(rec) {
  if (rec.frequencia === "trimestral") return tx(`${+rec.periodo.slice(4)}º tri de ${rec.periodo.slice(0, 4)}`, `Q${+rec.periodo.slice(4)} ${rec.periodo.slice(0, 4)}`);
  return rec.periodo;
}
const pesquisa = (rec) => tx(rec.pesquisa, rec.pesquisa.replace("Censo Demográfico", "Population Census").replace("PNAD Contínua trimestral", "Continuous PNAD (quarterly)").replace("PNAD Contínua anual", "Continuous PNAD (annual)"));
function fonte(rec, extra = "") {
  const codigos = [rec.codigo, (rec.codigo_extra || "").split(" (")[0]].filter(Boolean).join("; ");
  return `<p class="fonte">${tx("Fonte", "Source")}: IBGE, ${esc(pesquisa(rec))} (${esc(codigos)}). ${tx("Referência", "Reference")}: ${esc(periodo(rec))}. ${extra}</p>`;
}
/** Lista dos grupos. Cada linha é um botão: clicar destaca o grupo no mapa; clicar de novo desfaz. */
function legenda(m) {
  const linha = (g, fora) => `<li class="${fora ? "fora" : ""}${g.vazio ? " vazio" : ""}"><button type="button" class="leg-b" data-grupo="${g.id}" aria-pressed="false"${
    fora ? "" : ` style="--cor:${rgba(g.cor, g.alfa)}"`}>${BONECO}<span>${esc(g.nome)}</span><span class="num">${g.legenda}</span></button></li>`;
  let h = `<ul class="gente-leg" aria-label="${esc(tx("Grupos: clique para destacar no mapa", "Groups: click to highlight on the map"))}">` + m.grupos.map((g) => linha(g, false)).join("");
  if (m.fora.length) h += `<li class="titulo-fora">${tx("Fora desta conta", "Outside this count")}</li>` + m.fora.map((g) => linha(g, true)).join("");
  return h + `</ul><p class="gente-toque">${tx("Clique num grupo para destacá-lo no mapa.", "Click a group to highlight it on the map.")}</p>`;
}
const grupoDe = (r, id) => r.grupos.find((g) => g.id === id);
/** Assunto, título (a conclusão) e texto de cada recorte, nas duas línguas. */
const TEXTOS = {
  sexo: { k: ["Sexo", "Sex"],
    t: (r) => { const d = num((r.grupos[0].valor - r.grupos[1].valor) / 1e6, 1); return [`Há ${d} milhões de mulheres a mais que homens`, `There are ${d} million more women than men`]; },
    p: () => ["A posição no mapa aqui é só arrumação: não diz onde as pessoas moram.", "Position on the map here is just layout: it does not say where people live."] },
  idade: { k: ["Idade", "Age"],
    t: (r) => { const z = num(r.apoio.find((x) => x.id === "razao_dependencia").valor, 0); return [`Para cada 100 pessoas em idade de trabalhar há ${z} crianças e idosos`, `For every 100 people of working age there are ${z} children and elderly`]; },
    p: (r) => [`Em 2022, ${num(grupoDe(r, "0_14").pct, 1)}% tinham até 14 anos e ${num(grupoDe(r, "65_mais").pct, 1)}% tinham 65 ou mais. É essa proporção que pesa na previdência e nas contas públicas. As crianças aparecem desenhadas menores.`,
      `In 2022, ${num(grupoDe(r, "0_14").pct, 1)}% were 14 or younger and ${num(grupoDe(r, "65_mais").pct, 1)}% were 65 or older. This ratio is what weighs on pensions and public accounts. Children are drawn smaller.`] },
  cor: { k: ["Cor ou raça", "Color or race"],
    t: (r) => { const z = num(grupoDe(r, "parda").pct + grupoDe(r, "preta").pct, 1); return [`Pardos e pretos somam ${z}% da população`, `Brown and Black people make up ${z}% of the population`]; },
    p: () => ["A cor ou raça é a que cada pessoa declara ao Censo. Os nomes dos grupos são os do IBGE.", "Color or race is what each person declares to the Census. The group names are IBGE's."] },
  situacao: { k: ["Cidade ou campo", "Town or country"],
    t: (r) => [`${num(grupoDe(r, "urbana").pct, 1)}% vivem em área urbana`, `${num(grupoDe(r, "urbana").pct, 1)}% live in urban areas`],
    p: (r) => [`No campo vivem ${mi(grupoDe(r, "rural").valor, r)} milhões de pessoas. Área urbana é a classificação do IBGE para o lugar do domicílio, e inclui cidades pequenas.`,
      `${mi(grupoDe(r, "rural").valor, r)} million people live in rural areas. Urban area is IBGE's classification of where the household is, and it includes small towns.`] },
  trabalho: { k: ["Trabalho", "Work"],
    t: (r) => [`${num(r.grupos[0].pct, 1)}% da população está trabalhando`, `${num(r.grupos[0].pct, 1)}% of the population is working`],
    p: () => ["Ter idade para trabalhar não é o mesmo que trabalhar. Além dos ocupados há quem procura trabalho, quem está fora da força de trabalho (estudantes, aposentados, quem cuida da casa) e as crianças com menos de 14 anos.",
      "Being of working age is not the same as working. Besides the employed there are those looking for work, those outside the labor force (students, retirees, homemakers) and children under 14."],
    nota: (r, n) => [`A pesquisa estima ${of(r, r.base, mi(r.base.valor, r))} milhões de pessoas. O desenho mantém as ${num(n, 0)} pessoas do Censo e as reparte na proporção da pesquisa.`,
      `The survey estimates ${of(r, r.base, mi(r.base.valor, r))} million people. The drawing keeps the Census's ${num(n, 0)} people and splits them in the survey's proportions.`] },
  setor: { k: ["Em que trabalham", "What they work in"],
    t: (r) => [`${num(r.grupos[0].pct, 1)}% de quem trabalha está no comércio e nos serviços`, `${num(r.grupos[0].pct, 1)}% of those working are in trade and services`],
    p: (r) => { const inf = r.apoio.find((x) => x.id === "informalidade"); return [
      `Esta conta é só sobre quem trabalha: ${of(r, r.base, mi(r.base.valor, r))} milhões. Os demais saem do mapa e ficam ao lado, apagados. Entre os ocupados, ${of(r, inf, num(inf.valor, 1))}% estão na informalidade.`,
      `This count covers only those working: ${of(r, r.base, mi(r.base.valor, r))} million. Everyone else leaves the map and waits to the side, faded. Among the employed, ${of(r, inf, num(inf.valor, 1))}% are informal.`]; },
    extra: ["Informalidade: SIDRA 8529 / v12466.", "Informality: SIDRA 8529 / v12466."] },
  renda: { k: ["Com quanto vivem", "What they live on"],
    t: (r) => { const z = rs(r.pontos.find((x) => x.p === 50).valor); return [`Metade dos brasileiros vive com até ${z} por mês por pessoa`, `Half of Brazilians live on up to ${z} a month per person`]; },
    p: (r) => { const z = rs(r.pontos.find((x) => x.p === 90).valor), u = rs(r.pontos.find((x) => x.p === 99).valor); return [
      `A renda aqui é a de todos os moradores da casa somada e dividida pelo número de moradores. As pessoas estão em fila, da menor para a maior renda: quanto mais escuro, maior a renda. O risco vermelho marca a metade. Os 10% de cima começam em ${z}, e o 1% do topo, em ${u}.`,
      `Income here is the sum of everyone in the household divided by the number of residents. People are lined up from the lowest to the highest income: the darker, the higher. The red line marks the halfway point. The top 10% start at ${z}, and the top 1% at ${u}.`]; } },
  escolaridade: { k: ["Até onde estudaram", "How far they studied"],
    t: (r) => [`${num(grupoDe(r, "sem_fundamental").pct, 1)}% dos adultos não completaram o ensino fundamental`, `${num(grupoDe(r, "sem_fundamental").pct, 1)}% of adults did not finish primary school`],
    p: (r) => [`A conta é sobre quem tem 25 anos ou mais (${of(r, r.base, mi(r.base.valor, r))} milhões), idade em que a maioria já terminou de estudar. ${num(grupoDe(r, "superior").pct, 1)}% têm curso superior completo.`,
      `The count covers those aged 25 or over (${of(r, r.base, mi(r.base.valor, r))} million), by when most have finished studying. ${num(grupoDe(r, "superior").pct, 1)}% have a higher-education degree.`] },
  internet: { k: ["Internet", "Internet"],
    t: (r) => [`${num(grupoDe(r, "usaram").pct, 1)}% usaram a internet nos últimos três meses`, `${num(grupoDe(r, "usaram").pct, 1)}% used the internet in the last three months`],
    p: (r) => [`A pesquisa pergunta a quem tem 10 anos ou mais (${of(r, r.base, mi(r.base.valor, r))} milhões). Ficaram de fora da rede ${mi(grupoDe(r, "nao_usaram").valor, r)} milhões de pessoas.`,
      `The survey asks those aged 10 or over (${of(r, r.base, mi(r.base.valor, r))} million). ${mi(grupoDe(r, "nao_usaram").valor, r)} million people stayed offline.`] },
  religiao: { k: ["Religião", "Religion"],
    t: (r) => { const z = num(grupoDe(r, "catolica").pct + grupoDe(r, "evangelicas").pct, 1); return [`Católicos e evangélicos somam ${z}% de quem tem 10 anos ou mais`, `Catholics and Evangelicals make up ${z}% of those aged 10 or over`]; },
    p: (r) => [`A religião é a que cada pessoa declara ao Censo, e a pergunta vale para quem tem 10 anos ou mais. ${num(grupoDe(r, "sem_religiao").pct, 1)}% disseram não ter religião.`,
      `Religion is what each person declares to the Census, and the question covers those aged 10 or over. ${num(grupoDe(r, "sem_religiao").pct, 1)}% said they have no religion.`] },
};
function passoHtml(id) {
  const d = cena.dados.recortes, n = d.n_pessoas, unidade = num(d.unidade_desenho / 1000, 0);
  if (id === "populacao") {
    const r = recorte("populacao"), est = r.apoio.find((x) => x.id === "estimativa");
    return `<p class="kicker">${tx("Quantos somos", "How many we are")} · ${esc(pesquisa(r))}</p>
      <h2>${tx(`Somos ${of(r, r.base, mi(r.base.valor, r))} milhões. Aqui, cada pessoa desenhada vale ${unidade} mil`,
    `We are ${of(r, r.base, mi(r.base.valor, r))} million. Here, each drawn person stands for ${unidade} thousand`)}</h2>
      <p>${tx(`O Censo de 2022 contou ${of(r, r.base, num(r.base.valor, 0))} moradores. No desenho são ${num(n, 0)} pessoas. A estimativa do IBGE para ${est.consulta.periodo} é de ${of(r, est, mi(est.valor, r))} milhões, mas esta página usa a contagem do Censo.`,
    `The 2022 Census counted ${of(r, r.base, num(r.base.valor, 0))} residents. The drawing has ${num(n, 0)} people. IBGE's estimate for ${est.consulta.periodo} is ${of(r, est, mi(est.valor, r))} million, but this page uses the Census count.`)}</p>
      ${fonte(r, tx("Estimativa: SIDRA 6579 / v9324.", "Estimate: SIDRA 6579 / v9324."))}`;
  }
  if (id === "cidades") {
    const c = cena.dados.cidades, u = d.unidade_desenho, { torres } = alvoCidades();
    const grandes = c.cidades.filter((x) => x[6] >= u), popGrandes = grandes.reduce((s, x) => s + x[6], 0);
    const nomeadas = torres.filter((t) => t.pop >= ROTULO_CIDADE).length, corte = num(ROTULO_CIDADE / 1000, 0);
    return `<p class="kicker">${tx("Onde moram", "Where they live")} · ${esc(tx(c.pesquisa, "2022 Population Census"))}</p>
    <h2>${tx(`${num(100 * (1 - popGrandes / c.populacao_total), 1)}% dos brasileiros moram em municípios com menos de ${unidade} mil habitantes`,
    `${num(100 * (1 - popGrandes / c.populacao_total), 1)}% of Brazilians live in municipalities with fewer than ${unidade} thousand inhabitants`)}</h2>
    <p>${tx(`Cada torre é um dos ${grandes.length} municípios com ${unidade} mil habitantes ou mais, e a altura é a população. As pessoas menores, em tinta fina, são as cidades pequenas de cada região, somadas. Arraste para girar em volta do país e aproxime para ver o nome dos ${nomeadas} municípios com mais de ${corte} mil habitantes.`,
    `Each tower is one of the ${grandes.length} municipalities with ${unidade} thousand inhabitants or more, and its height is the population. The smaller people, in thin ink, are each region's small towns, added together. Drag to orbit the country and zoom in to see the names of the ${nomeadas} municipalities with more than ${corte} thousand inhabitants.`)}</p>
    <ul class="gente-leg" aria-label="${esc(tx("Maiores municípios", "Largest municipalities"))}">${torres.slice(0, 6).map((t) =>
    `<li><span class="leg-b">${BONECO}<span>${esc(t.nome)} (${t.uf})</span><span class="num"><span data-gente="cidades.${esc(t.nome)}" data-valor="${t.pop}">${num(t.pop, 0)}</span></span></span></li>`).join("")}</ul>
    <p class="fonte">${tx("Fonte", "Source")}: IBGE, ${esc(tx(c.pesquisa, "2022 Population Census"))} (${esc(c.codigo)}). ${tx("Regiões geográficas intermediárias: IBGE. A posição de cada município é o centro da sua área, não a sede (cálculo proprietário sobre a malha do IBGE).",
    "Intermediate geographic regions: IBGE. Each municipality is placed at the center of its area, not its seat (proprietary estimate on IBGE's mesh).")}</p>`;
  }
  const m = modelo(id), r = m.rec, T = TEXTOS[id];
  return `<p class="kicker">${tx(...T.k)} · ${esc(pesquisa(r))}</p>
    <h2>${tx(...T.t(r))}</h2>
    <p>${tx(...T.p(r))}</p>
    ${legenda(m)}
    ${T.nota ? `<p class="nota-base">${tx(...T.nota(r, n))}</p>` : ""}
    ${fonte(r, T.extra ? tx(...T.extra) : "")}`;
}
/** Todos os números da página numa tabela de verdade (leitor de tela, conferência, impressão). */
function tabelaFinal() {
  const linhas = [];
  PASSOS.filter((id) => id !== "populacao" && id !== "cidades").forEach((id) => {
    const m = modelo(id), r = m.rec, tema = tx(...TEXTOS[id].k), limpo = (h) => h.replace(/<small>.*?<\/small>/g, "").trim();
    const pct = (g) => { const o = (r.grupos || []).find((x) => x.id === g.id); return o ? num(o.pct, 1) + "%" : "–"; };
    [...m.grupos.map((g) => [g, false]), ...m.fora.map((g) => [g, true])].forEach(([g, fora]) => linhas.push(
      `<tr><td>${esc(tema)}</td><td>${esc(g.nome)}${fora ? ` <small>(${tx("fora da conta", "outside the count")})</small>` : ""}</td><td>${limpo(g.legenda)}</td><td>${fora || id === "renda" ? "–" : pct(g)}</td><td>${esc(r.codigo)}</td><td>${esc(periodo(r))}</td></tr>`));
  });
  const c = cena.dados.cidades;
  c.cidades.filter((x) => x[6] >= ROTULO_CIDADE).forEach((x) => linhas.push(
    `<tr><td>${tx("Cidades", "Cities")}</td><td>${esc(x[1])} (${x[2]})</td><td><span data-gente="cidades.${esc(x[1])}" data-valor="${x[6]}">${num(x[6], 0)}</span></td><td>–</td><td>${esc(c.codigo)}</td><td>${c.periodo}</td></tr>`));
  return `<details class="gente-tabela"><summary>${tx("Todos os números desta página", "All the figures on this page")}</summary>
    <div class="rolar"><table><thead><tr><th>${tx("Tema", "Topic")}</th><th>${tx("Grupo", "Group")}</th><th>${tx("Valor", "Value")}</th><th>${tx("% da base", "% of base")}</th><th>${tx("Tabela do IBGE", "IBGE table")}</th><th>${tx("Referência", "Reference")}</th></tr></thead>
    <tbody>${linhas.join("")}</tbody></table></div></details>`;
}
function escreverPassos() {
  const caixa = document.getElementById("passos");
  caixa.innerHTML = PASSOS.map((id) => `<section class="passo" id="p-${id}" data-passo="${id}">${passoHtml(id)}</section>`).join("");
  const d = cena.dados.recortes;
  document.getElementById("fim").innerHTML = `${tabelaFinal()}<p>${tx(
    `Dados coletados em ${quando(d.coletado_em, false)} e conferidos um a um no IBGE. Esta página não se atualiza sozinha: cada seção mostra a data do seu dado.`,
    `Data collected on ${quando(d.coletado_em, false)} and checked one by one at IBGE. This page does not update itself: each section shows the date of its data.`)}</p>
    <p>${tx("O contorno dos continentes vem do Natural Earth (domínio público) e é só desenho de fundo; o do Brasil e todos os números são do IBGE.",
    "The continents' outline comes from Natural Earth (public domain) and is background drawing only; Brazil's outline and every figure come from IBGE.")}</p>`;
  observar();
}

// ---------------------------------------------------------------- PNG do mapa (sempre em papel branco)
function quebrar(c, texto, largura) {
  const linhas = []; let atual = "";
  texto.split(" ").forEach((p) => { const t = atual ? atual + " " + p : p; if (c.measureText(t).width > largura && atual) { linhas.push(atual); atual = p; } else atual = t; });
  if (atual) linhas.push(atual);
  return linhas;
}
function baixarMapa() {
  if (!cena.dados) return;
  const L = 1200, MX = 40, MY = 150, ML = L - 80, MA = 780;
  const passo = document.getElementById("p-" + cena.passo), texto = (sel) => ((passo.querySelector(sel) || {}).textContent || "").trim().replace(/\s+/g, " ");
  const guardado = { ctx, larg, alt, C, giro: { ...cena.giro }, aproxima: cena.aproxima, desvio: { ...cena.desvio }, destaque: cena.destaque };
  const escala = Math.min(ML / larg, MA / alt), A = Math.round(MY + alt * escala + 250);
  const tela = document.createElement("canvas");
  tela.width = L * 2; tela.height = A * 2;
  const c = tela.getContext("2d");
  const repor = (cores) => { // refaz os alvos com as cores pedidas, sem animação, mantendo giro, aproximação e destaque
    C = cores; irPara(cena.passo, true);
    Object.assign(cena, { giro: { ...guardado.giro }, aproxima: guardado.aproxima, desvio: { ...guardado.desvio }, destaque: guardado.destaque, notasAlfa: 1 });
    avancar(performance.now());
    cena.notasAlfa = 1;
  };
  const claro = coresDe(true);
  c.scale(2, 2); c.fillStyle = rgba(claro.paper); c.fillRect(0, 0, L, A);
  c.fillStyle = rgba(claro.thin); c.font = `500 18px ${FONTE}`; c.textBaseline = "top";
  c.fillText(texto(".kicker"), MX, 30, ML);
  c.fillStyle = rgba(claro.ink); c.font = `300 34px ${SERIFA}`;
  quebrar(c, texto("h2"), ML).slice(0, 2).forEach((l, i) => c.fillText(l, MX, 58 + i * 40));
  // o mapa, na mesma vista que está na tela
  repor(claro);
  c.save(); c.translate(MX + (ML - larg * escala) / 2, MY); c.beginPath(); c.rect(0, 0, larg * escala, alt * escala); c.clip(); c.scale(escala, escala);
  ctx = c; desenhar(true);
  c.restore();
  ctx = guardado.ctx;
  // legenda
  let y = MY + alt * escala + 34, x = MX;
  c.textBaseline = "middle"; c.textAlign = "left"; c.font = `17px ${FONTE}`;
  [...passo.querySelectorAll(".gente-leg .leg-b")].forEach((b) => {
    const partes = [...b.children].filter((e) => e.tagName === "SPAN").map((e) => e.textContent.trim().replace(/\s+/g, " "));
    const rotulo = partes.join(": "), w = c.measureText(rotulo).width + 26;
    if (x + w > L - MX) { x = MX; y += 28; }
    c.fillStyle = b.style.getPropertyValue("--cor") ? rgba(claro.ink) : rgba(claro.thin, 0.6); c.fillRect(x, y - 2, 18, 4);
    c.fillStyle = rgba(claro.ink); c.fillText(rotulo, x + 26, y);
    x += w + 26;
  });
  // fonte, marca e endereço
  c.fillStyle = rgba(claro.thin); c.font = `15px ${FONTE}`; c.textBaseline = "top";
  quebrar(c, texto(".fonte"), L - 380).slice(0, 4).forEach((l, i) => c.fillText(l, MX, A - 100 + i * 20));
  c.fillStyle = rgba(claro.ink); c.font = `400 24px ${SERIFA}`; c.textBaseline = "alphabetic"; c.textAlign = "right";
  c.fillText("Leitura Econômica", L - MX, A - 64);
  const lw = c.measureText("Leitura Econômica").width, ly = A - 43, r = 6, cxl = L - MX - 36; // mesmas medidas de graficos.js
  c.strokeStyle = rgba(claro.ink); c.lineWidth = 2; c.lineCap = "round"; c.lineJoin = "round";
  c.beginPath(); c.moveTo(L - MX - lw, ly); c.lineTo(cxl - r, ly);
  c.bezierCurveTo(cxl + 1.6 * r, ly, cxl + 1.3 * r, ly - 2.4 * r, cxl, ly - 2.4 * r);
  c.bezierCurveTo(cxl - 1.3 * r, ly - 2.4 * r, cxl - 1.6 * r, ly, cxl + r, ly);
  c.lineTo(L, ly); c.stroke();
  c.fillStyle = rgba(claro.thin); c.font = `500 15px ${FONTE}`; c.textAlign = "center";
  c.fillText("leituraeconomica.com", L - MX - lw / 2, A - 19);
  repor(guardado.C);
  document.querySelectorAll("button.leg-b").forEach((b) => b.setAttribute("aria-pressed", String(!!guardado.destaque && b.dataset.grupo === guardado.destaque && b.closest(".passo").dataset.passo === cena.passo)));
  ajustarPalco(); desenhar();
  const a = document.createElement("a");
  a.download = `leitura-economica-gente-${cena.passo}-${estado.idioma}.png`; a.href = tela.toDataURL("image/png"); a.click();
}

let observador = null;
/** O passo ativo é o que cruza a linha no meio da área de texto visível (abaixo do globo, no celular). */
function observar() {
  if (observador) observador.disconnect();
  const palco = document.getElementById("palco").getBoundingClientRect(), topo = document.querySelector(".topo").offsetHeight;
  const aoLado = palco.width < innerWidth * 0.8; // tela larga: o texto rola ao lado do globo
  const linha = aoLado ? (topo + innerHeight) / 2 : topo + palco.height + (innerHeight - topo - palco.height) * 0.35;
  const cima = Math.round(linha), baixo = Math.round(innerHeight - linha - 1);
  observador = new IntersectionObserver((entradas) => {
    entradas.forEach((e) => { if (e.isIntersecting && e.target.dataset.passo !== cena.passo) irPara(e.target.dataset.passo); });
  }, { rootMargin: `-${cima}px 0px -${baixo}px 0px` });
  document.querySelectorAll(".passo").forEach((s) => observador.observe(s));
}

// ---------------------------------------------------------------- arrasto, tema, idioma
/** Aproxima em torno de um ponto do palco (px, py): o que está debaixo do cursor continua debaixo dele. */
function aproximar(fator, px = larg / 2, py = alt / 2) {
  const novo = Math.max(1, Math.min(8, cena.aproxima * fator)), f = novo / cena.aproxima;
  cena.desvio.x = px - larg / 2 - (px - larg / 2 - cena.desvio.x) * f;
  cena.desvio.y = py - alt / 2 - (py - alt / 2 - cena.desvio.y) * f;
  cena.aproxima = novo;
  if (novo <= 1.01) cena.desvio = { x: 0, y: 0 };
  ajustarPalco();
  pedir();
}
/** Cursor, dica e toque de acordo com o que o arrasto faz neste passo. */
function ajustarPalco() {
  const modo = ARRASTO[cena.passo], perto = cena.aproxima > 1.01;
  // no tamanho normal o dedo na vertical rola a página; aproximado, move o mapa
  canvas.style.touchAction = perto ? "none" : "pan-y";
  canvas.style.cursor = modo || perto ? "grab" : "default";
  const dica = document.querySelector(".gente-dica");
  const [pt, en] = modo === "orbita" ? ["arraste para girar · duplo clique aproxima", "drag to orbit · double-click to zoom"]
    : modo === "globo" ? ["arraste para girar o globo", "drag to spin the globe"]
      : ["duplo clique aproxima", "double-click to zoom"];
  dica.dataset.pt = pt; dica.dataset.en = en; dica.textContent = tx(pt, en);
}
function ligarArrasto() {
  const dedos = new Map();
  let de = null, pinca = null;
  const local = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  canvas.addEventListener("pointerdown", (e) => {
    dedos.set(e.pointerId, [e.clientX, e.clientY]);
    canvas.setPointerCapture(e.pointerId);
    canvas.classList.add("arrastando");
    de = { x: e.clientX, y: e.clientY, giro: { ...cena.giro }, desvio: { ...cena.desvio } };
    pinca = null;
  });
  canvas.addEventListener("pointermove", (e) => {
    if (!dedos.has(e.pointerId)) return;
    dedos.set(e.pointerId, [e.clientX, e.clientY]);
    if (dedos.size === 2) { // pinça: aproxima no meio dos dois dedos e acompanha o deslocamento
      const [a, b] = [...dedos.values()], r = canvas.getBoundingClientRect();
      const dist = Math.hypot(a[0] - b[0], a[1] - b[1]), mx = (a[0] + b[0]) / 2 - r.left, my = (a[1] + b[1]) / 2 - r.top;
      if (pinca) { cena.desvio.x += mx - pinca.mx; cena.desvio.y += my - pinca.my; aproximar(dist / pinca.dist, mx, my); }
      pinca = { dist, mx, my };
      return;
    }
    if (!de) return;
    const dx = e.clientX - de.x, dy = e.clientY - de.y, modo = ARRASTO[cena.passo], perto = cena.aproxima > 1.01;
    const vertical = e.pointerType !== "touch" || perto; // no toque sem aproximação, a vertical é da rolagem
    if (e.shiftKey || (!modo && perto)) { // mover o mapa
      cena.desvio.x = de.desvio.x + dx;
      if (vertical) cena.desvio.y = de.desvio.y + dy;
    } else if (modo === "orbita") { // girar em volta do Brasil e inclinar
      cena.giro.az = de.giro.az + dx * 0.3;
      if (vertical) cena.giro.tilt = Math.max(10 - cena.cam.tilt, Math.min(68 - cena.cam.tilt, de.giro.tilt + dy * 0.2));
    } else if (modo === "globo") { // girar o globo inteiro
      const R = camera().R;
      cena.giro.lon = de.giro.lon - dx / (R * RAD);
      if (vertical) cena.giro.lat = Math.max(-60, Math.min(60, de.giro.lat + dy / (R * RAD)));
    } else return;
    pedir();
  });
  const soltar = (e) => { dedos.delete(e.pointerId); pinca = null; de = null; if (!dedos.size) canvas.classList.remove("arrastando"); };
  canvas.addEventListener("pointerup", soltar);
  canvas.addEventListener("pointercancel", soltar);
  // Ctrl + roda (ou a pinça do touchpad) e o duplo clique aproximam no ponto; a roda sozinha continua rolando a página
  canvas.addEventListener("wheel", (e) => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); aproximar(e.deltaY < 0 ? 1.2 : 1 / 1.2, ...local(e)); }, { passive: false });
  canvas.addEventListener("dblclick", (e) => aproximar(e.shiftKey ? 1 / 1.8 : 1.8, ...local(e)));
  document.getElementById("z-mais").addEventListener("click", () => aproximar(1.5));
  document.getElementById("z-menos").addEventListener("click", () => aproximar(1 / 1.5));
  document.getElementById("z-volta").addEventListener("click", () => { cena.giro = { lon: 0, lat: 0, az: 0, tilt: 0 }; aproximar(0); });
  document.getElementById("z-png").addEventListener("click", baixarMapa);
  // teclado no palco: setas giram (onde há giro), + e − aproximam, 0 volta
  document.getElementById("palco").addEventListener("keydown", (e) => {
    const modo = ARRASTO[cena.passo], seta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (e.key === "+" || e.key === "=") aproximar(1.5);
    else if (e.key === "-") aproximar(1 / 1.5);
    else if (e.key === "0") { cena.giro = { lon: 0, lat: 0, az: 0, tilt: 0 }; aproximar(0); }
    else if (seta && modo === "orbita") { cena.giro.az += seta[0] * 10; cena.giro.tilt = Math.max(10 - cena.cam.tilt, Math.min(68 - cena.cam.tilt, cena.giro.tilt + seta[1] * 5)); pedir(); }
    else if (seta && modo === "globo") { cena.giro.lon += seta[0] * 10; cena.giro.lat = Math.max(-60, Math.min(60, cena.giro.lat - seta[1] * 10)); pedir(); }
    else return;
    e.preventDefault();
  });
  // legenda: clicar num grupo destaca as pessoas dele; clicar de novo desfaz
  document.getElementById("passos").addEventListener("click", (e) => {
    const b = e.target.closest("button.leg-b");
    if (!b || b.closest(".passo").dataset.passo !== cena.passo) return;
    cena.destaque = cena.destaque === b.dataset.grupo ? null : b.dataset.grupo;
    document.querySelectorAll("button.leg-b").forEach((x) => x.setAttribute("aria-pressed", String(x === b && !!cena.destaque)));
    pedir();
  });
}
function repintar() {
  lerCores();
  if (cena.dados && cena.passo) irPara(cena.passo, true);
  else desenhar();
}

/** Para a verificação externa (tests/verify_gente.py --tela): os números marcados na página e os títulos. */
window.rbTelaGente = () => ({
  idioma: estado.idioma,
  itens: [...document.querySelectorAll("[data-gente]")].map((e) => ({ id: e.dataset.gente, valor: e.dataset.valor, texto: e.textContent.trim() })),
  titulos: [...document.querySelectorAll(".passo")].map((s) => ({ passo: s.dataset.passo, h2: (s.querySelector("h2") || {}).textContent || "",
    texto: [...s.querySelectorAll("p:not(.kicker):not(.fonte)")].map((p) => p.textContent).join(" ") })),
});

async function iniciar() {
  definirIdioma(idiomaInicial());
  ligarTema();
  canvas = document.getElementById("globo");
  lerCores();
  const menu = document.getElementById("menu"), largo = matchMedia("(min-width: 72rem)");
  const topo = () => document.documentElement.style.setProperty("--topo-h", document.querySelector(".topo").offsetHeight + "px");
  const ajustarMenu = () => { menu.open = largo.matches; topo(); };
  largo.addEventListener("change", ajustarMenu);
  menu.addEventListener("toggle", topo);
  menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => { if (!largo.matches) menu.open = false; }));
  ajustarMenu();
  new ResizeObserver(() => { medir(); if (cena.dados) observar(); }).observe(canvas);
  ligarArrasto();
  document.getElementById("b-idioma").addEventListener("click", () => {
    definirIdioma(estado.idioma === "pt" ? "en" : "pt");
    if (cena.dados) { const onde = cena.passo; escreverPassos(); irPara(onde, true); } else ajustarPalco();
  });
  document.addEventListener("temamudou", repintar);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", repintar);
  try {
    await descobrirBase();
    const [recortes, cidades, malha, mundo] = await Promise.all(["recortes", "cidades", "malha_br", "mundo"].map((f) => ler(`gente/${f}.json`)));
    cena.dados = { recortes, cidades };
    cena.geo = decodificar(malha.topojson);
    cena.mundo = semLitoralDoBrasil(mundo.aneis, cena.geo);
    cena.n = recortes.n_pessoas;
    const inicio = lugares(cena.geo, cena.n).pts;
    cena.pessoas = inicio.map(([lon, lat]) => ({ lon, lat, pilha: 0, cor: C.ink, alfa: 1, esc: 1 }));
    escreverPassos();
    irPara(cena.passo || "populacao", true);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(desenhar);
  } catch (e) {
    document.getElementById("estado").textContent = tx("Não foi possível ler os dados.", "Data could not be read.");
    console.error(e);
  }
}
iniciar();
