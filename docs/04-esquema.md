# 04 — Esquema dos JSON publicados

Tudo o que o site lê está em `/data`. O site nunca chama uma API oficial; só lê estes arquivos.
Versão do esquema: `1.0` (campo `esquema` em todo arquivo). Datas no formato ISO `AAAA-MM-DD`;
horários em ISO 8601 com fuso. Números com ponto decimal.

## 1. Mapa dos arquivos

| Arquivo | Para quê | Tamanho típico |
|---|---|---|
| `data/latest.json` | Faixa de indicadores: último valor de 12 séries. É o arquivo leve que a home carrega primeiro. | ~6 KB |
| `data/secoes/<seção>.json` | Todas as séries de uma seção, com histórico, para tabelas e gráficos. Seções: `atividade`, `trabalho`, `inflacao`, `juros`, `credito`, `fiscal`, `externo`, `expectativas`, `mercados`, `eua`. | 30 KB a 1,7 MB |
| `data/series/<id>.json` | Uma série. É a unidade de verdade: os arquivos de seção são montados a partir destes. | 2 a 150 KB |
| `data/curvas/br_di_b3.json` | Curva de DI futuro (taxa de ajuste por vencimento) dos últimos 260 pregões. Não é série temporal. | cresce ~3 KB por dia |
| `data/calendario.json` | Próximas divulgações ligadas às séries do catálogo. | ~5 KB |
| `data/status.json` | Diário da última coleta: situação de cada série. | ~40 KB |
| `data/verificacao.json` | Resultado da última verificação externa (30 valores conferidos na fonte). | ~8 KB |
| `data/_alertas.json` | Alertas da última coleta. Uso interno do workflow (não vai para o site). | — |

## 2. Série (`data/series/<id>.json`)

```json
{
 "esquema": "1.0",
 "id": "br.ipca.12m",
 "nome": "IPCA - acumulado em 12 meses",
 "pais": "BR",
 "secao": "inflacao",
 "unidade": "%",
 "frequencia": "mensal",
 "fonte": "IBGE (SIDRA)",
 "codigo": "SIDRA 1737 / v2265",
 "url": "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2265/p/all?formato=json",
 "licenca": "IBGE: uso livre com citacao da fonte",
 "verificacao_nome": "sidra",
 "derivada": false,
 "data_referencia": "2026-10-01",
 "ultimo_valor": 4.63,
 "valor_anterior": 4.58,
 "coletado_em": "2026-12-05T21:15:06+00:00",
 "atualizado_em": "2026-12-05T21:08:17+00:00",
 "proxima_divulgacao": "2026-12-11T09:00:00-03:00",
 "n_observacoes": 166,
 "observacoes": [
  ["2013-01-01", 6.15],
  ["2013-02-01", 6.31]
 ]
}
```

| Campo | Significado |
|---|---|
| `id` | Identificador estável: `<país>.<tema>.<variante>`. Nunca muda depois de publicado. |
| `fonte`, `codigo`, `url`, `licenca` | Rastreabilidade: quem publica, o código da série lá, o endereço consultado e a licença. Nenhuma série é gravada sem esses quatro. Em séries derivadas `url` é nulo e `codigo` descreve a conta. |
| `verificacao_nome` | Como o nome do código foi confirmado: `catalogo_bcb`, `sidra`, `arquivo_oficial`, `derivada` ou `pendente`. **`pendente` não deve aparecer no site sem aviso.** |
| `derivada` | `true` quando é cálculo proprietário sobre séries oficiais (ex.: acumulado em 12 meses de um núcleo). |
| `frequencia` | `diaria`, `semanal`, `mensal` ou `trimestral`. |
| `data_referencia` | Período a que o último valor se refere — **não** a data da coleta. Mensal: dia 1 do mês. Trimestral: dia 1 do primeiro mês do trimestre. Trimestre móvel da PNAD: dia 1 do mês final. Focus: data da pesquisa. |
| `ultimo_valor`, `valor_anterior` | Os dois últimos valores, para o site não precisar percorrer a lista. |
| `coletado_em` | Momento (UTC) da última coleta em que a série foi conferida com sucesso. |
| `atualizado_em` | Momento (UTC) da última coleta em que algum valor mudou. |
| `proxima_divulgacao` | Próxima data oficial de divulgação, quando há calendário para a série (IBGE, BEA, Focus); senão `null`. |
| `historico` | Só aparece em séries que não têm histórico desde 2013 na fonte, explicando o porquê. |
| `substituta` | Só em `catalogo.json`: série mostrada no lugar desta enquanto tiver dado mais novo (vértice de 10 anos da Anbima em branco → 9,5 anos). |
| `pausa_anual` | Só em `catalogo.json`: a fonte interrompe a série todo fim de ano. Traz `inicio` e `fim` (MM-DD) e `referencia`, a série da mesma pesquisa que precisa estar em dia para a pausa valer. Hoje só `br.focus.selic.ano0` (após o último Copom do ano, até 15/01). |
| `observacoes` | Lista `[data, valor]` em ordem crescente, sem datas repetidas. |

### Séries sem histórico desde 2013 (limite da fonte, verificado)

| Série | Motivo |
|---|---|
| `br.ettj.*` (curva Anbima) | O site aberto da Anbima só guarda cerca de 5 dias úteis. A série cresce um dia por coleta. |
| `br.ibovespa` | Os arquivos da B3 existem para cerca de um ano para trás; a primeira carga busca 45 dias. |
| `curvas/br_di_b3.json` | Um pregão por coleta; o arquivo de preços tem 10 MB por dia. |
| `br.tesouro_direto.ntnf_2031` e `ntnf_2037` | Títulos ofertados só a partir de fev/2020 e fev/2026. |
| `us.gdpnow` e demais séries do FRED | Só entram quando a chave `FRED_API_KEY` estiver configurada. |

## 3. Faixa de indicadores (`data/latest.json`)

```json
{
 "esquema": "1.0",
 "gerado_em": "2026-12-06T01:15:08+00:00",
 "indicadores": [
  {"rotulo": "IPCA 12 meses", "serie": "br.ipca.12m", "disponivel": true,
   "ultimo_valor": 4.63, "valor_anterior": 4.58, "unidade": "%", "data_referencia": "2026-10-01",
   "frequencia": "mensal", "fonte": "IBGE (SIDRA)", "codigo": "SIDRA 1737 / v2265",
   "coletado_em": "…", "proxima_divulgacao": "2026-12-11T09:00:00-03:00", "verificacao_nome": "sidra"}
 ]
}
```

Se uma série da faixa ainda não tem dados, o cartão vem com `"disponivel": false` e sem valor: o
site mostra o cartão vazio em vez de quebrar. A lista de cartões está em `pipeline/catalogo.py` (`FAIXA`).

## 4. Seção (`data/secoes/<seção>.json`)

```json
{"esquema": "1.0", "secao": "inflacao", "gerado_em": "…", "series": [ { …série completa… }, … ]}
```

## 5. Curva de DI (`data/curvas/br_di_b3.json`)

```json
{
 "esquema": "1.0", "id": "curva.br_di_b3", "fonte": "B3 (boletim diario, BVBG.086)",
 "colunas": ["contrato", "vencimento (AAAA-MM)", "taxa_ajuste"],
 "data_referencia": "2026-12-04", "coletado_em": "…",
 "curvas": {"2026-12-04": [["DI1F27", "2027-01", 13.664], ["DI1G27", "2027-02", 13.67]]}
}
```

## 6. Calendário (`data/calendario.json`)

```json
{"esquema": "1.0", "gerado_em": "…", "eventos": [
  {"quando": "2026-12-11T09:00:00-03:00", "origem": "ibge",
   "evento": "Índice Nacional de Preços ao Consumidor Amplo", "series": ["br.ipca.mensal", "br.ipca.12m"]}]}
```

Origens: `ibge` (API de calendário do IBGE; a hora vem em UTC e é convertida para Brasília), `bea`
(arquivo `release_dates.json`), `regra` (Focus: segundas às 08:25). Copom, BLS, Tesouro e FOMC ainda
não têm leitura automática de calendário (ver relatório da Fase 2).

## 7. Diário da coleta (`data/status.json`)

Cada série recebe uma `situacao`:

| Situação | Significado | Abre alerta? |
|---|---|---|
| `atualizada` | Chegou data nova. | não |
| `revisada` | Sem data nova, mas a fonte mudou valores já publicados. | não (fica em `avisos`) |
| `sem_novidade` | A fonte respondeu e nada mudou. | não |
| `nao_publicado` | O dado do período ainda não saiu. | não |
| `sem_chave` | Falta a chave de API (FRED). | não |
| `sem_dados` | Primeira carga veio vazia. | sim, exceto séries que só crescem para frente |
| `erro_fonte` | A fonte falhou depois de 4 tentativas. O JSON anterior foi mantido. | sim |
| `rejeitada` | A validação reprovou o dado novo. O JSON anterior foi mantido. | sim |

Além disso, qualquer série cuja `data_referencia` esteja mais velha que `max_atraso_dias` (padrão:
diária 7, semanal 14, mensal 100, trimestral 200) recebe `desatualizada: true` e abre alerta,
salvo se estiver em `pausa_anual` ou com a `substituta` em dia.

## 8. Regras de validação (antes de gravar)

1. **Tipos**: data ISO válida; valor numérico finito.
2. **Ordem**: datas estritamente crescentes, sem repetição e sem data futura.
3. **Limites** opcionais por série (`minimo`, `maximo` no catálogo).
4. **Salto implausível**: a variação de cada ponto novo é comparada com as variações históricas da
   própria série, em escore-z robusto (mediana e desvio absoluto mediano). Acima de 12, rejeita. Só
   vale para pontos novos: a carga histórica não é barrada por choques reais do passado (2020).
5. **Comparação com o valor anterior**: valores já gravados que mudaram contam como revisão (aviso).
   Se mais da metade do trecho recarregado mudou de uma vez, rejeita (sinal de troca de base ou
   unidade), salvo séries marcadas `revisao_ampla_ok` (índices dessazonalizados, razões sobre o PIB).
   Observação gravada que desaparece da fonte também rejeita.

Rejeitou: o arquivo antigo fica intacto (a gravação é atômica), a situação vira `rejeitada` e o
workflow abre ou comenta uma issue com a etiqueta `alerta-dados`.

## 9. Análises (`data/analise/<nome>.json`, Fase 3)

Cálculos proprietários sobre séries oficiais. Todo arquivo traz: `esquema`, `id` (`analise.<nome>`),
`rio_brembo_original: true`, `gerado_em`, `nome`, `metodo` (uma frase), `nota` (caminho da nota metodológica),
`data_referencia` e os resultados. Arquivos: `dessaz`, `compostos`, `nowcast`, `curvas`, `copom`, `taylor`,
`trabalho_fiscal`, `eua`. Séries dentro deles seguem o formato `[[data, valor], ...]`.
Uso interno (não vão para a interface): `_status.json` (situação de cada análise), `_curvas_ajustes.json`
(cache do ajuste de curvas), `_nowcast_backtest.json` (backtest detalhado), `_verificacao.txt` (saída do
verify_analise no Actions). Falha de uma análise mantém o JSON anterior e entra em `_alertas.json`.

## 10. Página Gente (`data/gente/`, Fase 1 da página)

Dados sociodemográficos: tabelas de um período, não séries no tempo. Gerados por `python -m pipeline.gente`.

| Arquivo | Para quê | Tamanho |
|---|---|---|
| `data/gente/recortes.json` | Um bloco por recorte (12): base, grupos, quem fica fora da base e números de apoio. | ~57 KB |
| `data/gente/cidades.json` | Os 657 municípios com 50 mil habitantes ou mais e as 133 regiões geográficas intermediárias. | ~89 KB |
| `data/gente/malha_br.json` | Contorno dos estados (IBGE, TopoJSON, qualidade mínima). | ~32 KB |
| `data/gente/mundo.json` | Contorno dos continentes (Natural Earth). **Não é fonte oficial**: só desenho de fundo. | ~76 KB |
| `data/gente/_status.json` | Situação de cada item na última coleta e alertas. Uso interno. | ~1 KB |

### Recortes (`recortes.json`)

```json
{
 "esquema": "1.0", "id": "gente.recortes",
 "unidade_desenho": 200000, "n_pessoas": 1015, "populacao_desenho": 203080756,
 "coletado_em": "…", "atualizado_em": "…",
 "recortes": [
  {
   "id": "setor", "pesquisa": "PNAD Contínua trimestral", "fonte": "IBGE (SIDRA)",
   "codigo": "SIDRA 5434 / v4090", "url": "https://apisidra.ibge.gov.br/values/t/5434/…", "urls": ["…"],
   "licenca": "IBGE: uso livre com citacao da fonte", "frequencia": "trimestral", "max_atraso_dias": 200,
   "periodo": "202603", "data_referencia": "2026-07-01", "unidade": "mil pessoas",
   "base": {"nome": "Ocupados", "nome_en": "Employed", "valor": 103638, "consulta": {…}},
   "diferenca_arredondamento": 1,
   "grupos": [
    {"id": "industria", "nome": "Indústria e construção", "nome_en": "Industry and construction",
     "valor": 20822, "pct": 20.09, "pessoas": 99, "derivado": true,
     "partes": [{"valor": 13149, "rotulo": "Indústria geral",
                 "consulta": {"tabela": 5434, "variavel": 4090, "periodo": "202603", "classificacao": {"888": "47948"}}},
                {"valor": 7673, "rotulo": "Construção", "consulta": {…}}]}
   ],
   "fora_da_base": [{"id": "menores_14", "nome": "Menores de 14 anos", "valor": 37977, "pessoas": 180, "partes": [ … ]}],
   "apoio": [{"id": "informalidade", "valor": 37.5, "unidade": "%", "codigo": "SIDRA 8529 / v12466", "consulta": {…}}]
  }
 ]
}
```

| Campo | Significado |
|---|---|
| `unidade_desenho`, `n_pessoas`, `populacao_desenho` | Quanto vale cada pessoa desenhada, quantas são e a população usada (Censo 2022). |
| `base` | O denominador do recorte, com nome nas duas línguas. **Todo percentual é sobre a base.** |
| `grupos[].valor` | Na unidade do recorte (`pessoas` no Censo, `mil pessoas` na PNAD). É a soma das `partes`. |
| `grupos[].pct` | `100 * valor / base`, com duas casas. Calculado aqui, não copiado da fonte. |
| `grupos[].pessoas` | Pessoas desenhadas do grupo, pelo método dos maiores restos sobre grupos + `fora_da_base`. A soma é sempre `n_pessoas`. |
| `menos_de_uma_unidade` | Aparece quando o grupo existe mas ficou com zero pessoas desenhadas. O site mostra um boneco tracejado. |
| `partes[].consulta` | Tabela, variável, período e categorias que reproduzem o valor na fonte. É o que o verificador usa. |
| `derivado` | `true` quando o número é soma de várias categorias ou cálculo próprio. Com `formula` quando não há partes (diferença). |
| `fora_da_base` | Quem não entra na conta (crianças abaixo da idade da pergunta, quem não está ocupado). Fica no desenho, apagado. |
| `diferenca_arredondamento` | Base menos a soma dos grupos, quando a própria fonte não fecha (arredondamento em mil pessoas ou estimativa da amostra). |
| `apoio` | Números de apoio ao texto (estimativa de população, taxa de informalidade, razão de dependência). |
| `data_referencia` | Censo: `2022-08-01` (data de referência do Censo). PNAD trimestral: dia 1 do trimestre. PNAD anual: 1º de janeiro do ano. |
| `frequencia`, `max_atraso_dias` | `decenal` (5000), `anual` (1000) ou `trimestral` (200). Para a regra de dado defasado. |

Recortes: `populacao`, `sexo`, `idade` (com `faixas` de cinco anos), `cor`, `situacao`, `trabalho`, `setor`,
`vinculo`, `renda`, `escolaridade`, `internet`, `religiao`.

O recorte `renda` tem `"tipo": "percentis"`: em vez de grupos, traz `pontos` (`p` de 5 a 99 e o limite
superior da classe, em reais por pessoa do domicílio).

Regras de validação antes de gravar: os grupos têm de somar a base (folga só do arredondamento da fonte,
definida por recorte); nenhum grupo negativo; totais de tabelas diferentes do Censo têm de coincidir; a
soma dos municípios tem de dar a população do Censo. Recorte que falha mantém o bloco anterior e vai para
`_status.json`.

### Cidades (`cidades.json`)

```json
{
 "id": "gente.cidades", "codigo": "SIDRA 4714 / v93", "data_referencia": "2022-08-01",
 "corte_cidade": 50000, "populacao_total": 203080756, "n_municipios": 5570,
 "colunas": ["codigo", "nome", "uf", "regiao", "lon", "lat", "populacao"],
 "cidades": [["3550308", "São Paulo", "SP", "3501", -46.65, -23.647, 11451999]],
 "regioes": [{"codigo": "1101", "nome": "Porto Velho", "uf": "RO", "populacao": 845344,
              "pop_cidades": 607858, "pop_menores": 237486, "n_menores": 15, "lon": -63.803, "lat": -9.569,
              "pontos": [[-64.538, -11.304, 39387]]}]
}
```

`cidades` soma com `regioes[].pop_menores` a população do país. `pontos` são até 8 municípios menores de
cada região (posição e população), para espalhar o "interior" no desenho. A posição de um município é o
centro de área do seu maior polígono (`fonte_posicao`: cálculo proprietário sobre a malha do IBGE), não a
sede.
