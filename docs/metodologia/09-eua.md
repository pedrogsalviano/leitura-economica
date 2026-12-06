# 09 — EUA (versão resumida)

Código: `analise/eua.py` (e `taylor.taylor_eua`) · Saída: `data/analise/eua.json`

## Conteúdo (fiel ao econvitals, sem S&P 500, VIX, DXY e probabilidades do Fed — decisão D6)
- **Inflação**: CPI e CPI núcleo (BLS), PCE e PCE núcleo (BEA) em 1, 3 e 6 meses anualizados e 12 meses,
  sobre os índices já dessazonalizados pelos órgãos.
- **Trabalho**: payroll do mês e médias de 3 e 12 meses; desemprego hoje vs. 12 meses atrás; ganho médio por
  hora em 3m aa e 12m.
- **Juros**: Treasury de 10 anos = inflação implícita + juro real (curvas par do Tesouro: nominal − TIPS),
  variação desde o fim do ano anterior — a "pergunta 4" do econvitals.
- **Nowcast**: GDPNow (Atlanta Fed, via FRED).
- **Compostos**: mesmo método da nota 02 com payroll, desemprego, PIB, PCE núcleo, CPI núcleo, ganho por hora,
  CPI mediana e expectativa de 10 anos (Cleveland Fed).
- **Regra de Taylor**: nota 06.

## Paralisação do governo (out/2025)
O BLS não coletou o CPI nem a pesquisa domiciliar de outubro de 2025. O mês fica preenchido pela **média
geométrica dos vizinhos** (convenção do BLS para a variação de 12 meses), e o JSON lista os meses preenchidos
(`meses_preenchidos`).

Bug encontrado e corrigido nesta fase: as contas por defasagem eram feitas por **posição** e, com o mês
faltante, a variação de 12 meses do CPI comparava com 13 meses antes (4,08% em vez de 3,95%). As séries mensais
agora são indexadas por data, com lacunas explícitas. **Pendência no pipeline da Fase 2**: a série derivada
`us.cpi.12m` (função `variacao_12m`) fica sem valor para out/2026, porque falta out/2025 — corrigir lá com a
mesma convenção.

## Conferência cruzada (não oficial, só sanidade)
Os números batem com os publicados pelo econvitals em 05/12/2026 (eles usam a mesma convenção): CPI 1/3/6/12m
4,3/5,7/3,1/4,0 (nosso 4,29/5,72/3,07/3,95); PCE núcleo 3,6/3,6/3,0/3,3 (nosso 3,57/3,63/2,98/3,26); payroll
−6 mil, média de 3 meses 47 mil e de 12 meses 63 mil (iguais).
