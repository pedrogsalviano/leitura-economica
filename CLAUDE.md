# Projeto Leitura Econômica

## O que é
Um site público e gratuito, bilíngue (pt-BR padrão, inglês por botão), chamado **Leitura Econômica** (feito pela Rio Brembo, que é só a empresa; ver "Marca"),
que dá uma leitura contínua da saúde da economia brasileira, com uma seção resumida dos EUA.
Referência de funcionamento: https://econvitals.org/ (estudar a fundo o que mostra, como organiza
e como atualiza; NÃO copiar marca, textos ou identidade visual, pois a Leitura Econômica é um produto próprio).

## Público
Público geral. Cada seção abre com perguntas em linguagem simples respondidas com 2–3 números
(como as "4 perguntas" do econvitals) e, abaixo, tabelas e gráficos com a profundidade de um
economista de banco central.

## Regras de dados (inegociáveis)
- Somente fontes OFICIAIS: BCB (SGS, Olinda/Focus, PTAX), IBGE (SIDRA), Tesouro Nacional
  (Tesouro Direto, Resultado do Tesouro, dívida), Anbima (ETTJ, IMA, NTN-B), B3 (arquivos oficiais
  de fechamento/ajustes), CAGED/MTE, ANP etc. EUA: BEA, BLS, U.S. Treasury, Federal Reserve Board,
  FRED (St. Louis Fed), NY Fed, Atlanta Fed, Cleveland Fed, EIA.
- Nada de Yahoo, Investing.com ou scraping de terceiros. Se não existir fonte oficial gratuita
  para algo, declarar isso e propor a melhor alternativa oficial (ex.: fechamento D-1 em vez de intraday).
- Toda série tem: fonte, código (ex.: SGS 433, SIDRA 1737/v63), URL do endpoint, frequência,
  horário de divulgação (fuso de Brasília), defasagem típica e licença de uso.
- Histórico desde 2013-01-01.
- Toda tabela/gráfico do site mostra a nota de fonte e a data de referência do dado.

## Arquitetura (decidida)
- Repositório no GitHub, site estático no GitHub Pages.
- Coleta: scripts Python (um conector por fonte) rodados por GitHub Actions agendado (cron, em UTC),
  gravando JSON versionado em /data. O site só lê esses JSON.
- Sem botão "Atualizar" no site (removido por Pedro em 06/12/2026: os dados mudam uma vez por dia e
  recarregar a página já relê os JSON). O site nunca chama APIs oficiais pelo navegador.
- Chaves (ex.: FRED_API_KEY) só em GitHub Secrets, nunca no front-end.
- Calendário de divulgações gerado a partir dos calendários oficiais (IBGE, BCB/Copom, BLS, BEA, FOMC).

## Decisões da Fase 1 (Pedro, 05/12/2026)
- D1: Anbima e B3 contam como fontes oficiais de mercado (ler os termos de uso antes de publicar).
- D2: conta no FRED criada pelo Pedro. A chave da API é gerada por ele e fica só em GitHub Secrets
  (FRED_API_KEY). Nunca usar nem gravar a senha da conta.
- D3: coleta por cron do GitHub Actions, **uma vez ao dia, uma coleta por dado** (sem rodadas ao longo
  do dia, por enquanto). Isso suspende a meta de "macro em até 30 min após a divulgação": o dado macro
  aparece na coleta do dia seguinte. A meta de mercado D-1 às 07:00 de Brasília continua.
- D4: confiança do consumidor = Fecomércio-SP via BCB (SGS 4393), com a origem declarada.
- D5: versão 1 inclui dessazonalização própria do IPCA e Copom implícito na curva de DI; nowcast do PIB
  fica para depois.
- D6: seção EUA sem S&P 500, VIX, DXY e probabilidades do Fed.
- Detalhes e evidências: docs/01-econvitals.md, docs/02-fontes.csv e .md, docs/03-horarios.md.

## Pipeline (Fase 2)
- Estrutura: /connectors (um módulo por fonte), /pipeline, /data (JSON publicados), /site, /tests, /docs.
- Toda série publicada está em pipeline/catalogo.py. Esquema dos JSON: docs/04-esquema.md.
- Rodar: `.venv\Scripts\python -m pipeline.executar` (incremental) ou `--completo` (desde 2013);
  testes: `.venv\Scripts\python -m pytest tests -q`; aceite: `.venv\Scripts\python tests\verify_sources.py`.
- tests/verify_sources.py não pode importar /connectors nem /pipeline (verificação independente).
- Série com `verificacao_nome: "pendente"` não vai para o site sem aviso.
- Relatório e pendências: docs/05-relatorio-fase2.md.

## Análises (Fase 3)
- Decisões (Pedro, 05/12/2026): nowcast do PIB entra já (revoga essa parte da D5); sem X-13 — dessazonalização
  com STL robusto + regressão de calendário (diferença para o X-13 medida no IBC-Br).
- Pacote /analise: um módulo por método, saídas em data/analise/<nome>.json (todas com "rio_brembo_original").
  Notas metodológicas em docs/metodologia/01..09; relatório em docs/06-relatorio-fase3.md.
- Rodar: `.venv\Scripts\python -m analise.executar` (`--backtest` refaz nowcast e Copom); verificação
  independente: `.venv\Scripts\python testserify_analise.py` (não pode importar /analise nem /pipeline).
- Calendário oficial do Copom: preencher analise/config/copom_calendario.json (senão as reuniões além da
  próxima são estimadas e marcadas assim).

## Site (Fase 4)
- /site: index.html + assets (estilo.css, nucleo.js, graficos.js, secoes.js, app.js). Sem biblioteca externa
  além das fontes do Google. O site lê `data/` (no Pages) ou `../data/` (rodando da raiz do repositório).
- Ver localmente: `.venv\Scripts\python tests\servidor_local.py` e abrir http://localhost:8765/site/.
- Todo valor oficial na tela sai de `oficial()` / `oficialCartao()` (nucleo.js), que marcam série, data e
  valor no HTML. Conferência da tela: ver docs/07-relatorio-fase4.md §7 (`verify_sources.py --tela`).
- Texto novo no site sempre nas duas línguas (`tx("pt", "en")` ou `data-pt` / `data-en`).
- Relatório e pendências: docs/07-relatorio-fase4.md.

## Operação (Fase 5)
- Site: https://pedrogsalviano.github.io/leitura-economica/ (painel, sobre.html, status/). Repositório público
  pedrogsalviano/leitura-economica. GitHub CLI em "C:\Program Files\GitHub CLI\gh.exe" (fora do PATH).
- Workflows: coleta.yml (diária, também publica), monitor.yml (prazos, sem coletar; falha e abre issue),
  publicar.yml (republica o site quando site/ muda, sem coletar), testes.yml.
- Ações do Pages fixadas em upload-pages-artifact@v3 e deploy-pages@v4: as v5 falharam no deploy.
- Não enviar ao GitHub um data/ gerado localmente (falta a chave do FRED); deixar a coleta do GitHub gravar.
- A regra de "dado defasado" existe em site/assets/nucleo.js e em pipeline/monitor.py: mudar as duas juntas.
- Manutenção e "série nova em 5 passos": docs/09-manutencao.md. Pendências e riscos: docs/08-relatorio-final.md.


## Marca (decisões do Pedro, 07/12/2026)
- Produto = **Leitura Econômica**. A Rio Brembo é só a empresa e aparece UMA vez no site: no fim do
  sobre.html (seção "Quem faz"), junto com o nome do Pedro. No README, só como autora, no fim.
- Etiqueta de cálculo próprio: "cálculo proprietário" / "proprietary estimate".
- Repositório e site renomeados para `leitura-economica`. Sem redirecionamento do endereço antigo.
- Nomes internos que NÃO mudam (quebrariam verificação ou histórico): campo `rio_brembo_original` dos JSON
  de análise, `window.rbTela` / `rbAbrirTudo`, chave `rb-idioma`, User-Agent dos conectores e do
  verificador, loggers `riobrembo.*`, usuário `rio-brembo-bot` do workflow, nome da pasta local.
- `pipeline/catalogo.py` grava a fonte das séries derivadas como "Calculo proprietario sobre ...";
  `nomeFonte()` (nucleo.js) e secoes.js dependem de o texto começar com "Calculo".

## Design
Estilo visual **Traço** (usar a skill `traco`): tinta azul e lápis vermelho sobre papel; Newsreader (títulos e
números, peso 300) + Figtree (rótulos, tabelas, notas). Paleta (claro / escuro), definida em `site/assets/estilo.css`:
papel #ffffff / #0d1645; wash #f4f6fc / #131e57; tinta #1a2a86 / #e9ecff; tinta fina #5a66a6 / #a3acdf;
quadriculado #e6ecf8 e #cfd9f0; lápis #cf3125 / #ff6b4f; petróleo #0f7470 / #4fd0c3; ocre #c4850f / #f2b84b;
grafite #3b4054 / #c9cde0. Séries de gráfico na ordem tinta, ocre, petróleo, grafite; o vermelho não é série.
- Doodles e traços da página em `site/assets/traco.js` (um traço por seção, escolhido pelo significado).
- Os gráficos leem as cores das variáveis CSS (`cores()` em graficos.js); não escrever cor fixa em JS.
- Papel quadriculado só atrás de dados. Sem gradientes, sombras, blocos chapados ou caixa-alta espaçada.
- Mobile-first, sem rolagem horizontal, contraste AA, gráficos com download PNG (sempre em papel branco).

## Como trabalhar (padrão de ambição)
- Antes de executar cada fase, liste: o que um economista-chefe de banco central / pesquisador do
  BCB faria nesta etapa que não foi pedido; qual é a fonte mais bruta disponível; quais métodos e
  ferramentas um profissional de ponta usaria. Incorpore isso ao plano.
- Monte uma equipe de perspectivas e EXECUTE o trabalho de cada uma (não só o tom): economista
  macro, econometrista, analista de renda fixa, engenheiro de dados, designer de informação e um
  revisor cético (red team) que tenta achar números errados.
- Metas exigentes: dado de mercado do dia útil anterior disponível às 07:00 de Brasília; dado macro
  no site em até 30 min após a divulgação oficial (SUSPENSA pela decisão D3: hoje o dado macro entra na
  coleta do dia seguinte); zero número sem fonte rastreável.
- Verificação externa, nunca autoavaliação: scripts que comparam cada valor publicado com a fonte
  oficial e testes automatizados que falham se algo divergir.
- Ao final de cada fase: resumo do que foi feito, o que ficou de fora, riscos, e PARE para revisão.
