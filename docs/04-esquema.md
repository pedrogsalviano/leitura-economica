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
| `derivada` | `true` quando é cálculo do Rio Brembo sobre séries oficiais (ex.: acumulado em 12 meses de um núcleo). |
| `frequencia` | `diaria`, `semanal`, `mensal` ou `trimestral`. |
| `data_referencia` | Período a que o último valor se refere — **não** a data da coleta. Mensal: dia 1 do mês. Trimestral: dia 1 do primeiro mês do trimestre. Trimestre móvel da PNAD: dia 1 do mês final. Focus: data da pesquisa. |
| `ultimo_valor`, `valor_anterior` | Os dois últimos valores, para o site não precisar percorrer a lista. |
| `coletado_em` | Momento (UTC) da última coleta em que a série foi conferida com sucesso. |
| `atualizado_em` | Momento (UTC) da última coleta em que algum valor mudou. |
| `proxima_divulgacao` | Próxima data oficial de divulgação, quando há calendário para a série (IBGE, BEA, Focus); senão `null`. |
| `historico` | Só aparece em séries que não têm histórico desde 2013 na fonte, explicando o porquê. |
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
diária 7, semanal 14, mensal 100, trimestral 200) recebe `desatualizada: true` e abre alerta.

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

Cálculos próprios do Rio Brembo sobre séries oficiais. Todo arquivo traz: `esquema`, `id` (`analise.<nome>`),
`rio_brembo_original: true`, `gerado_em`, `nome`, `metodo` (uma frase), `nota` (caminho da nota metodológica),
`data_referencia` e os resultados. Arquivos: `dessaz`, `compostos`, `nowcast`, `curvas`, `copom`, `taylor`,
`trabalho_fiscal`, `eua`. Séries dentro deles seguem o formato `[[data, valor], ...]`.
Uso interno (não vão para a interface): `_status.json` (situação de cada análise), `_curvas_ajustes.json`
(cache do ajuste de curvas), `_nowcast_backtest.json` (backtest detalhado), `_verificacao.txt` (saída do
verify_analise no Actions). Falha de uma análise mantém o JSON anterior e entra em `_alertas.json`.
