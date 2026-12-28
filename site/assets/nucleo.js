// Núcleo do site: idioma, leitura dos JSON, formatação por idioma, selo de dado defasado.
// O site só lê os JSON de /data. Nunca chama uma API oficial.

export const estado = { idioma: "pt", base: "data/", versao: "", catalogo: null };
const REPO = "https://github.com/pedrogsalviano/leitura-economica/blob/main/";
export const linkDoc = (caminho) => REPO + caminho;

// ---------------------------------------------------------------- idioma
export function idiomaInicial() {
  const q = new URLSearchParams(location.search).get("lang");
  let salvo = null;
  try { salvo = localStorage.getItem("rb-idioma"); } catch (e) { /* sem armazenamento */ }
  const escolhido = q || salvo || "pt";
  return escolhido.toLowerCase().startsWith("en") ? "en" : "pt";
}
export function definirIdioma(idioma) {
  estado.idioma = idioma;
  try { localStorage.setItem("rb-idioma", idioma); } catch (e) { /* ok */ }
  document.documentElement.lang = idioma === "pt" ? "pt-BR" : "en";
  document.querySelectorAll("[data-pt]").forEach((el) => { el.textContent = el.dataset[idioma] ?? el.dataset.pt; });
  document.querySelectorAll("[data-aria-pt]").forEach((el) => {
    el.setAttribute("aria-label", idioma === "pt" ? el.dataset.ariaPt : el.dataset.ariaEn);
  });
}
/** Texto no idioma atual. */
export const tx = (pt, en) => (estado.idioma === "pt" ? pt : en);
const loc = () => (estado.idioma === "pt" ? "pt-BR" : "en-US");

// ---------------------------------------------------------------- tema claro / escuro
// Sem escolha do visitante, o site segue o aparelho. O botão grava a escolha (o <head> a aplica antes do CSS).
export const temaAtual = () => document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
export function ligarTema() {
  const b = document.getElementById("b-tema");
  if (!b) return;
  const pintar = () => {
    const escuro = temaAtual() === "dark";
    Object.assign(b.dataset, { pt: escuro ? "Claro" : "Escuro", en: escuro ? "Light" : "Dark",
      ariaPt: escuro ? "Mudar para o tema claro" : "Mudar para o tema escuro", ariaEn: escuro ? "Switch to light theme" : "Switch to dark theme" });
    b.textContent = tx(b.dataset.pt, b.dataset.en);
    b.setAttribute("aria-label", tx(b.dataset.ariaPt, b.dataset.ariaEn));
    const forcado = document.documentElement.dataset.theme;
    if (forcado) document.querySelectorAll('meta[name="theme-color"]').forEach((m) => { m.content = forcado === "dark" ? "#0d1645" : "#ffffff"; });
  };
  b.addEventListener("click", () => {
    const novo = temaAtual() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = novo;
    try { localStorage.setItem("le-tema", novo); } catch (e) { /* sem armazenamento */ }
    pintar();
    document.dispatchEvent(new Event("temamudou")); // os gráficos releem as cores
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", pintar);
  pintar();
}

// ---------------------------------------------------------------- formatação
export function num(v, casas = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return "–";
  return new Intl.NumberFormat(loc(), { minimumFractionDigits: casas, maximumFractionDigits: casas }).format(v)
    .replace("-", "−");
}
export const sinal = (v, casas = 1) => (v > 0 ? "+" : "") + num(v, casas);
export const pct = (v, casas = 1) => (v === null || v === undefined ? "–" : num(v, casas) + "%");
export const pb = (v) => (v === null || v === undefined ? "–" : sinal(v, 0) + tx(" p.b.", " bp"));
export const cls = (v) => (v < 0 ? ' class="neg"' : "");
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const MESES = { pt: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
  en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] };
/** Data de referência legível: mês (mensal), trimestre (trimestral) ou dia. */
export function ref(dataIso, frequencia = "diaria") {
  if (!dataIso) return "–";
  const [a, m, d] = dataIso.slice(0, 10).split("-").map(Number);
  const mes = MESES[estado.idioma][m - 1];
  if (frequencia === "mensal") return tx(`${mes}/${a}`, `${mes} ${a}`);
  if (frequencia === "trimestral") { const t = Math.floor((m - 1) / 3) + 1; return tx(`${t}º tri/${a}`, `Q${t} ${a}`); }
  if (frequencia === "anual") return String(a);
  return tx(`${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")}/${a}`, `${mes} ${d}, ${a}`);
}
export function quando(iso, comHora = true) {
  if (!iso) return "–";
  const opc = { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "America/Sao_Paulo" };
  if (comHora) Object.assign(opc, { hour: "2-digit", minute: "2-digit" });
  return new Intl.DateTimeFormat(loc(), opc).format(new Date(iso)) + (comHora ? tx(" (Brasília)", " (Brasília time)") : "");
}

// ---------------------------------------------------------------- leitura dos JSON
const memoria = new Map();
export async function descobrirBase() {
  // No GitHub Pages os dados ficam em ./data; rodando da raiz do repositório, em ../data.
  // (a página /status/ fica uma pasta abaixo: ../data no Pages, ../../data localmente)
  const candidatas = location.pathname.includes("/status") ? ["../data/", "../../data/"] : ["data/", "../data/"];
  for (const base of candidatas) {
    try {
      const r = await fetch(base + "latest.json", { cache: "no-store" });
      if (r.ok) { estado.base = base; memoria.set("latest.json", r.json()); return; }
    } catch (e) { /* tenta a próxima */ }
  }
  throw new Error("latest.json");
}
export function ler(caminho) {
  if (!memoria.has(caminho)) {
    const url = estado.base + caminho + (estado.versao ? "?v=" + estado.versao : "");
    memoria.set(caminho, fetch(url, { cache: "no-store" }).then((r) => {
      if (!r.ok) throw new Error(`${caminho}: HTTP ${r.status}`);
      return r.json();
    }));
    memoria.get(caminho).catch(() => memoria.delete(caminho));
  }
  return memoria.get(caminho);
}
/** Seção do pipeline como dicionário {id: série}. */
export async function secao(nome) {
  const doc = await ler(`secoes/${nome}.json`);
  return Object.fromEntries(doc.series.map((s) => [s.id, s]));
}
export const analise = (nome) => ler(`analise/${nome}.json`);
export async function catalogo() {
  if (!estado.catalogo) {
    const doc = await ler("catalogo.json");
    estado.catalogo = Object.fromEntries(doc.series.map((s) => [s.id, s]));
  }
  return estado.catalogo;
}

// ---------------------------------------------------------------- dado defasado
const LIMITE_DIAS = { diaria: 7, semanal: 14, mensal: 100, trimestral: 200, anual: 800 };
const TOLERANCIA_H = 30; // a coleta é diária (06:30): o dado novo pode levar até um dia para aparecer
/**
 * Um dado está defasado quando (a) a divulgação seguinte já passou há mais de 30 h e a série não
 * foi atualizada depois dela, ou (b) a data de referência é mais velha que o limite da frequência.
 * Série com `substituta` em dia não conta: a fonte parou de publicar aquele vértice (mesma regra em
 * pipeline/monitor.py; mudar as duas juntas). Série em `pausa_anual` (ex.: Focus da Selic do ano corrente
 * após o último Copom) também não conta, enquanto a série de referência estiver em dia.
 * Devolve null (em dia) ou um texto curto com o motivo.
 */
function emPausaAnual(meta, agora) {
  const cat = estado.catalogo || {};
  const pausa = meta.pausa_anual || (cat[meta.id] || {}).pausa_anual;
  const ref = pausa && cat[pausa.referencia];
  if (!ref || !ref.data_referencia || meta.data_referencia.slice(5) < pausa.inicio) return false;
  const hoje = agora.toISOString().slice(0, 10);
  if (hoje > `${Number(meta.data_referencia.slice(0, 4)) + 1}-${pausa.fim}`) return false;
  return (new Date(hoje) - new Date(ref.data_referencia)) / 864e5 <= (ref.max_atraso_dias || 100);
}
export function defasagem(meta, agora = new Date()) {
  if (!meta || !meta.data_referencia || emPausaAnual(meta, agora)) return null;
  if (meta.proxima_divulgacao) {
    const prox = new Date(meta.proxima_divulgacao);
    const horas = (agora - prox) / 36e5;
    if (horas > TOLERANCIA_H && new Date(meta.atualizado_em || 0) < prox) {
      return tx(`divulgação de ${quando(meta.proxima_divulgacao, false)} ainda não entrou`,
        `the ${quando(meta.proxima_divulgacao, false)} release is not in yet`);
    }
  }
  const idade = (agora - new Date(meta.data_referencia + "T12:00:00Z")) / 864e5;
  const limite = meta.max_atraso_dias || LIMITE_DIAS[meta.frequencia] || 100;
  if (idade > limite) {
    const sub = meta.substituta && estado.catalogo && estado.catalogo[meta.substituta];
    if (sub && sub.data_referencia && defasagem(sub, agora) === null) return null;
  }
  if (idade > limite) return tx(`último dado tem ${Math.round(idade)} dias`, `latest data point is ${Math.round(idade)} days old`);
  return null;
}
export function seloDefasado(meta) {
  const motivo = defasagem(meta);
  return motivo ? ` <span class="selo defasado" title="${esc(motivo)}">${tx("dado defasado", "stale data")}</span>` : "";
}
export function seloPendente(meta) {
  return meta && meta.verificacao_nome === "pendente"
    ? ` <span class="selo pendente" title="${esc(tx("O código desta série na fonte ainda não foi confirmado.", "The source code for this series has not been confirmed yet."))}">${tx("não confirmado", "unconfirmed")}</span>`
    : "";
}
export const seloOriginal = () => `<span class="original">${tx("cálculo proprietário", "proprietary estimate")}</span>`;

// ---------------------------------------------------------------- valores rastreáveis
/**
 * Valor oficial na tela: o <span> leva série, data e valor bruto, para a verificação externa
 * (tests/verify_sources.py --tela) conferir o que está NA TELA contra a fonte.
 */
export function oficial(serie, { i = -1, casas = 2, sufixo = "", prefixo = "" } = {}) {
  if (!serie || !serie.observacoes || !serie.observacoes.length) return "–";
  const obs = serie.observacoes.at(i);
  if (!obs) return "–";
  const marca = serie.derivada ? "" : ` data-serie="${serie.id}" data-data="${obs[0]}" data-valor="${obs[1]}" data-casas="${casas}"`;
  return `<span${marca}${obs[1] < 0 ? ' class="neg"' : ""}>${prefixo}${num(obs[1], casas)}${sufixo}</span>`;
}
/** O mesmo, para cartões de latest.json (que trazem só o último valor). */
export function oficialCartao(c, casas, sufixo = "") {
  const marca = c.verificacao_nome === "derivada" ? "" : ` data-serie="${c.serie}" data-data="${c.data_referencia}" data-valor="${c.ultimo_valor}" data-casas="${casas}"`;
  if (sufixo === "R$") return `<small>R$ </small><span${marca}>${num(c.ultimo_valor, casas)}</span>`;
  return `<span${marca}>${num(c.ultimo_valor, casas)}</span>${sufixo ? `<small> ${sufixo}</small>` : ""}`;
}
/** Observação mais recente com data <= alvo (para "há 12 meses", "fim do ano anterior"). */
export function obsAte(serie, alvoIso) {
  const o = serie.observacoes;
  for (let k = o.length - 1; k >= 0; k--) if (o[k][0] <= alvoIso) return k;
  return -1;
}
export function isoMenos(iso, { dias = 0, meses = 0, anos = 0 }) {
  const d = new Date(iso + "T12:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() - anos, d.getUTCMonth() - meses, d.getUTCDate() - dias);
  return d.toISOString().slice(0, 10);
}
export const ultimo = (lista) => (lista && lista.length ? lista[lista.length - 1] : [null, null]);
/** Nome da fonte como aparece na tela. Séries derivadas trazem "Calculo ... sobre <séries>" nos JSON. */
export const nomeFonte = (fonte) => String(fonte ?? "").replace(/^Calculo .*?sobre /, tx("cálculo proprietário sobre ", "proprietary estimate on "));
export function notaFonte(series, extra = "") {
  const fontes = [...new Set(series.filter(Boolean).map((s) => `${nomeFonte(s.fonte)} (${s.codigo})`))];
  return fontes.join("; ") + (extra ? (fontes.length ? ". " : "") + extra : "");
}
