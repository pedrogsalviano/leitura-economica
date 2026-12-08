# Página Gente: Fase 1 (dados)

Data: 08/12/2026. Situação: concluída localmente. Nada foi commitado nem publicado; nenhum workflow e nenhum
arquivo do site foi alterado.

## Decisão posterior (Pedro, 08/12/2026): coleta única

Os dados da Gente ficam congelados na coleta de 08/12/2026. Não há coleta diária, a página não entra no
`coleta.yml` nem no monitor, e nada é baixado de forma recorrente. O gerador e o verificador continuam
existindo para uma atualização manual, quando você pedir. Consequências:
- a página mostra a data de cada dado e um aviso de que não se atualiza sozinha;
- os recortes da PNAD (trabalho, setor, vínculo, internet, renda) vão envelhecer; os do Censo valem até o
  próximo Censo;
- os itens abaixo sobre `coleta.yml`, regra de dado defasado e download mensal da malha deixam de valer;
- na publicação, `data/gente/` gerado nesta máquina é o que vai para o repositório (exceção à regra de não
  enviar `data/` local, que existe por causa da chave do FRED e não se aplica aqui).

## O que foi feito

| Peça | Arquivo | O que faz |
|---|---|---|
| Conector de tabelas do IBGE | `connectors/ibge_tabelas.py` | Lê uma tabela do SIDRA num período, com categorias; população dos municípios; regiões intermediárias; malha dos estados; ponto de cada município |
| Conector do contorno dos continentes | `connectors/natural_earth.py` | Natural Earth 1:110 milhões, versão fixa (v5.1.2). Exceção declarada: não é fonte oficial |
| Catálogo e gerador | `pipeline/gente.py` | Os 12 recortes, as contas de base, a repartição das pessoas desenhadas, as cidades e a gravação |
| Dados | `data/gente/*.json` | recortes (57 KB), cidades (89 KB), malha do Brasil (32 KB), mundo (76 KB) |
| Testes | `tests/test_gente.py` | 19 testes, sem rede |
| Verificador independente | `tests/verify_gente.py` | Confere todos os números na outra API do IBGE; não importa `/connectors` nem `/pipeline` |
| Esquema | `docs/04-esquema.md`, seção 10 | Formato dos JSON novos |
| Fontes | `docs/02-fontes.csv` | 17 linhas novas (16 do IBGE e a do Natural Earth, marcada como não oficial) |

Como rodar:
- gerar: `.venv\Scripts\python -m pipeline.gente` (21 chamadas ao IBGE, cerca de 20 segundos);
- testes: `.venv\Scripts\python -m pytest tests -q`;
- aceite: `.venv\Scripts\python tests\verify_gente.py`.

## Resultado da verificação

- **Testes:** 76 passaram, 1 pulado (o pulado já existia). Os 19 novos passam.
- **Verificador:** 339 de 339 conferências passaram, 0 avisos. Relatório em `docs/verificacao-gente.json`.
  Ele confere todos os valores, não uma amostra: 12 recortes, todas as partes, percentuais, pessoas
  desenhadas, os 657 municípios, as 133 regiões e a posição de 25 municípios.
- **Teste de sabotagem:** numa cópia dos dados plantei 7 erros, entre eles três do vídeo de referência
  (agro com 9%, base do setor trocada pela população, Manaus com 2,9 milhões). O verificador acusou os 7
  (9 conferências falharam) e saiu com código 1.

## Os números, como ficaram

Desenho: 200 mil habitantes por pessoa, 1.015 pessoas, sobre os 203.080.756 do Censo 2022.

| Recorte | Fonte e data | Base | Grupos (valor, % da base, pessoas desenhadas) |
|---|---|---|---|
| sexo | Censo 2022, 9514 | 203,1 mi | mulheres 104,5 mi (51,48%, 523); homens 98,5 mi (48,52%, 492) |
| idade | Censo 2022, 9514 | 203,1 mi | 0 a 14: 40,1 mi (19,76%, 200); 15 a 64: 140,8 mi (69,32%, 704); 65+: 22,2 mi (10,92%, 111) |
| cor | Censo 2022, 9605 | 203,1 mi | parda 45,34% (460); branca 43,46% (441); preta 10,17% (103); indígena 0,60% (6); amarela 0,42% (5); sem declaração 11 mil (0) |
| situacao | Censo 2022, 9923 | 203,1 mi | urbana 177,5 mi (87,41%, 887); rural 25,6 mi (12,59%, 128) |
| trabalho | PNADC 3º tri 2026, 4092 e 5918 | 213,7 mi | ocupados 103,6 mi (492); desocupados 5,6 mi (27); fora da força 66,5 mi (316); menores de 14: 38,0 mi (180) |
| setor | PNADC 3º tri 2026, 5434 | 103,6 mi de ocupados | comércio e serviços 72,18% (355); indústria e construção 20,09% (99); agropecuária 7,68% (38); mal definidas 40 mil (0) |
| vinculo | PNADC 3º tri 2026, 4097 | 103,6 mi de ocupados | privado com carteira 38,03%; conta própria 25,21%; privado sem carteira 13,25%; setor público 12,70%; doméstico 5,22%; empregador 4,34%; familiar 1,26% |
| renda | PNADC anual 2025, 7438 | (percentis) | P10 R$ 451; P50 R$ 1.490; P90 R$ 4.609; P99 R$ 15.214 |
| escolaridade | Censo 2022, 10061 | 133,1 mi com 25 anos ou mais | sem fundamental 35,24% (235); fundamental 14,02% (93); médio 32,34% (215); superior 18,39% (122); fora: menores de 25 (350) |
| internet | PNADC anual 2025, 6793 | 186,4 mi com 10 anos ou mais | usaram 90,51% (803); não usaram 9,49% (84); fora: menores de 10 (128) |
| religiao | Censo 2022, 9537 | 176,6 mi com 10 anos ou mais | católica 56,75% (501); evangélicas 26,85% (237); sem religião 9,28% (82); outras 4,01% (36); espírita 1,84% (16); umbanda e candomblé 1,05% (9); demais 0,22% (2); fora: menores de 10 (132) |

Apoio: estimativa de população de 2026 = 214.211.951; razão de dependência = 44,3 por 100; taxa de
participação = 62,2%; informalidade = 37,5%.

Cidades: 657 municípios com 50 mil habitantes ou mais, listados um a um; os outros 4.913 entram somados nas
133 regiões intermediárias, cada uma com até 8 pontos para espalhar o interior.

## O que o revisor cético encontrou

1. **Tabelas do IBGE que não fecham sozinhas.** Em cinco recortes a soma das categorias difere da base em
   1 (setor, vínculo, internet, em mil pessoas; religião e escolaridade, em pessoas). É arredondamento da
   própria fonte. Fica registrado em `diferenca_arredondamento` e a folga é declarada por recorte; fora
   dela a coleta rejeita.
2. **Cor ou raça:** as cinco categorias somam 11.119 a menos que a população. A diferença sai como grupo
   "sem declaração", marcado como derivado.
3. **Percentual da tabela de escolaridade.** A variável de percentual da 10061 é sobre 18 anos ou mais.
   Publicamos o percentual recalculado sobre 25 anos ou mais (35,24%, não 30,40%).
4. **Base de 10 anos ou mais.** População menos a base da religião dá 26.480.606 menores de 10 anos; a
   contagem por idade dá 26.454.300 (0,1% de diferença, porque a base vem do questionário da amostra). O
   gerador aceita até 1% e guarda os dois números.
5. **Código repetido.** Na tabela 9923 a categoria "Urbana" tem código 1, o mesmo do Brasil na dimensão de
   território. O conector separa as dimensões pelo cabeçalho, e há teste para isso.
6. **Indústria.** "Indústria de transformação" é subitem de "indústria geral" na 5434. Somar as duas
   contaria gente duas vezes; o grupo usa indústria geral mais construção.
7. **Duas populações.** A PNAD do 3º tri de 2026 tem 213,7 milhões; o Censo, 203,1. Como o desenho é na
   escala do Censo (decisão sua), nos recortes da PNAD as pessoas desenhadas seguem a proporção da pesquisa:
   492 pessoas para os ocupados são 48,5% das 1.015, e o rótulo mostra os 103,6 milhões da PNAD. A página
   precisa dizer isso na nota dessas seções.

## O que ficou de fora

- Site, protótipo e botão no topo (Fases 2 e 3).
- Workflows: `coleta.yml` ainda não chama `python -m pipeline.gente`. Entra na Fase 5.
- Regra de dado defasado em `site/assets/nucleo.js` e `pipeline/monitor.py`: os JSON já trazem
  `frequencia` e `max_atraso_dias` (decenal, anual, trimestral), mas as duas regras só mudam na Fase 3.
- Calendário de divulgação da PNAD para estes recortes: o horário está "a confirmar" no CSV de fontes.
- União conjugal e "Onde você está", por decisão sua.
- Sede municipal: a posição é o centro de área do município. Na amostra de 25, a diferença para o
  centroide do IBGE foi de no máximo 0,008 grau, mas em municípios muito grandes o centro fica longe da
  cidade. Trocar pela coordenada da sede exigiria outra fonte do IBGE (cadastro de localidades).

## Riscos

- **Licença das malhas e da API de localidades:** ainda não li o texto dos termos. Precisa ser lido antes
  de publicar (Fase 5), como foi feito com Anbima e B3.
- **Contorno dos continentes x contorno do IBGE:** o Natural Earth em 1:110 milhões é grosseiro e o litoral
  do Brasil não coincide com a malha do IBGE. No protótipo o Brasil do IBGE é desenhado por cima; se a
  diferença aparecer, a saída é usar a escala 1:50 milhões só para a América do Sul.
- **Unidade ainda em teste:** `UNIDADE = 200_000` e `CORTE_CIDADE = 50_000` são constantes em
  `pipeline/gente.py`. Se o protótipo mostrar que outra unidade é melhor, muda-se a constante e roda-se de
  novo; o verificador refaz a conta.
- **`data/gente` local:** foi gerado nesta máquina e está fora do git. Diferente do resto de `data/`, não
  depende da chave do FRED, mas a regra do projeto continua: quem grava em produção é a coleta do GitHub.
- **Download diário da malha municipal (3,6 MB):** é usado só para calcular os pontos. Em produção vale
  rodar essa parte uma vez por mês, o que se decide na Fase 5.
