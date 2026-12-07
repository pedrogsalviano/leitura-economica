# 07 — Relatório da Fase 4: o site

Data: 06/12/2026. Estado: **site rodando localmente, conferido em 375 px e em desktop, nos dois
idiomas, com 278 de 278 valores da tela conferidos**. Ainda não publicado: o commit e o envio ao
GitHub aguardam revisão.

## 1. O que foi construído

| Arquivo | Conteúdo |
|---|---|
| `site/index.html` | Estrutura da página: cabeçalho, menu, 16 seções, rodapé. Todo texto fixo tem as duas línguas. |
| `site/assets/estilo.css` | Visual da Fase 4 (verde Grove, lima Zest, Oat/Paper, Red Hat Display + Hanken Grotesk), mobile-first. Substituído pelo estilo Traço em 07/12/2026 (ver a nota abaixo). |
| `site/assets/nucleo.js` | Idioma, leitura dos JSON, formatação de números e datas por idioma, selo de dado defasado. |
| `site/assets/graficos.js` | Gráficos em canvas, sem biblioteca externa: linha, degrau, barras, faixa, dica ao tocar, PNG, link. |
| `site/assets/secoes.js` | As 16 seções. Cada uma busca só os arquivos de que precisa. |
| `site/assets/app.js` | Partida, carregamento sob demanda, botões de idioma e de atualizar. |
| `tests/servidor_local.py` | Servidor local (só em 127.0.0.1) que também grava os valores exibidos para a verificação. |
| `tests/verify_sources.py --tela` | Novo modo: confere o que está na tela contra a fonte oficial. |

Ordem das seções, como pedido: indicadores-chave → 4 perguntas → termômetro (compostos) → PIB e
atividade → trabalho → salários e renda → inflação → juros e mercados → Copom → fiscal → crédito →
setor externo → expectativas (Focus) → EUA → calendário → metodologia e fontes.

Dois acréscimos no pipeline, necessários para o site:
- **Reuniões do FOMC no calendário**, lidas do calendário oficial do Federal Reserve (com teste).
- **`data/catalogo.json`**: metadados de todas as séries sem as observações (99 KB), para o selo de
  defasagem e a tabela de fontes sem baixar os históricos.

Ajustes pedidos na revisão (06/12/2026):
- **Barra superior em duas linhas**: marca e botões em cima; todas as seções numa linha só embaixo
  (a partir de 1152 px de largura; abaixo disso, as seções ficam no botão "Seções").
- **Símbolo ¶ removido** dos títulos das seções. O link direto para cada seção continua existindo
  pelo menu.
- **Página "Sobre"** (`site/sobre.html`), bilíngue, com link no topo e no rodapé.
- **Botão "Atualizar dados" removido**: ele só relia os arquivos do GitHub, que mudam uma vez por dia, e o
  nome sugeria uma busca nas fontes. Recarregar a página faz o mesmo. As linhas abaixo que citam o botão
  descrevem a versão anterior.

Mudança de estilo, marca e endereço (07/12/2026, decisão do Pedro):
- **Estilo Traço** no lugar do visual da Fase 4: tinta azul e lápis vermelho sobre papel, Newsreader + Figtree,
  uma linha de caneta que vira um desenho em cada seção (`site/assets/traco.js`), gráficos sobre papel
  quadriculado com a linha terminando num laço, barras hachuradas, tema claro e escuro. As cores dos gráficos
  passaram a ser lidas das variáveis de `estilo.css`. Estrutura, seções e dados não mudaram.
- **Marca**: o produto se chama só "Leitura Econômica". O nome da empresa aparece uma única vez, na seção
  "Quem faz" da página Sobre. A etiqueta de estimativa própria virou "cálculo proprietário" / "proprietary estimate".
  O PNG baixado leva "Leitura Econômica" e se chama `leitura-economica-<id>-<idioma>.png`.
- **Endereço**: repositório `pedrogsalviano/leitura-economica`, site em https://pedrogsalviano.github.io/leitura-economica/.
- O arquivo `docs/verificacao-tela-fase4.json` é o registro da conferência de 06/12/2026 e ficou como estava.

## 2. Como cada requisito foi atendido

| Requisito | Como |
|---|---|
| Bilíngue com botão | Botão no cabeçalho; a escolha fica gravada no navegador e também vale por `?lang=en`. Números (4,63 / 4.63), datas (out/2026 / Oct 2026) e trimestres mudam com o idioma. |
| "Atualizar dados" | Esquece tudo o que foi lido e busca os JSON de novo, sem recarregar a página. Não chama nenhuma API oficial. |
| "Atualizado em…" por série | Em cada linha de tabela (período de referência e data da última mudança) e, por fonte, na seção de metodologia. A linha de estado no topo mostra quando os dados foram coletados e quando a página os leu. |
| Selo de dado defasado | Aparece quando a divulgação seguinte já passou há mais de 30 horas e a série não mudou depois dela, ou quando o último dado é mais velho que o limite da frequência. Há também um aviso geral se a coleta diária não rodar por 36 horas. |
| Gráficos | 17 gráficos, todos com fonte, data de referência, "Baixar PNG" (1200×675, com título, fonte e marca) e "Copiar link" (o link abre a página já no gráfico). Períodos de 1 ano, 5 anos ou tudo. |
| Tabelas 1m/3m/6m/12m | Inflação brasileira (16 medidas) e americana (4 medidas). |
| Textos para leigos | Uma frase de abertura por seção e uma explicação curta em cada pergunta e cálculo próprio. |
| Calendário | Próximas 24 datas do Brasil e dos EUA; Copom e FOMC em destaque. |
| Só `latest.json` primeiro | A faixa de indicadores usa `latest.json` (5 KB) e `catalogo.json`. As outras seções só buscam dados quando se aproximam da tela. |
| Mobile-first, sem rolagem horizontal | Em 375 px nenhum elemento ultrapassa a largura da tela, em português e em inglês (medido elemento a elemento). Tabelas largas escondem a coluna menos importante em vez de rolar. |
| Acessibilidade | Link "pular para o conteúdo", foco visível, um `h1`, cabeçalhos de tabela com escopo, cada gráfico com descrição em texto e tabela dos últimos valores, botões com nome. Auditoria de contraste: nenhum texto abaixo de 4,5:1 depois de um ajuste (ver §4). |
| Marcas de procedência | "cálculo proprietário" (na Fase 4 a etiqueta levava o nome da empresa) em tudo o que é estimativa própria; "não confirmado" nas séries pendentes; "data estimada" nas reuniões futuras do Copom. |

## 3. Verificação

| Verificação | Resultado |
|---|---|
| Carregamento das 16 seções | Sem erro; nenhum "undefined" ou "NaN" na página, nos dois idiomas. |
| 375 px e desktop (1280 px) | Conferido por captura de tela e por medição: largura do documento = largura da janela. |
| **Valores na tela contra a fonte oficial** | **278 de 278 conferem** (139 em português, 139 em inglês). 276 foram consultados na fonte oficial naquele momento; os 2 restantes são o saldo do CAGED (série derivada), conferidos só contra o JSON e o texto. Resultado em `docs/verificacao-tela-fase4.json`. |
| Fontes cobertas na conferência | IBGE, BCB (SGS, Focus, PTAX), Anbima, B3, BEA, BLS, NY Fed, U.S. Treasury. |
| Selo de defasagem | Seis casos simulados (em dia, divulgação vencida, dentro da tolerância, atualizado depois, diário velho, limite próprio): todos corretos. |
| PNG e "Atualizar dados" | PNG gerado (imagem de ~230 KB); atualização relê os arquivos sem erro. |
| Testes unitários | 51 de 51 passam, incluindo o novo teste do calendário do FOMC. |

Cada teste da conferência de tela verifica três coisas: o texto exibido corresponde ao valor
arredondado; o valor é o do JSON publicado; e o valor é o que a fonte oficial devolve agora.

## 4. O que a verificação pegou

1. **Tabela estourava a tela em 375 px** (seção de renda, 36 px para fora). Corrigido com largura
   fixa de colunas no celular.
2. **Contraste insuficiente** no rótulo dos cartões (verde Olive sobre Oat, 3,9:1). Troquei por um
   tom mais escuro (cerca de 5,8:1 pela fórmula de contraste; a auditoria automática não acusou mais nada). É um desvio pequeno e deliberado da paleta.
3. **Meu próprio verificador errava o arredondamento**: acusou 4 falhas porque arredondava 22,15
   para 22,1, enquanto a tela mostra 22,2. A tela estava certa; corrigi o critério do verificador.
4. **Cartões de séries derivadas mostravam o identificador interno** como fonte. Agora dizem
   "cálculo proprietário sobre dados oficiais" (texto atual da etiqueta).

## 5. O que ficou de fora

| Item | Situação |
|---|---|
| **Publicação** | Nada foi enviado ao GitHub. A página no ar ainda é a provisória da Fase 2. |
| Verificação de tela automática no GitHub Actions | A extração dos valores da página foi feita com um navegador controlado nesta sessão. No Actions, a conferência diária continua sendo a dos JSON. Automatizar exige um navegador sem interface no workflow. |
| Parte dos valores na tela não tem fonte para conferir | Os números das análises próprias (núcleos em 3 meses, estimativa do PIB, Copom implícito, regra de Taylor, dívida projetada, compostos) não entram nos 278: são cálculos, conferidos pela verificação da Fase 3. |
| Leitor de tela de verdade | A estrutura foi verificada por inspeção; não testei com NVDA ou VoiceOver. |
| Outros navegadores e aparelhos | Testado só no navegador embutido (Chromium). Não testei Safari, Firefox nem um celular real. |
| Textos em inglês das notas metodológicas | As notas em `docs/metodologia` estão só em português; o site em inglês aponta para elas. |
| Conteúdo que as fases anteriores não produziram | Núcleo de serviços subjacentes, primário estrutural, Resultado do Tesouro, datas do BLS/Tesouro/CAGED no calendário. O site declara cada ausência no lugar. |

## 6. Riscos

- **Fontes tipográficas vêm do Google Fonts.** Se o serviço falhar, o site cai para a fonte do
  sistema (continua legível). É a única dependência externa em tempo de execução.
- **Histórico curto** da curva da Anbima e do Ibovespa: a coluna "no ano" da tabela de mercados
  aparece vazia para essas linhas até virar o ano, e o site explica isso.
- **Saldo do CAGED** está na faixa e numa das 4 perguntas com o selo "não confirmado".
- **Carga de dados**: abrir a página inteira baixa cerca de 150 arquivos pequenos (um por série). No
  GitHub Pages isso é rápido, mas não medi o tempo de carregamento em rede móvel.
- **Termos de uso de Anbima e B3** continuam sem leitura; o site agora exibe esses dados.

## 7. Como rodar e conferir

```
.venv\Scripts\python tests\servidor_local.py           # http://localhost:8765/site/
```
No console do navegador, com a página aberta:
```
await rbAbrirTudo(); await fetch("/__tela", {method: "POST", body: JSON.stringify(rbTela())})
```
Depois:
```
.venv\Scripts\python tests\verify_sources.py --tela .cache\tela.json --n 0
```
