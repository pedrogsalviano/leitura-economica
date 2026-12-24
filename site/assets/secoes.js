// Seções do site. Cada função busca só os JSON de que precisa e devolve HTML.
import { analise, catalogo, cls, esc, estado, isoMenos, ler, linkDoc, notaFonte, num, obsAte, oficial, oficialCartao,
  pb, pct, quando, ref, seloDefasado, seloOriginal, seloPendente, sinal, tx, ultimo } from "./nucleo.js";
import { grafico } from "./graficos.js";

const serie = (id) => ler(`series/${id}.json`);
async function S(ids) { const docs = await Promise.all(ids.map((i) => serie(i).catch(() => null))); return Object.fromEntries(ids.map((i, k) => [i, docs[k]])); }
const metodo = (n, rotulo) => `<a href="${linkDoc("docs/metodologia/" + n)}" rel="noopener">${rotulo || tx("Como é calculado", "How it is built")} →</a>`;
const caixa = (titulo, sub, cab, linhas, fonte, extra = "") => `<div class="tabela-caixa bloco"><h3>${titulo}</h3><p class="sub">${sub}</p>
  <table><thead><tr>${cab.map((c, i) => `<th scope="col"${c.estreito ? ' class="some-estreito"' : ""}>${c.t ?? c}</th>`).join("")}</tr></thead><tbody>${linhas}</tbody></table>
  <p class="fonte">${tx("Fonte", "Source")}: ${fonte}</p>${extra}</div>`;
const kpi = (rotulo, valor, refTexto, escuro = false) => `<div class="cartao${escuro ? " escuro" : ""}"><p class="rotulo">${rotulo}</p><p class="numero">${valor}</p><p class="ref">${refTexto}</p></div>`;
const td = (v, casas = 1, suf = "") => `<td${cls(v)}>${v === null || v === undefined ? "–" : num(v, casas) + suf}</td>`;
const meses12 = (s) => obsAte(s, isoMenos(s.data_referencia, { anos: 1 }));
/** Linha "último | anterior | um ano antes" de uma série oficial. */
function linhaUA(s, nome, casas = 1, suf = "") {
  if (!s) return `<tr><th scope="row">${nome}</th><td colspan="3">${tx("sem dados", "no data")}</td></tr>`;
  const k12 = meses12(s);
  return `<tr><th scope="row">${nome}${seloPendente(s)}${seloDefasado(s)}<small>${ref(s.data_referencia, s.frequencia)} · ${tx("atualizado em", "updated")} ${quando(s.atualizado_em, false)}</small></th>
    <td>${oficial(s, { casas, sufixo: suf })}</td><td class="some-estreito">${oficial(s, { i: -2, casas, sufixo: suf })}</td>
    <td>${k12 >= 0 ? oficial(s, { i: k12, casas, sufixo: suf }) : "–"}</td></tr>`;
}
const cabUA = () => [tx("Indicador", "Indicator"), tx("Último", "Latest"), { t: tx("Anterior", "Previous"), estreito: true }, tx("Um ano antes", "A year earlier")];
const obsDe = (s, desde = "2013-01-01") => (s ? s.observacoes.filter((o) => o[0] >= desde) : []);

// ============================================================== faixa de indicadores
const FAIXA = {
  "br.pib.tt_dessaz": ["PIB (trimestre contra trimestre)", "GDP (quarter on quarter)", 1, "%"],
  "br.caged.saldo": ["Empregos formais criados no mês", "Formal jobs added in the month", 0, ""],
  "br.rendimento.real": ["Rendimento médio real do trabalho", "Average real labor earnings", 0, "R$"],
  "br.desocupacao": ["Desocupação", "Unemployment", 1, "%"],
  "br.ipca.12m": ["Inflação (IPCA) em 12 meses", "Inflation (IPCA), 12 months", 2, "%"],
  "br.ipca15.12m": ["Prévia da inflação (IPCA-15), 12 meses", "Inflation preview (IPCA-15), 12 months", 2, "%"],
  "br.ipca.nucleo_ms.12m": ["Núcleo de inflação (MS), 12 meses", "Core inflation (MS), 12 months", 2, "%"],
  "br.selic.meta": ["Juro básico (meta Selic)", "Policy rate (Selic target)", 2, "% a.a."],
  "br.ettj.pre.10a": ["Juro prefixado de 10 anos", "10-year nominal yield", 2, "% a.a."],
  "br.ettj.inclinacao_10a_2a": ["Inclinação da curva (10a − 2a)", "Curve slope (10y − 2y)", 2, "p.p."],
  "br.ettj.pre.9a5": ["Juro prefixado de 9,5 anos", "9.5-year nominal yield", 2, "% a.a."],
  "br.ettj.inclinacao_9a5_2a": ["Inclinação da curva (9,5a − 2a)", "Curve slope (9.5y − 2y)", 2, "p.p."],
  "br.ibovespa": ["Ibovespa", "Ibovespa", 0, tx("pontos", "points")],
  "br.cambio.ptax_venda": ["Dólar (PTAX)", "US dollar (PTAX)", 4, "R$"],
  "br.fiscal.dbgg_pib": ["Dívida bruta do governo", "Gross government debt", 1, tx("% do PIB", "% of GDP")],
};
export async function indicadores() {
  const d = await ler("latest.json");
  const cat = await catalogo().catch(() => ({}));
  const cartoes = d.indicadores.map((c, i) => {
    const [pt, en, casas, un] = FAIXA[c.serie] || [c.rotulo, c.rotulo, 2, c.unidade];
    if (!c.disponivel) return kpi(tx(pt, en), "–", tx("ainda sem dados", "no data yet"));
    const meta = cat[c.serie] || c;
    const unidade = c.serie === "br.ibovespa" ? tx("pontos", "points") : c.serie === "br.fiscal.dbgg_pib" ? tx("% do PIB", "% of GDP") : un;
    return kpi(tx(pt, en), oficialCartao(c, casas, unidade),
      `${ref(c.data_referencia, c.frequencia)} · ${String(c.fonte).startsWith("Calculo") ? tx("cálculo proprietário sobre dados oficiais", "proprietary estimate on official data") : esc(c.fonte)}${seloPendente(c)}${seloDefasado(meta)}`, i === 3 || i === 6);
  });
  return `<div class="faixa">${cartoes.join("")}</div>
    <p class="fonte">${tx("Cada cartão mostra o último dado oficial, o período a que ele se refere e quem publica. Os dados são coletados uma vez por dia, por volta das 6h30 de Brasília.",
    "Each card shows the latest official figure, the period it refers to and the publisher. Data are collected once a day, at around 6:30 am Brasília time.")}</p>`;
}

// ============================================================== 4 perguntas
export async function perguntas() {
  const [dz, cv, nc, s] = await Promise.all([analise("dessaz"), analise("curvas"), analise("nowcast"),
    S(["br.focus.ipca.ano1", "br.desocupacao", "br.caged.saldo", "br.pib.tt_dessaz", "br.pib.4tri", "br.inflacao.meta"])]);
  const nuc = dz.series.media_nucleos, meta = s["br.inflacao.meta"] ? ultimo(s["br.inflacao.meta"].observacoes)[1] : 3;
  const des = s["br.desocupacao"], k12 = meses12(des), caged = s["br.caged.saldo"];
  const media3 = caged ? caged.observacoes.slice(-3).reduce((a, o) => a + o[1], 0) / 3 : null;
  const v = cv.variacao_no_ano_pb;
  const par = (dt, dd) => `<div class="par"><dt>${dt}</dt><dd>${dd}</dd></div>`;
  const q = (titulo, pares, texto, alvo, rot) => `<div class="pergunta"><h3>${titulo}</h3><dl>${pares.join("")}</dl><p>${texto}</p><a href="#${alvo}">${rot} →</a></div>`;
  return `<div class="grade g2">
  ${q(tx(`A inflação está voltando para a meta de ${num(meta, 0)}%?`, `Is inflation heading back to the ${num(meta, 0)}% target?`), [
    par(tx("Média dos núcleos, 12 meses", "Average of core measures, 12 months"), pct(ultimo(nuc.m12)[1])),
    par(tx("Ritmo recente (3 meses, anualizado)", "Recent pace (3 months, annualized)"), pct(ultimo(nuc.m3_aa)[1])),
    par(tx("Projeção do mercado para o ano que vem", "Market forecast for next year"), oficial(s["br.focus.ipca.ano1"], { casas: 2, sufixo: "%" })),
  ], tx("Os núcleos tiram do índice os preços que mais oscilam. O número de 12 meses diz onde a inflação esteve; o de 3 meses, para onde está indo.",
    "Core measures strip out the most volatile prices. The 12-month figure says where inflation has been; the 3-month one, where it is heading."), "inflacao", tx("Inflação", "Inflation"))}
  ${q(tx("O mercado de trabalho está esfriando?", "Is the labor market cooling?"), [
    par(tx("Desocupação", "Unemployment rate"), oficial(des, { casas: 1, sufixo: "%" })),
    par(tx("Um ano antes", "A year earlier"), k12 >= 0 ? oficial(des, { i: k12, casas: 1, sufixo: "%" }) : "–"),
    par(tx("Empregos formais, média de 3 meses", "Formal jobs, 3-month average"), media3 === null ? "–" : sinal(media3 / 1000, 0) + tx(" mil", "k")),
  ], tx("A taxa de desocupação (IBGE) e a criação de empregos com carteira (Novo CAGED) mostram, juntas, se as empresas seguem contratando.",
    "The unemployment rate (IBGE) and formal job creation (Novo CAGED) together show whether firms are still hiring."), "trabalho", tx("Trabalho", "Labor"))}
  ${q(tx("A atividade está forte ou fraca?", "Is activity strong or weak?"), [
    par(tx("PIB, último trimestre", "GDP, latest quarter") + ` <small>(${ref(s["br.pib.tt_dessaz"].data_referencia, "trimestral")})</small>`, oficial(s["br.pib.tt_dessaz"], { casas: 1, sufixo: "%" })),
    par(tx("PIB, quatro trimestres", "GDP, four quarters"), oficial(s["br.pib.4tri"], { casas: 1, sufixo: "%" })),
    par(tx("Nossa estimativa para o trimestre atual", "Our estimate for the current quarter"), `${sinal(nc.nowcast_tt, 1)}% <small>± ${num(nc.banda_pp, 1)}</small>`),
  ], tx("O PIB sai com dois meses de atraso. A estimativa do trimestre atual usa os dados mensais já divulgados e é um cálculo proprietário, não um número oficial.",
    "GDP comes out two months late. The current-quarter estimate uses monthly data already released and is a proprietary estimate, not an official figure."), "atividade", tx("PIB e atividade", "GDP and activity"))}
  ${q(tx("Por que os juros longos se mexeram neste ano?", "Why have long-term rates moved this year?"), [
    par(tx("Juro prefixado de 10 anos, no ano", "10-year nominal yield, year to date"), pb(v.pre_10a)),
    par(tx("Parte da inflação esperada", "Expected-inflation part"), pb(v.implicita_10a)),
    par(tx("Parte do juro real", "Real-rate part"), pb(v.real_10a)),
  ], tx("O juro de 10 anos é, grosso modo, a inflação esperada mais um juro real. Saber qual parte mudou diz se o mercado vê mais inflação ou um custo real de crédito maior. As partes vêm de curvas ajustadas separadamente e não somam exatamente.",
    "The 10-year rate is roughly expected inflation plus a real rate. Which part moved tells whether markets see more inflation or a higher real cost of borrowing. The parts come from separately fitted curves and do not add up exactly."), "juros", tx("Juros e mercados", "Rates and markets"))}
  </div><p class="fonte">${seloOriginal()} ${tx("Média dos núcleos, estimativa do PIB e decomposição dos juros são cálculos proprietários sobre dados do IBGE, BCB e Tesouro Nacional.", "The core average, the GDP estimate and the rate decomposition are proprietary estimates built on IBGE, BCB and National Treasury data.")}</p>`;
}

// ============================================================== compostos
function rotuloZ(z) {
  const a = Math.abs(z);
  if (a < 0.5) return tx("perto do usual", "about usual");
  const lado = z > 0 ? tx("acima", "above") : tx("abaixo", "below");
  return a < 1 ? tx(`um pouco ${lado} do usual`, `somewhat ${lado} usual`) : tx(`bem ${lado} do usual`, `well ${lado} usual`);
}
export async function compostos() {
  const c = await analise("compostos");
  const bloco = (nome, x, tipo) => kpi(nome, `${sinal(x.ultimo, 1)} σ`, tipo === "nivel" ? rotuloZ(x.ultimo) : (Math.abs(x.ultimo) < 0.5 ? tx("como esperado", "as expected") : x.ultimo > 0 ? tx("acima do esperado", "above expectations") : tx("abaixo do esperado", "below expectations")), tipo === "nivel");
  const g = (id, titulo, sub, x) => grafico({ id, titulo, sub, original: true, casas: 2, freq: "diaria", data: c.data_referencia,
    fonte: tx("cálculo proprietário sobre IBGE, BCB e MTE", "proprietary estimate on IBGE, BCB and MTE data"),
    series: [{ nome: tx("Atividade", "Activity"), pontos: x.atividade.serie }, { nome: tx("Inflação", "Inflation"), pontos: x.inflacao.serie }], linhaRef: { valor: 0, nome: tx("Usual / esperado", "Usual / expected") } });
  return `<div class="kpis">
    ${bloco(tx("Atividade vs. a própria história", "Activity vs. its own history"), c.nivel.atividade, "nivel")}
    ${bloco(tx("Inflação vs. a própria história", "Inflation vs. its own history"), c.nivel.inflacao, "nivel")}
    ${bloco(tx("Atividade vs. o esperado", "Activity vs. expectations"), c.surpresa.atividade, "surpresa")}
    ${bloco(tx("Inflação vs. o esperado", "Inflation vs. expectations"), c.surpresa.inflacao, "surpresa")}</div>
  <div class="grade g2" style="margin-top:1rem">
    ${g("g-composto-nivel", tx("Como a economia está em relação ao próprio passado", "How the economy compares with its own past"), tx("Desvios-padrão em relação à história desde 2013; zero é uma leitura típica", "Standard deviations from history since 2013; zero is a typical reading"), c.nivel)}
    ${g("g-composto-surpresa", tx("Quanto os dados surpreenderam", "How surprising the data have been"), tx("Dado divulgado menos a mediana do Focus, em desvios-padrão", "Released figure minus the Focus median, in standard deviations"), c.surpresa)}
  </div>
  <ul class="notas"><li>${tx(`${c.nivel.componentes.length} indicadores entram na leitura contra a história, com mais peso para os dados mais novos. Recalculado toda semana.`, `${c.nivel.componentes.length} indicators feed the reading against history, with more weight on newer data. Rebuilt every week.`)}</li>
  <li>${tx("Limite declarado: o Focus não pesquisa IBC-Br, produção industrial, comércio, serviços nem CAGED; a surpresa de atividade usa só PIB e desocupação.", "Stated limit: the Focus survey does not cover IBC-Br, industrial output, retail, services or CAGED; the activity surprise uses only GDP and unemployment.")}</li></ul>
  <p class="fonte">${metodo("02-compostos.md")}</p>`;
}

// ============================================================== PIB e atividade
export async function atividade() {
  const [nc, s] = await Promise.all([analise("nowcast"), S(["br.pib.tt_dessaz", "br.pib.aa", "br.pib.4tri", "br.ibcbr.dessaz",
    "br.pim.mm_dessaz", "br.pmc.mm_dessaz", "br.pmc_ampliado.mm_dessaz", "br.pms.mm_dessaz", "br.confianca.consumidor"])]);
  const bt = nc.backtest, tri = nc.trimestre.replace("T", tx("T", "Q"));
  const ponte = Object.entries(nc.componentes.pontes).map(([k, v]) => `${k.toUpperCase()} ${sinal(v, 2)}`).join(" · ");
  return `<div class="grade g2">
  <div class="bloco">
    <div class="kpis" style="grid-template-columns:repeat(2,minmax(0,1fr))">
      ${kpi(tx(`Estimativa do PIB de ${tri}`, `GDP estimate for ${tri}`), `${sinal(nc.nowcast_tt, 1)}%`, tx(`contra o trimestre anterior; margem de ± ${num(nc.banda_pp, 1)} ponto`, `quarter on quarter; margin of ± ${num(nc.banda_pp, 1)} point`), true)}
      ${kpi(tx("Em ritmo anual", "At an annual rate"), `${sinal(nc.nowcast_tt_anualizado, 1)}%`, `${seloOriginal()}`)}
    </div>
    <ul class="notas"><li>${tx("Média de dois métodos: equações-ponte por indicador e um modelo de fatores.", "Average of two methods: bridge equations by indicator and a factor model.")} <small>${esc(ponte)} · DFM ${sinal(nc.componentes.dfm, 2)}</small></li>
    <li>${tx(`Histórico de acerto em ${bt.meio_do_trimestre.n} trimestres: erro típico de ${num(bt.meio_do_trimestre.rmse_combinado, 2)} ponto no meio do trimestre e ${num(bt.vespera_do_pib.rmse_combinado, 2)} na véspera do PIB, contra ${num(bt.meio_do_trimestre.rmse_ar1, 2)} de um modelo ingênuo.`,
      `Track record over ${bt.meio_do_trimestre.n} quarters: typical error of ${num(bt.meio_do_trimestre.rmse_combinado, 2)} point mid-quarter and ${num(bt.vespera_do_pib.rmse_combinado, 2)} on the eve of the release, against ${num(bt.meio_do_trimestre.rmse_ar1, 2)} for a naive model.`)}</li>
    <li>${tx("O teste usa os dados como estão hoje, já revisados; em tempo real o erro seria maior.", "The test uses data as they stand today, already revised; in real time the error would be larger.")}</li></ul>
    <p class="fonte">${metodo("03-nowcast-pib.md")}</p>
  </div>
  ${caixa(tx("PIB", "GDP"), tx("Variação em %", "Percent change"), cabUA(),
    linhaUA(s["br.pib.tt_dessaz"], tx("Contra o trimestre anterior, com ajuste sazonal", "Quarter on quarter, seasonally adjusted")) +
    linhaUA(s["br.pib.aa"], tx("Contra o mesmo trimestre do ano anterior", "Against the same quarter a year earlier")) +
    linhaUA(s["br.pib.4tri"], tx("Acumulado em quatro trimestres", "Four-quarter cumulative")), notaFonte([s["br.pib.tt_dessaz"], s["br.pib.aa"], s["br.pib.4tri"]]))}
  ${grafico({ id: "g-pib", titulo: tx("PIB: variação contra o trimestre anterior", "GDP: quarter-on-quarter change"), sub: tx("Em %, com ajuste sazonal", "Percent, seasonally adjusted"), casas: 1, freq: "trimestral",
    data: s["br.pib.tt_dessaz"].data_referencia, fonte: notaFonte([s["br.pib.tt_dessaz"]]), periodo: "tudo", series: [{ nome: "PIB", tipo: "barra", pontos: obsDe(s["br.pib.tt_dessaz"]) }] })}
  ${grafico({ id: "g-ibcbr", titulo: tx("IBC-Br: a prévia mensal da atividade", "IBC-Br: the monthly activity gauge"), sub: tx("Índice com ajuste sazonal", "Seasonally adjusted index"), casas: 1, freq: "mensal",
    data: s["br.ibcbr.dessaz"].data_referencia, fonte: notaFonte([s["br.ibcbr.dessaz"]]), series: [{ nome: "IBC-Br", pontos: obsDe(s["br.ibcbr.dessaz"]) }] })}
  ${caixa(tx("Indicadores mensais", "Monthly indicators"), tx("Variação contra o mês anterior, com ajuste sazonal, em %", "Change from the previous month, seasonally adjusted, percent"), cabUA(),
    linhaUA(s["br.pim.mm_dessaz"], tx("Produção industrial (PIM)", "Industrial output (PIM)")) + linhaUA(s["br.pmc.mm_dessaz"], tx("Comércio varejista (PMC)", "Retail sales (PMC)")) +
    linhaUA(s["br.pmc_ampliado.mm_dessaz"], tx("Varejo ampliado", "Broad retail")) + linhaUA(s["br.pms.mm_dessaz"], tx("Serviços (PMS)", "Services (PMS)")) +
    linhaUA(s["br.confianca.consumidor"], tx("Confiança do consumidor (índice, Fecomércio-SP)", "Consumer confidence (index, Fecomércio-SP)")),
    notaFonte([s["br.pim.mm_dessaz"], s["br.pmc.mm_dessaz"], s["br.pms.mm_dessaz"], s["br.confianca.consumidor"]]))}
  </div>`;
}

// ============================================================== trabalho
export async function trabalho() {
  const s = await S(["br.desocupacao", "br.pnad.ocupados", "br.caged.saldo", "br.caged.estoque"]);
  const caged = s["br.caged.saldo"];
  const med = (n) => (caged ? caged.observacoes.slice(-n).reduce((a, o) => a + o[1], 0) / n / 1000 : null);
  return `<div class="grade g2">
  ${grafico({ id: "g-desocupacao", titulo: tx("Taxa de desocupação", "Unemployment rate"), sub: tx("Em % da força de trabalho, trimestre móvel", "Percent of the labor force, rolling quarter"), casas: 1, freq: "mensal",
    data: s["br.desocupacao"].data_referencia, fonte: notaFonte([s["br.desocupacao"]]), periodo: "tudo", series: [{ nome: tx("Desocupação", "Unemployment"), pontos: obsDe(s["br.desocupacao"]) }] })}
  <div class="bloco grade">
  ${caixa(tx("Pesquisa domiciliar (PNAD Contínua)", "Household survey (PNAD Contínua)"), tx("Trimestre móvel encerrado no mês", "Rolling quarter ending in the month"), cabUA(),
    linhaUA(s["br.desocupacao"], tx("Taxa de desocupação (%)", "Unemployment rate (%)")) + linhaUA(s["br.pnad.ocupados"], tx("Pessoas ocupadas (mil)", "Employed people (thousands)"), 0),
    notaFonte([s["br.desocupacao"], s["br.pnad.ocupados"]]))}
  ${caixa(tx("Emprego formal (Novo CAGED)", "Formal employment (Novo CAGED)") + seloPendente(caged), tx("Saldo de vagas com carteira, em mil por mês", "Net formal jobs, thousands per month"),
    [tx("Indicador", "Indicator"), tx("1 mês", "1 month"), tx("Média 3 m", "3-mo avg"), tx("Média 12 m", "12-mo avg")],
    `<tr><th scope="row">${tx("Saldo", "Net jobs")}<small>${ref(caged.data_referencia, "mensal")}</small></th>${td(med(1), 0)}${td(med(3), 0)}${td(med(12), 0)}</tr>`,
    notaFonte([s["br.caged.estoque"]]),
    `<p class="fonte">${tx("Este saldo é a variação do estoque de empregos formais que o Banco Central republica. Ele corresponde ao saldo com ajuste do Novo CAGED, que inclui declarações entregues fora do prazo; por isso os meses anteriores mudam um pouco a cada divulgação e deixam de coincidir com o saldo anunciado na época pelo Ministério do Trabalho.",
      "This is the change in the stock of formal jobs republished by the central bank. It matches the adjusted Novo CAGED balance, which includes late filings; that is why earlier months change slightly with each release and no longer match the figure the Labor Ministry announced at the time.")}</p>`)}
  </div></div>`;
}

// ============================================================== salários e renda
export async function renda() {
  const [tf, s] = await Promise.all([analise("trabalho_fiscal"), S(["br.rendimento.real", "br.rendimento.nominal", "br.massa.real"])]);
  const c = tf.custo_do_trabalho, u = c.ultimo;
  return `<div class="grade g2">
  ${caixa(tx("Rendimento do trabalho", "Labor income"), tx("PNAD Contínua, trimestre móvel", "PNAD Contínua, rolling quarter"), cabUA(),
    linhaUA(s["br.rendimento.real"], tx("Rendimento médio real (R$)", "Average real earnings (R$)"), 0) + linhaUA(s["br.rendimento.nominal"], tx("Rendimento médio nominal (R$)", "Average nominal earnings (R$)"), 0) +
    linhaUA(s["br.massa.real"], tx("Massa de rendimento real (R$ milhões)", "Real wage bill (R$ million)"), 0), notaFonte([s["br.rendimento.real"], s["br.massa.real"]]))}
  <div class="bloco"><div class="kpis" style="grid-template-columns:repeat(2,minmax(0,1fr))">
    ${kpi(tx("Rendimento real, 12 meses", "Real earnings, 12 months"), pct(u.rendimento_real_12m), ref(c.data_referencia, "trimestral"))}
    ${kpi(tx("Custo do trabalho por unidade produzida", "Unit labor cost"), pct(u.cut_nominal_12m), tx("12 meses, nominal", "12 months, nominal"))}
    ${kpi(tx("Produtividade, 12 meses", "Productivity, 12 months"), pct(u.produtividade_12m), tx("PIB por pessoa ocupada", "GDP per employed person"))}
    ${kpi(tx("Inflação compatível com os salários", "Inflation consistent with wages"), pct(u.inflacao_implicita_trabalho), tx(`meta: ${num(c.meta_do_ano, 0)}%`, `target: ${num(c.meta_do_ano, 0)}%`), true)}
  </div>
  <ul class="notas"><li>${tx(`A conta: custo do trabalho (${pct(u.cut_nominal_12m)}) menos a tendência da produtividade (${pct(u.produtividade_tendencia)}) = ${pct(u.inflacao_implicita_trabalho)}. O resultado é muito sensível à tendência de produtividade escolhida.`,
    `The arithmetic: unit labor cost (${pct(u.cut_nominal_12m)}) minus trend productivity (${pct(u.produtividade_tendencia)}) = ${pct(u.inflacao_implicita_trabalho)}. The result is very sensitive to the productivity trend chosen.`)}</li></ul>
  <p class="fonte">${seloOriginal()} ${metodo("07-custo-do-trabalho.md")}</p></div>
  ${grafico({ id: "g-cut", titulo: tx("Salários, produtividade e custo do trabalho", "Wages, productivity and labor cost"), sub: tx("Variação em 12 meses, em %", "12-month change, percent"), original: true, casas: 1, freq: "trimestral", data: c.data_referencia, periodo: "tudo",
    fonte: tx("cálculo proprietário sobre IBGE (PNAD Contínua e Contas Nacionais)", "proprietary estimate on IBGE data (PNAD Contínua and National Accounts)"),
    series: [{ nome: tx("Custo unitário do trabalho", "Unit labor cost"), pontos: c.serie.cut_nominal_12m }, { nome: tx("Rendimento real", "Real earnings"), pontos: c.serie.rendimento_real_12m },
      { nome: tx("Produtividade", "Productivity"), pontos: c.serie.produtividade_12m }], linhaRef: { valor: 0, nome: tx("Zero", "Zero") } })}
  </div>`;
}

// ============================================================== inflação
const NOMES_INFL = { "IPCA": "IPCA (headline)", "IPCA-15": "IPCA-15 (preview)", "Média dos 5 núcleos": "Average of 5 core measures (EX0, EX2, MS, MA, DP)", "Núcleo EX0": "Core EX0", "Núcleo EX2": "Core EX2",
  "Núcleo MS": "Core MS (smoothed trimmed mean)", "Núcleo MA": "Core MA (trimmed mean)", "Núcleo DP": "Core DP (double weighted)", "Serviços": "Services", "Livres": "Market prices",
  "Monitorados": "Regulated prices", "Comercializáveis": "Tradables", "Não comercializáveis": "Non-tradables", "Duráveis": "Durables", "Semiduráveis": "Semi-durables", "Não duráveis": "Non-durables" };
export async function inflacao() {
  const [dz, s] = await Promise.all([analise("dessaz"), S(["br.ipca.12m", "br.ipca.mensal", "br.ipca.difusao", "br.inflacao.meta", "br.igpm.mensal", "br.inpc.mensal"])]);
  const meta = s["br.inflacao.meta"] ? ultimo(s["br.inflacao.meta"].observacoes)[1] : 3;
  const grupos = { 0: tx("Índices", "Headline"), 2: tx("Núcleos", "Core measures"), 8: tx("Grupos", "Groups") };
  const linhas = dz.tabela.map((r, i) => `${grupos[i] ? `<tr class="grupo"><th colspan="5" scope="colgroup">${grupos[i]}</th></tr>` : ""}
    <tr${i === 0 || i === 2 ? ' class="destaque"' : ""}><th scope="row">${tx(r.nome === "Média dos 5 núcleos" ? "Média de 5 núcleos (EX0, EX2, MS, MA, DP)" : r.nome, NOMES_INFL[r.nome] || r.nome)}</th><td class="some-estreito"${cls(r.m1_aa)}>${num(r.m1_aa, 1)}</td>${td(r.m3_aa)}${td(r.m6_aa)}${td(r.m12)}</tr>`).join("");
  const nuc = dz.series.media_nucleos, ip = dz.series["br.ipca.mensal"];
  return `<div class="grade g2">
  ${caixa(tx("Inflação em quatro horizontes", "Inflation at four horizons") + " " + seloOriginal(), tx(`Em % ao ano, com ajuste sazonal próprio nos horizontes de 1, 3 e 6 meses · até ${ref(dz.tabela[0].data_referencia, "mensal")}`, `Percent, annual rate, with our own seasonal adjustment at 1, 3 and 6 months · through ${ref(dz.tabela[0].data_referencia, "mensal")}`),
    [tx("Medida", "Measure"), { t: tx("1 mês", "1 mo"), estreito: true }, tx("3 meses", "3 mo"), tx("6 meses", "6 mo"), tx("12 meses", "12 mo")], linhas,
    tx("IBGE (SIDRA 1737, 3065) e BCB (SGS); ajuste sazonal e anualização: cálculo proprietário.", "IBGE (SIDRA 1737, 3065) and BCB (SGS); seasonal adjustment and annualization: proprietary estimate."),
    `<p class="fonte">${tx("O IBGE não publica o IPCA com ajuste sazonal. Em tempo real, o ritmo de 3 meses costuma ser revisado em cerca de 0,6 ponto.", "IBGE does not publish a seasonally adjusted IPCA. In real time the 3-month pace is typically revised by about 0.6 point.")} ${tx("A média usa os núcleos EX0, EX2, MS, MA e DP. Não é o conjunto de cinco núcleos que o Banco Central costuma destacar (EX0, EX3, MS, DP e P55): os códigos de EX3 e P55 ainda não foram confirmados na fonte.", "The average uses the EX0, EX2, MS, MA and DP core measures. It is not the set of five the central bank usually highlights (EX0, EX3, MS, DP and P55): the source codes for EX3 and P55 have not been confirmed yet.")} ${metodo("01-dessazonalizacao.md")}</p>`)}
  <div class="bloco grade">
  ${grafico({ id: "g-ipca12", titulo: tx("Inflação em 12 meses e a meta", "12-month inflation and the target"), sub: tx("Em %", "Percent"), casas: 2, freq: "mensal", data: s["br.ipca.12m"].data_referencia,
    fonte: notaFonte([s["br.ipca.12m"]], tx("média dos núcleos: cálculo proprietário sobre BCB (SGS)", "core average: proprietary estimate on BCB (SGS) data")),
    series: [{ nome: "IPCA", pontos: obsDe(s["br.ipca.12m"]) }, { nome: tx("Média dos núcleos", "Core average"), pontos: nuc.m12 }], linhaRef: { valor: meta, nome: tx("Meta", "Target") } })}
  <div class="kpis" style="grid-template-columns:repeat(2,minmax(0,1fr))">
    ${kpi(tx("Inflação subjacente (mediana de 18 medidas)", "Underlying inflation (median of 18 measures)"), pct(dz.inflacao_ecumenica.ultimo), seloOriginal(), true)}
    ${kpi(tx("Difusão: itens que subiram no mês", "Diffusion: items that rose in the month"), oficial(s["br.ipca.difusao"], { casas: 1, sufixo: "%" }), `${ref(s["br.ipca.difusao"].data_referencia, "mensal")} · BCB${seloDefasado(s["br.ipca.difusao"])}`)}
  </div></div>
  ${grafico({ id: "g-ipca3m", titulo: tx("O ritmo recente da inflação", "The recent pace of inflation"), sub: tx("Três meses, anualizado e com ajuste sazonal, em %", "Three months, annualized and seasonally adjusted, percent"), original: true, casas: 1, freq: "mensal", data: ultimo(ip.m3_aa)[0],
    fonte: tx("cálculo proprietário sobre IBGE (SIDRA 1737) e BCB (SGS)", "proprietary estimate on IBGE (SIDRA 1737) and BCB (SGS) data"),
    series: [{ nome: "IPCA", pontos: ip.m3_aa }, { nome: tx("Média dos núcleos", "Core average"), pontos: nuc.m3_aa }, { nome: tx("Serviços", "Services"), pontos: dz.series["br.ipca.servicos.mensal"].m3_aa }], linhaRef: { valor: meta, nome: tx("Meta", "Target") } })}
  ${caixa(tx("Outros índices de preços", "Other price indices"), tx("Variação no mês, em %", "Monthly change, percent"), cabUA(),
    linhaUA(s["br.ipca.mensal"], "IPCA", 2) + linhaUA(s["br.inpc.mensal"], "INPC", 2) + linhaUA(s["br.igpm.mensal"], tx("IGP-M (FGV, via BCB)", "IGP-M (FGV, via BCB)"), 2),
    notaFonte([s["br.ipca.mensal"], s["br.inpc.mensal"], s["br.igpm.mensal"]]))}
  </div>`;
}

// ============================================================== juros e mercados
function variacoes(s, tipo) {
  const o = s.observacoes, n = o.length, u = o[n - 1];
  const dif = (k) => (k < 0 || k >= n - 0 ? null : tipo === "pb" ? (u[1] - o[k][1]) * 100 : (u[1] / o[k][1] - 1) * 100);
  const kSem = obsAte(s, isoMenos(u[0], { dias: 7 })), kAno = obsAte(s, `${Number(u[0].slice(0, 4)) - 1}-12-31`);
  const anoOk = kAno >= 0 && o[kAno][0] >= `${Number(u[0].slice(0, 4)) - 1}-12-20`;
  return [n > 1 ? dif(n - 2) : null, kSem >= 0 && kSem < n - 1 ? dif(kSem) : null, anoOk ? dif(kAno) : null];
}
export async function juros() {
  const [cv, s] = await Promise.all([analise("curvas"), S(["br.selic.meta", "br.cdi.anualizado", "br.ettj.pre.2a", "br.ettj.pre.10a", "br.ettj.ipca.10a", "br.ettj.implicita.10a",
    "br.ettj.pre.9a5", "br.ettj.implicita.9a5", "br.cambio.ptax_venda", "br.ibovespa", "br.tesouro_direto.ntnb_2035"])]);
  const fmt = (v, tipo) => (v === null ? "<td>–</td>" : `<td${cls(v)}>${tipo === "pb" ? sinal(v, 0) : sinal(v, 1) + "%"}</td>`);
  const linha = (id, nome, casas, tipo, suf = "") => {
    const x = s[id]; if (!x) return "";
    const [d1, d7, da] = variacoes(x, tipo);
    return `<tr><th scope="row">${nome}${seloDefasado(x)}<small>${ref(x.data_referencia)}</small></th><td>${oficial(x, { casas, sufixo: suf })}</td>${fmt(d1, tipo)}<td class="some-estreito"${cls(d7)}>${d7 === null ? "–" : tipo === "pb" ? sinal(d7, 0) : sinal(d7, 1) + "%"}</td>${fmt(da, tipo)}</tr>`;
  };
  // a Anbima deixa o vértice de 10 anos em branco quando não há prefixado tão longo; aí entra o de 9,5 anos
  const linha10 = (curva, pt, en) => {
    const dez = s[`br.ettj.${curva}.10a`], nove = s[`br.ettj.${curva}.9a5`];
    const usa9 = nove && (!dez || nove.data_referencia > dez.data_referencia);
    return linha(`br.ettj.${curva}.${usa9 ? "9a5" : "10a"}`, usa9 ? tx(`${pt} 9,5 anos`, `9.5-year ${en}`) : tx(`${pt} 10 anos`, `10-year ${en}`), 2, "pb");
  };
  const sem10 = s["br.ettj.pre.9a5"] && (!s["br.ettj.pre.10a"] || s["br.ettj.pre.9a5"].data_referencia > s["br.ettj.pre.10a"].data_referencia);
  const grupo = (t) => `<tr class="grupo"><th colspan="5" scope="colgroup">${t}</th></tr>`;
  const u = cv.ultimo, v = cv.variacao_no_ano_pb;
  const vert = [["1a", tx("1 ano", "1 year")], ["2a", tx("2 anos", "2 years")], ["3a", tx("3 anos", "3 years")], ["5a", tx("5 anos", "5 years")], ["10a", tx("10 anos", "10 years")]];
  return `<div class="grade g2">
  ${caixa(tx("Mercados: fechamento do dia útil anterior", "Markets: previous business day close"), tx("Juros: variação em pontos-base · câmbio e bolsa: variação em %", "Rates: change in basis points · FX and equities: percent change"),
    [tx("Mercado", "Market"), tx("Último", "Latest"), tx("1 dia", "1 day"), { t: tx("1 semana", "1 week"), estreito: true }, tx("No ano", "YTD")],
    grupo(tx("Juros (% ao ano)", "Rates (% per year)")) + linha("br.selic.meta", tx("Meta Selic", "Selic target"), 2, "pb") + linha("br.cdi.anualizado", "CDI", 2, "pb") +
    linha("br.ettj.pre.2a", tx("Prefixado 2 anos", "2-year nominal"), 2, "pb") + linha10("pre", "Prefixado", "nominal") +
    grupo(tx("Inflação nos preços", "Inflation-priced")) + linha("br.ettj.ipca.10a", tx("Juro real 10 anos (NTN-B)", "10-year real rate (NTN-B)"), 2, "pb") + linha10("implicita", "Inflação implícita", "breakeven inflation") +
    grupo(tx("Câmbio e bolsa", "FX and equities")) + linha("br.cambio.ptax_venda", tx("Dólar PTAX (R$)", "US dollar PTAX (R$)"), 4, "pct") + linha("br.ibovespa", "Ibovespa", 0, "pct"),
    notaFonte([s["br.selic.meta"], s["br.ettj.pre.10a"], s["br.cambio.ptax_venda"], s["br.ibovespa"]]),
    `<p class="fonte">${tx("Não há cotação durante o pregão: os dados são do fechamento oficial. A curva da Anbima e o Ibovespa só têm histórico a partir do início da coleta, por isso a variação no ano aparece vazia.", "There are no intraday quotes: figures are official closes. The Anbima curve and the Ibovespa only have history since collection started, so year-to-date changes are blank.")}${sem10 ? " " + tx("O prefixado e a inflação implícita aparecem no prazo de 9,5 anos porque a Anbima não publica o de 10 anos enquanto não há título prefixado tão longo.", "Nominal and breakeven rates are shown at 9.5 years because Anbima does not publish the 10-year point while no nominal bond is that long.") : ""}</p>`)}
  <div class="bloco grade">
  <div class="kpis" style="grid-template-columns:repeat(3,minmax(0,1fr))">
    ${kpi(tx("Prefixado 10 anos, no ano", "10-year nominal, YTD"), pb(v.pre_10a), `${num(u.pre_10a, 2)}%`, true)}
    ${kpi(tx("Inflação implícita", "Breakeven inflation"), pb(v.implicita_10a), `${num(u.implicita_10a, 2)}%`)}
    ${kpi(tx("Juro real", "Real rate"), pb(v.real_10a), `${num(u.real_10a, 2)}%`)}
  </div>
  ${caixa(tx("A curva de juros hoje", "The yield curve today") + " " + seloOriginal(), tx(`Em % ao ano · ${ref(cv.data_referencia)}`, `Percent per year · ${ref(cv.data_referencia)}`),
    [tx("Prazo", "Maturity"), tx("Prefixado", "Nominal"), tx("Real", "Real"), tx("Inflação implícita", "Breakeven")],
    vert.map(([k, r]) => `<tr><th scope="row">${r}</th>${td(u["pre_" + k] ?? null, 2)}${td(u["real_" + k] ?? null, 2)}${td(u["implicita_" + k] ?? null, 2)}</tr>`).join(""),
    tx("cálculo proprietário (curva ajustada aos títulos do Tesouro Direto)", "proprietary estimate (curve fitted to Tesouro Direto bonds)"),
    `<p class="fonte">${tx("Prazos sem título de referência ficam em branco: a curva vai no máximo 1 ano além do título mais longo e 3 meses aquém do mais curto.", "Maturities without a reference bond are left blank: the curve goes at most 1 year beyond the longest bond and 3 months short of the shortest.")} ${metodo("04-curvas-e-decomposicao.md")}</p>`)}
  </div>
  ${grafico({ id: "g-decomposicao", titulo: tx("O juro de 10 anos em duas partes", "The 10-year rate in two parts"), sub: tx("Prefixado = juro real + inflação implícita, em % ao ano", "Nominal = real rate + breakeven inflation, percent per year"), original: true, casas: 2, freq: "diaria", data: cv.data_referencia,
    fonte: tx("cálculo proprietário sobre Tesouro Nacional (Tesouro Direto)", "proprietary estimate on National Treasury (Tesouro Direto) data"),
    series: [{ nome: tx("Prefixado 10 anos", "10-year nominal"), pontos: cv.serie.pre_10a }, { nome: tx("Juro real 10 anos", "10-year real rate"), pontos: cv.serie.real_10a }, { nome: tx("Inflação implícita", "Breakeven inflation"), pontos: cv.serie.implicita_10a }] })}
  ${grafico({ id: "g-ntnb", titulo: tx("Juro real de um título longo", "Real rate on a long bond"), sub: tx("Tesouro IPCA+ 2035, taxa de compra, em % ao ano", "Tesouro IPCA+ 2035, bid rate, percent per year"), casas: 2, freq: "diaria", data: s["br.tesouro_direto.ntnb_2035"].data_referencia,
    fonte: notaFonte([s["br.tesouro_direto.ntnb_2035"]]), periodo: "tudo", series: [{ nome: "NTN-B 2035", pontos: obsDe(s["br.tesouro_direto.ntnb_2035"]) }] })}
  </div>`;
}

// ============================================================== Copom
function traduzCenario(c) {
  return tx(c, c.replace("manutenção", "hold").replace("alta de", "hike of").replace("corte de", "cut of").replace("p.b.", "bp"));
}
export async function copom() {
  const [cp, ty, s] = await Promise.all([analise("copom"), analise("taylor"), S(["br.selic.meta"])]);
  if (!cp.disponivel) return `<p>${tx("Sem curva de DI disponível.", "No DI curve available.")}</p>`;
  const px = cp.proxima_reuniao, probs = Object.entries(px.probabilidades || {}).sort((a, b) => b[1] - a[1]);
  const reunioes = cp.reunioes.map((r) => `<tr><th scope="row">${ref(r.reuniao_data)}${String(r.origem_data).startsWith("SGS") ? "" : ` <span class="selo estimado">${tx("data estimada", "estimated date")}</span>`}</th>
    ${td(r.selic_implicita, 2)}<td${cls(r.variacao_pb)}>${sinal(r.variacao_pb, 0)}</td><td class="some-estreito">${r.focus_mediana === null || r.focus_mediana === undefined ? "–" : num(r.focus_mediana, 2)}</td></tr>`).join("");
  const b = ty.brasil, bt = cp.backtest;
  return `<div class="grade g2">
  <div class="bloco">
    <div class="kpis" style="grid-template-columns:repeat(2,minmax(0,1fr))">
      ${kpi(tx("Meta Selic hoje", "Selic target today"), oficial(s["br.selic.meta"], { casas: 2, sufixo: "%" }), tx("Banco Central (SGS 432)", "Central Bank (SGS 432)"), true)}
      ${kpi(tx(`Próxima reunião: ${ref(px.reuniao_data)}`, `Next meeting: ${ref(px.reuniao_data)}`), probs.length ? pct(probs[0][1] * 100, 0) : "–", probs.length ? tx(`chance de ${traduzCenario(probs[0][0])}`, `chance of a ${traduzCenario(probs[0][0])}`) : "")}
      ${kpi(tx("Selic no fim do ano, pelo mercado", "Year-end Selic, market-implied"), pct(cp.selic_fim_do_ano, 2), tx(`Focus: ${px.focus_mediana === undefined ? "–" : num(px.focus_mediana, 2)}%`, `Focus survey: ${px.focus_mediana === undefined ? "–" : num(px.focus_mediana, 2)}%`))}
      ${kpi(tx("Fim do ano seguinte", "End of next year"), pct(cp.selic_fim_do_ano_seguinte, 2), seloOriginal())}
    </div>
    <h3 style="margin-top:1rem">${tx("O que os juros futuros embutem para a próxima reunião", "What futures price for the next meeting")}</h3>
    <div class="barras-prob">${probs.map(([c, p]) => `<div class="barra-prob"><span>${traduzCenario(c)}</span><span class="trilho"><i style="width:${Math.round(p * 100)}%"></i></span><b>${pct(p * 100, 0)}</b></div>`).join("")}</div>
    <ul class="notas"><li>${tx(`Extraído das taxas de ajuste do DI futuro da B3 de ${ref(cp.data_curva)}. Não é pesquisa nem previsão: é o que os preços embutem, e inclui prêmio de risco.`, `Extracted from B3 DI futures settlement rates of ${ref(cp.data_curva)}. This is neither a survey nor a forecast: it is what prices embed, risk premium included.`)}</li>
    <li>${tx(`Em ${bt.n} reuniões passadas, o erro médio na véspera foi de ${num(bt.erro_medio_abs_implicito_pb, 1)} ponto-base (Focus: ${num(bt.erro_medio_abs_focus_pb, 1)}).`, `Over ${bt.n} past meetings the average eve-of-meeting error was ${num(bt.erro_medio_abs_implicito_pb, 1)} basis point (Focus: ${num(bt.erro_medio_abs_focus_pb, 1)}).`)}</li></ul>
    <p class="fonte">${tx("Fonte", "Source")}: ${esc(cp.fonte)}. ${metodo("05-copom-implicito.md")}</p>
  </div>
  ${caixa(tx("Selic embutida por reunião", "Selic priced in, by meeting") + " " + seloOriginal(), tx("Em % ao ano; variação em pontos-base", "Percent per year; change in basis points"),
    [tx("Reunião", "Meeting"), tx("Selic implícita", "Implied Selic"), tx("Variação", "Change"), { t: "Focus", estreito: true }], reunioes, esc(cp.fonte),
    `<p class="fonte">${tx("As datas das reuniões além da próxima são estimadas até a publicação do calendário oficial do Banco Central.", "Meeting dates beyond the next one are estimates until the central bank's official calendar is loaded.")}</p>`)}
  ${grafico({ id: "g-taylor", titulo: tx("A Selic e o que uma regra simples recomendaria", "The Selic and what a simple rule would recommend"), sub: tx("Regra de Taylor: mediana e faixa de 6 variantes, em % ao ano", "Taylor rule: median and range of 6 variants, percent per year"), original: true, casas: 2, freq: "mensal", data: b.data_referencia, periodo: "tudo",
    fonte: tx("cálculo proprietário sobre BCB (SGS 432, Focus) e IBGE", "proprietary estimate on BCB (SGS 432, Focus) and IBGE data"),
    series: [{ nome: tx("Meta Selic", "Selic target"), pontos: b.serie.selic_meta, tipo: "degrau" }, { nome: tx("Regra (mediana)", "Rule (median)"), pontos: b.serie.regra_mediana }],
    faixa: { nome: tx("Faixa entre as variantes", "Range across variants"), min: b.serie.regra_minima, max: b.serie.regra_maxima } })}
  <div class="takeaway bloco"><span class="etq">${tx("Leitura", "Reading")}</span>
    <p>${tx(`A regra indica entre ${num(b.regra_minima, 1)}% e ${num(b.regra_maxima, 1)}% (mediana ${num(b.regra_mediana, 1)}%), contra uma Selic de ${num(b.selic_meta, 2)}%.`, `The rule points to between ${num(b.regra_minima, 1)}% and ${num(b.regra_maxima, 1)}% (median ${num(b.regra_mediana, 1)}%), against a Selic of ${num(b.selic_meta, 2)}%.`)}</p>
    <p class="fonte">${tx("A resposta depende do juro neutro e da medida de ociosidade escolhidos; por isso mostramos a faixa, não um número só.", "The answer depends on the neutral rate and slack measure chosen; that is why we show the range, not a single number.")} ${metodo("06-regra-de-taylor.md")}</p></div>
  </div>`;
}

// ============================================================== fiscal
export async function fiscal() {
  const [tf, s] = await Promise.all([analise("trabalho_fiscal"), S(["br.fiscal.primario_12m_pib", "br.fiscal.nominal_12m_pib", "br.fiscal.dbgg_pib", "br.fiscal.dlsp_pib"])]);
  const d = tf.divida.ultimo, p = s["br.fiscal.primario_12m_pib"], n = s["br.fiscal.nominal_12m_pib"], pj = tf.projecao_divida;
  const sinalFiscal = (x) => { const v = ultimo(x.observacoes)[1]; return (v > 0 ? tx("déficit de ", "deficit of ") : tx("superávit de ", "surplus of ")); };
  const abs = (x) => `<span data-serie="${x.id}" data-data="${x.data_referencia}" data-valor="${x.ultimo_valor}" data-casas="2" data-modulo="1">${num(Math.abs(x.ultimo_valor), 2)}</span>%`;
  return `<div class="kpis">
    ${kpi(tx("Resultado primário, 12 meses", "Primary balance, 12 months"), abs(p), `${sinalFiscal(p)}${tx("% do PIB", "% of GDP")} · ${ref(p.data_referencia, "mensal")}${seloDefasado(p)}`)}
    ${kpi(tx("Resultado nominal (com juros)", "Overall balance (with interest)"), abs(n), `${sinalFiscal(n)}${tx("% do PIB", "% of GDP")} · ${ref(n.data_referencia, "mensal")}`)}
    ${kpi(tx("Dívida bruta do governo", "Gross government debt"), oficial(s["br.fiscal.dbgg_pib"], { casas: 1, sufixo: "%" }), tx("do PIB", "of GDP") + " · " + ref(s["br.fiscal.dbgg_pib"].data_referencia, "mensal"), true)}
    ${kpi(tx("Primário que estabiliza a dívida", "Debt-stabilizing primary balance"), pct(d.primario_estabilizador, 1), tx("superávit, % do PIB · ", "surplus, % of GDP · ") + seloOriginal())}
  </div>
  <div class="grade g2" style="margin-top:1rem">
  ${grafico({ id: "g-divida", titulo: tx("Dívida pública", "Public debt"), sub: tx("Em % do PIB", "Percent of GDP"), casas: 1, freq: "mensal", data: s["br.fiscal.dbgg_pib"].data_referencia, periodo: "tudo",
    fonte: notaFonte([s["br.fiscal.dbgg_pib"], s["br.fiscal.dlsp_pib"]]),
    series: [{ nome: tx("Dívida bruta (DBGG)", "Gross debt (DBGG)"), pontos: obsDe(s["br.fiscal.dbgg_pib"]) }, { nome: tx("Dívida líquida (DLSP)", "Net debt (DLSP)"), pontos: obsDe(s["br.fiscal.dlsp_pib"]) }] })}
  ${caixa(tx("Por que a dívida mudou em 12 meses", "Why debt changed over 12 months") + " " + seloOriginal(), tx(`Em pontos do PIB · até ${ref(tf.divida.data_referencia, "mensal")}`, `Percentage points of GDP · through ${ref(tf.divida.data_referencia, "mensal")}`),
    [tx("Componente", "Component"), tx("Pontos do PIB", "Points of GDP")],
    `<tr><th scope="row">${tx("Juros", "Interest")}</th>${td(d.juros, 2)}</tr><tr><th scope="row">${tx("Déficit primário", "Primary deficit")}</th>${td(d.primario_deficit, 2)}</tr>
     <tr><th scope="row">${tx("Crescimento do PIB nominal", "Nominal GDP growth")}</th>${td(d.efeito_crescimento, 2)}</tr><tr><th scope="row">${tx("Outros fatores", "Other factors")}</th>${td(d.residuo, 2)}</tr>
     <tr class="destaque"><th scope="row">${tx("Variação da dívida", "Change in debt")}</th>${td(d.variacao_12m, 2)}</tr>`,
    tx("cálculo proprietário sobre BCB (SGS 13762, 5727, 5793, 4382)", "proprietary estimate on BCB data (SGS 13762, 5727, 5793, 4382)"), `<p class="fonte">${metodo("08-fiscal.md")}</p>`)}
  ${caixa(tx("Para onde a dívida vai", "Where debt is heading") + " " + seloOriginal(), tx("Dívida bruta em % do PIB, com as medianas do Focus", "Gross debt, percent of GDP, using Focus medians"),
    [tx("Ano", "Year"), tx("Custo = Selic", "Cost = Selic"), tx("Custo médio atual", "Current average cost"), "Focus"],
    pj.trajetoria.map((t) => `<tr><th scope="row">${t.ano}</th>${td(t.dbgg_projetada, 1)}${td(t.dbgg_projetada_custo_implicito, 1)}${td(t.dbgg_focus, 1)}</tr>`).join(""),
    tx("cálculo proprietário sobre BCB (SGS e Focus)", "proprietary estimate on BCB data (SGS and Focus)"),
    `<p class="fonte">${tx("Dois cenários porque o custo da dívida não é a Selic: há títulos antigos a taxas menores. O resultado estrutural (sem receitas extraordinárias) não é calculado: não há série oficial aberta.", "Two scenarios because the cost of debt is not the Selic: older bonds carry lower rates. The structural balance (excluding one-off revenue) is not computed: there is no open official series.")}</p>`)}
  </div>
  <p class="fonte">${tx("Convenção do Banco Central: nas séries de necessidade de financiamento, número positivo é déficit.", "Central bank convention: in borrowing-requirement series, a positive number is a deficit.")}</p>`;
}

// ============================================================== crédito
export async function credito() {
  const s = await S(["br.credito.saldo_pib", "br.credito.concessoes", "br.credito.taxa_media", "br.credito.taxa_media_pf_livres", "br.credito.spread",
    "br.credito.inadimplencia", "br.credito.inadimplencia_pf", "br.familias.endividamento", "br.familias.comprometimento"]);
  return `<div class="grade g2">
  ${caixa(tx("Crédito bancário", "Bank credit"), tx("Sistema financeiro nacional", "National financial system"), cabUA(),
    linhaUA(s["br.credito.saldo_pib"], tx("Saldo de crédito (% do PIB)", "Credit stock (% of GDP)")) + linhaUA(s["br.credito.concessoes"], tx("Concessões no mês (R$ milhões)", "New loans in the month (R$ million)"), 0) +
    linhaUA(s["br.credito.taxa_media"], tx("Taxa média de juros (% a.a.)", "Average interest rate (% per year)")) + linhaUA(s["br.credito.taxa_media_pf_livres"], tx("Taxa média, pessoas físicas, recursos livres", "Average rate, households, non-earmarked")) +
    linhaUA(s["br.credito.spread"], tx("Spread médio (pontos)", "Average spread (points)")) + linhaUA(s["br.credito.inadimplencia"], tx("Inadimplência total (%)", "Delinquency, total (%)"), 2) +
    linhaUA(s["br.credito.inadimplencia_pf"], tx("Inadimplência, pessoas físicas (%)", "Delinquency, households (%)"), 2) +
    linhaUA(s["br.familias.endividamento"], tx("Endividamento das famílias (% da renda)", "Household debt (% of income)")) + linhaUA(s["br.familias.comprometimento"], tx("Renda comprometida com dívidas (%)", "Debt service (% of income)")),
    notaFonte([s["br.credito.saldo_pib"], s["br.credito.spread"], s["br.credito.inadimplencia"], s["br.familias.endividamento"]]))}
  ${grafico({ id: "g-credito", titulo: tx("Inadimplência e custo do crédito", "Delinquency and the cost of credit"), sub: tx("Inadimplência em % da carteira; spread em pontos percentuais", "Delinquency as % of loans; spread in percentage points"), casas: 2, freq: "mensal",
    data: s["br.credito.inadimplencia"].data_referencia, fonte: notaFonte([s["br.credito.inadimplencia"], s["br.credito.inadimplencia_pf"]]), periodo: "tudo",
    series: [{ nome: tx("Inadimplência total", "Total delinquency"), pontos: obsDe(s["br.credito.inadimplencia"]) }, { nome: tx("Pessoas físicas", "Households"), pontos: obsDe(s["br.credito.inadimplencia_pf"]) }] })}
  </div>`;
}

// ============================================================== setor externo
export async function externo() {
  const s = await S(["br.externo.tc_12m_pib", "br.externo.tc_mensal", "br.externo.idp_mensal", "br.externo.reservas", "br.cambio.ptax_venda"]);
  return `<div class="grade g2">
  ${grafico({ id: "g-tc", titulo: tx("Saldo das contas externas", "External balance"), sub: tx("Transações correntes em 12 meses, em % do PIB (negativo = déficit)", "Current account over 12 months, percent of GDP (negative = deficit)"), casas: 2, freq: "mensal",
    data: s["br.externo.tc_12m_pib"].data_referencia, fonte: notaFonte([s["br.externo.tc_12m_pib"]]), periodo: "tudo", series: [{ nome: tx("Transações correntes", "Current account"), pontos: obsDe(s["br.externo.tc_12m_pib"]) }], linhaRef: { valor: 0, nome: tx("Equilíbrio", "Balance") } })}
  ${caixa(tx("Contas externas", "External accounts"), tx("Banco Central do Brasil", "Central Bank of Brazil"), cabUA(),
    linhaUA(s["br.externo.tc_12m_pib"], tx("Transações correntes, 12 meses (% do PIB)", "Current account, 12 months (% of GDP)"), 2) + linhaUA(s["br.externo.tc_mensal"], tx("Transações correntes no mês (US$ milhões)", "Current account in the month (US$ million)"), 0) +
    linhaUA(s["br.externo.idp_mensal"], tx("Investimento direto no país (US$ milhões)", "Foreign direct investment (US$ million)"), 0) + linhaUA(s["br.externo.reservas"], tx("Reservas internacionais (US$ milhões)", "International reserves (US$ million)"), 0),
    notaFonte([s["br.externo.tc_12m_pib"], s["br.externo.idp_mensal"], s["br.externo.reservas"]]))}
  ${grafico({ id: "g-ptax", titulo: tx("Dólar", "US dollar"), sub: tx("PTAX de venda, em R$", "PTAX selling rate, R$"), casas: 4, freq: "diaria", data: s["br.cambio.ptax_venda"].data_referencia, fonte: notaFonte([s["br.cambio.ptax_venda"]]),
    series: [{ nome: tx("Dólar PTAX", "US dollar PTAX"), pontos: obsDe(s["br.cambio.ptax_venda"]) }] })}
  </div>`;
}

// ============================================================== expectativas
export async function expectativas() {
  const ids = ["ipca", "pib", "selic", "cambio"].flatMap((x) => [`br.focus.${x}.ano0`, `br.focus.${x}.ano1`]).concat(["br.focus.ipca.12m_suavizada", "br.inflacao.meta"]);
  const s = await S(ids);
  const meta = s["br.inflacao.meta"] ? ultimo(s["br.inflacao.meta"].observacoes)[1] : 3;
  const nomes = { ipca: tx("Inflação (IPCA, %)", "Inflation (IPCA, %)"), pib: tx("Crescimento do PIB (%)", "GDP growth (%)"), selic: tx("Selic no fim do ano (%)", "Year-end Selic (%)"), cambio: tx("Dólar no fim do ano (R$)", "Year-end US dollar (R$)") };
  const linha = (x, off) => {
    const d = s[`br.focus.${x}.ano${off}`]; if (!d) return "";
    const ano = Number(d.data_referencia.slice(0, 4)) + off;
    const k1 = obsAte(d, isoMenos(d.data_referencia, { dias: 7 })), k4 = obsAte(d, isoMenos(d.data_referencia, { dias: 28 }));
    return `<tr><th scope="row">${nomes[x]} · ${ano}</th><td>${oficial(d, { casas: 2 })}</td><td class="some-estreito">${k1 >= 0 ? oficial(d, { i: k1, casas: 2 }) : "–"}</td><td>${k4 >= 0 ? oficial(d, { i: k4, casas: 2 }) : "–"}</td></tr>`;
  };
  const d0 = s["br.focus.ipca.ano0"];
  return `<div class="grade g2">
  ${caixa(tx("O que o mercado espera (Focus)", "What the market expects (Focus survey)"), tx(`Mediana das projeções · pesquisa de ${ref(d0.data_referencia)}`, `Median forecasts · survey of ${ref(d0.data_referencia)}`) + seloDefasado(d0),
    [tx("Projeção", "Forecast"), tx("Agora", "Now"), { t: tx("Há 1 semana", "1 week ago"), estreito: true }, tx("Há 4 semanas", "4 weeks ago")],
    ["ipca", "pib", "selic", "cambio"].map((x) => linha(x, 0) + linha(x, 1)).join(""), notaFonte([d0]),
    `<p class="fonte">${tx("O Banco Central publica o Focus toda segunda-feira, com as respostas até a sexta anterior.", "The central bank publishes the Focus survey every Monday, with answers up to the previous Friday.")}</p>`)}
  ${grafico({ id: "g-focus", titulo: tx("Expectativas de inflação e a meta", "Inflation expectations and the target"), sub: tx("Mediana do Focus, em %", "Focus median, percent"), casas: 2, freq: "diaria", data: d0.data_referencia, fonte: notaFonte([s["br.focus.ipca.ano1"], s["br.focus.ipca.12m_suavizada"]]),
    series: [{ nome: tx("IPCA do ano seguinte", "Next-year IPCA"), pontos: obsDe(s["br.focus.ipca.ano1"]) }, { nome: tx("12 meses à frente", "12 months ahead"), pontos: obsDe(s["br.focus.ipca.12m_suavizada"]) }], linhaRef: { valor: meta, nome: tx("Meta", "Target") } })}
  </div>`;
}

// ============================================================== EUA
export async function eua() {
  const [e, ty, s] = await Promise.all([analise("eua"), analise("taylor"), S(["us.pib.tt_anualizado", "us.fed.meta_min", "us.fed.meta_max", "us.fed.effr", "us.treasury.2a", "us.treasury.10a", "us.desemprego", "us.payroll.nivel"])]);
  const t = e.trabalho, j = e.juros_10a, tu = ty.eua, vars = Object.values(tu.variantes_ultimo);
  const en = { "CPI núcleo": "Core CPI", "PCE núcleo": "Core PCE" };
  return `<div class="kpis">
    ${kpi(tx("PIB (trimestre, ritmo anual)", "GDP (quarter, annual rate)"), oficial(s["us.pib.tt_anualizado"], { casas: 1, sufixo: "%" }), `${ref(s["us.pib.tt_anualizado"].data_referencia, "trimestral")} · BEA`, true)}
    ${kpi(tx("Empregos criados no mês", "Jobs added in the month"), sinal(t.payroll_mes, 0) + tx(" mil", "k"), `${ref(t.data_referencia, "mensal")} · BLS · ${tx("média 3 m", "3-mo avg")}: ${sinal(t.payroll_media_3m, 0)}`)}
    ${kpi(tx("Desemprego", "Unemployment"), oficial(s["us.desemprego"], { casas: 1, sufixo: "%" }), `${ref(s["us.desemprego"].data_referencia, "mensal")} · BLS · ${tx("há um ano", "a year ago")}: ${num(t.desemprego_12m_atras, 1)}%`)}
    ${kpi(tx("Juro básico (Fed funds)", "Policy rate (Fed funds)"), `${oficial(s["us.fed.meta_min"], { casas: 2 })}–${oficial(s["us.fed.meta_max"], { casas: 2, sufixo: "%" })}`, `${ref(s["us.fed.meta_max"].data_referencia)} · NY Fed`)}
    ${kpi(tx("Juro de 10 anos", "10-year yield"), oficial(s["us.treasury.10a"], { casas: 2, sufixo: "%" }), `${ref(s["us.treasury.10a"].data_referencia)} · U.S. Treasury · ${tx("no ano", "YTD")}: ${pb(j.variacao_no_ano_pb.nominal)}`, true)}
    ${kpi(tx("Juro de 2 anos", "2-year yield"), oficial(s["us.treasury.2a"], { casas: 2, sufixo: "%" }), `${ref(s["us.treasury.2a"].data_referencia)} · U.S. Treasury`)}
    ${kpi(tx("Atividade vs. a própria história", "Activity vs. its own history"), `${sinal(e.compostos.atividade.ultimo, 1)} σ`, rotuloZ(e.compostos.atividade.ultimo) + " · " + seloOriginal())}
    ${kpi(tx("Inflação vs. a própria história", "Inflation vs. its own history"), `${sinal(e.compostos.inflacao.ultimo, 1)} σ`, rotuloZ(e.compostos.inflacao.ultimo) + " · " + seloOriginal())}
  </div>
  <div class="grade g2" style="margin-top:1rem">
  ${caixa(tx("Inflação nos EUA", "US inflation"), tx(`Em % ao ano, a partir de índices com ajuste sazonal · até ${ref(e.inflacao[0].data_referencia, "mensal")}`, `Percent, annual rate, from seasonally adjusted indices · through ${ref(e.inflacao[0].data_referencia, "mensal")}`),
    [tx("Medida", "Measure"), { t: tx("1 mês", "1 mo"), estreito: true }, tx("3 meses", "3 mo"), tx("6 meses", "6 mo"), tx("12 meses", "12 mo")],
    e.inflacao.map((r) => `<tr><th scope="row">${tx(r.nome, en[r.nome] || r.nome)}<small>${r.fonte}</small></th><td class="some-estreito">${num(r.m1_aa, 1)}</td>${td(r.m3_aa)}${td(r.m6_aa)}${td(r.m12)}</tr>`).join(""),
    tx("BLS (CUSR0000SA0, CUSR0000SA0L1E) e BEA (DPCERG, DPCCRG); ritmos anualizados: cálculo proprietário.", "BLS (CUSR0000SA0, CUSR0000SA0L1E) and BEA (DPCERG, DPCCRG); annualized rates: proprietary estimate."),
    `<p class="fonte">${tx("O mês de outubro de 2025 não foi coletado pelo governo americano; foi preenchido pela convenção do BLS.", "October 2025 was not collected by the US government; it is filled in using the BLS convention.")} ${metodo("09-eua.md")}</p>`)}
  ${grafico({ id: "g-eua10", titulo: tx("EUA: o juro de 10 anos em duas partes", "US: the 10-year yield in two parts"), sub: tx("Nominal = juro real (TIPS) + inflação implícita, em % ao ano", "Nominal = real rate (TIPS) + breakeven inflation, percent per year"), casas: 2, freq: "diaria", data: j.data_referencia, periodo: "tudo",
    fonte: tx("U.S. Treasury (curvas par diárias, nominal e real); inflação implícita = diferença, cálculo proprietário", "U.S. Treasury (daily par curves, nominal and real); breakeven = difference, proprietary estimate"),
    series: [{ nome: tx("Nominal 10 anos", "10-year nominal"), pontos: j.serie.nominal }, { nome: tx("Real 10 anos", "10-year real"), pontos: j.serie.real }, { nome: tx("Inflação implícita", "Breakeven"), pontos: j.serie.implicita }] })}
  <div class="takeaway bloco"><span class="etq">${tx("Leitura", "Reading")}</span>
    <p>${tx(`No ano, o juro de 10 anos variou ${pb(j.variacao_no_ano_pb.nominal)}: ${pb(j.variacao_no_ano_pb.real)} de juro real e ${pb(j.variacao_no_ano_pb.implicita)} de inflação esperada.`, `Year to date the 10-year yield moved ${pb(j.variacao_no_ano_pb.nominal)}: ${pb(j.variacao_no_ano_pb.real)} from the real rate and ${pb(j.variacao_no_ano_pb.implicita)} from expected inflation.`)}</p>
    <p class="fonte">${tx(`Regra de Taylor para o Fed: entre ${num(Math.min(...vars), 1)}% e ${num(Math.max(...vars), 1)}% conforme o juro neutro suposto (0,5% ou 2%), contra uma taxa efetiva de ${num(tu.effr, 2)}%.`, `Taylor rule for the Fed: between ${num(Math.min(...vars), 1)}% and ${num(Math.max(...vars), 1)}% depending on the assumed neutral rate (0.5% or 2%), against an effective rate of ${num(tu.effr, 2)}%.`)}
    ${e.gdpnow && e.gdpnow.ultimo !== undefined ? tx(`Estimativa do Fed de Atlanta para o PIB do trimestre: ${num(e.gdpnow.ultimo, 1)}%.`, `Atlanta Fed estimate for this quarter's GDP: ${num(e.gdpnow.ultimo, 1)}%.`) : ""}</p></div>
  </div>
  <p class="fonte">${tx("Esta seção não mostra bolsa americana, VIX, índice do dólar nem probabilidades de decisão do Fed: não há fonte oficial gratuita para esses dados.", "This section does not show US equities, the VIX, the dollar index or Fed decision probabilities: there is no free official source for them.")}</p>`;
}

// ============================================================== calendário
const EVENTOS = {
  "focus": ["Relatório Focus (expectativas do mercado)", "Focus report (market expectations)", "BR"],
  "Índice Nacional de Preços ao Consumidor Amplo": ["Inflação do mês (IPCA)", "Monthly inflation (IPCA)", "BR"],
  "Índice Nacional de Preços ao Consumidor Amplo 15": ["Prévia da inflação (IPCA-15)", "Inflation preview (IPCA-15)", "BR"],
  "Sistema de Contas Nacionais Trimestrais": ["PIB do trimestre", "Quarterly GDP", "BR"],
  "Divulgação mensal": ["Desocupação (PNAD Contínua)", "Unemployment (PNAD Contínua)", "BR"],
  "PIM-PF Brasil": ["Produção industrial (PIM)", "Industrial output (PIM)", "BR"],
  "Pesquisa Mensal de Comércio": ["Vendas do comércio (PMC)", "Retail sales (PMC)", "BR"],
  "Pesquisa Mensal de Serviços": ["Volume de serviços (PMS)", "Services volume (PMS)", "BR"],
  "Gross Domestic Product": ["EUA: PIB", "US: GDP", "EUA"],
  "Personal Income and Outlays": ["EUA: renda, consumo e inflação PCE", "US: income, spending and PCE inflation", "EUA"],
  "FOMC Meeting": ["EUA: decisão de juros do Fed (FOMC)", "US: Fed rate decision (FOMC)", "EUA"],
};
export async function calendario() {
  const [cal, cp] = await Promise.all([ler("calendario.json"), analise("copom").catch(() => null)]);
  const agora = new Date();
  const itens = cal.eventos.map((e) => ({ quando: e.quando, chave: e.evento, origem: e.origem, forte: e.evento === "FOMC Meeting" }));
  if (cp && cp.reunioes) cp.reunioes.slice(0, 3).forEach((r) => itens.push({ quando: r.reuniao_data + "T18:30:00-03:00", chave: "copom", origem: "bcb", forte: true, estimada: !String(r.origem_data).startsWith("SGS") }));
  const futuros = itens.filter((i) => new Date(i.quando) >= agora).sort((a, b) => a.quando.localeCompare(b.quando)).slice(0, 24);
  const parte = (iso, opc) => new Intl.DateTimeFormat(estado.idioma === "pt" ? "pt-BR" : "en-US", { ...opc, timeZone: "America/Sao_Paulo" }).format(new Date(iso));
  const dia = (iso) => `${parte(iso, { weekday: "short" }).replace(".", "")} ${estado.idioma === "pt" ? parte(iso, { day: "2-digit", month: "2-digit" }) : parte(iso, { month: "short", day: "numeric" })}`;
  const hora = (iso) => new Intl.DateTimeFormat(estado.idioma === "pt" ? "pt-BR" : "en-US", { hour: "2-digit", minute: "2-digit", timeZone: "America/Sao_Paulo" }).format(new Date(iso));
  const origem = { ibge: "IBGE", bea: "BEA", fed: "Federal Reserve", regra: tx("Banco Central", "Central Bank"), bcb: tx("Banco Central", "Central Bank") };
  const li = futuros.map((i) => {
    const [pt, en, pais] = i.chave === "copom" ? ["Decisão de juros do Copom", "Copom rate decision", "BR"] : (EVENTOS[i.chave] || [i.chave, i.chave, ""]);
    return `<li${i.forte ? ' class="forte"' : ""}><span class="quando">${dia(i.quando)}<small>${hora(i.quando)}</small></span>
      <span class="oque">${tx(pt, en)}${i.estimada ? ` <span class="selo estimado">${tx("data estimada", "estimated date")}</span>` : ""}<small>${pais ? tx(pais === "BR" ? "Brasil" : "EUA", pais === "BR" ? "Brazil" : "US") + " · " : ""}${origem[i.origem] || i.origem}</small></span></li>`;
  }).join("");
  return `<ul class="agenda">${li}</ul>
  <p class="fonte">${tx("Horários de Brasília. Fontes: calendário de divulgações do IBGE, calendário do BEA, calendário do Federal Reserve e Banco Central do Brasil. Como a coleta é diária, um dado divulgado hoje aparece no site na manhã seguinte.",
    "Brasília time. Sources: IBGE release calendar, BEA schedule, Federal Reserve calendar and the Central Bank of Brazil. Because data are collected once a day, a figure released today shows up here the next morning.")}</p>
  <p class="fonte">${tx("Ainda sem leitura automática: datas do BLS (emprego e CPI dos EUA), do Tesouro Nacional e do CAGED.", "Not yet read automatically: dates from the BLS (US jobs and CPI), the National Treasury and CAGED.")}</p>`;
}

// ============================================================== metodologia e fontes
export async function metodologia() {
  const [cat, st, ver] = await Promise.all([catalogo(), ler("status.json").catch(() => null), ler("verificacao.json").catch(() => null)]);
  const series = Object.values(cat), porFonte = {};
  series.forEach((s) => { const f = s.derivada ? tx("Cálculo proprietário (série derivada)", "Proprietary estimate (derived series)") : s.fonte; (porFonte[f] = porFonte[f] || []).push(s); });
  const linhas = Object.entries(porFonte).sort((a, b) => b[1].length - a[1].length).map(([f, lista]) => {
    const maisVelha = lista.reduce((a, b) => ((a.coletado_em || "") < (b.coletado_em || "") ? a : b));
    const defas = lista.filter((x) => seloDefasado(x)).length;
    return `<tr><th scope="row">${esc(f)}<small>${esc(lista[0].licenca || "")}</small></th><td>${lista.length}</td><td class="some-estreito">${quando(maisVelha.coletado_em)}</td><td>${defas ? `<span class="selo defasado">${defas}</span>` : "0"}</td></tr>`;
  }).join("");
  const notas = [["01-dessazonalizacao.md", "Ajuste sazonal e ritmos anualizados", "Seasonal adjustment and annualized rates"], ["02-compostos.md", "Compostos de atividade e inflação", "Activity and inflation composites"],
    ["03-nowcast-pib.md", "Estimativa do PIB do trimestre", "Current-quarter GDP estimate"], ["04-curvas-e-decomposicao.md", "Curvas de juros e decomposição", "Yield curves and decomposition"],
    ["05-copom-implicito.md", "Copom implícito nos juros futuros", "Copom pricing in rate futures"], ["06-regra-de-taylor.md", "Regra de Taylor", "Taylor rule"],
    ["07-custo-do-trabalho.md", "Custo do trabalho", "Labor cost"], ["08-fiscal.md", "Dinâmica da dívida", "Debt dynamics"], ["09-eua.md", "Estados Unidos", "United States"]];
  const pend = series.filter((s) => s.verificacao_nome === "pendente").map((s) => s.id);
  return `<div class="grade g2">
  <div class="bloco"><h3>${tx("Regras deste site", "Rules of this site")}</h3>
    <ul class="notas"><li>${tx("Só fontes oficiais. Onde não existe fonte oficial gratuita, o site diz isso em vez de usar terceiros.", "Official sources only. Where no free official source exists, the site says so instead of using third parties.")}</li>
    <li>${tx("Todo número mostra a fonte, o código da série e o período a que se refere.", "Every figure shows its source, series code and reference period.")}</li>
    <li>${tx("O que é cálculo nosso leva a etiqueta \"cálculo proprietário\" e tem nota metodológica pública.", "Anything we compute ourselves is tagged \"proprietary estimate\" and has a public methodology note.")}</li>
    <li>${tx("A cada coleta, 30 valores sorteados são conferidos de novo direto na fonte oficial.", "On every collection, 30 randomly drawn values are checked again directly against the official source.")}
      ${ver ? tx(`Última conferência: ${ver.conferem} de ${ver.total} conferem (${quando(ver.executado_em)}).`, `Latest check: ${ver.conferem} of ${ver.total} match (${quando(ver.executado_em)}).`) : ""}</li>
    ${pend.length ? `<li>${tx(`Séries com código ainda não confirmado na fonte: ${pend.join(", ")}.`, `Series whose source code is not yet confirmed: ${pend.join(", ")}.`)}</li>` : ""}
    <li>${tx("Dados de mercado da Anbima e da B3 são de fechamento do dia útil anterior.", "Anbima and B3 market data are previous-business-day closes.")}</li></ul>
    <h3 style="margin-top:1rem">${tx("Notas metodológicas", "Methodology notes")}</h3>
    <ul class="notas">${notas.map(([a, pt, en]) => `<li><a href="${linkDoc("docs/metodologia/" + a)}" rel="noopener">${tx(pt, en)}</a></li>`).join("")}
      <li><a href="${linkDoc("docs/02-fontes.md")}" rel="noopener">${tx("Catálogo completo de fontes e endpoints", "Full catalog of sources and endpoints")}</a></li>
      <li><a href="${linkDoc("docs/04-esquema.md")}" rel="noopener">${tx("Formato dos arquivos de dados", "Data file format")}</a></li>
      <li><a href="status/">${tx("Status dos dados: última coleta de cada fonte", "Data status: latest collection for each source")}</a></li></ul>
  </div>
  ${caixa(tx("Fontes e atualização", "Sources and freshness"), tx(`${series.length} séries · última coleta: ${st ? quando(st.gerado_em) : "–"}`, `${series.length} series · latest collection: ${st ? quando(st.gerado_em) : "–"}`),
    [tx("Fonte e licença", "Source and license"), tx("Séries", "Series"), { t: tx("Atualizado em", "Updated at"), estreito: true }, tx("Defasadas", "Stale")], linhas,
    tx("arquivos data/catalogo.json e data/status.json deste site", "this site's data/catalogo.json and data/status.json files"))}
  </div>`;
}
