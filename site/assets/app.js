// Partida do site: carrega latest.json primeiro, desenha a faixa e só busca o resto quando a
// seção se aproxima da tela. A troca de idioma redesenha o que já foi aberto. Não há botão de atualizar:
// os dados mudam uma vez por dia, e recarregar a página já busca os arquivos mais recentes.
import { definirIdioma, descobrirBase, estado, idiomaInicial, ler, ligarTema, quando, tx } from "./nucleo.js";
import { ligarGraficos } from "./graficos.js";
import * as secoes from "./secoes.js";
import { tracos } from "./traco.js";

const ORDEM = ["indicadores", "perguntas", "compostos", "atividade", "trabalho", "renda", "inflacao", "juros", "copom",
  "fiscal", "credito", "externo", "expectativas", "eua", "calendario", "metodologia"];
const abertas = new Set();

async function desenhar(id) {
  const alvo = document.getElementById("c-" + id);
  if (!alvo) return;
  abertas.add(id);
  alvo.setAttribute("aria-busy", "true");
  try {
    alvo.innerHTML = await secoes[id]();
    ligarGraficos(alvo);
  } catch (e) {
    console.error(id, e);
    alvo.innerHTML = `<p class="erro">${tx("Não foi possível carregar esta seção.", "This section could not be loaded.")} <button type="button" class="mini">${tx("Tentar de novo", "Try again")}</button></p>`;
    alvo.querySelector("button").addEventListener("click", () => desenhar(id));
  }
  alvo.removeAttribute("aria-busy");
}
const redesenharAbertas = () => Promise.all([...abertas].map(desenhar));

async function linhaDeEstado() {
  const el = document.getElementById("estado"), aviso = document.getElementById("aviso-geral");
  try {
    const d = await ler("latest.json");
    const horas = (Date.now() - new Date(d.gerado_em)) / 36e5;
    el.textContent = tx(`Dados coletados em ${quando(d.gerado_em)} · lidos por esta página às ${new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" })}`,
      `Data collected on ${quando(d.gerado_em)} · read by this page at ${new Date().toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" })}`);
    aviso.hidden = horas < 36;
    aviso.textContent = tx(`Atenção: a coleta diária não roda há ${Math.round(horas)} horas. Os números abaixo podem estar desatualizados.`,
      `Warning: the daily collection has not run for ${Math.round(horas)} hours. The figures below may be out of date.`);
  } catch (e) {
    el.textContent = tx("Não foi possível ler os dados.", "Data could not be read.");
  }
}

function observar() {
  const obs = new IntersectionObserver((entradas) => entradas.forEach((e) => {
    if (e.isIntersecting) { obs.unobserve(e.target); desenhar(e.target.dataset.secao); }
  }), { rootMargin: "700px 0px" });
  ORDEM.slice(1).forEach((id) => { const s = document.getElementById(id); if (s) { s.dataset.secao = id; obs.observe(s); } });
  // destaque do item de menu da seção visível
  const marca = new IntersectionObserver((entradas) => entradas.forEach((e) => {
    if (e.isIntersecting) document.querySelectorAll(".menu nav a").forEach((a) => a.setAttribute("aria-current", String(a.getAttribute("href") === "#" + e.target.id)));
  }), { rootMargin: "-30% 0px -60% 0px" });
  ORDEM.forEach((id) => { const s = document.getElementById(id); if (s) marca.observe(s); });
}

async function irParaHash() {
  const h = decodeURIComponent(location.hash.slice(1));
  if (!h) return;
  if (!document.getElementById(h)) await Promise.all(ORDEM.filter((id) => !abertas.has(id)).map(desenhar)); // link direto para um gráfico
  const alvo = document.getElementById(h);
  if (alvo) setTimeout(() => alvo.scrollIntoView(), 60);
}

function ligarCabecalho() {
  const bIdioma = document.getElementById("b-idioma"), menu = document.getElementById("menu");
  bIdioma.addEventListener("click", async () => {
    definirIdioma(estado.idioma === "pt" ? "en" : "pt");
    await Promise.all([redesenharAbertas(), linhaDeEstado()]);
  });
  const largo = window.matchMedia("(min-width: 72rem)");
  const ajustar = () => { menu.open = largo.matches; };
  largo.addEventListener("change", ajustar); ajustar();
  menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => { if (!largo.matches) menu.open = false; }));
  window.addEventListener("hashchange", irParaHash);
}

/** Valores oficiais que estão na tela agora (usado por tests/verify_sources.py --tela). */
window.rbTela = () => [...document.querySelectorAll("[data-serie]")].map((el) => ({
  serie: el.dataset.serie, data: el.dataset.data, valor: Number(el.dataset.valor), casas: Number(el.dataset.casas),
  modulo: el.dataset.modulo === "1", texto: el.textContent.trim(), idioma: estado.idioma }));
window.rbAbrirTudo = () => Promise.all(ORDEM.filter((id) => !abertas.has(id)).map(desenhar));

(async function iniciar() {
  definirIdioma(idiomaInicial());
  ligarCabecalho();
  ligarTema();
  tracos();
  try {
    await descobrirBase();
  } catch (e) {
    document.getElementById("c-indicadores").innerHTML = `<p class="erro">${tx("Não foi possível ler os dados (latest.json).", "Data could not be read (latest.json).")}</p>`;
    return;
  }
  await Promise.all([desenhar("indicadores"), linhaDeEstado()]);
  observar();
  irParaHash();
})();
