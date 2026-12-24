# 15 — Histórico do projeto

Escrito em 24/12/2026. É uma **reconstrução** a partir dos commits, dos relatórios em `docs/`, do `CLAUDE.md`,
dos esboços e dos registros do GitHub (issues e execuções). As conversas originais de trabalho não estão
disponíveis. Onde o motivo de uma decisão não ficou escrito em lugar nenhum, está dito "motivo não registrado".

Para retomar o projeto: ler o `CLAUDE.md` (regras em vigor), a seção 4 deste arquivo (o que está pendente) e
`docs/09-manutencao.md` (operação).

## 1. Linha do tempo

As datas são as dos commits e dos relatórios.

| Data | O que aconteceu | Commit | Detalhes |
|---|---|---|---|
| 05/12/2026 | **Fase 1, pesquisa:** estudo do econvitals.org, catálogo de fontes oficiais, horários de divulgação. Decisões D1 a D6. | `8167684` | docs/01 a 03 |
| 05/12 | **Fase 2, dados:** 12 conectores, catálogo de séries, validação, verificador independente, coleta no GitHub Actions. Verificação externa: 30 de 30. | `8167684`, `a86977d` | docs/05 |
| 06/12 | **Fase 3, análises:** dessazonalização, compostos, nowcast do PIB, curvas, Copom implícito, regra de Taylor, custo do trabalho, dívida, EUA. Conferência: 15 de 15. | `62d6587` | docs/06, docs/metodologia |
| 06/12 | **Fase 4, site:** painel bilíngue com 16 seções. Valores na tela: 278 de 278. | `076a93e` | docs/07 |
| 06/12 | **Fase 5, operação:** monitor de prazos, página de status, publicação sem coleta, guia de manutenção e revisão cética final. | `7db300e`, `9c08a59` | docs/08 e 09 |
| 06/12 | As ações do Pages na v5 falham no deploy; volta para v3 e v4. | `65a0098` | docs/08 |
| 06/12 | "Leitura Econômica" vira o nome do painel. IGP-M e CAGED confirmados pelo Ipeadata; o CAGED volta ao topo. | `dc4b699` | docs/08 |
| 06/12 | Os agendamentos mudam de minuto, porque nenhum disparo automático tinha acontecido. | `4d39926` | seção 4.1 |
| 07/12 | **Estilo Traço, marca e endereço novos** (`leitura-economica`). Botão de tema claro e escuro. | `63dd850`, `819aa57`, `861cb48` | docs/07 |
| 08/12 | **Página Gente**, da pesquisa à publicação no mesmo dia. Conferência: 627 de 627. Logo oficial e áreas no topo. Domínio leituraeconomica.com. | `45e0acf`, `30f3ce1` | docs/10 a 14 |
| 08/12 | A B3 não responde e a coleta estoura o limite de 30 minutos, perdendo também as outras fontes. | (execução cancelada) | |
| 09/12 | Correção: espera curta e teto de tempo para a B3, cuja falha não derruba mais a coleta. **Última mudança de código.** | `ecb1309` | |
| 10/12 em diante | Só commits automáticos de dados. | `rio-brembo-bot` | |
| 24/12 | **Página Vieses**, terceira área do site: 14 vieses e 10 conceitos, a partir de um artifact do Pedro. O topo foi refeito no celular para caber três áreas. | (este commit) | CLAUDE.md, "Página Vieses" |

## 2. Decisões e motivos

### Dados e operação
| Decisão | Motivo |
|---|---|
| Só fontes oficiais; nada de Yahoo, Investing ou scraping de terceiros | Regra inegociável do projeto: nenhum número sem fonte rastreável. |
| D1: Anbima e B3 contam como oficiais | São as fontes primárias desses dados de mercado. Condição: ler os termos antes de publicar (seção 4.2). |
| D2: chave do FRED só em GitHub Secrets | Segurança: o repositório é público. |
| D3: uma coleta por dia | Começar simples. Custo aceito: o dado macro aparece no dia seguinte, e a meta de 30 minutos fica suspensa. |
| D4: confiança do consumidor da Fecomércio-SP, via BCB | A da FGV é licenciada. |
| D5: dessazonalização própria e Copom implícito na versão 1 | Motivo não registrado. O nowcast do PIB ficaria para depois, mas foi incluído na Fase 3. |
| D6: EUA sem S&P 500, VIX, DXY e probabilidades do Fed | Regra de fontes: o S&P 500 tem direitos da S&P e as probabilidades do FedWatch são da CME (docs/01 e 03). |
| Dessazonalização com STL e calendário, sem X-13 | Usar só bibliotecas do PyPI. A diferença é medida: correlação de 0,84 com o IBC-Br oficial. |
| Sem botão "Atualizar" | Os dados mudam uma vez por dia; o nome sugeria uma busca nas fontes. |
| Verificadores não importam o código que verificam | Conferência externa, nunca autoavaliação. |
| Não enviar `data/` gerado localmente | Falta a chave do FRED na máquina local. |

### Marca e visual
| Decisão | Motivo |
|---|---|
| Produto se chama só "Leitura Econômica"; a Rio Brembo aparece uma vez, no fim do Sobre | Em 06/12 a Rio Brembo ainda era apresentada como casa de análise; em 07/12 passou a ser só a empresa. Motivo não registrado. |
| Estilo Traço no lugar do visual verde da Fase 4 | Motivo não registrado. Estrutura, seções e dados não mudaram. |
| Etiqueta "cálculo proprietário" | Substituiu a etiqueta com o nome da empresa, junto com a mudança de marca. |
| Logo: nome em letras e linha com laço embaixo | Venceu depois de quatro rodadas. As versões com o laço como letra foram descartadas (`docs/esbocos/14-logo.html`). |
| PNG sempre com leituraeconomica.com | Pedido do Pedro; motivo não registrado. |

### Página Gente
| Decisão | Motivo |
|---|---|
| Mostrar sempre a base de cada percentual, com quem está fora apagado no mapa | O vídeo que serviu de referência errava os denominadores: aplicava o percentual dos ocupados à população inteira. |
| 200 mil habitantes por pessoa desenhada (1.015 pessoas) | Meio-termo: com 100 mil, as pessoas viram textura no celular; a recomendação inicial era 250 mil. |
| Censo 2022 como escala do desenho | Recomendação da pesquisa, aceita. A PNAD entra por proporção. |
| Cidades pequenas somadas por região, em boneco menor e tinta fina | 43,1% da população vive em municípios com menos de 100 mil habitantes; só torres esconderiam essa gente. |
| Câmera aérea e orbital nas cidades | A primeira câmera estava pouco inteligível, e São Paulo cobria o Nordeste. |
| Régua de valores na renda | Um rótulo dentro de cada faixa ficou ilegível. |
| Contorno dos continentes do Natural Earth | Exceção declarada à regra de fontes oficiais: só desenho, nenhum número. |
| Sem união conjugal | Decisão do Pedro. A pesquisa não achou no SIDRA uma tabela de estado civil legal do Censo 2022. |
| Coleta única, congelada em 08/12/2026 | Decisão do Pedro; motivo não registrado. Atualizar só a pedido. |

### Página Vieses

- Nome "Vieses", sem acento, e "Biases" em inglês. Topo do site com o miolo do artifact, sem reescrever os textos.
- Exceção à regra de fontes oficiais: é conteúdo editorial. Créditos aos autores no fim da página.
- As frases que citavam os cards de origem foram reescritas, porque o visitante não os vê.

## 3. Erros que ensinaram algo

- **Fuso do calendário do IBGE:** a API devolve UTC; o calendário saía com três horas de erro.
- **Coluna errada na curva da Anbima:** só apareceu na primeira execução real.
- **Segredo do FRED com quebra de linha no fim:** as três séries falharam na primeira coleta no GitHub.
- **Falso alarme do CAGED:** o saldo de outubro (+3.271) parecia dado parcial e saiu do topo. O Ipeadata
  mostrou que era o número oficial, e ele voltou. O `docs/08` ainda diz que está fora do topo; vale o commit
  `dc4b699`, posterior.
- **STL puro no IBC-Br:** correlação de só 0,37 com o oficial; com dias úteis e Carnaval, subiu para 0,84.
- **Uma fonte lenta derrubava todas:** foi o caso da B3 em 08/12.

## 4. O que ficou pendente

### 4.1 Problemas encontrados em 24/12/2026 (corrigidos: 1, 3 e 4)

1. **A coleta rodava duas vezes por dia, contra a decisão D3 (corrigido em 24/12/2026).** O commit `4d39926`
   mudou o cron de reserva para `25 12 * * *`, mas o passo "Decidir se coleta" de `coleta.yml` continuou
   comparando com `30 12 * * *`, então a rede de segurança sempre coletava de novo. Os dois textos agora são
   iguais; ao mudar um, mudar o outro.
2. **A meta das 07:00 não está sendo cumprida.** O cron pede 06:25 de Brasília, mas de 17/12 a 23/12 a
   primeira gravação do dia saiu entre 12:09 e 16:18. O atraso é do agendador do GitHub; uma saída é um
   disparador externo, já citado em `docs/03-horarios.md`.
3. **Curva da Anbima de 10 anos parada em 10/12 (contornado em 24/12/2026).** A Anbima deixa em branco a taxa
   prefixada e a implícita quando não há prefixado tão longo. O vencimento de janeiro de 2037 tinha exatos
   2.520 dias úteis em 10/12 e 2.519 no dia seguinte. Enquanto isso, o site mostra o prazo de 9,5 anos (vértice
   2.394), com esse nome e histórico desde 16/12. Quando o de 10 anos voltar, ele volta sozinho.
4. **Conferência do Copom implícito que falhava (corrigida em 24/12/2026).** O número publicado se sustenta
   (4,3 p.b. em 22/12). O erro era da conferência: usava um contrato com 2 dias úteis depois da reunião, o que
   multiplica por 13 qualquer diferença no CDI. Agora exige 10 dias úteis, e o resultado é 3,4 p.b.
5. **Links antigos:** o README e o aviso do `monitor.yml` ainda apontam para o endereço github.io.

### 4.2 Pendências herdadas, em ordem de importância

1. **Ler os termos de uso de Anbima e B3.** O relatório final chama de risco mais sério, com o site já no ar.
2. **Ler os termos das malhas e da API de localidades do IBGE**, usadas na Gente. Não há registro de leitura.
3. **Preencher o calendário oficial do Copom** em `analise/config/copom_calendario.json`. Está vazio, e as
   reuniões além da próxima são estimadas. É tarefa de todo dezembro.
4. **Ver a página Gente num celular de verdade:** toque, pinça e fluidez.
5. **Confirmar os códigos dos núcleos EX3 e P55.**
6. **Revisão humana dos textos**, em português e em inglês.
7. **Safras dos dados** para testes honestos do nowcast. O histórico do git já guarda os JSON de cada coleta
   desde 05/12/2026 e pode servir de ponto de partida.
8. **Texto do Sobre:** diz que os dados são coletados todo dia, sem avisar que os da Gente são congelados (apontado em `docs/13`).

Lista completa de riscos e melhorias: `docs/08-relatorio-final.md`, seções 3 e 4.

### 4.3 Ideias adiadas

- "Onde você está", na página Gente (desenho em `docs/10`, item g).
- Novas áreas no topo do site, como um fiscal didático.
- Mais de uma coleta por dia (agenda pronta em `docs/03`).
