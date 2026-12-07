# 01 — Engenharia reversa do econvitals.org e equivalentes brasileiros

Fase 1 (pesquisa). Levantamento feito em 05/12/2026 (sábado), entre 17h e 18h30 de Brasília, com o
navegador (conteúdo renderizado + requisições de rede) e chamadas diretas aos arquivos públicos do site.
Nada aqui copia marca, texto ou identidade visual: o objetivo é entender o funcionamento.

Convenções: **[verificado]** = observado diretamente nesta sessão; **[inferido]** = deduzido de evidência
indireta; **[não verificado]** = conhecimento prévio, a confirmar.

---

## Parte A — Como o econvitals funciona

### A.1 Quem faz e como é feito [verificado]

- Autor: Jason Furman (página About), com dois estudantes de Harvard. O próprio autor declara que o
  sistema tem ~500 mil linhas de código geradas por IA, sem revisão manual linha a linha. Os commits do
  repositório de dados são coassinados por um modelo de IA.
- É gratuito, sem login, com assinatura de e-mails (nota matinal, briefing diário, alertas de divulgação).
- Regra editorial central: tudo que o site **constrói** (em vez de republicar de uma agência) recebe a
  etiqueta "Econvitals original" e uma entrada em linguagem simples na página Methods, com método,
  ressalvas, fontes e data da última revisão. Há 42 entradas em 13 famílias.
- Existe um repositório público de replicação (`github.com/econvitals/replication`): um script curto por
  medida, conferido toda noite contra o que o site mostra, e o histórico de acertos dos estimadores.

### A.2 Arquitetura técnica [verificado pelas requisições de rede]

| Camada | O que observamos |
|---|---|
| Hospedagem | Site estático na Netlify (`Server: Netlify`, `Cache-Control: public,max-age=0,must-revalidate`). |
| Dados | Repositório público separado `github.com/econvitals/econvitals-data` ("data plane"). O navegador baixa JSON de `raw.githubusercontent.com/econvitals/econvitals-data/<SHA do commit>/data/*.json`. O SHA fixa a versão: todos os arquivos de uma página vêm do mesmo commit. A pasta `data/` tem 785 arquivos. |
| Arquivos lidos pela home | `dashboard.json` (267 KB, todas as tabelas e a faixa de indicadores), `markets.json`, `equities.json`, `treasury-yield-curve.json`, `fed-dec-forecast.json`, `composite-activity.json`, `composite-inflation.json`, `predictions-macro.json`; e, do próprio site, `data/calendar.json`, `data/reaction.json`, `methods/methods.json`. |
| Gráficos | Dois tipos: (1) PNG pré-renderizado no servidor, servido do mesmo repositório (`img/*.png`), com texto alternativo descritivo ("Unemployment Rate. Line chart, 2020 to November 2026. 4.0% in November…"); (2) gráficos interativos desenhados no navegador com Observable Plot 0.6.16 (carregado de `esm.sh`). |
| Único endpoint dinâmico | `/api/fed-kalshi` (função serverless, `Cache-Control: max-age=60`) para a probabilidade ao vivo do mercado de previsão. Todo o resto é arquivo estático. |
| Proveniência por valor | Cada item do JSON traz `provenance` ("hard" = número oficial), `source`, `as_of`, `basis` ("official close") e, nos juros, o valor-base do YTD. O cabeçalho traz `generated_at`, `builder_commit` e `schema_version`. |
| Outros | Fonte tipográfica Literata (Google Fonts), analytics Plausible (sem cookies), busca própria, PWA manifest. |

**Leitura para a Leitura Econômica:** a arquitetura que já decidimos (coleta agendada → JSON versionado →
site estático que só lê JSON) é a mesma. Três ideias valem ser aproveitadas: (a) fixar o SHA do commit
para a página nunca misturar versões; (b) metadados de proveniência em cada valor; (c) registro único de
metodologias (`methods.json`) que alimenta tanto a página de métodos quanto a etiqueta nos gráficos.

### A.3 Frequência de atualização [verificado no histórico de commits do repositório de dados]

A coleta **não** roda em GitHub Actions: os commits citam máquinas próprias ("jason-hks", "jason-server").
Cadência observada em 04–05/12/2026 (horários em UTC; ET = UTC−5 nesta época):

| Rotina (mensagem do commit) | Horário UTC observado | Equivale a (ET) |
|---|---|---|
| "Markets micro-update" | a cada 30 min, 14:00 → 22:30 | 9:00 → 17:30 (pregão dos EUA) |
| "slow-morning" | ~11:40 | ~6:40 |
| "slow-noon" | ~17:20–17:30 | ~12:20–12:30 |
| "slow-evening" | ~21:35 | ~16:35 |
| "desk: publish treasury-eod-curve" | 23:10 | 18:10 |
| "Auto-refresh dashboard data" | 23:33 e 01:03 | 18:33 e 20:03 |
| "deep-run" | ~04:10 | ~23:10 |
| "cb-stance: refresh policy rates" | várias vezes ao dia | — |

Outros horários declarados nas páginas: selo "MARKETS UPDATED 5:30 PM ET" na seção financeira;
GDP Trackers "refreshes weekdays at 8:45 am, 1:05 pm and 7:25 pm ET"; compostos semanais "rebuilt every
Friday"; `calendar.json` gerado às 06:21 ET; alertas por e-mail "no minuto" das grandes divulgações.
Há ainda um arquivo `reaction.json` com a reação do mercado nas primeiras horas após uma divulgação
(ex.: payroll das 8:30 até 11:05 ET).

### A.4 Mapa de seções

Menu: Home · GDP · Labor · Inflation · Financial · Fiscal · Other · International · Tools · Briefings ·
Calendar · About (com Methods e Terms). Páginas de detalhe: `/gdp/gdpdetail/`, `/labor/employmentdetail/`,
`/labor/demographicdetail/`, `/inflation/cpidetail/`, `/inflation/pcedetail/`,
`/other/householdfinancedetail/`, `/other/tradedetail/`.

**Home (uma página longa, cada bloco com âncora):**

1. **Key Indicators** — faixa com 12 cartões: Real GDP (t/t anualizado), Payrolls (m/m), Unemployment,
   PCE a/a, Core PCE a/a, Core CPI a/a, Fed funds target, 10-year (com variação no ano em bp), 10Y–2Y,
   S&P 500 (% no ano), Brent (% no ano), Broad Dollar (% no ano). Cada cartão: valor, período de
   referência e, nos de mercado, a data do fechamento.
2. **Faixa "Coming up"** — próximas 3 divulgações + link para o calendário e para "o que os analistas esperam".
3. **The Economy in Four Questions** — quatro perguntas em linguagem simples, cada uma respondida com
   2–3 números, uma frase de explicação e link para a seção: inflação volta a 2%? (núcleo PCE 12m e
   ritmo 3m anualizado); mercado de trabalho enfraquece? (payroll do mês, média 3m, desemprego vs. um ano
   antes); demanda forte ou fraca? (vendas finais reais a compradores privados domésticos, trimestre e 4
   trimestres); por que os juros longos subiram? (variação no ano do 10 anos = inflação implícita + juro real).
4. **How Is the Economy Doing, and How Surprising Has It Been?** — compostos semanais de atividade e de
   inflação, cada um lido de duas formas: contra a própria história desde 2013 (em desvios-padrão) e contra
   o consenso (surpresa). Rótulos mecânicos ("about usual", "much higher than usual").
5. **GDP & Productivity** — tabela de crescimento real (último trimestre anualizado e 4 trimestres) por
   componente da despesa, outras medidas (GDI, média GDP/GDI, vendas finais privadas, renda disponível,
   deflator) e produtividade/custos; cartões de nowcast do trimestre corrente.
6. **Labor Market** — payroll (variação média mensal em 1, 3 e 12 meses, por setor); pesquisa domiciliar
   (desemprego, longo prazo, participação, EPOP, EPOP 25–54, U-6: último, 1 mês antes, 12 meses antes);
   horas; JOLTS (taxas de vagas, contratações, demissões voluntárias, V/U).
7. **Wages** — salários nominais e reais em 1m/3m anualizado e 12m; Atlanta Fed Wage Tracker, ECI,
   remuneração por hora; cartão "Underlying Unit Labor Costs (PCE-equiv.)".
8. **Inflation** — duas tabelas (CPI e PCE) no formato **1 mês anualizado · 3m anualizado · 6m anualizado
   · 12m**, com linhas: cheio, núcleo, mediana, média aparada, bens do núcleo, serviços do núcleo,
   habitação, alimentos, energia.
9. **Financial** — decomposição do 10 anos (nominal = real + implícita), curva de juros (último, um mês
   antes, fim do ano anterior), spread de crédito; tabela de mercados com colunas **Latest · 1-day ·
   1-week · YTD** em blocos: juros, "precificado em inflação" (real 10a, implícita 10a, 5y5y), crédito e
   risco (VIX, NFCI), câmbio, commodities, bolsas, "Fed (implícito)".
10. **Fed** — meta atual, probabilidade da próxima reunião, taxa implícita para o fim do ano, número de
    movimentos precificados; gráfico "previsão do mercado para dezembro vs. taxa efetiva"; quadro com a
    visão de bancos ("f = as reported by forecasters").
11. **Other** — ISM/PMI; atividade e consumo; poupança e confiança; habitação; expectativas de inflação;
    finanças das famílias; financiamento imobiliário; conta-corrente e conta financeira (% do PIB).
12. **International** — tabela de 10 economias (inclui o Brasil): PIB t/t e 4 trimestres, inflação,
    núcleo, desemprego, juro básico, 10 anos. A nota explica as diferenças de definição de núcleo — para o
    Brasil usa o IPCA-MS (SGS 4466).

**Páginas internas** repetem as tabelas da home e acrescentam gráficos:

- *Inflation*: "Underlying Inflation" (medida "ecumênica" + tabelas em unidades PCE-equivalentes), PCE
  (8 gráficos: contribuições, núcleo CPI vs. PCE, núcleo, market-based, serviços ex-habitação, média
  aparada…), CPI (9 gráficos, incluindo dispersão e assimetria).
- *Labor*: Employment (payroll, horas, desemprego, participação, EPOP, dispersão do emprego entre
  setores, crescimento por setor), JOLTS (curva de Beveridge), Wages.
- *Financial*: Bonds, Commodities (Brent spot + curva futura), FX (dólar amplo), Equities (10 índices),
  Fed (probabilidades por resultado, trajetória implícita por reunião, distribuição de fim de ano,
  incerteza 12 meses à frente), Prediction Markets.
- *Fiscal*: dívida em poder do público, receitas e despesas, déficit e déficit primário, juros líquidos
  nominais e reais, comparação internacional de déficit e dívida, duration da dívida, prazo médio; um
  "monte o seu" e o Fiscal Explorer.
- *Other*: Consumer, Household Finance, Business, Housing, Inflation Expectations, External.
- *Calendar*: tabela Data · Divulgação · Período · Realizado · Consenso · Anterior, com seta de direção
  vs. consenso e cor de "melhor/pior"; inclui FOMC, falas do presidente do Fed e decisões de BCE/BoE/BoJ.

**Ferramentas (15):** Economy vs. Trend, Fed Dot Plot, Fedspeak Tracker, GDP Trackers, Global Central
Bank Stance, Global Fiscal Explorer, Inequality Explorer, Interest Rate Decomposer, Macro Simulator,
Recession Explorer, Risk Monitor, Taylor Rule, U.S. Fiscal Explorer, What Forecasters Expect.

### A.5 Lista de indicadores e fonte citada por eles

Rodapé da home: "Macro data from the statistical agencies (BEA, BLS, Census, Treasury and the Federal
Reserve), with CME FedWatch, Atlanta Fed GDPNow, the New York Fed Staff Nowcast and **Yahoo Finance**."

| Bloco | Indicadores | Fonte citada |
|---|---|---|
| PIB | PIB real e componentes, GDI, vendas finais, renda disponível real, deflator | BEA (NIPA) |
| Produtividade | Produtividade, remuneração/hora, custo unitário do trabalho, ECI | BLS |
| Nowcasts | GDPNow; Staff Nowcast; J.P. Morgan, Goldman Sachs, Moody's, Morgan Stanley; mercado Kalshi; estimativa e composto próprios | Atlanta Fed; NY Fed; relatórios de bancos; Kalshi; próprios |
| Trabalho | Payroll por setor, horas, ganho médio por hora | BLS (CES) |
| Trabalho | Desemprego, U-6, participação, EPOP, longo prazo | BLS (CPS) |
| Trabalho | Vagas, contratações, quits, demissões, V/U | BLS (JOLTS) |
| Salários | Wage Growth Tracker | Atlanta Fed |
| Inflação | CPI e componentes | BLS |
| Inflação | PCE e componentes, market-based | BEA |
| Inflação | Mediana e média aparada do CPI; mediana do PCE | Cleveland Fed (com estimativa própria no dia) |
| Inflação | Média aparada do PCE | Dallas Fed |
| Juros | Curva par, juro real (TIPS), implícitas | U.S. Treasury (curva diária oficial) |
| Juros intraday | 5, 10 e 30 anos ao vivo | Índices de yield da Cboe |
| Crédito | Spread GZ e excess bond premium | Federal Reserve Board |
| Risco | VIX; NFCI | Cboe; Chicago Fed |
| Hipoteca | 30 anos | Freddie Mac (via FRED) [inferido] |
| Câmbio | DXY e pares | ICE / cotações de mercado; dólar amplo: Federal Reserve Board |
| Commodities | WTI, Brent, gás, ouro, prata, cobre (1º futuro) | cotações de mercado; Brent spot: EIA; curva: ICE |
| Bolsas | S&P 500, Dow, Nasdaq, Russell, índices globais | "Yahoo Finance" (fechamento anterior); S&P Dow Jones Indices |
| Fed | Meta dos Fed funds; taxa efetiva | Federal Reserve Board; NY Fed |
| Fed implícito | Probabilidades por reunião, taxa implícita | CME FedWatch (fim do dia) + Kalshi (ao vivo) |
| Outros | ISM (marcado "f", reportado por analistas), vendas no varejo, bens duráveis, moradias, FHFA, UMich, Conference Board | ISM; Census; FHFA; Univ. de Michigan |
| Expectativas | UMich 1 ano; Cleveland Fed 1 e 10 anos; implícitas | UMich; Cleveland Fed; Treasury |
| Famílias | Dívida/renda, serviço da dívida, inadimplência, patrimônio | Federal Reserve Board; NY Fed |
| Externo | Conta-corrente e conta financeira em % do PIB | BEA |
| Fiscal | Dívida, receitas, despesas, déficit; projeções | Treasury; CBO; OMB |
| Calendário | Datas e consenso | agências; consenso do calendário da Nasdaq |
| Internacional | Juros básicos; curvas | BIS e bancos centrais |

**Ponto importante para nós:** o econvitals usa fontes que as regras da Leitura Econômica proíbem (Yahoo
Finance, calendário da Nasdaq para consenso, Kalshi/Polymarket, CME FedWatch, relatórios de bancos).
Onde ele depende delas, precisamos de substituto oficial ou declarar a lacuna (ver `03-horarios.md`, §4).

### A.6 Recursos de UX observados

| Recurso | Como funciona |
|---|---|
| Faixa de indicadores | 12 cartões no topo; valor grande, período pequeno, variação no ano nos de mercado. |
| Quatro perguntas | Pergunta simples → 2–3 números rotulados → uma frase "por que estes números" → link. |
| Tabelas 1/3/6/12m | Inflação em taxa anualizada de 1, 3 e 6 meses e 12 meses; emprego em média mensal de 1/3/12 meses; mercado em 1 dia/1 semana/no ano. Cabeçalho da tabela sempre traz "through Oct 2026". |
| Etiqueta de data por linha | Quando uma linha tem data diferente do cabeçalho, a data vem na própria linha ("Real AHE · Oct"). |
| Decomposição de juros | Gráfico empilhado: nominal 10a = juro real (TIPS) + inflação implícita; e a ferramenta completa (A.7). |
| Curva de juros | Três linhas: último, um mês atrás, fim do ano anterior. |
| Nowcasts | Cartões lado a lado (composto, próprio, GDPNow, NY Fed, bancos, mercado) + frase "o que mexeu". |
| Probabilidades de juros | Barras por resultado (manter, +25, +50), taxa implícita, trajetória por reunião, distribuição de fim de ano. |
| Botões em todo gráfico | "Download PNG", "Copy chart", "Copy link"; nas ferramentas, também "Download data (CSV)". |
| Rodapé do gráfico | Fonte por extenso + "author's calculations" quando há cálculo + marca d'água do site. |
| Notas de rodapé | Símbolos († * f) explicando exceções (mês não coletado, estimativa do dia, dado reportado por analistas). |
| Selo de frescor | "MARKETS UPDATED 5:30 PM ET"; "Data as of Dec 5, 2026"; "Data through…" no topo de cada ferramenta. |
| Estimativa marcada | Valor estimado no dia leva asterisco/barra esmaecida e é trocado automaticamente pelo oficial. |
| Acessibilidade | Link "Skip to content"; texto alternativo que descreve o gráfico e o último valor. |
| Âncoras | Cada seção tem "¶" para link direto; ferramentas têm "Copy link to this view" (estado na URL). |
| Simples / completo | Ferramentas com abas "Simple" e "The Works". |

### A.7 Como cada indicador "original" é construído (resumo do registro Methods)

| Medida | Construção (resumida) | Fontes | Validação declarada |
|---|---|---|---|
| **Compostos de atividade e inflação** (4 índices semanais) | 14 indicadores. Leitura absoluta: (valor − mediana desde 2013) ÷ desvio robusto, média com pesos equilibrados por tema. Leitura de surpresa: primeira divulgação − consenso, escalada pelo tamanho típico da surpresa, com pesos pelo quanto o juro de 2 anos reage. Média com decaimento (meia-vida ~1 mês); surpresas saem após 120 dias, leituras após 185. | Agências; consenso do calendário Nasdaq | "Nada com que validar" (admitido) |
| **Inflação subjacente "ecumênica"** | 8 medidas de PCE (ou 7 de CPI) × horizontes de 3, 6 e 12 meses anualizados → mediana dos 24 (ou 21) números, depois de pôr todas em "unidades PCE-equivalentes". | BEA, BLS, Cleveland e Dallas Fed | — |
| **Unidades PCE-equivalentes** | Soma-se a cada medida uma constante que iguala sua média histórica à do PCE cheio (janelas 1996–2020 / 1977–2020). | BEA, BLS | — |
| **Estimativa do dia da divulgação** | Reconstrói mediana e média aparada a partir dos componentes publicados às 8:30 (45 do CPI, 177 do PCE) com a receita publicada pelos Feds; troca pelo oficial quando sai. | BLS, BEA | Diferença vs. oficial acompanhada |
| **Dispersão e assimetria da inflação** | Desvio-padrão ponderado da inflação 12m de 177 categorias; média ponderada − mediana ponderada. | BLS | — |
| **Rastreador do PCE** | Monta o PCE do mês ainda não publicado a partir de CPI (71% do núcleo), PPI (até 85%) e preços de importação, seguindo o mapa de fontes do BEA. | BLS, BEA | Erro médio ~5 bp/mês em teste em tempo real |
| **Estimativa de PIB do trimestre corrente** | Cada componente vem dos dados mensais que o BEA usa, traduzido por regressão na história do BEA desde 2012, ponderado e somado; meses faltantes por regra declarada; correção de viés de +0,35 pp. | BEA, Census, BLS | Erro médio 0,91 pp vs. 0,75 do GDPNow em 47 trimestres |
| **Composto de nowcasts** | Mistura GDPNow, NY Fed, mediana de bancos e estimativa própria; pesos fixos por distância até a divulgação (própria sempre 10%); banda = erro histórico do GDPNow no mesmo horizonte. | Atlanta Fed, NY Fed, bancos | Pontuado a cada trimestre |
| **Custo unitário do trabalho subjacente** | Média ponderada de 5 medidas de salário em 12m, cada uma deslocada para base PCE, menos o excesso de produtividade tendencial. | BLS, Atlanta Fed, BEA | — |
| **Dispersão do emprego** | Desvio-padrão ponderado (medida de Lilien) do crescimento 12m do emprego em ~89 setores. | BLS | — |
| **Aperto do mercado de trabalho** | 5 medidas em desvios-padrão (2001–2018) contra fev/2020. | BLS | — |
| **Taxas ajustadas por idade** | Decomposição encadeada em 30 células idade×sexo, separando comportamento de composição. | BLS | — |
| **Prêmio de prazo (Interest Rate Decomposer)** | Método Adrian–Crump–Moench: 5 fatores da curva zero-cupom, reestimado mensalmente; yield = trajetória esperada da política + prêmio de prazo. Para os EUA separa ainda real/inflação com âncora em pesquisa de expectativas. | Curvas zero-cupom oficiais de cada país; TIPS; SPF | Correlação 0,996 com a série do NY Fed; **o job não publica se o teste falhar** |
| **Regra de Taylor** | Para cada reunião do FOMC desde 1960, usa só os dados já publicados no dia; regra inercial "balanced approach" (ρ = 0,85) como destaque; tabelas regra × previsão e regra × inércia; mostra a aritmética linha a linha. | BLS, BEA, CBO, NY Fed (r*), SEP, ALFRED | Ainda não reconciliada com as tabelas do Fed (admitido) |
| **Fed Dot Plot** | Todos os "dots" desde 2012, com reprodução animada e comparação projeção vs. realizado ("reunião mais errada"). | Federal Reserve (SEP) | — |
| **Fedspeak Score** | Um modelo de linguagem lê cada comunicação três vezes sob rubrica fixa, de −3 a +3; mediana. | Arquivo de discursos do Fed | — |
| **Expectativa implícita de mercado** | Média da distribuição implícita nos contratos Kalshi, com regras próprias de preço e ordenação. | Kalshi | — |
| **Duration da dívida** | Título a título, líquida das posições do Fed; trava que recusa publicar se não reproduzir o prazo médio oficial. | Treasury, NY Fed | Trava automática |
| Outras | Renda nacional real, varejo real por tipo de loja, preço de imóveis/renda, patrimônio por faixa de riqueza, balança ex-data centers, exploradores fiscal/desigualdade/recessão, monitor de risco (percentis desde 1990). | Diversas | — |

Padrão que vale copiar como **prática** (não como conteúdo): toda medida própria tem método, ressalva
honesta ("ninguém mais calcula isso, não há contra o que validar"), fonte, data de revisão e, quando
existe um gêmeo oficial, um teste automático que **bloqueia a publicação** se divergir.

---

## Parte B — Equivalentes brasileiros

### B.0 O que um economista-chefe de banco central acrescentaria (incorporado ao plano)

Exigência do CLAUDE.md: listar o que não foi pedido, a fonte mais bruta e os métodos de ponta.

| Perspectiva | O que acrescenta |
|---|---|
| Economista macro | Juro real ex-ante (swap/DI 1 ano − Focus 12 meses) e comparação com o neutro; distância das expectativas Focus à meta (desancoragem) por horizonte; hiato do produto; câmbio real efetivo; termos de troca. |
| Econometrista | Dessazonalização própria (X-13ARIMA-SEATS) para as tabelas 1/3/6 meses anualizados, porque o IBGE não publica o IPCA dessazonalizado; armazenamento de safras (cada divulgação e revisão), para medir surpresa e revisão; nowcast do PIB por equações-ponte (IBC-Br, PIM, PMC, PMS) com histórico de erro publicado. |
| Analista de renda fixa | Curva zero-cupom prefixada e real (parâmetros Svensson publicados pela Anbima); inflação implícita por vértice e 5y5y; Copom implícito extraído dos ajustes do DI futuro; prêmio de prazo (método ACM) numa fase posterior. |
| Engenheiro de dados | Um conector por fonte; cópia bruta de cada resposta; proveniência por valor; SHA fixo por página; novas tentativas (o SGS devolveu resposta vazia numa das chamadas de hoje); alarme quando a série fica mais velha que a defasagem típica. |
| Designer de informação | Uma pergunta, 2–3 números; data de referência em toda linha; marcação visual do que é estimativa própria; mobile-first sem rolagem horizontal (tabelas largas viram cartões). |
| Revisor cético | Ver §B.6 — os erros que esta fase já pegou. |

Fonte mais bruta por tema: microdados do IPCA por subitem (SIDRA 7060, ~377 subitens com pesos);
arquivo XML de preços da B3 (BVBG.086) com o ajuste de cada vencimento de DI; arquivo de mercado
secundário da Anbima (taxa indicativa por título); CSV completo do Tesouro Direto; microdados do Novo CAGED.

### B.1 Faixa de indicadores (12 cartões)

| econvitals | Leitura Econômica (Brasil) | Fonte / código |
|---|---|---|
| Real GDP t/t anualizado | PIB t/t com ajuste sazonal (e anualizado) | IBGE, SIDRA 5932 (v6564) e 1621 |
| Payrolls m/m | Saldo do Novo CAGED no mês | MTE (PDET); espelho SGS 28763 (estoque → saldo pela diferença) |
| Unemployment | Taxa de desocupação, trimestre móvel | IBGE, SIDRA 6381 (v4099); espelho SGS 24369 |
| PCE a/a | IPCA 12 meses | IBGE, SIDRA 1737 (v2265); SGS 13522 |
| Core PCE a/a | Média dos núcleos do BCB, 12 meses | BCB, SGS 11427, 27839, 4466, 16122, 28750 |
| Core CPI a/a | IPCA-15 12 meses (prévia) | IBGE, SIDRA 7062 |
| Fed funds target | Meta Selic | BCB, SGS 432 |
| 10-year | Prefixado 10 anos (ETTJ, vértice de 10 anos) | Anbima (ETTJ) — ver decisão D1 |
| 10Y–2Y | Inclinação 10a − 2a (ETTJ prefixada) | Anbima (ETTJ) |
| S&P 500 | Ibovespa (fechamento D-1) | B3, arquivo de índices do boletim diário |
| Brent | Brent (US$) e, opcional, gasolina na bomba | EIA (Brent spot); ANP (preços semanais) |
| Broad Dollar | Dólar PTAX (R$/US$) | BCB, Olinda PTAX / SGS 1 |

### B.2 As quatro perguntas, versão Brasil

| Pergunta | Números | Fonte |
|---|---|---|
| A inflação está voltando para a meta de 3%? | Média dos núcleos em 12 meses; ritmo de 3 meses anualizado e dessazonalizado; Focus para o ano seguinte | BCB (SGS), Olinda Focus; dessazonalização própria |
| O mercado de trabalho está esfriando? | Saldo do CAGED no mês; média de 3 meses; desocupação vs. um ano antes | MTE, IBGE |
| A atividade está forte ou fraca? | PIB do último trimestre; IBC-Br dessazonalizado em 3 meses; nowcast do trimestre | IBGE, BCB (SGS 24364), próprio |
| Por que os juros longos mexeram? | Variação no ano do prefixado 10 anos = juro real (NTN-B) + inflação implícita | Anbima (ETTJ) |
| (5ª, exigida pelo Brasil) As contas públicas estão melhorando? | Primário 12 meses % do PIB; nominal 12 meses; DBGG % do PIB | BCB, SGS 5793, 5727, 13762 |

### B.3 Seção por seção

| Elemento do econvitals | Equivalente brasileiro mais fiel | Fonte oficial / código | Observação |
|---|---|---|---|
| **PIB por componente da despesa** | PIB: consumo das famílias, governo, FBCF, exportações, importações; e ótica da oferta (agro, indústria, serviços) | IBGE, SIDRA 5932 (taxas), 1621 (índice dessaz.), 1846 (valores correntes) | Brasil publica também pela oferta; mostrar as duas. |
| GDI, vendas finais privadas | Demanda doméstica privada (consumo + FBCF) calculada | IBGE, SIDRA 1621 | "cálculo proprietário" (agregação Törnqvist). |
| Produtividade e custos | Produtividade por pessoa ocupada (PIB ÷ ocupados PNAD) | IBGE | Não há série oficial trimestral de produtividade; cálculo próprio marcado como tal. |
| GDPNow / Staff Nowcast | IBC-Br (proxy mensal oficial) + nowcast próprio por equações-ponte + mediana Focus do PIB trimestral | BCB SGS 24363/24364; IBGE PIM/PMC/PMS; Olinda Focus (trimestrais) | Não existe nowcast oficial do BCB publicado em série. |
| Bancos e Kalshi nos nowcasts | Focus: mediana, mínimo, máximo, Top 5 | Olinda Focus | Substitui "Street" por fonte oficial. |
| **Payroll** | Novo CAGED: saldo, admissões, desligamentos, por setor | MTE/PDET; SGS 28763+ | Média de 1/3/12 meses como no original. |
| Pesquisa domiciliar | PNAD Contínua: desocupação, participação, nível da ocupação, subutilização, informalidade | IBGE, SIDRA 6381, 6318, 4099 (v4118 = subutilização), 6390 | Trimestre móvel, sem ajuste sazonal oficial → ajuste próprio. |
| JOLTS | Sem equivalente oficial | — | Lacuna. Aproximação: rotatividade do CAGED (admissões e desligamentos a pedido). |
| Salários | Rendimento médio real habitual (PNAD); salário de admissão (CAGED); massa de rendimento | IBGE SIDRA 6390; MTE | — |
| **PCE / CPI** | IPCA (meta) e IPCA-15 (prévia); INPC; IGP-M | IBGE SIDRA 1737, 7060, 7062, 1736; SGS 189 (FGV) | IGP-M é da FGV, redistribuído pelo BCB. |
| Núcleo, mediana, média aparada | Núcleos do BCB: EX0, EX3, MS, DP, P55 (e a média dos cinco) | BCB SGS 11427, 27839, 4466, 16122, 28750 | Nomes de 27839 e 28750 a confirmar (§B.6). |
| Bens do núcleo, serviços, habitação | Serviços, serviços subjacentes, bens industriais, alimentação no domicílio | BCB SGS 10844 (serviços, confirmado); 27863 e 27864 (a confirmar qual é qual) | Classificação do BCB. |
| Alimentos, energia | Grupos do IPCA (9 grupos, com pesos) | IBGE SIDRA 7060 | — |
| (não existe nos EUA) | **Administrados vs. livres; comercializáveis vs. não comercializáveis; duráveis/semi/não duráveis** | BCB SGS 4449, 11428, 4447, 4448, 10843, 10842, 10841 | Exigência brasileira. |
| Dispersão da inflação | **Índice de difusão** do IPCA | BCB SGS 21379 | Série oficial; opcionalmente recalcular por subitem. |
| Inflação "ecumênica" | Mediana de {5 núcleos + serviços subjacentes} × {3, 6, 12 meses} | cálculo próprio sobre SGS | "cálculo proprietário"; depende da dessazonalização. |
| **Fed funds / FOMC** | Meta Selic, Selic efetiva, CDI; calendário e comunicados do Copom | BCB SGS 432, 11, 1178, 12; API de comunicados do Copom | — |
| FedWatch | **Copom implícito na curva de DI**: taxa a termo entre reuniões a partir do ajuste diário do DI1 | B3, boletim diário (arquivo de preços BVBG.086) | Cálculo próprio, D-1; mostrar a aritmética. |
| Dot Plot | Não existe. Substituto: projeções do Relatório de Política Monetária + distribuição Focus da Selic por reunião | BCB; Olinda Focus (ExpectativasMercadoSelic) | — |
| Sell-side | Focus (mediana, desvio, mín., máx., nº de respondentes; Top 5) | Olinda Focus | **Todas as medianas**: IPCA, IPCA administrados/livres/serviços/alimentação/industriais, IGP-M, PIB total e por componente, câmbio, Selic, conta-corrente, balança, IDP, DLSP, DBGG, primário, nominal, desocupação (26 indicadores verificados). |
| Regra de Taylor | Regra de Taylor para o Brasil com Focus, hiato e juro neutro declarados | BCB, IBGE | Fase posterior. |
| **Treasury 10 anos / curva** | Curva prefixada (LTN/NTN-F) — ETTJ por vértice | Anbima ETTJ; alternativa 100% governo: Tesouro Direto | — |
| TIPS | NTN-B: curva real (ETTJ IPCA) | Anbima ETTJ; Tesouro Direto (Tesouro IPCA+) | — |
| Breakeven, 5y5y | Inflação implícita por vértice e 5y5y calculada | Anbima ETTJ (publica a implícita) | Verificado: arquivo traz "ETTJ IPCA; ETTJ PREF; Inflação Implícita". |
| Spread de crédito corporativo | Spread médio do crédito (livre, PJ, PF) | BCB SGS 20783, 20786, 20787 | Mensal, não diário. Spread de debêntures (Anbima) fica fora por licença. |
| VIX, NFCI | Sem equivalente oficial gratuito | — | Lacuna declarada. |
| Hipoteca 30 anos | Taxa do financiamento imobiliário; taxa média PF | BCB SGS (crédito) | — |
| DXY e pares | PTAX dólar e euro; câmbio real efetivo | BCB Olinda PTAX; SGS 1, 21619, 11752 | DXY é índice privado (ICE) → usar o dólar amplo do Fed (H.10). |
| Commodities | IC-Br (índice de commodities do BCB); Brent | BCB SGS 27574; EIA | — |
| S&P 500 | Ibovespa fechamento D-1 | B3 | Intraday não é gratuito. |
| **ISM / PMI** | PIM-PF, PMC, PMS (IBGE) | SIDRA 8888, 8880, 8881, 5906 | PMI é da S&P Global (licenciado) → fora. |
| UMich / Conference Board | Confiança do consumidor | SGS 4393 (Fecomércio-SP, redistribuída pelo BCB) | FGV (ICC, ICI) é licenciada → decisão D4. |
| Expectativas de inflação | Focus 12 meses suavizada; implícita 1–5 anos | Olinda Focus; Anbima | — |
| Finanças das famílias | Endividamento e comprometimento de renda | BCB SGS 29037, 29038, 29034 | — |
| **Crédito (exigência brasileira)** | Saldo (total, livre, PF), saldo/PIB, concessões, taxa média, spread, inadimplência | BCB SGS 20539, 20542, 20541, 20622, 20631, 20714, 20740, 20783, 21082, 21084, 21085 | Todos confirmados no catálogo. |
| **Fiscal (exigência brasileira)** | Primário e nominal 12m % PIB; DLSP; DBGG; resultado do Governo Central; estoque e perfil da DPF | BCB SGS 5793, 5727, 4513, 13762, 4649; Tesouro (RTN, RMD) | Dois conceitos: "abaixo da linha" (BCB) e "acima da linha" (Tesouro) — mostrar ambos, rotulados. |
| **Externo** | Transações correntes (mês e 12m % PIB), IDP, reservas | BCB SGS 22701, 23079, 22885, 23080, 13621, 13982 | — |
| Calendário | Calendário IBGE (API), Copom, notas do BCB, Tesouro; BLS, BEA, FOMC | APIs oficiais | Consenso: Focus (não Nasdaq). |

### B.4 Seção EUA (resumida, fiel ao original)

| Bloco | Conteúdo | Fonte oficial |
|---|---|---|
| Indicadores-chave | PIB real t/t anualizado, payroll, desemprego, PCE e núcleo PCE 12m, núcleo CPI 12m, meta dos Fed funds, 10 anos, 10a−2a | BEA, BLS, Federal Reserve Board, U.S. Treasury |
| Inflação | Tabela 1/3/6/12m para CPI, núcleo CPI, PCE, núcleo PCE; mediana e média aparada | BLS, BEA; Cleveland Fed (via FRED) |
| Trabalho | Payroll 1/3/12m, desemprego, participação, EPOP 25–54, ganho médio por hora | BLS |
| Fed | Meta, taxa efetiva (EFFR), calendário do FOMC, medianas do SEP | Federal Reserve Board; NY Fed |
| Treasuries / curva | Curva par diária (último, um mês atrás, fim do ano anterior), 2s10s | U.S. Treasury |
| Decomposição do 10 anos | Nominal = real (TIPS) + implícita; e trajetória esperada + prêmio de prazo (série ACM do NY Fed, publicada) | U.S. Treasury; NY Fed |
| Nowcast | GDPNow e Staff Nowcast (somente os dois oficiais) | Atlanta Fed; NY Fed |

Fora da seção EUA por regra de fontes: probabilidades do FedWatch (CME), S&P 500 em tempo real, VIX,
DXY, consenso de mercado, mercados de previsão.

### B.5 O que NÃO vamos replicar agora

Fedspeak, exploradores de desigualdade/recessão/fiscal global, simulador macro, monitor de risco,
briefings escritos por IA e e-mails. Ficam como ideias para depois da versão 1.

### B.6 Achados do revisor cético nesta fase

1. **Código errado de memória:** SGS 16121 é o núcleo **EX2**, não EX1 (confirmado no catálogo do BCB).
2. **SGS 28763 é estoque** de empregos formais (48,4 milhões), não o saldo mensal. O saldo é a diferença
   mês a mês ou vem direto das tabelas do MTE.
3. **SGS 7 (Ibovespa) parou em 30/09/2019.** O BCB não redistribui mais o índice; só a B3.
4. **SGS 432 (meta Selic) vem preenchida até a data da próxima reunião** (hoje devolveu 09/12/2026). Não
   usar a última data da série como "data de referência".
5. **Séries diárias do SGS aceitam no máximo 10 anos por consulta** (erro 406 ao pedir desde 2013): o
   coletor precisa quebrar em janelas.
6. **O SGS devolveu resposta vazia (HTTP 304) numa chamada repetida.** É preciso nova tentativa e nunca
   gravar arquivo vazio por cima de dado bom.
7. **Cinco códigos têm valor plausível mas nome não confirmado** no catálogo de dados abertos (27838,
   27839, 28750, 27863, 27864), além dos que são de outras fontes redistribuídas (433, 189, 24369…).
   Confirmar na Fase 2 contra a página do SGS antes de publicar.
8. **O feed da curva do Tesouro dos EUA ainda mostrava 03/12** na noite de sábado 05/12, enquanto o
   econvitals já exibia o fechamento de 04/12. Há atraso ou cache nesse endpoint; ver `03-horarios.md`.
9. **`fred.stlouisfed.org/graph/fredgraph.csv` (sem chave) não respondeu** desta máquina em nenhuma das 27 tentativas (tempo esgotado).
   O caminho confiável é a API com chave.
10. **Coerência cruzada que bateu:** desocupação 5,1% (SIDRA 6381 = SGS 24369 = tabela internacional do
    econvitals); IPCA 12m 4,63% (SGS 13522) vs. 4,6% no econvitals; IPCA mensal 0,14% (SIDRA 1737 = SGS 433).
