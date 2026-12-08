// Gráficos em <canvas>, sem biblioteca externa. Linha, degrau, barras e faixa; legenda em HTML;
// dica ao passar o dedo/mouse; download em PNG com título, fonte e data; link direto.
import { estado, num, ref, tx, esc } from "./nucleo.js";

// As cores vêm das variáveis do CSS (estilo.css), para o gráfico acompanhar o tema claro ou escuro.
// Ordem das séries: tinta, ocre, petróleo, grafite. O lápis vermelho não é série: marca o que pede atenção.
const NOMES = ["paper", "wash", "ink", "thin", "faint", "grid", "grid2", "pencil", "petrol", "ochre", "graphite"];
let memoCores = {};
function cores(claro = false) {
  const chave = claro ? "claro" : "tema";
  if (!memoCores[chave]) {
    const caixa = document.createElement("span"), prova = document.createElement("span");
    if (claro) caixa.className = "tema-claro"; // o PNG baixado sai sempre no papel branco
    caixa.style.cssText = "position:absolute;visibility:hidden";
    caixa.appendChild(prova); document.body.appendChild(caixa);
    const c = {};
    NOMES.forEach((n) => { prova.style.color = `var(--${n})`; c[n] = getComputedStyle(prova).color; });
    caixa.remove();
    c.series = [c.ink, c.ochre, c.petrol, c.graphite];
    memoCores[chave] = c;
  }
  return memoCores[chave];
}
const FONTE = `"Figtree", "Helvetica Neue", Arial, sans-serif`, SERIFA = `"Newsreader", "Iowan Old Style", Georgia, serif`;
const registro = new Map(); // id -> configuração (para redesenhar ao trocar idioma, período ou tamanho)
const vivos = new Set();    // funções de redesenho dos gráficos que estão na página
const jaDesenhados = new Set(); // gráficos cuja linha já foi desenhada pela caneta (não repete)
const DURACAO = 1600;
const semMovimento = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const trocouTema = () => { memoCores = {}; vivos.forEach((f) => f()); };
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", trocouTema);
document.addEventListener("temamudou", trocouTema);
/** Quanto da linha a caneta já desenhou (0 a 1). */
function progresso(cfg) {
  if (cfg.inicio === undefined) return 0;
  if (cfg.inicio === null) return 1;
  const p = Math.min(1, (performance.now() - cfg.inicio) / DURACAO);
  return p < 0.5 ? 2 * p * p : 1 - 2 * (1 - p) * (1 - p);
}

/**
 * Monta o HTML de um gráfico. cfg:
 *  id, titulo, sub, fonte, data (ISO), freq, casas, original (bool),
 *  series: [{ nome, pontos: [[iso, v]], tipo: "linha" | "degrau" | "barra", cor, tracejado }],
 *  faixa: { nome, min: [[iso, v]], max: [[iso, v]] }, linhaRef: { valor, nome }, periodo: "5a" | "1a" | "tudo"
 */
export function grafico(cfg) {
  cfg.periodo = cfg.periodo || "5a";
  registro.set(cfg.id, cfg);
  const botoes = [["1a", tx("1 ano", "1y")], ["5a", tx("5 anos", "5y")], ["tudo", tx("Tudo", "All")]]
    .map(([p, r]) => `<button type="button" class="mini" data-periodo="${p}" aria-pressed="${cfg.periodo === p}">${r}</button>`).join("");
  return `<figure class="grafico" id="${cfg.id}">
    <div class="cab"><h3>${esc(cfg.titulo)} ${cfg.original ? `<span class="original">${tx("cálculo proprietário", "proprietary estimate")}</span>` : ""}</h3>
      <div class="periodos" role="group" aria-label="${tx("Período do gráfico", "Chart period")}">${botoes}</div></div>
    <p class="sub">${esc(cfg.sub || "")}</p>
    <div class="tela"><canvas role="img" aria-label=""></canvas></div>
    <ul class="legenda"></ul>
    <figcaption>${tx("Fonte", "Source")}: ${esc(cfg.fonte)}. ${tx("Dado de referência", "Reference date")}: ${ref(cfg.data, cfg.freq)}.</figcaption>
    <div class="acoes">
      <button type="button" class="mini" data-acao="png">${tx("Baixar PNG", "Download PNG")}</button>
      <button type="button" class="mini" data-acao="link">${tx("Copiar link", "Copy link")}</button>
    </div>
    <details class="dados"><summary>${tx("Ver os últimos valores em tabela", "Show latest values as a table")}</summary><div class="tab"></div></details>
  </figure>`;
}

/** Liga os gráficos recém-inseridos dentro de `raiz` (desenho, botões, redimensionamento). */
export function ligarGraficos(raiz) {
  raiz.querySelectorAll("figure.grafico").forEach((fig) => {
    const cfg = registro.get(fig.id);
    if (!cfg || fig.dataset.ligado) return;
    fig.dataset.ligado = "1";
    const canvas = fig.querySelector("canvas");
    const redesenhar = () => {
      if (!fig.isConnected) { vivos.delete(redesenhar); return; }
      desenhar(canvas, cfg); legenda(fig, cfg); tabela(fig, cfg);
    };
    vivos.add(redesenhar);
    new ResizeObserver(redesenhar).observe(canvas);
    // a linha se desenha uma vez, quando o gráfico entra na tela
    if (jaDesenhados.has(cfg.id) || semMovimento()) cfg.inicio = null;
    else {
      const fim = () => { if (cfg.inicio !== null) { cfg.inicio = null; jaDesenhados.add(cfg.id); desenhar(canvas, cfg); } };
      const ver = new IntersectionObserver((entradas) => {
        if (!entradas.some((e) => e.isIntersecting)) return;
        ver.disconnect();
        cfg.inicio = performance.now();
        const quadro = () => { if (cfg.inicio === null) return; desenhar(canvas, cfg); if (progresso(cfg) < 1) requestAnimationFrame(quadro); else fim(); };
        requestAnimationFrame(quadro);
        setTimeout(fim, DURACAO + 400); // garante o gráfico completo mesmo com a aba em segundo plano
      }, { threshold: 0.2 });
      ver.observe(canvas);
    }
    fig.querySelectorAll("[data-periodo]").forEach((b) => b.addEventListener("click", () => {
      cfg.periodo = b.dataset.periodo;
      fig.querySelectorAll("[data-periodo]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      redesenhar();
    }));
    fig.querySelector('[data-acao="png"]').addEventListener("click", () => baixarPng(cfg));
    fig.querySelector('[data-acao="link"]').addEventListener("click", async (ev) => {
      const url = location.origin + location.pathname + "#" + cfg.id;
      try { await navigator.clipboard.writeText(url); ev.target.textContent = tx("Link copiado", "Link copied"); }
      catch (e) { location.hash = cfg.id; ev.target.textContent = tx("Link na barra de endereço", "Link is in the address bar"); }
      setTimeout(() => { ev.target.textContent = tx("Copiar link", "Copy link"); }, 2500);
    });
    dica(fig, canvas, cfg);
    redesenhar();
  });
}

// ---------------------------------------------------------------- preparação dos dados
function corte(cfg) {
  const fim = todasDatas(cfg).at(-1);
  if (!fim || cfg.periodo === "tudo") return "0000";
  const d = new Date(fim + "T12:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() - (cfg.periodo === "1a" ? 1 : 5));
  return d.toISOString().slice(0, 10);
}
function todasDatas(cfg) {
  const s = new Set();
  cfg.series.forEach((x) => x.pontos.forEach((p) => s.add(p[0])));
  return [...s].sort();
}
function visiveis(cfg) {
  const c = corte(cfg);
  const filtra = (pts) => pts.filter((p) => p[0] >= c && p[1] !== null);
  return {
    series: cfg.series.map((s, i) => ({ ...s, indice: i, pontos: filtra(s.pontos) })),
    faixa: cfg.faixa ? { ...cfg.faixa, min: filtra(cfg.faixa.min), max: filtra(cfg.faixa.max) } : null,
  };
}
const tempo = (iso) => Date.parse(iso + "T12:00:00Z");
function passoBonito(amplitude, alvo) {
  const bruto = amplitude / alvo, pot = 10 ** Math.floor(Math.log10(bruto)), f = bruto / pot;
  return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * pot;
}

// ---------------------------------------------------------------- desenho
function desenhar(canvas, cfg, opc = {}) {
  const dpr = opc.dpr || window.devicePixelRatio || 1;
  const larg = opc.largura || canvas.clientWidth, alt = opc.altura || canvas.clientHeight;
  if (!larg || !alt) return null;
  if (!opc.ctx) { canvas.width = Math.round(larg * dpr); canvas.height = Math.round(alt * dpr); }
  const ctx = opc.ctx || canvas.getContext("2d");
  const c = opc.cores || cores(), p = opc.ctx ? 1 : progresso(cfg);
  ctx.save();
  if (!opc.ctx) ctx.scale(dpr, dpr);
  ctx.translate(opc.x || 0, opc.y || 0);
  if (!opc.ctx) ctx.clearRect(0, 0, larg, alt);
  const vis = visiveis(cfg), faixa = vis.faixa;
  const series = vis.series.map((s) => ({ ...s, cor: s.cor || c.series[s.indice % c.series.length] }));
  const pontos = series.flatMap((s) => s.pontos).concat(faixa ? faixa.min.concat(faixa.max) : []);
  const m = { e: 44, d: 22, c: 20, b: 22 };
  ctx.font = `12px ${FONTE}`;
  if (!pontos.length) { ctx.fillStyle = c.thin; ctx.fillText(tx("Sem dados no período", "No data in this period"), m.e, alt / 2); ctx.restore(); return null; }
  let lo = Math.min(...pontos.map((q) => q[1])), hi = Math.max(...pontos.map((q) => q[1]));
  if (cfg.linhaRef) { lo = Math.min(lo, cfg.linhaRef.valor); hi = Math.max(hi, cfg.linhaRef.valor); }
  if (series.some((s) => s.tipo === "barra")) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
  if (hi === lo) { hi += 1; lo -= 1; }
  const passo = passoBonito(hi - lo, 4);
  lo = Math.floor(lo / passo) * passo; hi = Math.ceil(hi / passo) * passo;
  const t0 = Math.min(...pontos.map((q) => tempo(q[0]))), t1 = Math.max(...pontos.map((q) => tempo(q[0])));
  const x0 = m.e, x1 = larg - m.d, yTopo = m.c, yBase = alt - m.b;
  const XT = (t) => x0 + ((t - t0) / Math.max(1, t1 - t0)) * (x1 - x0);
  const X = (iso) => XT(tempo(iso));
  const Y = (v) => yTopo + (1 - (v - lo) / (hi - lo)) * (yBase - yTopo);
  const casasEixo = passo < 1 ? (passo < 0.1 ? 2 : 1) : 0;
  const reta = (xa, ya, xb, yb) => { ctx.moveTo(xa, ya); ctx.lineTo(xb, yb); };
  const fino = (n) => Math.round(n) + 0.5;

  // marcas do eixo X: anos (ou meses, quando o período é curto)
  const anos = (t1 - t0) / (365.25 * 864e5);
  const d0 = new Date(t0), marcas = [];
  if (anos > 1.6) {
    const pula = Math.max(1, Math.ceil(anos / Math.max(2, Math.floor((larg - m.e) / 56))));
    for (let a = d0.getUTCFullYear() + 1; Date.UTC(a, 0, 1) <= t1; a += pula) marcas.push([Date.UTC(a, 0, 1), String(a)]);
  } else {
    const nMeses = Math.max(1, Math.round(anos * 12)), pula = Math.max(1, Math.ceil(nMeses / Math.max(2, Math.floor((larg - m.e) / 60))));
    for (let k = 1; k <= nMeses; k += pula) {
      const d = new Date(Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth() + k, 1));
      if (d.getTime() <= t1) marcas.push([d.getTime(), ref(d.toISOString().slice(0, 10), "mensal")]);
    }
  }

  // papel quadriculado só atrás dos dados, alinhado a eles: linhas grossas nas marcas dos eixos,
  // finas nas subdivisões (meio passo no eixo Y; meses, trimestres ou anos no eixo X)
  ctx.fillStyle = c.paper; ctx.fillRect(x0, yTopo, x1 - x0, yBase - yTopo);
  ctx.lineWidth = 1; ctx.setLineDash([]);
  ctx.strokeStyle = c.grid; ctx.beginPath();
  for (let v = lo + passo / 2; v < hi; v += passo) reta(x0, fino(Y(v)), x1, fino(Y(v)));
  const pxMes = (x1 - x0) / Math.max(1, anos * 12), unidade = [1, 3, 6, 12, 24, 60, 120].find((u) => u * pxMes >= 16) || 120;
  for (let k = d0.getUTCFullYear() * 12 + d0.getUTCMonth() + 1; ; k++) {
    const t = Date.UTC(Math.floor(k / 12), k % 12, 1);
    if (t >= t1) break;
    if (k % unidade === 0) reta(fino(XT(t)), yTopo, fino(XT(t)), yBase);
  }
  ctx.stroke();
  ctx.strokeStyle = c.grid2; ctx.beginPath();
  for (let v = lo; v <= hi + passo / 2; v += passo) reta(x0, fino(Y(v)), x1, fino(Y(v)));
  marcas.forEach(([t]) => reta(fino(XT(t)), yTopo, fino(XT(t)), yBase));
  ctx.rect(fino(x0), fino(yTopo), Math.round(x1 - x0), Math.round(yBase - yTopo));
  ctx.stroke();
  if (lo < 0 && hi > 0) { ctx.strokeStyle = c.thin; ctx.beginPath(); reta(x0, fino(Y(0)), x1, fino(Y(0))); ctx.stroke(); }
  // rótulos dos eixos
  ctx.fillStyle = c.thin; ctx.textBaseline = "middle"; ctx.textAlign = "right";
  for (let v = lo; v <= hi + passo / 2; v += passo) ctx.fillText(num(v, casasEixo), x0 - 6, Y(v));
  ctx.textAlign = "center"; ctx.textBaseline = "top";
  marcas.forEach(([t, r]) => ctx.fillText(r, Math.min(x1 - 14, Math.max(x0 + 14, XT(t))), yBase + 6));

  // faixa (mínimo–máximo)
  if (faixa && faixa.min.length) {
    ctx.fillStyle = c.faint; ctx.beginPath();
    faixa.max.forEach((q, i) => (i ? ctx.lineTo(X(q[0]), Y(q[1])) : ctx.moveTo(X(q[0]), Y(q[1]))));
    [...faixa.min].reverse().forEach((q) => ctx.lineTo(X(q[0]), Y(q[1])));
    ctx.closePath(); ctx.fill();
  }
  // linha de referência (meta, zero): pontilhada, em tinta fina
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  if (cfg.linhaRef) {
    ctx.strokeStyle = c.thin; ctx.setLineDash([2, 6]); ctx.lineWidth = 1.5;
    ctx.beginPath(); reta(x0, Y(cfg.linhaRef.valor), x1, Y(cfg.linhaRef.valor)); ctx.stroke();
    ctx.setLineDash([]);
  }
  // séries: a caneta desenha da esquerda para a direita
  ctx.save();
  if (p < 1) { ctx.beginPath(); ctx.rect(0, 0, x0 + (x1 - x0) * p, alt); ctx.clip(); }
  series.forEach((s, i) => {
    if (!s.pontos.length) return;
    if (s.tipo === "barra") {
      // barras: contorno com hachura de caneta, nunca preenchimento chapado; negativas em lápis vermelho
      const w = Math.max(1.5, Math.min(18, ((x1 - x0) / s.pontos.length) * 0.7));
      s.pontos.forEach((q) => {
        const bx = X(q[0]) - w / 2, by = Math.min(Y(0), Y(q[1])), bh = Math.abs(Y(q[1]) - Y(0)) || 1;
        ctx.strokeStyle = ctx.fillStyle = q[1] < 0 ? c.pencil : s.cor;
        if (w < 5) { ctx.fillRect(bx, by, w, bh); return; }
        ctx.save(); ctx.beginPath(); ctx.rect(bx, by, w, bh); ctx.clip();
        ctx.lineWidth = 1; ctx.beginPath();
        for (let k = -bh; k < w + 4; k += 4) reta(bx + k, by + bh, bx + k + bh, by);
        ctx.stroke(); ctx.restore();
        ctx.lineWidth = 1.5; ctx.strokeRect(bx, by, w, bh);
      });
      return;
    }
    ctx.strokeStyle = s.cor; ctx.lineWidth = i === 0 ? 2.5 : 1.8;
    ctx.setLineDash(s.tracejado ? [5, 4] : []);
    ctx.beginPath();
    s.pontos.forEach((q, k) => {
      const x = X(q[0]), y = Y(q[1]);
      if (!k) ctx.moveTo(x, y);
      else { if (s.tipo === "degrau") ctx.lineTo(x, Y(s.pontos[k - 1][1])); ctx.lineTo(x, y); }
    });
    const u = s.pontos.at(-1), ux = X(u[0]), uy = Y(u[1]);
    if (i === 0 && !s.tracejado) {
      // a linha principal termina num laço, sem tirar a caneta do papel
      const r = 4.5, cx = ux + r;
      ctx.bezierCurveTo(cx + 1.6 * r, uy, cx + 1.3 * r, uy - 2.4 * r, cx, uy - 2.4 * r);
      ctx.bezierCurveTo(cx - 1.3 * r, uy - 2.4 * r, cx - 1.6 * r, uy, cx + r, uy);
      ctx.stroke();
    } else {
      ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = c.paper; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(ux, uy, 3, 0, 6.3); ctx.fill(); ctx.stroke();
    }
    ctx.setLineDash([]);
  });
  ctx.restore();
  ctx.restore();
  const descricao = series.filter((s) => s.pontos.length).map((s) => `${s.nome}: ${num(s.pontos.at(-1)[1], cfg.casas ?? 1)} (${ref(s.pontos.at(-1)[0], cfg.freq)})`).join("; ");
  if (!opc.ctx) canvas.setAttribute("aria-label", `${cfg.titulo}. ${cfg.sub || ""}. ${descricao}.`);
  return { X, Y, t0, t1, m, larg, alt, series, cores: c };
}

function legenda(fig, cfg) {
  const { series, faixa } = visiveis(cfg), c = cores();
  const itens = series.filter((s) => s.pontos.length).map((s) =>
    `<li><i style="background:${s.cor || c.series[s.indice % c.series.length]}"></i>${esc(s.nome)}: <b>${num(s.pontos.at(-1)[1], cfg.casas ?? 1)}</b></li>`);
  if (faixa && faixa.min.length) itens.push(`<li><i style="background:${c.faint};height:.7rem"></i>${esc(faixa.nome)}</li>`);
  if (cfg.linhaRef) itens.push(`<li><i style="background:repeating-linear-gradient(90deg, ${c.thin} 0 2px, transparent 2px 5px)"></i>${esc(cfg.linhaRef.nome)}: <b>${num(cfg.linhaRef.valor, cfg.casas ?? 1)}</b></li>`);
  fig.querySelector(".legenda").innerHTML = itens.join("");
}

function tabela(fig, cfg) {
  const datas = todasDatas(cfg).slice(-8);
  const cab = cfg.series.map((s) => `<th scope="col">${esc(s.nome)}</th>`).join("");
  const linhas = datas.map((d) => `<tr><th scope="row">${ref(d, cfg.freq)}</th>${cfg.series.map((s) => {
    const p = s.pontos.find((x) => x[0] === d);
    return `<td>${p ? num(p[1], cfg.casas ?? 1) : "–"}</td>`;
  }).join("")}</tr>`).join("");
  fig.querySelector(".tab").innerHTML = `<table><thead><tr><th scope="col">${tx("Período", "Period")}</th>${cab}</tr></thead><tbody>${linhas}</tbody></table>`;
}

function dica(fig, canvas, cfg) {
  const tela = fig.querySelector(".tela");
  const caixa = document.createElement("div");
  caixa.className = "dica"; caixa.hidden = true; tela.appendChild(caixa);
  const mostrar = (ev) => {
    const g = desenhar(canvas, cfg);
    if (!g) return;
    const r = canvas.getBoundingClientRect(), x = ev.clientX - r.left;
    const t = g.t0 + ((x - g.m.e) / Math.max(1, g.larg - g.m.e - g.m.d)) * (g.t1 - g.t0);
    const linhas = [];
    let dataPerto = null;
    g.series.forEach((s) => {
      if (!s.pontos.length) return;
      const p = s.pontos.reduce((a, b) => (Math.abs(tempo(b[0]) - t) < Math.abs(tempo(a[0]) - t) ? b : a));
      dataPerto = dataPerto || p[0];
      linhas.push(`${esc(s.nome)}: <b>${num(p[1], cfg.casas ?? 1)}</b> <small>(${ref(p[0], cfg.freq)})</small>`);
    });
    if (!dataPerto) return;
    const ctx = canvas.getContext("2d"), dpr = window.devicePixelRatio || 1;
    ctx.save(); ctx.scale(dpr, dpr); ctx.strokeStyle = g.cores.thin; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(g.X(dataPerto), g.m.c); ctx.lineTo(g.X(dataPerto), g.alt - g.m.b); ctx.stroke(); ctx.restore();
    caixa.innerHTML = linhas.join("<br>"); caixa.hidden = false;
    const meio = caixa.offsetWidth / 2;
    caixa.style.left = Math.max(meio, Math.min(g.larg - meio, g.X(dataPerto))) + "px"; caixa.style.top = "0px";
  };
  canvas.addEventListener("pointermove", mostrar);
  canvas.addEventListener("pointerdown", mostrar);
  canvas.addEventListener("pointerleave", () => { caixa.hidden = true; desenhar(canvas, cfg); });
}

// ---------------------------------------------------------------- PNG
function baixarPng(cfg) {
  const L = 1200, A = 675, tela = document.createElement("canvas"), c = cores(true);
  tela.width = L * 2; tela.height = A * 2;
  const ctx = tela.getContext("2d");
  ctx.scale(2, 2); ctx.fillStyle = c.paper; ctx.fillRect(0, 0, L, A);
  ctx.fillStyle = c.ink; ctx.font = `300 34px ${SERIFA}`; ctx.textBaseline = "top";
  ctx.fillText(cfg.titulo, 40, 30, L - 80);
  ctx.fillStyle = c.thin; ctx.font = `18px ${FONTE}`;
  ctx.fillText(cfg.sub || "", 40, 76, L - 80);
  desenhar(null, cfg, { ctx, x: 40, y: 112, largura: L - 80, altura: A - 250, dpr: 2, cores: c });
  // legenda
  const { series } = visiveis(cfg);
  let x = 40; const y = A - 122;
  ctx.font = `17px ${FONTE}`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
  series.filter((s) => s.pontos.length).forEach((s) => {
    const texto = `${s.nome}: ${num(s.pontos.at(-1)[1], cfg.casas ?? 1)}`;
    ctx.fillStyle = s.cor || c.series[s.indice % c.series.length]; ctx.fillRect(x, y - 2, 22, 4);
    ctx.fillStyle = c.ink; ctx.fillText(texto, x + 30, y);
    x += 30 + ctx.measureText(texto).width + 28;
  });
  ctx.fillStyle = c.thin; ctx.font = `15px ${FONTE}`; ctx.textBaseline = "top";
  const rodape = `${tx("Fonte", "Source")}: ${cfg.fonte}. ${tx("Dado de referência", "Reference date")}: ${ref(cfg.data, cfg.freq)}.` +
    (cfg.original ? ` ${tx("Cálculo proprietário.", "Proprietary estimate.")}` : "");
  quebrar(ctx, rodape, L - 320).slice(0, 3).forEach((linha, i) => ctx.fillText(linha, 40, A - 86 + i * 20));
  // marca: o nome e a linha de caneta, que dá um laço e sai pela direita
  ctx.fillStyle = c.ink; ctx.font = `400 24px ${SERIFA}`; ctx.textBaseline = "alphabetic"; ctx.textAlign = "right";
  ctx.fillText("Leitura Econômica", L - 40, A - 58);
  const lw = ctx.measureText("Leitura Econômica").width, ly = A - 37, r = 6, cx = L - 76; // a linha fica 21 px abaixo da base do nome
  ctx.strokeStyle = c.ink; ctx.lineWidth = 2; ctx.lineCap = "round"; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(L - 40 - lw, ly); ctx.lineTo(cx - r, ly);
  ctx.bezierCurveTo(cx + 1.6 * r, ly, cx + 1.3 * r, ly - 2.4 * r, cx, ly - 2.4 * r);
  ctx.bezierCurveTo(cx - 1.3 * r, ly - 2.4 * r, cx - 1.6 * r, ly, cx + r, ly);
  ctx.lineTo(L, ly); ctx.stroke();
  ctx.fillStyle = c.thin; ctx.font = `500 15px ${FONTE}`; ctx.textBaseline = "alphabetic"; ctx.textAlign = "center";
  ctx.fillText("leituraeconomica.com", L - 40 - lw / 2, A - 13); // centrado sob o nome
  const a = document.createElement("a");
  a.download = `leitura-economica-${cfg.id}-${estado.idioma}.png`; a.href = tela.toDataURL("image/png"); a.click();
}
function quebrar(ctx, texto, largura) {
  const linhas = []; let atual = "";
  texto.split(" ").forEach((p) => {
    if (ctx.measureText(atual + " " + p).width > largura && atual) { linhas.push(atual); atual = p; } else atual = atual ? atual + " " + p : p;
  });
  if (atual) linhas.push(atual);
  return linhas;
}
