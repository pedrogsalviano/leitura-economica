# 05 — Copom implícito na curva de DI

Código: `analise/copom.py` · Saída: `data/analise/copom.json` · Configuração: `analise/config/copom_calendario.json`

## O que mostra
O que o mercado de DI futuro (B3) precifica para a Selic em cada reunião do Copom dos próximos 12 meses: meta
implícita, variação por reunião, probabilidades para a próxima reunião, Selic de fim de ano — lado a lado com
a mediana do Focus por reunião. É o equivalente brasileiro do CME FedWatch.

## Método
- Cada DI1 vence no 1º dia útil do mês; a taxa de ajuste r embute o CDI acumulado do pregão até o vencimento:
  `(1+r)^(du/252) = Π (1+CDI_t)^(1/252)`.
- Hipótese padrão: CDI_t = meta vigente + spread constante, com spread = CDI (SGS 4389) − meta (SGS 432)
  medido no dia (hoje −0,10 p.p.). A meta muda no dia útil seguinte a cada reunião.
- Incógnitas: o nível do CDI depois de cada reunião. Sistema linear no log dos fatores, resolvido por mínimos
  quadrados com todos os contratos até 24 meses, com uma penalidade mínima (ridge 10⁻⁴) nas diferenças entre
  trechos consecutivos, só para resolver trechos sem vencimento próprio.
- Probabilidades: leitura binária entre os dois múltiplos de 25 p.b. vizinhos (ex.: −15 p.b. = 60% de corte
  de 25 e 40% de manutenção), como o FedWatch.
- Publicamos só 12 meses: além disso o prêmio de prazo domina e só há contratos trimestrais.

## Datas das reuniões
- Passadas: API de comunicados do Copom (BCB).
- **Próxima**: a SGS 432 é preenchida pelo BCB até o dia da próxima decisão — a última data dela é a próxima
  reunião (fonte oficial, automática).
- Seguintes: **estimadas** como a mesma reunião do ano anterior + 52 semanas (mantém a quarta-feira), marcadas
  `origem_data: estimada`. Não achei o calendário oficial em formato legível por máquina no site do BCB
  (as páginas são renderizadas por JavaScript e a rota da agenda não responde). Para usar as datas oficiais,
  basta preencher `analise/config/copom_calendario.json` uma vez por ano (o BCB divulga o calendário do ano
  seguinte em meados do ano). Data errada em uma reunião futura desloca a atribuição entre duas reuniões
  vizinhas, mas não muda a Selic de fim de ano.

## Backtest (últimas 10 reuniões com arquivo da B3 na véspera, set/2025–nov/2026)
| Medida | Curva de DI | Focus |
|---|---|---|
| Erro médio absoluto da variação, p.b. | **2,8** | 2,5 |
| Cenário mais provável = decisão | **10 de 10** | — |

Destaque: em 04/11/2026 o Focus esperava corte de 25 p.b.; a curva precificava −7 p.b. (71% de manutenção) e o
Copom manteve.

O revisor cético pegou, na primeira versão, que o backtest não incluía as reuniões *futuras* daquela data (só
as já realizadas), e um único trecho absorvia 24 meses de curva (erros de −83 e +114 p.b.); corrigido com o
mesmo calendário estimado da produção. Teste unitário: com uma curva gerada por um caminho conhecido
(−25, −25, 0, −25), o método recupera o caminho com erro < 2 p.b.

## Verificação independente
`tests/verify_analise.py` refaz a próxima reunião pelo método de um contrato (o primeiro DI1 com pelo menos
10 dias úteis depois da vigência; com menos, o erro do CDI de partida é multiplicado) com calendário e contagem de dias úteis próprios: 1,8 p.b. vs. 1,7 p.b. publicado.

## Limites
- Spread CDI−meta constante; prêmio de prazo ignorado no curto prazo (pequeno até 6 meses, crescente depois).
- Curva de DI só existe para os pregões coletados (ou baixados para o backtest); histórico longo do implícito
  exigiria ~10 MB por pregão.

## Referências
- Kuttner, K. N. (2001). Monetary policy surprises and interest rates: Evidence from the Fed funds futures
  market. *Journal of Monetary Economics*, 47(3), 523–544.
- Gürkaynak, R. S., Sack, B. e Swanson, E. (2005). Do actions speak louder than words? The response of asset
  prices to monetary policy actions and statements. *International Journal of Central Banking*, 1(1), 55–93.
- B3. Especificações do contrato futuro de taxa média de DI de um dia (DI1).
