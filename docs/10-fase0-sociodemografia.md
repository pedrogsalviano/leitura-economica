# Página sociodemográfica: Fase 0 (pesquisa e sugestões)

Data: 08/12/2026. Situação: só pesquisa. Nenhum código do site, conector ou JSON de `data/` foi criado ou
alterado. Nada foi commitado nem publicado.

Arquivos desta fase:
- este documento;
- `docs/esbocos/10-pessoas-e-globo.html`: esboço estático do desenho das pessoas e do globo (item f).
  Ver com `.venv\Scripts\python tests\servidor_local.py` em
  http://localhost:8765/docs/esbocos/10-pessoas-e-globo.html

Todos os números abaixo foram consultados hoje na API do SIDRA (`apisidra.ibge.gov.br`), tabela por tabela.
Onde algo não foi conferido, está escrito.

## Resumo para decidir

1. **Nome**: recomendo **Gente** no botão, com o título "Gente: quem faz a economia" (item a).
2. **Erros do vídeo**: os percentuais dele estão quase todos próximos do oficial; o que está errado são as
   bases e os absolutos. O setor econômico aparece com o dobro de gente (213 milhões em vez de 103,6 milhões
   de ocupados), Manaus tem 2,06 milhões e não "quase 3", e os números de religião e estado civil não têm
   apoio no Censo (seção 1).
3. **Roteiro**: 10 seções principais e 3 opcionais (item c).
4. **Unidade**: recomendo 250 mil habitantes por pessoa desenhada (812 pessoas). Com 100 mil, no celular,
   as 2.031 pessoas viram textura (item d e esboço).
5. **Técnica**: canvas 2D com projeção própria, sem biblioteca externa (item e).
6. **"Onde você está"**: quatro réguas independentes (idade, renda por pessoa do domicílio, escolaridade,
   tamanho da cidade), calculadas no navegador com tabelas oficiais, sem enviar nada (item g).
7. As decisões que preciso de você estão listadas no fim.

## Decisões do Pedro (08/12/2026)

Estas decisões valem sobre as recomendações do resto do documento, que fica como registro da pesquisa.

1. **Nome:** Gente / People.
2. **Seções:** as 10 principais, mais internet e religião (12 no total). União conjugal fica fora.
3. **Unidade:** testar 200 mil por pessoa no protótipo (1.015 pessoas). Cidades menores que a unidade não
   ficam fora do mapa: entram como boneco menor, somadas por região geográfica intermediária, valendo os
   mesmos 200 mil. O protótipo mostra duas versões desse boneco (menor e em tinta fina).
4. **População do desenho:** Censo 2022.
5. **Globo:** Brasil em destaque, com o contorno dos continentes, sobre uma esfera cujas linhas de latitude
   e longitude são traços de caneta. O contorno dos continentes vem do Natural Earth (domínio público), que
   não é fonte oficial: é exceção declarada, só para desenho de fundo, nunca para dado.
6. **"Onde você está":** fora da primeira versão.
7. **Botão:** "Gente" no topo, visível também no celular.
8. **Técnica:** canvas 2D sem biblioteca externa (recomendação aceita com o "pode seguir").

## O que foi além do pedido

Antes de montar o plano, a pergunta do CLAUDE.md: o que um economista de banco central faria aqui?

- **Bases explícitas na tela.** O erro central do vídeo é de denominador. Na nossa página, quando a conta
  é sobre "pessoas de 14 anos ou mais" ou "ocupados", quem está fora da conta continua no mapa, apagado,
  com rótulo ("fora desta conta: 38,0 milhões de menores de 14 anos"). O leitor vê a base.
- **Razão de dependência.** Para cada 100 pessoas de 15 a 64 anos há 44,3 crianças e idosos
  ((40,1 + 22,2) / 140,8 milhões, Censo 2022). É o número que liga a seção de idade à previdência e ao
  bloco Fiscal do painel.
- **Taxa de participação, não "idade ativa".** Estar entre 15 e 64 anos não é trabalhar. Dos 175,7 milhões
  com 14 anos ou mais, 109,3 milhões estão na força de trabalho (62,2%, PNAD Contínua, 3º tri 2026).
- **Datas diferentes na mesma página.** Censo é de 2022 e só muda por volta de 2032; a PNAD Contínua muda
  todo trimestre. Cada seção mostra a sua data e a página não soma números de datas diferentes.
- **Posição não é geografia.** Nas seções de recorte, o lugar da pessoa no mapa é só arrumação. Só a seção
  final (cidades) diz onde as pessoas moram. Isso fica escrito na nota de cada seção.
- **Interior.** 43,1% dos brasileiros vivem em municípios com menos de 100 mil habitantes. Torres só nas
  cidades grandes escondem quase metade do país. O item d propõe como mostrar.

## 1. Os números do vídeo contra a fonte oficial

População de referência: Censo 2022 = 203.080.756 (SIDRA 9514). Estimativa do IBGE para 2026 = 214.211.951
(SIDRA 6579). O vídeo usa cerca de 213 milhões (soma de 109 + 104) com percentuais do Censo de 2022, isto é,
mistura duas datas sem dizer.

| Recorte | Vídeo | Oficial | Tabela | Veredito |
|---|---|---|---|---|
| Sexo | mulheres 51% (109 mi), homens 49% (104 mi) | mulheres 51,5% (104,5 mi), homens 48,5% (98,5 mi) | Censo 2022, 9514 | percentual certo; absolutos são de outra data |
| Religião | cristãos 183 mi; sem religião 10% (21 mi); afro, espírita e outras 4% (8,5 mi) | católica 56,7% (100,2 mi); evangélicas 26,9% (47,4 mi); sem religião 9,3% (16,4 mi); outras religiosidades 4,0% (7,1 mi); espírita 1,8% (3,3 mi); umbanda e candomblé 1,0% (1,8 mi) | Censo 2022, 9537 | errado: base é 10 anos ou mais (176,6 mi); católicos + evangélicos = 147,6 mi, não 183 |
| Idade | 0 a 14: 19% (40 mi); 15 a 64: 70% (149 mi); 65+: 11% (23 mi) | 19,8% (40,1 mi); 69,3% (140,8 mi); 10,9% (22,2 mi) | Censo 2022, 9514 | percentual certo; "15 a 64 é quem trabalha" está errado (ver força de trabalho) |
| Urbano x rural | 88% (187 mi) x 12% (25 mi) | 87,4% (177,5 mi) x 12,6% (25,6 mi) | Censo 2022, 9923 | arredondou para cima; absoluto urbano inflado |
| Setor econômico | agro 9% (19 mi); indústria 20% (42 mi); serviços 71% (151 mi) | agro 7,7% (8,0 mi); indústria com construção 20,1% (20,8 mi); comércio e serviços 72,2% (74,8 mi) | PNADC 3º tri 2026, 5434 | **errado: base é 103,6 mi de ocupados, não a população. Os absolutos dele são o dobro** |
| Internet | 86% online (183 mi); 14% offline (29 mi) | 90,5% usaram (168,7 mi); 9,5% não usaram (17,7 mi) | PNADC anual (TIC) 2025, 6793 | desatualizado e com base errada: a pesquisa cobre 10 anos ou mais |
| Estado civil | solteiros 38% (80 mi); casados 50% (106 mi); divorciados e viúvos 12% (25 mi) | viviam em união 51,3% (90,3 mi); não viviam 48,7% (85,8 mi). Das uniões: consensual 38,9%; civil e religioso 37,9%; só civil 20,5%; só religioso 2,6% | Censo 2022, 10183 e 10187 | errado: base é 10 anos ou mais (176,1 mi); "casado" mistura casamento e união |
| São Paulo | 11.451.245 | 11.451.999 | Censo 2022, 4714 | diverge em 754; parece ser o número da primeira divulgação do Censo (não conferi a origem) |
| Rio de Janeiro | 6,211 mi | 6.211.223 | 4714 | certo |
| Brasília | 2,8 mi | 2.817.381 | 4714 | certo |
| Fortaleza | 2,4 mi | 2.428.708 | 4714 | certo |
| Manaus | "quase 3 milhões" | 2.063.689 (estimativa 2026: 2.327.101) | 4714 e 6579 | **errado** |

Outras divergências:
- Ele diz que quem tem 65 anos ou mais "pode se aposentar" e que 15 a 64 "é ativamente econômico". Nenhuma
  das duas coisas é o que a faixa etária mede.
- "Cidade" no vídeo é município. São Paulo com 11,5 milhões é só o município; a região metropolitana é outra
  conta. A página deve dizer "município".
- Estado civil legal (solteiro, casado, divorciado, viúvo) do Censo 2022: **não encontrei tabela no SIDRA**.
  O que existe é estado conjugal (vive ou não em união) e natureza da união. Proponho usar esses dois e não
  mostrar estado civil legal enquanto não houver tabela oficial. A conferir de novo na Fase 1.

Como o setor fica certo, com todo mundo na conta (PNAD Contínua, 3º tri 2026, 213,7 milhões):

| Grupo | Milhões | Tabela |
|---|---|---|
| Ocupados | 103,6 | 4092 |
| Desocupados (procuram trabalho) | 5,6 | 4092 |
| Fora da força de trabalho (14 anos ou mais) | 66,5 | 4092 |
| Menores de 14 anos | 38,0 | 5918 |

## a) Nome da página

O site já tem o botão "Sobre" e a seção "Quem faz" no sobre.html, então nomes como "Quem somos" confundem.

| # | Português | Inglês | Comentário |
|---|---|---|---|
| 1 | **Gente** | **People** | curto, cabe no topo do celular, linguagem de conversa |
| 2 | Retrato do Brasil | Portrait of Brazil | claro, mas genérico e muito usado |
| 3 | O Brasil em pessoas | Brazil in people | descreve a mecânica do desenho |
| 4 | Quem faz a economia | Who makes the economy | liga direto ao painel; longo para botão |
| 5 | Leitura da população | Reading the population | combina com a marca; soa técnico |
| 6 | Quem são os brasileiros | Who Brazilians are | pergunta simples; longo |
| 7 | População | Population | neutro; não diz que é uma página diferente |

**Recomendação:** botão **Gente / People**; título da página "Gente: quem faz a economia" /
"People: who makes the economy"; no navegador, "Gente · Leitura Econômica". O botão fica curto, o título
explica por que um site de economia fala de população, e a marca continua sendo Leitura Econômica.

**Onde o botão entra.** Hoje o topo tem a marca à esquerda e, à direita, Sobre (só em tela larga), Escuro e
English. Proposta:
- link **Gente** em `.topo-acoes`, antes de "Sobre", visível também no celular (é a única outra página de
  conteúdo; "Sobre" continua só em tela larga e no menu);
- primeiro item do menu "Seções" no celular;
- nas três páginas existentes (index, sobre, status) e, na página nova, um link **Painel** de volta;
- arquivo `site/gente.html`, endereço `/gente.html`;
- opcional: uma chamada de uma linha no painel, perto de Trabalho e Renda ("Quem são essas pessoas? Veja em
  Gente").

## b) Inventário de dados

Todas as tabelas abaixo existem no SIDRA e tiveram os metadados lidos hoje. "Menor nível" é o menor recorte
geográfico que a tabela oferece. Na PNAD Contínua, "município" significa só capitais.

### Recortes do vídeo

| Recorte | Fonte e tabela | Variável e classificação | Referência | Atualiza | Menor nível | Base correta |
|---|---|---|---|---|---|---|
| População hoje | Estimativas de População, 6579 | v9324 | 2026 | anual (meio do ano) | município | população total |
| Sexo | Censo 2022, 9514 | v93; c2 | 2022 | decenal | município | população total |
| Idade | Censo 2022, 9514 | v93; c287 (idade simples e faixas) | 2022 | decenal | município | população total |
| Religião | Censo 2022, 9537 | v140; c133 (10 categorias) | 2022 | decenal | município | 10 anos ou mais |
| Urbano x rural | Censo 2022, 9923 | v93; c1 | 2022 | decenal | município | população total |
| Setor econômico | PNADC trimestral, 5434 | v4090 (mil pessoas), v4108 (%); c888 (12 grupamentos) | 3º tri 2026 | trimestral | UF | ocupados |
| Força de trabalho | PNADC trimestral, 4092 e 5918 | v1641; c629 / v606; c58 | 3º tri 2026 | trimestral | UF e capitais | 14 anos ou mais, mais os menores de 14 |
| Internet | PNADC anual (TIC), 6793 | v140, v10648; c422 | 2025 | anual | grande região | 10 anos ou mais |
| União conjugal | Censo 2022, 10183 e 10187 | v140; c464 / v693; c1598 | 2022 | decenal | município | 10 anos ou mais |
| Cidades | Censo 2022, 4714 | v93, por município | 2022 | decenal | município | população total |

### Recortes novos sugeridos

| Recorte | Fonte e tabela | Número de hoje | Base correta | Menor nível | Recomendo? |
|---|---|---|---|---|---|
| Cor ou raça | Censo 2022, 9605 (v93; c86) | parda 45,3%; branca 43,5%; preta 10,2%; indígena 0,6%; amarela 0,4% | população total | município | sim |
| Escolaridade | Censo 2022, 10061 (v2667; c1568; 25 anos ou mais) | sem instrução ou fundamental incompleto 35,2%; fundamental completo 14,0%; médio completo 32,3%; superior completo 18,4% | 25 anos ou mais (133,1 mi) | município | sim |
| Vínculo de trabalho | PNADC trimestral, 4097 (v4090; c11913) e 8529 | com carteira no setor privado 39,4 mi; conta própria 26,1 mi; sem carteira 13,7 mi; setor público 13,2 mi; domésticos 5,4 mi; empregadores 4,5 mi. Informalidade 37,5% | ocupados | UF | sim, junto com setor |
| Renda por pessoa do domicílio | PNADC anual, 7438 (v10769; c1019) | metade vive com até R$ 1.490 por pessoa; os 10% de cima começam em R$ 4.609; o 1% em R$ 15.214 (2025) | população total | UF | sim |
| Desigualdade | PNADC anual, 7435 (Gini) | não consultado hoje | população total | UF | como número de apoio |
| Moradia | PNADC anual, 6821 (v10117; c63) | casa própria quitada 61,0%; alugada 22,9%; cedida 8,7%; própria ainda pagando 7,2% (2025) | moradores | UF e capitais | segunda leva |
| Programas sociais | PNADC anual, 7457 (v9784; c1035) | 22,7% dos domicílios recebem algum; Bolsa Família 17,2%; BPC 5,3% (2025) | **domicílios**, não pessoas | UF | segunda leva |
| Tipo de domicílio | Censo 2022, 9879 (v800; c460) | nuclear 64,1%; unipessoal 18,9%; estendida 15,4%; composta 1,5% | **domicílios** | município | segunda leva |
| Migração | Censo 2022, 10158 | não consultado hoje | quem mora há menos de 10 anos no município | município | cortaria na v1 |
| Saneamento | Censo 2022 e PNADC anual (6731 para água) | tabela do Censo a localizar | domicílios ou moradores | município | cortaria na v1 |
| Aposentadoria e pensão | PNADC anual, rendimento de todas as fontes | **tabela a localizar na Fase 1** | pessoas com rendimento | UF | só se a tabela existir por pessoa |
| Pirâmide no tempo | Projeções da População, 7358 | o SIDRA tem a revisão 2018; a revisão mais nova pode estar só em arquivo | população total | UF | cortaria na v1 |

Um cuidado que apareceu na conferência: a tabela 10061 devolve o percentual "do total geral" sobre 18 anos
ou mais. Para a faixa de 25 anos ou mais os percentuais precisam ser recalculados sobre 133,1 milhões (é o
que está na tabela acima). É o mesmo tipo de erro do vídeo, e o verificador precisa pegar.

**Por que cortaria três na v1.** Migração e saneamento pedem uma história própria e não se ligam ao painel
atual. A pirâmide no tempo depende das projeções, cuja revisão mais recente pode não estar no SIDRA, e
exigiria um conector de arquivo. Programas sociais e tipo de domicílio têm base em domicílios: mostrar com
pessoas desenhadas exigiria trocar a unidade no meio da página.

### Endereços

Padrão do SIDRA: `https://apisidra.ibge.gov.br/values/t/{tabela}/n{nível}/{territórios}/v/{variáveis}/p/{período}/c{classificação}/{categorias}?formato=json`

- Sexo: `/t/9514/n1/all/v/93/p/2022/c2/all/c287/100362/c286/113635`
- Idade: `/t/9514/n1/all/v/93/p/2022/c2/6794/c287/all/c286/113635`
- Urbano x rural: `/t/9923/n1/all/v/93,1000093/p/2022/c1/all`
- Religião: `/t/9537/n1/all/v/140/p/2022/c133/all/c2/6794/c58/95253`
- Cor ou raça: `/t/9605/n1/all/v/93,1000093/p/2022/c86/all`
- União: `/t/10183/n1/all/v/140/p/2022/c464/all/c2/6794/c58/95253/c133/95278`
- Natureza da união: `/t/10187/n1/all/v/693,1000693/p/2022/c1598/all/c2/6794/c58/95253/c133/95278`
- Escolaridade: `/t/10061/n1/all/v/2667/p/2022/c1568/all/c58/108866/c2/6794/c86/95251`
- Municípios: `/t/4714/n6/all/v/93/p/2022` (5.570 linhas, cerca de 1 MB)
- Estimativa: `/t/6579/n1/all/v/9324/p/last 1`
- Força de trabalho: `/t/4092/n1/all/v/1641/p/last 1/c629/all`
- Faixas de idade da PNADC: `/t/5918/n1/all/v/606/p/last 1/c58/all`
- Setor: `/t/5434/n1/all/v/4090,4108/p/last 1/c888/all`
- Vínculo: `/t/4097/n1/all/v/4090/p/last 1/c11913/all`
- Informalidade: `/t/8529/n1/all/v/all/p/last 1`
- Internet: `/t/6793/n1/all/v/140,10648/p/last 1/c1/6795/c2/6794/c422/all`
- Percentis de renda: `/t/7438/n1/all/v/10769/p/last 1/c1019/all`
- Moradia: `/t/6821/n1/all/v/10117/p/last 1/c63/all`
- Programas sociais: `/t/7457/n1/all/v/9784/p/last 1/c1035/all`
- Tipo de domicílio: `/t/9879/n1/all/v/800,1000800/p/2022/c460/all/c68/9902/c11561/100679/c12237/104570/c11562/72593`

Metadados (para o verificador independente): `https://servicodados.ibge.gov.br/api/v3/agregados/{tabela}/metadados`

Contorno do Brasil (API de malhas do IBGE):
`https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/json&qualidade=minima&intrarregiao=UF`
- estados em TopoJSON, qualidade mínima: 31 KB;
- estados em GeoJSON: 98 KB;
- municípios em GeoJSON: 3,6 MB. Não vai para o site: o conector calcula o ponto de cada município e grava
  só as coordenadas.

O conector `connectors/ibge_sidra.py` de hoje só lê séries no tempo para o Brasil (`n1`). Os recortes do
Censo são tabelas de um período com várias categorias e, no caso das cidades, por município. Precisa de um
modo novo (ou de um conector `ibge_censo.py`), e o esquema dos JSON (docs/04-esquema.md) ganha um formato de
"tabela de categorias". Isso é trabalho da Fase 1.

## c) Roteiro

A ordem vai de quem somos para como vivemos e termina onde moramos. Os números são os de hoje; na página
saem do JSON.

| # | Pergunta de abertura | Números que respondem | Fonte | Liga ao painel |
|---|---|---|---|---|
| 1 | Quantos somos? | 203,1 milhões contados em 2022; 214,2 milhões estimados em 2026; cada pessoa desenhada vale 250 mil | Censo 9514; Estimativas 6579 | abertura |
| 2 | Quantas são mulheres? | 51,5% mulheres, 48,5% homens; 6,0 milhões de mulheres a mais | Censo 9514 | Trabalho (participação por sexo) |
| 3 | Somos um país jovem? | 19,8% têm até 14 anos; 10,9% têm 65 ou mais; 44 dependentes para cada 100 em idade de trabalhar | Censo 9514 | Fiscal (previdência) |
| 4 | Como os brasileiros se declaram? | parda 45,3%; branca 43,5%; preta 10,2% | Censo 9605 | Renda |
| 5 | Cidade ou campo? | 87,4% em área urbana; 25,6 milhões no campo | Censo 9923 | Atividade (agro) |
| 6 | Quem trabalha? | 103,6 milhões ocupados; 5,6 milhões procurando; 66,5 milhões fora da força de trabalho; 38,0 milhões com menos de 14 anos | PNADC 4092 e 5918 | Trabalho (taxa de desocupação) |
| 7 | Em que trabalham? | serviços e comércio 72,2%; indústria e construção 20,1%; agro 7,7%; 37,5% na informalidade | PNADC 5434 e 8529 | Trabalho e PIB por setor |
| 8 | Com quanto vivem? | metade vive com até R$ 1.490 por pessoa; os 10% de cima começam em R$ 4.609 | PNADC anual 7438 | Renda e Inflação (poder de compra) |
| 9 | Até onde estudaram? | 35,2% não completaram o fundamental; 18,4% têm superior (25 anos ou mais) | Censo 10061 | Renda |
| 10 | Onde moram? | 319 municípios com 100 mil ou mais reúnem 56,9% da população; São Paulo 11,5 milhões | Censo 4714 | fecho |

Opcionais, vindas do vídeo e menos ligadas à economia. Entram se você quiser, entre a 9 e a 10:

| # | Pergunta | Números | Fonte |
|---|---|---|---|
| A | Quem está na internet? | 90,5% usaram nos últimos três meses; 17,7 milhões não (10 anos ou mais) | PNADC anual 6793 |
| B | Quem vive junto? | 51,3% vivem em união; 38,9% das uniões são consensuais (10 anos ou mais) | Censo 10183 e 10187 |
| C | Qual a religião? | católica 56,7%; evangélicas 26,9%; sem religião 9,3% (10 anos ou mais) | Censo 9537 |

Movimento entre seções (para a Fase 2): da 5 para a 6, as crianças saem para o lado e ficam apagadas
("fora desta conta"); da 6 para a 7, só os ocupados se reorganizam e os demais esperam apagados. É aí que
a correção do erro do vídeo vira imagem. Da 9 para a 10, todos voltam ao lugar onde moram e se empilham.

Depois da seção 10 entra o bloco "Onde você está" (item g) e, no fim, uma tabela com todos os números e
fontes.

## d) Unidade e arredondamento

**Quanto vale cada pessoa.** Testei duas escalas no esboço:

| Unidade | Pessoas desenhadas (Censo 2022) | Espaço por pessoa num mapa de 340 px (celular) | Leitura |
|---|---|---|---|
| 100 mil | 2.031 | cerca de 4,5 px | vira hachura; não se vê que são pessoas |
| 200 mil | 1.015 | cerca de 6 px | não desenhado; intermediário |
| 250 mil | 812 | cerca de 7 px | dá para ver cabeça e pernas |

**Recomendação: 250 mil por pessoa, a mesma unidade em todas as telas.** O argumento do 100 mil é ser o
número do vídeo e um número redondo; o problema é que no celular o desenho deixa de ser de gente. Uma
unidade só para todas as telas evita a frase "cada pessoa vale X" mudar conforme o aparelho. O protótipo da
Fase 2 deve testar 200 mil num celular de verdade antes de fechar.

Com 250 mil, os grupos pequenos ainda aparecem: indígenas (1,23 mi) = 5 pessoas; amarela (0,85 mi) = 3;
umbanda e candomblé (1,85 mi) = 7; desocupados (5,6 mi) = 22.

**Arredondamento.**
- Método dos maiores restos: cada grupo recebe a parte inteira de (pessoas / unidade) e as unidades que
  sobram vão para os maiores restos. Assim a soma dos grupos é sempre igual ao total desenhado.
  Exemplo: homens 394,1 e mulheres 418,2 viram 394 e 418 = 812.
- Grupo com gente mas menos de meia unidade nunca some: ganha uma pessoa em contorno tracejado, fora da
  soma, com o rótulo "menos de 250 mil" e o número real.
- O rótulo sempre mostra o número exato da fonte. O desenho ilustra; o número é o dado.

**Quando a base muda.** Religião e união são sobre 10 anos ou mais; escolaridade, 25 ou mais; setor, só
ocupados. Quem está fora da base fica no mapa, apagado (cor `--faint`), num canto, com rótulo. O total
desenhado não muda no meio da página.

**Duas datas.** O total desenhado precisa de uma população só. Recomendo fixar no Censo 2022 (812 pessoas),
que é a única contagem completa, e nas seções da PNAD Contínua aplicar as proporções da pesquisa a esse
total, com o rótulo mostrando o número e a data da PNAD. A nota da seção diz isso. A alternativa é desenhar
na escala da estimativa de 2026 (857 pessoas); fica mais "de hoje", mas apoia todo o desenho numa estimativa.

**Cidades e interior.** Com 250 mil por pessoa, só 116 municípios têm ao menos uma unidade, e eles somam
41,9% da população. Proposta:
1. distribuir as 812 pessoas pelas 133 regiões geográficas intermediárias do IBGE, por maiores restos;
2. dentro de cada região, os municípios com uma unidade ou mais ganham torre;
3. as pessoas que sobram na região ficam no chão, espalhadas dentro dela ("o interior").

Assim a soma fecha e o interior aparece. A lista de município por região vem da API de localidades do IBGE.

## e) Opções técnicas para o globo e a animação

| | A. Canvas 2D, projeção própria | B. WebGL sem biblioteca | C. Biblioteca externa |
|---|---|---|---|
| O que é | um `<canvas>`; projeção ortográfica escrita à mão (poucas linhas); pessoas desenhadas como traços | shaders próprios; pessoas como pontos ou quadrados com textura | three.js com globo, ou d3-geo para a projeção |
| Peso | cerca de 15 KB de JS, mais 31 KB do contorno e os JSON | parecido, com mais código | three.js: mais de 150 KB comprimido; d3-geo: cerca de 15 KB |
| Celular | 812 a 2.031 traços por quadro é leve | sobra desempenho | three.js pesa na carga inicial |
| Estilo Traço | traço de caneta é natural no canvas; cores lidas das variáveis CSS como em `graficos.js` | linha fina com ponta redonda é difícil em WebGL | o visual padrão de globo 3D briga com o caderno de engenharia |
| Download PNG | direto, em papel branco, como os gráficos atuais | precisa de cuidado extra | depende da biblioteca |
| Regra do site | cumpre (sem biblioteca) | cumpre | quebra |
| Esforço | médio | alto | baixo para o globo, médio para deixar com a cara do site |

**Recomendação: A.** As contas da projeção ortográfica são simples, e nela uma torre é só o mesmo ponto
multiplicado por (1 + altura / raio), o que dá o efeito 3D sem motor 3D. A parte difícil de um globo feito
à mão é recortar polígonos no horizonte; evitamos limitando o giro para o Brasil nunca sair da face visível.
Se na Fase 2 a projeção der mais trabalho que o previsto, o plano B é d3-geo (pequeno, só a matemática), e
a decisão volta para você.

Como funciona a rolagem:
- o canvas fica preso na tela (`position: sticky`) e os textos passam ao lado (em tela larga) ou por baixo
  (no celular);
- cada bloco de texto que entra na tela dispara a transição para o estado daquela seção
  (`IntersectionObserver`, como o resto do site);
- transição de cerca de 1 segundo, com as pessoas saindo em ordem; depois de arrumadas, nada se mexe
  sozinho (regra do Traço);
- arrastar na horizontal gira o globo dentro de um limite; a rolagem vertical nunca é sequestrada
  (`touch-action: pan-y`); setas do teclado também giram.

Acessibilidade:
- com `prefers-reduced-motion`, cada seção aparece já arrumada, sem transição;
- o canvas é decorativo para leitor de tela (`aria-hidden`); cada seção tem o texto e uma tabela HTML de
  verdade com os mesmos números, marcados por `oficial()`;
- contraste AA nas cores de grupo nos dois temas; grupo nunca é diferenciado só por cor: o rótulo fica
  sobre a área do grupo.

**O que aparece no globo além do Brasil.** A malha do IBGE só tem o Brasil. Duas opções:
1. só o Brasil e as linhas de latitude e longitude (recomendo: tudo oficial, e combina com o traço);
2. os continentes de fundo, vindos do Natural Earth (domínio público). É desenho de fundo, não dado, mas
   não é fonte oficial. Decisão sua.

## f) Como desenhar as pessoas e o globo

Esboço: `docs/esbocos/10-pessoas-e-globo.html` (estático, feito com o contorno oficial do IBGE e os números
do Censo; as posições das torres usam um ponto médio aproximado).

- **A pessoa é um traço só.** A caneta sobe por uma perna, dá um laço para a cabeça e desce pela outra. O
  laço é o mesmo que já marca os pontos nos gráficos do site, então a pessoa nasce do vocabulário do Traço
  em vez de ser um pictograma importado.
- **Tamanhos:** adulto e criança (0 a 14 anos, menor). No mapa a pessoa tem de 7 a 14 px e vira dois riscos
  e um círculo.
- **Cor é o grupo**, na ordem das séries: tinta, ocre, petróleo, grafite. Nada de rosa e azul nem saia e
  calça: mulheres e homens se distinguem pela cor e pelo rótulo.
- **Vermelho não é grupo.** É o lápis do revisor: o risco que separa dois grupos e, no bloco "Onde você
  está", a pessoa que é você.
- **O globo** é a esfera de linhas finas (`--grid2`), com o contorno do Brasil e dos estados em tinta fina.
  Sem textura de satélite, sem sombra, sem bandeira pintada no território.
- **As torres** são as pessoas empilhadas para fora da esfera, com um laço vermelho no topo das cinco
  maiores e o rótulo ao lado.

O que o esboço mostrou de problema, para resolver na Fase 2:
- com 100 mil por pessoa as figuras se fundem numa hachura (compare as duas molduras);
- no Sudeste as torres se sobrepõem e os rótulos encostam uns nos outros; precisa de inclinação do globo e
  de regra de rótulos;
- as torres só mostram 56,9% do país (item d).

## g) "Onde você está"

A ideia: a pessoa informa 3 ou 4 dados e vê onde fica entre os brasileiros.

A limitação que define o desenho: o site é estático e só tem tabelas agregadas. O IBGE publica cada
característica separada e alguns cruzamentos, mas não a tabela "idade x renda x escolaridade x cidade".
Três caminhos:

**G1. Quatro réguas independentes (recomendo para a v1).** Cada resposta é comparada com a sua própria
distribuição oficial. As frases da coluna "O que vê" são exemplos de formato; os números dentro delas são
ilustrativos, não calculados (o mesmo vale para o exemplo do G2).

| A pessoa informa | O que vê | Tabela | Precisão |
|---|---|---|---|
| Idade | "63% dos brasileiros são mais novos que você" | Censo 9514 (idade ano a ano) | exata |
| Renda do domicílio e número de moradores | "sua renda por pessoa fica acima da de cerca de 70% dos brasileiros" | PNADC anual 7438 (12 pontos de corte, de P5 a P99) | por faixa; dentro da faixa é interpolação e a tela diz "cerca de" |
| Escolaridade | "18,4% dos adultos têm o seu nível ou mais" | Censo 10061 (25 anos ou mais) | exata, 4 níveis |
| Município | "sua cidade tem 120 mil habitantes; 54% dos brasileiros moram em cidades maiores" | Censo 4714 | exata |

No desenho: a multidão se ordena pela régua escolhida, quem está "atrás" fica em tinta, quem está "à frente"
fica apagado, e uma pessoa em vermelho é você. Trocar de régua reordena a multidão.

**G2. "Gente como você".** Usa os cruzamentos que o IBGE publica: sexo x idade x cor (Censo 9606) e
escolaridade x idade x sexo x cor (Censo 10061). Resultado do tipo "são 4,1 milhões de mulheres pardas de
30 a 34 anos: 16 pessoas no desenho; entre elas, 21% têm superior". Fica limitado aos cruzamentos
existentes. Boa segunda etapa.

**G3. Microdados.** O pipeline leria os microdados públicos da PNAD Contínua anual e gravaria um cubo
pequeno (sexo x faixa de idade x escolaridade x décimo de renda x região). Aí dá para dizer "0,8% dos
brasileiros têm o seu perfil". É cálculo proprietário, com erro amostral nas células pequenas (seria
preciso esconder as de pouca amostra) e um download pesado na coleta. Deixaria para depois.

Como operacionalizar o G1:
- os números vêm dos mesmos JSON da página, lidos uma vez;
- a conta é feita no navegador; nada é enviado nem gravado, e a tela diz isso;
- renda por pessoa precisa de explicação: a página soma a renda de todos do domicílio e divide pelo número
  de moradores (dois campos);
- sexo e cor não entram como régua, porque não têm ordem; entram só no G2;
- os campos têm rótulo, funcionam por teclado e o resultado sai também em texto.

## h) Verificação

No padrão do `tests/verify_sources.py`: um script que não importa `/connectors` nem `/pipeline`.

1. **Valor por valor.** Cada número do JSON guarda tabela, variável, categorias, período e nível. O
   verificador monta o endereço de novo, busca no IBGE e compara. Contagens do Censo: igualdade exata.
   PNAD: igualdade com o arredondamento publicado.
2. **Caminho independente.** O conector usa `apisidra.ibge.gov.br`; o verificador usa
   `servicodados.ibge.gov.br/api/v3/agregados`, a outra API oficial do IBGE para as mesmas tabelas.
3. **Derivados recalculados.** Faixas de idade somadas, indústria com construção, percentuais com base
   própria: o verificador refaz a conta a partir dos valores brutos e compara. No JSON esses números saem
   marcados como cálculo proprietário, com a fórmula.
4. **Teste de base.** Para cada recorte, a soma dos grupos tem de ser igual à base declarada (população
   total, 10 anos ou mais, 14 anos ou mais, 25 anos ou mais, ocupados). É o teste que pegaria o erro do
   vídeo e o da tabela 10061.
5. **Desenho.** O número de pessoas por grupo é recalculado pelos maiores restos e a soma tem de dar o
   total desenhado.
6. **Tela.** Todo número visível sai de `oficial()` e o modo `--tela` compara a tela com a fonte, como na
   Fase 4.
7. **Revisor cético.** Na Fase 4, conferência manual de cada seção contra a página do SIDRA, com registro
   em docs/.

## i) Riscos e o que fica de fora

Riscos:
- **Censo é decenal.** Os números de 2022 ficam até o próximo Censo. A página precisa mostrar a data sem
  parecer defasada, e a regra de "dado defasado" (em `nucleo.js` e `pipeline/monitor.py`, mudar as duas
  juntas) precisa de uma classe para dado decenal e anual.
- **Revisões.** Números do Censo podem ser revistos (o de São Paulo no vídeo, 11.451.245, difere do que o
  SIDRA mostra hoje, 11.451.999). A coleta diária pega revisões; o verificador avisa.
- **Datas misturadas.** Censo 2022, PNAD trimestral de 2026 e PNAD anual de 2025 na mesma página. Mitigado
  com data em cada seção e sem somar entre fontes.
- **Tabelas a localizar.** Estado civil legal, aposentadoria por pessoa, saneamento do Censo e a revisão
  mais nova das projeções não foram achados no SIDRA hoje.
- **Licença.** O site já usa dados do IBGE com citação da fonte. Para as malhas e a API de localidades,
  ler os termos na Fase 1 antes de publicar, como foi feito com Anbima e B3. Natural Earth só se você
  aprovar.
- **Temas sensíveis.** Cor ou raça, religião e sexo: usar exatamente os nomes das categorias do IBGE, sem
  reagrupar de um jeito que esconda grupos, e explicar que são autodeclarados.
- **Desempenho e rolagem.** Celulares fracos e rolagem com canvas preso podem travar. Por isso a Fase 2 é
  um protótipo com duas ou três seções antes de construir o resto.
- **Sobreposição das torres** no Sudeste e rótulos encostados, como o esboço já mostrou.
- **Operação.** `data/` gerado localmente não vai para o GitHub; os JSON novos entram pela coleta do
  GitHub na Fase 5.

Fora desta fase: código da página, conectores, JSON em `data/`, mudança no topo do site, animação das
pessoas andando, commit e publicação.

## Decisões que preciso de você

1. **Nome:** Gente / People, com o título "Gente: quem faz a economia"? Ou outro da lista?
2. **Seções:** as 10 principais como estão? Entram as opcionais A (internet), B (união) e C (religião)?
3. **Unidade:** 250 mil por pessoa (recomendado), 100 mil como no vídeo, ou testar 200 mil no protótipo?
4. **População do desenho:** Censo 2022 (recomendado) ou estimativa de 2026?
5. **Técnica:** canvas 2D sem biblioteca (recomendado)?
6. **Globo:** só o Brasil e as linhas (recomendado) ou continentes do Natural Earth ao fundo?
7. **"Onde você está":** G1 com as quatro réguas na v1 (recomendado)? G2 depois?
8. **Estado civil:** aceitar "vive em união" e natureza da união no lugar de solteiro, casado e divorciado,
   se a tabela oficial não existir?
9. **Botão:** "Gente" visível no topo também no celular, antes de "Sobre"?
