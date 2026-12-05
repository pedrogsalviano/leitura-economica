# 02 — Catálogo de fontes

Companheiro de [`02-fontes.csv`](02-fontes.csv), que tem **uma linha por série** (128 linhas: 103 do
Brasil, 25 dos EUA). O CSV usa ponto e vírgula como separador e não tem acentos, para abrir sem
problemas no Excel em português.

Todos os testes foram feitos com chamadas reais em **05/12/2026 (sábado), entre 17h e 18h30 de
Brasília**, de uma única máquina. É uma fotografia: horários de publicação e atrasos precisam ser
medidos de novo em dias úteis (ver `03-horarios.md`, §5).

## 1. Placar dos testes

| Resultado | Séries | O que significa |
|---|---|---|
| OK | 116 | Endpoint respondeu e o valor foi lido. |
| Nome confirmado, valor não testado | 2 | SGS 24363 e 4649: constam no catálogo do BCB; a chamada de valor não foi feita. |
| Não testado | 2 | SGS 10842 e CPI do BLS: mesma API de vizinhos testados. |
| Parcial | 2 | Arquivo de índices da B3 (baixou, conteúdo não validado); CSV da ANP (link achado, não baixado). |
| Falhou | 5 | Tabelas do Novo CAGED no MTE (404); XLSX do GDPNow (404); arquivos planos e calendário do BLS (403); CSV sem chave do FRED (sem resposta). |
| Descontinuada | 1 | SGS 7 (Ibovespa), parada em 30/09/2019. |

Das 116 "OK", **18 têm o valor plausível mas o nome ainda não confirmado** numa fonte oficial de
metadados. Estão marcadas na coluna de observações. Nenhuma delas deve ir ao ar antes dessa confirmação.

## 2. Como ler cada coluna

| Coluna | Conteúdo |
|---|---|
| `codigo` | Código da série na fonte (ex.: `SGS 433`, `SIDRA 1737 / v63`). |
| `endpoint_testado` | URL exata da chamada feita. Para histórico desde 2013, ver os padrões da §3. |
| `horario_divulgacao_brt` | Horário de Brasília. "(a medir)" = horário conhecido só de regra geral, sem evidência nesta sessão. |
| `defasagem` | Tempo típico entre o fim do período de referência e a publicação. |
| `cors` | "sim (*)" = o servidor libera qualquer origem; "sim" = reflete a origem; "restrito" = só domínios próprios; "não" = sem cabeçalho. Irrelevante para a nossa arquitetura (o navegador só lê os nossos JSON), mas registrado como pedido. |
| `teste_2026-12-05` | Resultado e valor lido. |

## 3. Padrões de endpoint por fonte

| Fonte | Padrão para histórico desde 2013 | Pegadinhas verificadas |
|---|---|---|
| BCB — SGS | `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{código}/dados?formato=json&dataInicial=01/01/2013&dataFinal=dd/mm/aaaa` | Séries **diárias** aceitam no máximo 10 anos por consulta (erro 406): dividir em 2013–2022 e 2023–hoje. Série mensal desde 2013 voltou em 1,4 s. Uma chamada repetida devolveu HTTP 304 sem corpo. Data em `dd/mm/aaaa`, valor como texto. |
| BCB — Olinda (Focus, PTAX) | OData: `…/odata/{Recurso}?$filter=…&$orderby=Data desc&$format=json` | Sem filtro as consultas são lentas (até 4 s para uma linha). PTAX usa datas `MM-DD-AAAA`. |
| BCB — catálogo | `https://dadosabertos.bcb.gov.br/api/3/action/package_search?q=codigo_sgs:{código}` | Dá título, periodicidade, início e licença. Não cobre todos os códigos. |
| IBGE — SIDRA | `https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variáveis}/p/{períodos}/c{classificação}/{categorias}?formato=json` | A primeira linha do JSON é o cabeçalho. Períodos: `last 12`, `201301-202612` ou `all`. Há limite de células por consulta (a confirmar; dividir consultas grandes como a 7060). |
| IBGE — calendário | `https://servicodados.ibge.gov.br/api/v3/calendario/?qtd=…&de=MM-DD-AAAA` | Traz data e hora de cada divulgação. |
| Tesouro Transparente | CKAN: `…/ckan/api/3/action/package_show?id={conjunto}` e depois a URL do recurso | O nome do arquivo muda a cada mês (`seriehistoricaout26.xlsx`): nunca fixar a URL do arquivo. |
| Anbima | Arquivo diário `ms{aammdd}.txt`; ETTJ e IMA por POST com `Dt_Ref=dd/mm/aaaa&saida=csv` | Codificação Latin-1; decimal com vírgula. Não há `robots.txt` (404). Guarda só alguns dias no site aberto (a confirmar): o histórico desde 2013 **não** vem daqui. |
| B3 | `https://www.b3.com.br/pesquisapregao/download?filelist={PR|IR}{aammdd}.zip` | ZIP dentro de ZIP; o arquivo de preços tem ~115 MB por versão e sai em quatro versões no mesmo dia. |
| U.S. Treasury | XML/CSV por mês ou ano no `home.treasury.gov`; API `fiscaldata.treasury.gov` | A curva diária apareceu com um dia de atraso em relação ao esperado. |
| BLS | `https://api.bls.gov/publicAPI/v2/timeseries/data/{série}` | Sem chave: 25 consultas por dia, 10 anos por consulta. O site e os arquivos planos recusam clientes automáticos (403). |
| BEA | API com chave; ou `https://apps.bea.gov/national/Release/TXT/FlatFiles.zip` sem chave | O ZIP sem chave é publicado no mesmo segundo da divulgação. |
| FRED | `https://api.stlouisfed.org/fred/series/observations?series_id=…&api_key=…&file_type=json` | Só com chave. |

## 4. Licenças — o que sabemos e o que falta

| Fonte | Licença observada | Situação |
|---|---|---|
| BCB (SGS, Olinda) | Open Database License (ODbL), declarada no catálogo de dados abertos | Verificado. Exige atribuição e, para bases derivadas, a mesma licença. |
| Tesouro Nacional | ODbL, declarada no Tesouro Transparente | Verificado para Tesouro Direto e RTN. |
| IBGE | Uso livre com citação da fonte | **Não verificado**: confirmar o texto exato da política do IBGE. |
| Governo dos EUA (BEA, BLS, Treasury, Fed Board) | Domínio público | Conhecimento geral; não verificado página a página. |
| FRED (St. Louis Fed) | Termos de uso próprios; algumas séries pertencem a terceiros (ex.: S&P 500) | Ler os termos antes de usar; exigem um aviso de que o produto usa a API do FRED sem ser endossado. |
| NY Fed, Atlanta Fed, Cleveland Fed | Termos de uso de cada banco | Não verificado. |
| **Anbima** | Associação privada (não é órgão público) | **Risco**: os dados são abertos no site, mas a redistribuição pode ser restrita. Decisão D1. |
| **B3** | Empresa privada; política comercial de market data | **Risco**: arquivos de fechamento são públicos, mas a republicação pode exigir contrato. Decisão D1. |
| FGV (IGP-M, sondagens) | Proprietária | Usar só a variação do IGP-M que o BCB redistribui; sondagens ficam fora. |
| Fecomércio-SP (SGS 4393) | Privada, redistribuída pelo BCB | Decisão D4. |

## 5. Séries ainda sem código confirmado (trabalho da Fase 2)

- Núcleos EX3 e P55 e segmentos do BCB (serviços subjacentes, industriais, alimentação no domicílio):
  os códigos 27838, 27839, 28750, 28751, 27863 e 27864 respondem, mas não sei qual é qual.
- Saldo, admissões e desligamentos do Novo CAGED direto do MTE (endereço atual das tabelas).
- Fechamento do Ibovespa dentro do arquivo de índices da B3.
- Prazo médio, custo médio e composição da Dívida Pública Federal (recurso exato no Tesouro Transparente).
- Séries do FRED e da API do BEA (dependem das chaves).
- CPI e núcleo no BLS (mesma API já testada, série ainda não chamada).
- Histórico desde 2013 das curvas (ETTJ) — a Anbima aberta guarda poucos dias; alternativas: reconstruir
  a curva a partir do CSV do Tesouro Direto (desde 2004) ou dos arquivos históricos da B3.
