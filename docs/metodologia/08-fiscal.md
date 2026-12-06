# 08 — Fiscal: dinâmica e trajetória da dívida bruta

Código: `analise/trabalho_fiscal.py` (`dinamica_divida`, `projecao_divida`) · Saída: `data/analise/trabalho_fiscal.json`

## 1. Decomposição da variação da DBGG em 12 meses (contábil)
`Δd ≈ juros + déficit primário − [g/(1+g)] × d₋₁₂ + resíduo`

- d = DBGG/PIB (BCB, SGS 13762); juros = resultado nominal − primário em 12 meses, % PIB (NFSP do setor
  público consolidado, SGS 5727 e 5793; positivo = déficit); g = crescimento do PIB nominal em 12 meses
  (SGS 4382).
- Resíduo = diferença de conceito (DBGG × setor público consolidado), variação cambial, reconhecimento de
  dívidas e operações compromissadas do BCB. Publicado, não escondido (Escolano, 2010).
- **Taxa implícita** da dívida = juros 12m / d₋₁₂ (custo médio aparente, hoje 11,5% a.a.).
- **Primário que estabiliza a dívida**: `s* = (i − g)/(1 + g) × d` (Blanchard, 1990). Hoje 3,6% do PIB,
  contra déficit de 0,4% do PIB nos últimos 12 meses.

Verificação independente: a decomposição fecha exatamente (soma = variação), e d é o último valor da SGS 13762.

## 2. Trajetória com as medianas do Focus (5 anos)
`d_{t+1} = d_t (1+i)/(1+g) − superávit_{t+1}`, com g = (1 + PIB real Focus)(1 + IPCA Focus) − 1 (IPCA como
proxy do deflator) e superávit primário do Focus (atenção: no Focus, **positivo = superávit**, sinal oposto ao
da NFSP — conferido contra os realizados de 2022–2025). Dois cenários para o custo i:
(a) Selic média esperada no ano; (b) taxa implícita atual, constante.

Comparação externa com a DBGG que o próprio Focus espera (05/12/2026):

| Ano | (a) Selic | (b) custo implícito | Focus |
|---|---|---|---|
| 2026 | 84,6 | 82,5 | 83,6 |
| 2027 | 90,8 | 87,1 | 88,0 |
| 2028 | 96,5 | 92,2 | 91,5 |
| 2029 | 101,1 | 97,0 | 94,2 |
| 2030 | 105,5 | 102,1 | 96,7 |

O cenário (b) fica a ~1 p.p. do Focus até 2028; depois diverge para cima. Os respondentes do Focus
provavelmente assumem custo da dívida caindo com a Selic, o que o cenário (b) não faz. Histórico: a DBGG
esperada pelo Focus ficou 1–3 p.p. **acima** da realizada em 2022–2025.

## 3. Primário estrutural — não calculado (decisão técnica)
O resultado estrutural oficial é publicado pela SPE/Ministério da Fazenda em planilha anual, sem série em API.
Um cálculo próprio exige separar receitas extraordinárias e não recorrentes (concessões, dividendos, Refis,
precatórios), que não existem em série oficial aberta. Sem isso, o "estrutural" seria só o primário menos um
termo de ciclo, e enganaria. Proposta: ler a planilha da SPE numa fase futura.

## Referências
- Blanchard, O. J. (1990). Suggestions for a new set of fiscal indicators. OECD Economics Department Working
  Paper 79.
- Escolano, J. (2010). A practical guide to public debt dynamics, fiscal sustainability, and cyclical
  adjustment of budgetary aggregates. IMF Technical Notes and Manuals 10/02.
