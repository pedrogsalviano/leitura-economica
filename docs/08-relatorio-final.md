# 08 — Relatório final (Fase 5)

Data: 06/12/2026.

**URL pública:** https://pedrogsalviano.github.io/leitura-economica/
· Sobre: https://pedrogsalviano.github.io/leitura-economica/sobre.html
· Status: https://pedrogsalviano.github.io/leitura-economica/status/
· Repositório: https://github.com/pedrogsalviano/leitura-economica

**Nota de 07/12/2026:** o site passou ao estilo visual Traço, o produto passou a se chamar só "Leitura
Econômica" (o nome da empresa aparece uma vez, no fim da página Sobre), a etiqueta de estimativa própria
virou "cálculo proprietário" e o repositório e o site foram renomeados para `leitura-economica`. Os
endereços acima já são os novos; o endereço antigo não tem redirecionamento. Detalhes em
`07-relatorio-fase4.md`.

## 1. O que foi entregue nesta fase

| Item | Situação |
|---|---|
| Publicação no GitHub Pages | No ar. Conferido de fora: painel, Sobre, Status e os arquivos de dados respondem; as 16 seções e os 17 gráficos carregam sem erro na URL pública. |
| Repositório e segredos | Já existiam desde a Fase 2 (repositório público, `FRED_API_KEY` cadastrada). Nenhuma ação sua é necessária. |
| Monitor de prazos | `pipeline/monitor.py` + `monitor.yml`: roda ao meio-dia, não coleta nada, **falha e abre issue** se a coleta não rodou, se alguma série passou do prazo, se uma série falhou ou se a verificação externa não fechou 100%. Fecha a própria issue quando tudo normaliza. 7 testes. |
| Página /status | Última coleta, séries fora do prazo, resultado da conferência na fonte, tabela por fonte e lista das 135 séries. Bilíngue. |
| Publicação sem coleta | `publicar.yml`: republica o site quando o código de `site/` muda, sem disparar uma coleta extra. |
| README e guia de manutenção | `README.md` e `docs/09-manutencao.md`, com "como adicionar uma série em 5 passos". |
| Revisão red team | Seção 3 abaixo. |

Verificações desta fase: 58 testes unitários passam (local e no GitHub); monitor executado no
GitHub com resultado "tudo dentro do prazo (135 séries)"; verificação independente das análises
15 de 15; site conferido na URL pública.

## 2. O que NÃO foi verificado

- **O disparo automático pelo cron ainda não foi observado.** Todas as execuções da coleta até
  agora foram manuais. A primeira automática está marcada para hoje, 06:30 de Brasília, depois do
  fechamento deste relatório. É também a primeira carga completa de domingo e a primeira vez que as
  análises rodam no GitHub.
- **O ramo de falha do monitor no GitHub** (abrir a issue) só foi testado nos testes unitários. No
  GitHub rodou apenas o caminho "tudo certo".
- **A conferência dos valores na tela** (278 de 278, Fase 4) foi feita antes das últimas mudanças
  de layout e não foi repetida depois; as mudanças não alteraram a forma como os valores oficiais
  são exibidos, mas a troca de um cartão da faixa não passou por ela.

## 3. Revisão red team final

### 3.1 Encontrado e corrigido

| # | Problema | Correção |
|---|---|---|
| 1 | **Saldo do CAGED em destaque sem confirmação.** O número vem da diferença do estoque republicado pelo BCB; o último mês (+3 mil) destoa dos anteriores (57 mil a 228 mil), sinal de dado parcial. Estava na faixa do topo e numa das 4 perguntas. | Saiu da faixa (entrou o rendimento real, do IBGE) e da pergunta (entrou a variação das pessoas ocupadas, do IBGE). Continua só na seção Trabalho, com o selo e um aviso mais explícito. |
| 2 | **"Média dos 5 núcleos" enganava quem conhece o tema.** O site usa EX0, EX2, MS, MA e DP; o Banco Central destaca EX0, EX3, MS, DP e P55. | A tabela agora nomeia os cinco usados e uma nota explica a diferença e o motivo (códigos de EX3 e P55 não confirmados). |
| 3 | **Ninguém seria avisado se a coleta simplesmente não rodasse.** Os alertas nasciam dentro da própria coleta. | Monitor separado, em outro horário. |
| 4 | **Mudar o site exigia rodar uma coleta** para publicar, contrariando "uma coleta por dia". | `publicar.yml`. |
| 5 | **Ações do GitHub em versões descontinuadas** (aviso de Node 20). | `checkout` e `setup-python` atualizadas para v7 e validadas. As duas ações do Pages foram testadas em v5, **falharam no deploy** e voltaram para v3/v4, que funcionam. |
| 6 | **Horário de coleta dito como exato** ("às 6h30"), mas o agendador do GitHub atrasa. | Texto mudado para "por volta das 6h30". |
| 7 | **Botão "Atualizar dados" sugeria busca nas fontes.** | Removido (decisão do Pedro). |
| 8 | **Catálogo da Fase 1 citava a tabela errada do IPCA-15** (SIDRA 7062, que só começa em 2020). | Nota acrescentada em `02-fontes.csv`; o pipeline usa a 3065. |
| 9 | **"3.812 R$"** com a moeda depois do número. | "R$ 3.812". |
| 9b | **CLAUDE.md** ainda listava a meta "macro no site em até 30 min", suspensa pela decisão D3. | Anotado no próprio arquivo. |
| 10 | Erros achados nas fases anteriores e já corrigidos: filtro do Focus, coluna da curva da Anbima, fuso do calendário do IBGE, segredo do FRED com quebra de linha, tabela estourando no celular, contraste dos rótulos, arredondamento do verificador. | Ver relatórios 05 e 07. |

**Atualização de 06/12/2026, depois deste relatório.** O site de séries do Banco Central recusa
consultas ("Requisição inválida"), então a conferência foi feita por outro caminho: o Ipeadata (Ipea,
governo federal), que republica as mesmas séries com nome.
- **IGP-M confirmado**: a SGS 189 é igual à série "IGP-M (% a.m.)" do Ipeadata em 167 de 167 meses
  desde 2013.
- **CAGED confirmado**: a variação mensal da SGS 28763 é igual ao "saldo com ajuste do Novo Caged" do
  Ipeadata em 79 de 81 meses desde fev/2020, inclusive o mais recente. **A suspeita do item 1 da
  tabela acima estava errada**: o saldo de +3.271 em outubro é o número oficial, não um dado parcial.
  As duas séries deixaram de ser "pendentes". O CAGED continua fora da faixa do topo até decisão do Pedro.
- **EX3 e P55 continuam sem confirmação**: o Ipeadata não tem esses dois núcleos.

### 3.2 Pode estar errado (não corrigido)

| # | Risco | Por que não foi resolvido |
|---|---|---|
| 1 | **Três séries com código não confirmado** na fonte: IGP-M (SGS 189) e o estoque e o saldo do CAGED (SGS 28763). Os valores são plausíveis, mas o nome oficial do código não foi confirmado. Além disso, os núcleos EX3 e P55 ficaram de fora pelo mesmo motivo. | O catálogo de dados abertos do BCB não lista esses códigos e a página de metadados do SGS não respondeu a consultas automáticas. Exige conferência manual no site do BCB. |
| 2 | **Termos de uso de Anbima e B3 não foram lidos.** O site republica curva de juros, inflação implícita, Ibovespa e DI futuro. | Decisão D1 aceitou as fontes como oficiais "lendo os termos antes de publicar". A leitura não foi feita e o site está publicado. **É o risco mais sério desta lista.** |
| 3 | **Testes de desempenho em "pseudo-tempo real".** A estimativa do PIB e os termômetros foram testados com dados já revisados; a vantagem sobre o Focus está superestimada. | Exige arquivar a versão dos dados de cada dia (proposta na seção 4). |
| 4 | **Ajuste sazonal próprio, não o X-13.** Correlação de 0,84 com a série oficial do IBC-Br; o ritmo de 3 meses é revisado em ~0,6 ponto em tempo real. | Decisão da Fase 3. O site declara. |
| 5 | **"Inflação compatível com os salários" (8,5%)** depende muito da tendência de produtividade escolhida. | O site mostra a conta e o aviso; ainda assim é o número próprio mais frágil. |
| 6 | **Projeção da dívida** em dois cenários que divergem 5 a 9 pontos do PIB em 2030. | Limite do método, declarado. |
| 7 | **Curva própria (Tesouro Direto, manhã) vs. Anbima (fechamento)**: até ~25 pontos-base de diferença em dias voláteis. As duas aparecem na mesma seção. | Declarado na nota; pode confundir. |
| 8 | **Regras duplicadas**: o critério de "dado defasado" existe em JavaScript (site) e em Python (monitor). Se um mudar e o outro não, site e monitor discordam. | Sem teste que compare os dois. |

### 3.3 Pode ficar desatualizado

| # | Item | Quando |
|---|---|---|
| 1 | Datas das reuniões do Copom além da próxima são **estimadas**. | Até alguém preencher `analise/config/copom_calendario.json` (todo dezembro). |
| 2 | Texto fixo "a meta de inflação é de 3%" na abertura da seção Inflação. O gráfico usa a série oficial da meta; o texto, não. | Se o CMN mudar a meta. |
| 3 | Calendário do FOMC só traz as reuniões do ano já publicadas pelo Fed. | Virada de ano. |
| 4 | Hipóteses da regra de Taylor dos EUA (juro neutro de 0,5% ou 2%). | Revisão anual. |
| 5 | Limiar de validação (salto de 12 desvios) escolhido por julgamento. | Primeiro choque real ou primeiro erro que passar. |
| 6 | Versões fixadas das ações do Pages (v3/v4). | Quando o GitHub desligar o Node 20 de vez. |
| 7 | Endereços das fontes. Duas já mudaram durante o projeto (CAGED no MTE, planilha do GDPNow). | Imprevisível; o monitor avisa. |

### 3.4 Pode estar mal explicado

| # | Item |
|---|---|
| 1 | **Os textos foram escritos por IA e revisados só por mim.** Nenhum economista ou editor humano os leu. A versão em inglês não foi revisada por falante nativo. |
| 2 | **Data da meta Selic.** A série do BCB é preenchida todos os dias, então o cartão mostra a data de hoje (inclusive em fim de semana), não a data da última decisão. |
| 3 | **"σ" nos termômetros.** O símbolo de desvio-padrão aparece sem explicação curta ao lado; há só o texto "perto do usual". |
| 4 | **"No ano" vazio** para a curva da Anbima e o Ibovespa, explicado em nota abaixo da tabela, não na célula. |
| 5 | **Convenção de sinal fiscal** (positivo = déficit nas séries do BCB): o site converte para "déficit de X%", mas a tabela de decomposição da dívida usa "déficit primário" positivo sem repetir a explicação. |
| 6 | **Notas metodológicas só em português**; o site em inglês aponta para elas. |
| 7 | **Selo "não confirmado"** não diz ao leitor leigo o que fazer com a informação. |

### 3.5 Não testado

Leitor de tela de verdade; Safari, Firefox e celulares reais; tempo de carregamento em rede móvel;
comportamento com JavaScript desligado (há só uma mensagem); impressão.

## 4. Melhorias futuras, em ordem de prioridade

| # | Melhoria | Por quê |
|---|---|---|
| 1 | **Ler os termos de uso de Anbima e B3** e, se necessário, trocar essas séries pelo Tesouro Direto ou pedir autorização. | Risco jurídico de um site já público. |
| 2 | **Confirmar à mão os códigos pendentes** (CAGED, IGP-M, EX3, P55) e ligar o CAGED direto ao Ministério do Trabalho. | Permite voltar com o emprego formal ao topo e publicar a média oficial dos núcleos. |
| 3 | **Arquivar a versão diária dos dados** (safras). | Testes de desempenho honestos e medição de surpresas e revisões. |
| 4 | **Conferência da tela automática** no GitHub, com navegador sem interface. | Hoje depende de uma sessão manual. |
| 5 | **Calendário oficial do Copom** e datas do BLS, do Tesouro e do CAGED. | Tira o "data estimada" e melhora o selo de defasagem. |
| 6 | **Revisão humana dos textos**, em português e inglês, por alguém da área. | Qualidade editorial. |
| 7 | **Mais de uma coleta por dia** (decisão D3 revisitada): rodada após 09:00 e após 18:30. | Dado macro no mesmo dia. A agenda está pronta em `03-horarios.md`. |
| 8 | **Hospedar as fontes tipográficas no próprio site.** | Tira a única dependência externa e não expõe o endereço IP do visitante ao Google. |
| 9 | **Núcleo de serviços subjacentes e resultado primário estrutural.** | Pedidos na Fase 3, sem fonte aberta pronta. |
| 10 | **Resultado do Tesouro, perfil da dívida, Brent e preços da ANP.** | Completar fiscal e commodities. |
| 11 | **Um arquivo por seção para o site** em vez de ~150 arquivos pequenos. | Menos requisições no celular. |
| 12 | **Domínio próprio e contagem de visitas sem cookies.** | Saber se o site é usado. |
| 13 | **Notas metodológicas em inglês.** | Coerência do site bilíngue. |
| 14 | **Teste que compare a regra de defasagem** do site com a do monitor. | Evitar divergência silenciosa. |
| 15 | **Prêmio de prazo** (método Adrian–Crump–Moench) e **Copom implícito com opções**. | Próximo degrau de análise. |

## 5. Onde está cada coisa

| Documento | Conteúdo |
|---|---|
| `README.md` | Visão geral e como rodar. |
| `docs/09-manutencao.md` | Rotina, avisos, série nova em 5 passos. |
| `docs/01` a `03` | Pesquisa: econvitals, catálogo de fontes, horários. |
| `docs/04-esquema.md` | Formato dos JSON. |
| `docs/05`, `06`, `07` | Relatórios das Fases 2, 3 e 4. |
| `docs/metodologia/` | Nove notas metodológicas. |
