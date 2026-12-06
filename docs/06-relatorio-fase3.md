# 06 — Relatório da Fase 3: indicadores e análise próprios

Data: 05/12/2026. Estado: **8 análises rodando localmente, 51 testes unitários e 15 de 15 conferências
independentes passando**. Ainda não rodou no GitHub Actions (o workflow foi atualizado; ver §6).

## 1. Decisões tomadas nesta fase (Pedro)
- **Nowcast do PIB entra agora** (revoga a parte da D5 que o adiava).
- **Sem X-13ARIMA-SEATS**: só bibliotecas do PyPI (numpy, pandas, scipy, statsmodels). Dessazonalização com
  STL robusto + regressão de calendário, com a diferença para o X-13 medida e publicada.

## 2. O que foi entregue
| Análise | Arquivo | Nota | Destaque de 05/12/2026 |
|---|---|---|---|
| Inflação dessazonalizada (1/3/6/12m), média dos núcleos, inflação "ecumênica" | `dessaz.json` | 01 | IPCA 3m aa dessaz. 4,6%; média dos núcleos 4,1%; ecumênica 4,4% |
| Compostos de nível e de surpresa (atividade e inflação), semanais desde 2014 | `compostos.json` | 02 | atividade −0,26σ, inflação −0,05σ (perto do usual); surpresa de inflação −0,35σ |
| Nowcast do PIB (pontes + DFM) com backtest | `nowcast.json` | 03 | 4º tri/2026: +0,16% t/t (±0,59 p.p.), 0,64% anualizado |
| Curvas pré e real desde 2013 (NSS sobre o Tesouro Direto), decomposição dos juros longos | `curvas.json` | 04 | pré 10a 14,76%; real 7,46%; implícita 6,79%; no ano: +100 p.b. = +74 implícita + 18 real |
| Copom implícito no DI (B3) vs. Focus, com backtest | `copom.json` | 05 | reunião de 9/12: 93% manutenção, 7% alta de 25 p.b. |
| Regra de Taylor BR (6 variantes) e EUA (4 variantes) | `taylor.json` | 06 | BR: mediana 12,3% (faixa 10,8–13,7%) vs. Selic 13,75% |
| Custo do trabalho e pressão salarial | `trabalho_fiscal.json` | 07 | inflação implícita pelos custos do trabalho 8,5% vs. meta 3% |
| Dinâmica e trajetória da dívida | `trabalho_fiscal.json` | 08 | primário estabilizador 3,6% do PIB; DBGG 2028: 92–97% (Focus 91,5%) |
| EUA (resumo fiel ao econvitals) | `eua.json` | 09 | PCE núcleo 3m aa 3,6%; 10a +90 p.b. no ano, dos quais +102 p.b. de juro real |

Novas séries oficiais no catálogo (pipeline): meta de inflação (SGS 13521), CDI (SGS 4389), PIB nominal 12m
(SGS 4382), ocupados, rendimento nominal e massas nominal/real da PNAD (SIDRA 6320, 6390, 6392), taxa natural
de desemprego do CBO (FRED NROU).

Insumos buscados pelas análises (`analise/insumos.py`, com cache): painéis do Focus (mensal, trimestral, anual,
Selic por reunião), CSV completo do Tesouro Direto, comunicados do Copom, curvas de DI da B3 nas vésperas das
reuniões (backtest), PIB dessaz. desde 1996 (SIDRA 1621).

## 3. Verificação
| Tipo | Resultado |
|---|---|
| Testes unitários com resposta conhecida (`tests/test_analise.py`) | 11 novos; 51 de 51 no total passam. Ex.: Copom recupera um caminho sintético (−25, −25, 0, −25) com erro < 2 p.b.; NSS recupera curva sintética com erro < 3 p.b.; STL remove sazonalidade sintética. |
| Conferência independente (`tests/verify_analise.py`, não importa /analise) | **15 de 15**: 12m vs. SIDRA/SGS; curva vs. ETTJ Anbima (≤ 7 p.b. no último dia); Copom por método de um contrato (1,8 vs. 1,7 p.b.); Taylor refeita; dívida fecha; PCE núcleo vs. BEA; nowcast bate AR(1). |
| Backtest do nowcast (38 trimestres) | RMSE 0,49–0,68 p.p. vs. 0,72–0,77 do AR(1); interanual 0,59–0,74 vs. Focus 0,62–1,23 (com ressalva de safra, §5) |
| Backtest do Copom (10 reuniões) | erro 2,8 p.b. (Focus 2,5); cenário mais provável acertou 10 de 10 |
| Dessazonalização vs. X-13 oficial (IBC-Br) | correlação 0,84, erro 0,39 p.p. m/m |

## 4. O que o revisor cético encontrou (e o que foi feito)
| # | Achado | Efeito | Ação |
|---|---|---|---|
| 1 | STL puro no IBC-Br ficou longe do X-13 do BCB (correlação 0,37) | dessazonalização de atividade inútil | regressão de dias úteis e Carnaval, à la X-11 → 0,84 |
| 2 | Vértice real de 1 ano extrapolado abaixo do título mais curto | 94 p.b. de erro vs. Anbima | regra de não extrapolar |
| 3 | Backtest do Copom sem as reuniões futuras daquela data | erros de −83 e +114 p.b. | calendário completo estimado também no backtest → 2,8 p.b. |
| 4 | Mês sem coleta nos EUA (out/2025) + contas por posição | CPI 12m 4,08 em vez de 3,95 | séries mensais indexadas por data; lacuna isolada preenchida pela convenção do BLS |
| 5 | Tendência de produtividade contaminada pela pandemia | viés na inflação implícita pelos custos | média desde 2013 sem 2020T2–2021T4 |
| 6 | Projeção da dívida com custo = Selic superestima | DBGG 5–9 p.p. acima do Focus em 2030 | segundo cenário com custo implícito; os dois publicados |
| 7 | PIB trimestral do Focus é interanual, não t/t | surpresa de PIB errada | conferido nos dados e corrigido antes de publicar |
| 8 | Primário do Focus tem sinal oposto ao da NFSP | trajetória da dívida invertida | conferido contra 2022–2025 e tratado |
| 9 | Ajuste das curvas levava 3 min por dia | custo no Actions | cache de ajustes; 7 s nos dias normais |

## 5. Limites e riscos (honestos)
- **Pseudo-tempo real**: nowcast e compostos usam a safra atual dos dados. A vantagem do nowcast sobre o Focus
  está superestimada. Correção: arquivar as safras diárias (proposta abaixo).
- **Datas futuras do Copom são estimadas** (exceto a próxima, que vem da SGS 432). Preencher
  `analise/config/copom_calendario.json` com o calendário oficial do BCB uma vez por ano.
- **Inflação implícita pelos custos do trabalho (8,5%)** é sensível à tendência de produtividade; o site deve
  mostrar a conta, não só o número.
- **Revisão do 3m aa dessazonalizado** em tempo real: ~0,6 p.p. em média.
- **Tesouro Direto (manhã) vs. Anbima (fechamento)**: até ~25 p.b. em dias voláteis.
- **Rodada local x CI**: as séries do FRED (inclusive a nova NROU) só entram no Actions; localmente a regra de
  Taylor dos EUA usa a tendência HP do desemprego e diz isso no JSON.
- **Tempo no Actions** (estimado, a medir na 1ª execução): diário +1–2 min (Focus e Tesouro sem cache); domingo
  +3–4 min (backtests e ~10 arquivos de 10 MB da B3).

## 6. O que ficou de fora
| Item | Por quê / proposta |
|---|---|
| Núcleo de serviços subjacentes do BCB | Não existe em série aberta; exige subitens do IPCA (SIDRA 7060/1419) e a lista de itens do BCB. Fase 4. |
| Primário estrutural | Exige receitas não recorrentes, sem série oficial aberta; ler a planilha da SPE. Fase futura. |
| Safras (vintages) | Arquivar `data/series` por data a cada coleta (barato) para backtests em tempo real verdadeiros. |
| Execução no Actions | Workflow atualizado (`coleta.yml`: passos de análise e de verificação, issue em caso de falha), mas só roda depois do commit. |
| Correção do `us.cpi.12m` no pipeline | Mesma convenção da lacuna (nota 09). |

## 7. Como rodar
```
.venv\Scripts\python -m analise.executar               # diário (usa backtests gravados)
.venv\Scripts\python -m analise.executar --backtest    # refaz nowcast e Copom (domingos no Actions)
.venv\Scripts\python -m pytest tests -q -k "not integracao"
.venv\Scripts\python tests\verify_analise.py
```
