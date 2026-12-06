# 03 — Nowcast do PIB do trimestre

Código: `analise/nowcast.py` · Saídas: `data/analise/nowcast.json`, `data/analise/_nowcast_backtest.json`

Decisão do Pedro (Fase 3): o nowcast entra agora (revoga a parte da D5 que o adiava).

## Alvo
Variação do PIB contra o trimestre anterior, com ajuste sazonal (IBGE, índice de volume SIDRA 1621). Também
publicamos a forma anualizada (comparável ao padrão dos EUA) e a interanual implícita (comparável ao Focus).

## Modelos
1. **Equações-ponte** (Baffigi, Golinelli e Parigi, 2004), uma por indicador mensal — IBC-Br, PIM-PF, PMC
   ampliada, PMS (log do nível dessaz.) e saldo do Novo CAGED:
   - meses ainda não divulgados do trimestre são completados por um AR(2) na variação mensal (estimado sem
     2020, janela de 10 anos);
   - agrega-se a média trimestral e regride-se o PIB t/t sobre a variação trimestral do indicador (MQO,
     2013 em diante, sem 2020T1–2021T1);
   - o nowcast-ponte é a **média simples** das pontes (combinação de previsões: pesos iguais são difíceis de
     bater fora da amostra — Timmermann, 2006).
2. **Fator dinâmico de frequência mista** (Giannone, Reichlin e Small, 2008; Bańbura e Modugno, 2014),
   `statsmodels.DynamicFactorMQ`: 1 fator AR(1), erros idiossincráticos AR(1), variáveis padronizadas, EM
   com dados faltantes; a pandemia entra como dado faltante na estimação.
3. **Nowcast publicado** = média de (1) e (2). Banda = ± RMSE do backtest no horizonte mais próximo do dia.

## Pseudo-tempo real
Em cada data simulada só entram os meses cuja divulgação estimada (fim do mês + defasagem: IBC-Br 45, PIM 35,
PMC 42, PMS 44, CAGED 30 dias) já ocorreu, e só os PIBs já divulgados (+62 dias). Os valores são da safra atual.

## Backtest (38 trimestres, 2016T1–2026T3, sem 2020T1–2021T1)
RMSE em p.p. do PIB t/t:

| Horizonte (dias do fim do trimestre) | Combinado | Pontes | DFM | AR(1) do PIB | Interanual: nosso | Interanual: **Focus** |
|---|---|---|---|---|---|---|
| Início (−45) | 0,68 | 0,67 | 0,69 | 0,77 | 0,74 | 1,23 |
| Meio (−15) | 0,59 | 0,60 | 0,61 | 0,72 | 0,66 | 0,89 |
| Fim (+15) | 0,53 | 0,54 | 0,54 | 0,72 | 0,63 | 0,81 |
| Véspera do PIB (+55) | 0,49 | 0,46 | 0,52 | 0,72 | 0,59 | 0,62 |

Acerto de sinal do t/t: 74% no início do trimestre e 92% a partir do fim.

## Leitura honesta (revisor cético)
- **Bate o AR(1) em todos os horizontes** — o modelo extrai informação dos dados mensais.
- **A vantagem sobre o Focus está superestimada**: nosso backtest usa a safra *final* dos indicadores e do
  PIB, que já incorpora revisões; o Focus foi feito em tempo real com dados preliminares. Sem um arquivo de
  safras (ALFRED não cobre o Brasil; o IBGE não publica safras em API) não dá para corrigir. Até lá, a
  comparação com o Focus é indicativa, não prova de superioridade.
- A combinação não é melhor que as pontes sozinhas na véspera do PIB (0,49 vs. 0,46): o DFM ajuda no início
  do trimestre e atrapalha um pouco no fim. Mantivemos a média por robustez; reavaliar com mais trimestres.
- Equações-ponte usam os mesmos dados que o IBGE usa para o PIB (PIM, PMC, PMS), por isso a precisão cresce
  muito quando esses meses saem.

## Próximo passo sugerido
Guardar a safra de cada coleta (o pipeline já regrava as séries diariamente: basta arquivar o JSON por data)
para, em 1–2 anos, ter um backtest em tempo real verdadeiro.

## Referências
- Giannone, D., Reichlin, L. e Small, D. (2008). Nowcasting: The real-time informational content of
  macroeconomic data. *Journal of Monetary Economics*, 55(4), 665–676.
- Bańbura, M. e Modugno, M. (2014). Maximum likelihood estimation of factor models on datasets with arbitrary
  pattern of missing data. *Journal of Applied Econometrics*, 29(1), 133–160.
- Baffigi, A., Golinelli, R. e Parigi, G. (2004). Bridge models to forecast the euro area GDP.
  *International Journal of Forecasting*, 20(3), 447–460.
- Timmermann, A. (2006). Forecast combinations. In *Handbook of Economic Forecasting*, vol. 1, 135–196.
