# 04 — Curvas de juros e decomposição dos juros longos

Código: `analise/curvas.py` · Saídas: `data/analise/curvas.json` (+ cache interno `_curvas_ajustes.json`)

## Por que reconstruir a curva
A ETTJ oficial da Anbima só fica no site aberto por ~5 dias úteis (Fase 1), então não dá para ter história
desde 2013 com ela. O Tesouro Nacional publica, em dados abertos, as taxas diárias de **todos** os títulos do
Tesouro Direto desde 2004. Reconstruímos as curvas com o método da própria Anbima e **validamos contra a ETTJ
da Anbima** nos dias em que temos as duas.

## Método
- Títulos: LTN e NTN-F (curva prefixada); NTN-B Principal e NTN-B (curva real, IPCA+). Taxa usada = média da
  taxa de compra e de venda da manhã (a de compra sozinha fica abaixo do mercado secundário pelo spread do
  Tesouro Direto).
- Fluxos: NTN-F com cupom de 10% a.a. (semestral 4,8809%) e NTN-B com 6% a.a. (2,9563%), datas semestrais
  contadas para trás a partir do vencimento; dias úteis base 252 com o calendário nacional.
- Curva: **Nelson-Siegel-Svensson** (Nelson e Siegel, 1987; Svensson, 1994) ajustada minimizando o erro de
  **preço** de cada título dividido por preço × duration (≈ erro em taxa, em p.b.) — mesma lógica da Anbima.
  Com menos de 8 títulos no dia, Nelson-Siegel (4 parâmetros) para não sobreajustar.
- Vértices publicados: 1, 2, 3, 5 e 10 anos, com **extrapolação limitada** (no máximo 3 meses aquém do título mais curto
  e 1 ano além do mais longo). Por isso o juro real de 1 e 2 anos às vezes não existe: o IPCA+ mais curto à
  venda vence depois.
- Decomposição (Fisher composto): `(1+prefixado) = (1+inflação implícita) × (1+juro real)`.
  Implícita 5 anos daqui a 5 anos (5y5y): `[(1+π10)^10/(1+π5)^5]^(1/5) − 1`.
- História: fim de cada mês desde 2013 e todos os dias desde 1º de janeiro do ano anterior. Ajustes antigos
  ficam em cache; os últimos 15 dias são sempre reajustados.

## Leitura publicada (como o econvitals faz para os EUA)
"Por que os juros longos se moveram no ano?": variação desde o último dia útil do ano anterior do prefixado de
10 anos, separada em inflação implícita e juro real.

**Proxy de prêmio de inflação** = implícita 5y5y − mediana Focus do IPCA para t+4. Não é expectativa pura:
inclui prêmio de risco de inflação, convexidade e diferença de liquidez entre NTN-B e prefixados (Gürkaynak,
Sack e Wright, 2010). O site deve rotular assim.

## Validação
| Teste | Resultado (05/12/2026) |
|---|---|
| vs. ETTJ Anbima, 6 dias em comum, diferença média (máx. abs.) | prefixado 10a −3,8 p.b. (24); real 10a +0,7 p.b. (21); implícita 10a −4,2 p.b. (13); prefixado 5a −5,1 p.b. (18) |
| Erro médio do ajuste (resíduo em taxa) | 3,7 p.b. (pré) e 2,7 p.b. (real) em 625 datas |
| Títulos sintéticos gerados por uma curva NSS conhecida | curva recuperada com erro < 3 p.b. (teste unitário) |

O revisor cético pegou que o vértice real de 1 ano era extrapolado e saía 94 p.b. longe da Anbima; corrigido
com a regra que limita a extrapolação.

## Limites
- Taxas da **manhã** do Tesouro Direto vs. fechamento da Anbima: diferenças diárias de até ~25 p.b. em dias
  voláteis. A média é pequena; para o número do dia o site pode preferir a ETTJ da Anbima quando houver.
- O Tesouro Direto oferta poucos vencimentos; a curva é menos detalhada que a da Anbima (que usa todo o
  mercado secundário).

## Referências
- Nelson, C. R. e Siegel, A. F. (1987). Parsimonious modeling of yield curves. *Journal of Business*, 60(4),
  473–489.
- Svensson, L. E. O. (1994). Estimating and interpreting forward interest rates: Sweden 1992–1994. NBER
  Working Paper 4871.
- Gürkaynak, R. S., Sack, B. e Wright, J. H. (2007). The U.S. Treasury yield curve: 1961 to the present.
  *Journal of Monetary Economics*, 54(8), 2291–2304.
- Gürkaynak, R. S., Sack, B. e Wright, J. H. (2010). The TIPS yield curve and inflation compensation.
  *American Economic Journal: Macroeconomics*, 2(1), 70–92.
- Anbima. Metodologia da Estrutura a Termo das Taxas de Juros (ETTJ) — documento público no site da Anbima.
