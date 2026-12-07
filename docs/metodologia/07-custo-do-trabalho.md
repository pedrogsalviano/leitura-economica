# 07 — Custo unitário do trabalho e pressão salarial

Código: `analise/trabalho_fiscal.py` (`custo_do_trabalho`) · Saída: `data/analise/trabalho_fiscal.json`

## Medidas (trimestres-calendário da PNAD Contínua: trimestres móveis que terminam em mar, jun, set e dez)
| Medida | Conta | Fontes |
|---|---|---|
| Custo unitário do trabalho (CUT) nominal, 12m | massa de rendimento nominal habitual / PIB real | IBGE: SIDRA 6392 (v6288), 1621 |
| Produtividade do trabalho, 12m | PIB real / pessoas ocupadas | IBGE: SIDRA 1621, 6320 (v4090) |
| Rendimento médio nominal e real, 12m | — | IBGE: SIDRA 6390 (v5929, v5933) |
| **Inflação implícita pelos custos do trabalho** (cálculo proprietário) | rendimento nominal 12m − tendência da produtividade | idem |

Tudo em variação interanual porque as séries da PNAD não são dessazonalizadas.

A "inflação implícita pelos custos do trabalho" é o ritmo de preços que manteria estável a participação do
trabalho na renda: salários nominais crescendo acima da produtividade de tendência pressionam preços (ou
margens). É o equivalente do "Underlying unit labor costs (PCE-equiv.)" do econvitals, e se compara à meta.

**Tendência da produtividade** = média da produtividade em 12 meses desde 2013, **sem 2020T2–2021T4**. Na
pandemia a composição dos ocupados mudou (os informais de baixa renda perderam o emprego primeiro), gerando um
salto artificial de produtividade seguido de queda; o revisor cético pediu para retirar esse período.

## Leitura (05/12/2026, 3º tri/2026)
Rendimento nominal +8,1% em 12 meses, produtividade de tendência −0,45% a.a. → inflação implícita pelos custos
do trabalho **8,5%**, contra meta de 3,0%. A produtividade medida pela PNAD praticamente não cresce desde 2013
(recessão de 2015–16 e expansão do emprego informal), o que é consistente com a literatura sobre a estagnação
da produtividade no Brasil. Esse número é o mais sensível às escolhas: com a produtividade de tendência em +1%
a.a. ele cairia para ~7%.

## Limites
- PNAD mede rendimento habitual (inclui informais); não há série oficial aberta de salário médio de admissão do
  Novo CAGED em API, nem de custo total do trabalho (encargos).
- Não há núcleo de "serviços subjacentes" do BCB em série aberta (a lista de itens é publicada em boxes do
  Relatório de Inflação). Construí-lo exige os subitens do IPCA (SIDRA 7060 e 1419) com os pesos e a lista de
  itens do BCB — proposta para a próxima fase, não feito aqui.
