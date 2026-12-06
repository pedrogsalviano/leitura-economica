// Gráficos em <canvas>, sem biblioteca externa. Linha, degrau, barras e faixa; legenda em HTML;
// dica ao passar o dedo/mouse; download em PNG com título, fonte e data; link direto.
import { estado, num, ref, tx, esc } from "./nucleo.js";

export const CORES = ["#1C3A27", "#5E7C2A", "#B5D334", "#8B8C84", "#D9CBA6", "#D8572A"];
const GRADE = "#DAD9D1", ROTULO = "#6B6D66", TOMATE = "#D8572A";
const registro = new Map(); // id -> configuração (para redesenhar ao trocar idioma, período ou tamanho)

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
    <div class="cab"><h3>${esc(cfg.titulo)} ${cfg.original ? `<span class="original">${tx("cálculo Rio Brembo", "Rio Brembo estimate")}</span>` : ""}</h3>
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
    const redesenhar = () => { desenhar(canvas, cfg); legenda(fig, cfg); tabela(fig, cfg); };
    new ResizeObserver(redesenhar).observe(canvas);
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
    series: cfg.series.map((s, i) => ({ ...s, cor: s.cor || CORES[i % CORES.length], pontos: filtra(s.pontos) })),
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
  ctx.save();
  if (!opc.ctx) ctx.scale(dpr, dpr);
  ctx.translate(opc.x || 0, opc.y || 0);
  if (!opc.ctx) ctx.clearRect(0, 0, larg, alt);
  const { series, faixa } = visiveis(cfg);
  const pontos = series.flatMap((s) => s.pontos).concat(faixa ? faixa.min.concat(faixa.max) : []);
  const m = { e: 44, d: 12, c: 8, b: 22 };
  ctx.font = `12px "Hanken Grotesk", system-ui, sans-serif`;
  if (!pontos.length) { ctx.fillStyle = ROTULO; ctx.fillText(tx("Sem dados no período", "No data in this period"), m.e, alt / 2); ctx.restore(); return null; }
  let lo = Math.min(...pontos.map((p) => p[1])), hi = Math.max(...pontos.map((p) => p[1]));
  if (cfg.linhaRef) { lo = Math.min(lo, cfg.linhaRef.valor); hi = Math.max(hi, cfg.linhaRef.valor); }
  if (series.some((s) => s.tipo === "barra")) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
  if (hi === lo) { hi += 1; lo -= 1; }
  const passo = passoBonito(hi - lo, 4);
  lo = Math.floor(lo / passo) * passo; hi = Math.ceil(hi / passo) * passo;
  const t0 = Math.min(...pontos.map((p) => tempo(p[0]))), t1 = Math.max(...pontos.map((p) => tempo(p[0])));
  const X = (iso) => m.e + ((tempo(iso) - t0) / Math.max(1, t1 - t0)) * (larg - m.e - m.d);
  const Y = (v) => m.c + (1 - (v - lo) / (hi - lo)) * (alt - m.c - m.b);
  const casasEixo = passo < 1 ? (passo < 0.1 ? 2 : 1) : 0;

  // grade e eixo Y
  ctx.lineWidth = 1; ctx.textBaseline = "middle"; ctx.textAlign = "right";
  for (let v = lo; v <= hi + passo / 2; v += passo) {
    ctx.strokeStyle = Math.abs(v) < passo / 1e6 ? "#8B8C84" : GRADE;
    ctx.beginPath(); ctx.moveTo(m.e, Y(v)); ctx.lineTo(larg - m.d, Y(v)); ctx.stroke();
    ctx.fillStyle = ROTULO; ctx.fillText(num(v, casasEixo), m.e - 6, Y(v));
  }
  // eixo X: anos (ou meses, quando o período é curto)
  ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.fillStyle = ROTULO;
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
  marcas.forEach(([t, r]) => {
    const x = m.e + ((t - t0) / Math.max(1, t1 - t0)) * (larg - m.e - m.d);
    ctx.fillText(r, Math.min(larg - m.d - 14, Math.max(m.e + 14, x)), alt - m.b + 6);
  });
  // faixa (mínimo–máximo)
  if (faixa && faixa.min.length) {
    ctx.fillStyle = "rgba(239,232,214,.9)"; ctx.beginPath();
    faixa.max.forEach((p, i) => (i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1]))));
    [...faixa.min].reverse().forEach((p) => ctx.lineTo(X(p[0]), Y(p[1])));
    ctx.closePath(); ctx.fill();
  }
  // linha de referência
  if (cfg.linhaRef) {
    ctx.strokeStyle = TOMATE; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(m.e, Y(cfg.linhaRef.valor)); ctx.lineTo(larg - m.d, Y(cfg.linhaRef.valor)); ctx.stroke();
    ctx.setLineDash([]);
  }
  // séries
  series.forEach((s, i) => {
    if (!s.pontos.length) return;
    if (s.tipo === "barra") {
      const w = Math.max(1.5, Math.min(18, ((larg - m.e - m.d) / s.pontos.length) * 0.7));
      s.pontos.forEach((p) => {
        ctx.fillStyle = p[1] < 0 ? TOMATE : s.cor;
        ctx.fillRect(X(p[0]) - w / 2, Math.min(Y(0), Y(p[1])), w, Math.abs(Y(p[1]) - Y(0)) || 1);
      });
      return;
    }
    ctx.strokeStyle = s.cor; ctx.lineWidth = i === 0 ? 2.5 : 1.8; ctx.lineJoin = "round";
    ctx.setLineDash(s.tracejado ? [5, 4] : []);
    ctx.beginPath();
    s.pontos.forEach((p, k) => {
      const x = X(p[0]), y = Y(p[1]);
      if (!k) ctx.moveTo(x, y);
      else { if (s.tipo === "degrau") ctx.lineTo(x, Y(s.pontos[k - 1][1])); ctx.lineTo(x, y); }
    });
    ctx.stroke(); ctx.setLineDash([]);
    const u = s.pontos.at(-1);
    ctx.fillStyle = s.cor; ctx.beginPath(); ctx.arc(X(u[0]), Y(u[1]), i === 0 ? 3.5 : 2.5, 0, 6.3); ctx.fill();
  });
  ctx.restore();
  const descricao = series.filter((s) => s.pontos.length).map((s) => `${s.nome}: ${num(s.pontos.at(-1)[1], cfg.casas ?? 1)} (${ref(s.pontos.at(-1)[0], cfg.freq)})`).join("; ");
  if (!opc.ctx) canvas.setAttribute("aria-label", `${cfg.titulo}. ${cfg.sub || ""}. ${descricao}.`);
  return { X, Y, t0, t1, m, larg, alt, series };
}

function legenda(fig, cfg) {
  const { series, faixa } = visiveis(cfg);
  const itens = series.filter((s) => s.pontos.length).map((s) =>
    `<li><i style="background:${s.cor}"></i>${esc(s.nome)}: <b>${num(s.pontos.at(-1)[1], cfg.casas ?? 1)}</b></li>`);
  if (faixa && faixa.min.length) itens.push(`<li><i style="background:#EFE8D6;height:.7rem"></i>${esc(faixa.nome)}</li>`);
  if (cfg.linhaRef) itens.push(`<li><i style="background:${TOMATE}"></i>${esc(cfg.linhaRef.nome)}: <b>${num(cfg.linhaRef.valor, cfg.casas ?? 1)}</b></li>`);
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
    ctx.save(); ctx.scale(dpr, dpr); ctx.strokeStyle = "#8B8C84"; ctx.lineWidth = 1;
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
  const L = 1200, A = 675, c = document.createElement("canvas");
  c.width = L * 2; c.height = A * 2;
  const ctx = c.getContext("2d");
  ctx.scale(2, 2); ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, L, A);
  ctx.fillStyle = "#1C3A27"; ctx.font = `600 30px "Red Hat Display", system-ui, sans-serif`; ctx.textBaseline = "top";
  ctx.fillText(cfg.titulo, 40, 32, L - 80);
  ctx.fillStyle = "#4A4F48"; ctx.font = `18px "Hanken Grotesk", system-ui, sans-serif`;
  ctx.fillText(cfg.sub || "", 40, 74, L - 80);
  desenhar(null, cfg, { ctx, x: 40, y: 112, largura: L - 80, altura: A - 250, dpr: 2 });
  // legenda
  const { series } = visiveis(cfg);
  let x = 40; const y = A - 122;
  ctx.font = `17px "Hanken Grotesk", system-ui, sans-serif`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
  series.filter((s) => s.pontos.length).forEach((s) => {
    const texto = `${s.nome}: ${num(s.pontos.at(-1)[1], cfg.casas ?? 1)}`;
    ctx.fillStyle = s.cor; ctx.fillRect(x, y - 3, 22, 6);
    ctx.fillStyle = "#1B211C"; ctx.fillText(texto, x + 30, y);
    x += 30 + ctx.measureText(texto).width + 28;
  });
  ctx.fillStyle = "#6B6D66"; ctx.font = `15px "Hanken Grotesk", system-ui, sans-serif`; ctx.textBaseline = "top";
  const rodape = `${tx("Fonte", "Source")}: ${cfg.fonte}. ${tx("Dado de referência", "Reference date")}: ${ref(cfg.data, cfg.freq)}.` +
    (cfg.original ? ` ${tx("Cálculo Rio Brembo.", "Rio Brembo estimate.")}` : "");
  quebrar(ctx, rodape, L - 300).slice(0, 3).forEach((linha, i) => ctx.fillText(linha, 40, A - 86 + i * 20));
  // marca
  ctx.strokeStyle = "#1C3A27"; ctx.lineWidth = 3; ctx.fillStyle = "#1C3A27";
  ctx.font = `700 18px "Hanken Grotesk", system-ui, sans-serif`; ctx.textBaseline = "middle"; ctx.textAlign = "center";
  const lw = 128, lx = L - 40 - lw, ly = A - 70;
  ctx.beginPath(); ctx.roundRect(lx, ly, lw, 34, 17); ctx.stroke();
  ctx.fillText("rio brembo", lx + lw / 2, ly + 17);
  const a = document.createElement("a");
  a.download = `rio-brembo-${cfg.id}-${estado.idioma}.png`; a.href = c.toDataURL("image/png"); a.click();
}
function quebrar(ctx, texto, largura) {
  const linhas = []; let atual = "";
  texto.split(" ").forEach((p) => {
    if (ctx.measureText(atual + " " + p).width > largura && atual) { linhas.push(atual); atual = p; } else atual = atual ? atual + " " + p : p;
  });
  if (atual) linhas.push(atual);
  return linhas;
}
