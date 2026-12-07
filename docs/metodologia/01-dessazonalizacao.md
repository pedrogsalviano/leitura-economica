# 01 — Dessazonalização e ritmos anualizados

Código: `analise/dessaz.py` · Saída: `data/analise/dessaz.json` · Testes: `tests/test_analise.py`

## Problema
O IBGE e o BCB não publicam o IPCA (nem seus núcleos e grupos) com ajuste sazonal. Sem ajuste, um ritmo de
3 meses anualizado mistura inflação de fundo com padrões que se repetem todo ano (matrículas em fevereiro,
alimentos no início do ano, vestuário no fim). Bancos centrais leem a inflação recente em 3 e 6 meses
anualizados **dessazonalizados**; é isso que estas tabelas entregam.

## Método
1. **Inflação (taxas mensais, %)**: STL robusto (Cleveland et al., 1990) aplicado diretamente sobre a taxa
   mensal, modelo aditivo, período 12, janela sazonal de 13 meses (sazonalidade que evolui devagar), versão
   robusta (pesos baixos para outliers como 2020 e choques de energia). A sazonalidade da inflação está na
   variação mensal, por isso o ajuste é feito na taxa, não no nível do índice.
2. **Índices de atividade (nível)**: log do índice, efeitos de calendário por regressão e STL robusto. Os
   efeitos de dias úteis (desvio do número de dias úteis do mês em relação à média daquele mês-calendário,
   com o calendário nacional de feriados) e de Carnaval são estimados como no X-11 (Shiskin et al., 1967):
   regressão do componente irregular sobre os regressores, iterada 3 vezes, sem 2020 na estimação.
3. **Ritmos**: 1, 3 e 6 meses anualizados sobre a taxa ajustada,
   `((Π(1+x_i))^(12/k) − 1)`; 12 meses sobre a taxa **original** (a soma dos fatores sazonais em 12 meses é
   ~0, e 12 meses é o número oficial).
4. **Média dos 5 núcleos** (EX0, EX2, MS, MA, DP): média simples das taxas ajustadas, como o BCB acompanha.
5. **Inflação "ecumênica"** (cálculo proprietário): mediana de 18 medidas = {5 núcleos + serviços} × {3m aa,
   6m aa, 12m}. É uma leitura robusta do "centro" da inflação, que não depende de escolher um núcleo.

## Escolhas e por quê
- **STL e não X-13ARIMA-SEATS**: decisão do Pedro (Fase 3) de não baixar o executável do Census Bureau. O
  X-13 é o padrão de IBGE e BCB (Findley et al., 1998). O STL é aceito na literatura e é mais transparente,
  mas não modela calendário nem outliers por regARIMA. Compensamos com a regressão de calendário (item 2) e
  com a versão robusta. **A diferença foi medida** (abaixo).
- **Ajuste concorrente**: o STL é reestimado a cada coleta. Meses recentes podem ser revistos; publicamos a
  revisão típica.

## Validação (externa, não autoavaliação)
| Teste | Resultado (05/12/2026) |
|---|---|
| Mesmo método aplicado ao IBC-Br sem ajuste (SGS 24363) vs. ajuste oficial do BCB (SGS 24364, X-13), 2013–2026 sem 2020 | correlação da variação mensal **0,84**; erro médio absoluto **0,39 p.p.** (m/m) e **0,44 p.p.** (3m). Sem a regressão de calendário: correlação 0,37 e erro 1,21 p.p. — foi o revisor cético que pegou isso. |
| Sazonalidade residual (teste F de dummies mensais na série ajustada) | p-valor > 0,2 em todas as 16 séries (sem sazonalidade sobrando) |
| Revisão em tempo real do 3m aa do IPCA (reestimando só com dados até cada mês, últimos 36 meses) | revisão média absoluta **0,58 p.p.**, máxima 1,69 p.p., viés −0,03 p.p. |
| 12 meses publicados vs. SIDRA/SGS | idênticos (verify_analise) |
| Série sintética com sazonalidade conhecida | fator recuperado com correlação > 0,95 (teste unitário) |

## Limites
- A revisão em tempo real de ~0,6 p.p. no 3m aa é relevante: o site deve mostrar "estimativa sujeita a
  revisão" ao lado do ritmo do último mês.
- Calendário de feriados é o nacional; feriados regionais (que afetam o IBC-Br) não entram.

## Referências
- Cleveland, R. B., Cleveland, W. S., McRae, J. E. e Terpenning, I. (1990). STL: A seasonal-trend
  decomposition procedure based on loess. *Journal of Official Statistics*, 6(1), 3–73.
- Findley, D. F., Monsell, B. C., Bell, W. R., Otto, M. C. e Chen, B.-C. (1998). New capabilities and methods
  of the X-12-ARIMA seasonal-adjustment program. *Journal of Business & Economic Statistics*, 16(2), 127–152.
- Shiskin, J., Young, A. H. e Musgrave, J. C. (1967). The X-11 variant of the Census Method II seasonal
  adjustment program. Technical Paper 15, U.S. Bureau of the Census.
- Bell, W. R. e Hillmer, S. C. (1984). Issues involved with the seasonal adjustment of economic time series.
  *Journal of Business & Economic Statistics*, 2(4), 291–320.
