# 02 — Compostos de Atividade e Inflação (nível e surpresa)

Código: `analise/compostos.py` · Saída: `data/analise/compostos.json`

## Pergunta que respondem
"Como está a economia em relação ao normal dela, e quão surpreendentes têm sido os dados?" — em desvios-padrão.
0 = típico; +1 = atividade bem forte / inflação bem alta; −1 = o contrário.

## Composto de nível
**Componentes** (todos oficiais; sinal orientado para "maior = mais forte / mais inflação"):

| Lado | Componente | Transformação | Defasagem de divulgação usada |
|---|---|---|---|
| Atividade | IBC-Br dessaz. (BCB) | 3m/3m anualizado | fim do mês + 45 dias |
| | PIM-PF, PMC ampliada, PMS (IBGE, dessaz.) | 3m/3m anualizado | +35 / +42 / +44 |
| | Novo CAGED (saldo, MTE via BCB) | média de 3 meses | +30 |
| | Desocupação (PNAD) | queda em 3 meses (sinal invertido) | +30 |
| | Massa de rendimento real (PNAD) | 12 meses | +30 |
| | Confiança do consumidor (Fecomércio-SP via BCB, decisão D4) | nível | +5 |
| | PIB (IBGE) | t/t anualizado | fim do trimestre + 62 |
| Inflação | IPCA, média dos 5 núcleos, serviços, IPCA-15 | 3m aa dessazonalizado (nota 01) | +10 (IPCA-15: −5) |
| | Difusão do IPCA | dessaz., média de 3 meses | +10 |
| | Rendimento nominal habitual (PNAD) | 12 meses | +30 |
| | Focus: IPCA 12 meses à frente | nível semanal | +3 |

**Padronização**: escore-z contra a própria história desde 2013, com média e desvio calculados **sem**
mar/2020–jun/2021 (a pandemia inflaria o desvio e deixaria todo o resto "perto de zero"); limitado a ±4.

**Agregação semanal** (toda sexta-feira): para cada componente, o último escore já divulgado até aquela
sexta; peso `0,5^(idade/6 semanas)` desde a divulgação; componentes sem divulgação há mais de 26 semanas
saem. Composto = média ponderada. É a ideia de Aruoba, Diebold e Scotti (2009) — combinar indicadores de
frequências diferentes à medida que saem — numa versão simples e transparente (sem filtro de Kalman).

## Composto de surpresa
Surpresa = realizado − mediana do Focus **da última pesquisa antes da divulgação** (o consenso vigente),
dividida pelo desvio-padrão histórico das surpresas daquele indicador (Scotti, 2016). Meia-vida de 4
semanas; idade máxima 13 semanas.

| Lado | Indicadores com expectativa no Focus |
|---|---|
| Inflação | IPCA do mês; IPCA livres, serviços e administrados (Focus desde set/2021); IGP-M |
| Atividade | PIB trimestral (o Focus pesquisa a variação **interanual** — confirmado nos dados: erro 0,54 p.p. contra a interanual vs. 2,27 p.p. contra a t/t); desocupação (trimestre móvel) |

**Limite declarado**: o Focus não pesquisa IBC-Br, PIM, PMC, PMS nem CAGED. A surpresa de atividade usa só
PIB e desocupação e por isso se mexe pouco entre divulgações do PIB.

## Pseudo-tempo real
As datas de divulgação são estimadas por defasagem típica (docs/03-horarios.md), e os valores são os da safra
atual. O histórico do composto, portanto, **não é** o que o site teria mostrado naquele dia (revisões do PIB,
do IBC-Br e da dessazonalização). Para o número de hoje isso não importa; para gráficos históricos, o site
deve dizer "reconstrução com dados revisados".

## Checagens
- 2020: o composto de atividade cai de +0,5 em fev para −3,0 em jun/2020 e se recupera — coerente com o choque.
- Viés das surpresas (média sem pandemia): IPCA +0,005 p.p. (Focus não enviesado); **PIB +0,40 p.p.** —
  o mercado subestimou o PIB sistematicamente desde 2016; o composto de surpresa de atividade carrega esse viés.
- Teste unitário: dado novo pesa mais que dado velho; choque fora da amostra é limitado em ±4.

## Referências
- Aruoba, S. B., Diebold, F. X. e Scotti, C. (2009). Real-time measurement of business conditions.
  *Journal of Business & Economic Statistics*, 27(4), 417–427.
- Scotti, C. (2016). Surprise and uncertainty indexes: Real-time aggregation of real-activity
  macro-surprises. *Journal of Monetary Economics*, 82, 1–19.
- Stock, J. H. e Watson, M. W. (1989). New indexes of coincident and leading economic indicators.
  *NBER Macroeconomics Annual*, 4, 351–394.
