# 05 — Relatório da Fase 2: pipeline de dados

Data: 05/12/2026. Estado: **pipeline rodando localmente e no GitHub Actions, verificado nos dois**.
Repositório: https://github.com/pedrogsalviano/leitura-economica — página: https://pedrogsalviano.github.io/leitura-economica/

## 1. O que foi construído

| Pasta | Conteúdo |
|---|---|
| `connectors/` | 12 módulos, um por fonte: `bcb_sgs`, `bcb_focus`, `bcb_ptax`, `ibge_sidra`, `tesouro`, `anbima`, `b3`, `fred`, `bls`, `bea`, `treasury` e `nyfed` (extra: taxa efetiva e faixa-alvo dos Fed funds sem depender de chave). `base.py` tem o cliente HTTP comum. |
| `pipeline/` | `catalogo.py` (lista única das séries), `executar.py` (orquestração), `validacao.py`, `transformacoes.py` (séries derivadas), `armazenamento.py` (gravação atômica), `calendario.py`. |
| `data/` | 125 séries publicadas, 10 arquivos de seção, `latest.json`, curva de DI, calendário, diário da coleta e relatório de verificação. 7,5 MB. |
| `tests/` | 40 testes unitários (sem rede), 1 teste de integração (coleta completa real) e `verify_sources.py`. |
| `.github/workflows/` | `coleta.yml` (cron diário + manual + commit + issue + Pages) e `testes.yml`. |
| `site/` | Uma página provisória que lê `latest.json`, só para provar a publicação. |
| `docs/04-esquema.md` | Esquema dos JSON e regras de validação. |

### O que cada conector faz, conforme pedido

| Requisito | Como foi atendido |
|---|---|
| Novas tentativas com espera | 4 tentativas, espera de 2, 4, 8 s mais ruído, em erro de rede, 429, 5xx e resposta vazia. Erro 4xx não repete. |
| Timeout | Em toda chamada (60 s; 300 s para arquivos grandes). |
| Cache | Em disco, com validade, para arquivos baixados mais de uma vez no dia (ZIP do BEA, CSV do Tesouro Direto, boletim da B3, anos fechados da curva dos EUA). |
| "Ainda não publicado" | Situação própria (`nao_publicado`), sem alerta: arquivo vazio da Anbima ou inexistente da B3. Para séries macro, a coleta devolve `sem_novidade` e o alerta só nasce quando a idade do dado passa do limite da frequência. |
| Coleta incremental | Cada fonte é consultada a partir da última data gravada menos uma margem de revisão (15 dias para diárias, ~13 meses para mensais, ~26 meses para trimestrais). |
| Carga histórica desde 2013 | `--completo`. Onde a fonte não tem 2013, o JSON traz o campo `historico` explicando. |
| Logs | Uma linha por série com o número de observações; avisos de nova tentativa; resumo final por situação. |

## 2. Resultados medidos

| Medida | Resultado |
|---|---|
| Carga histórica completa (128 séries do catálogo) | ~3 min, 177 chamadas HTTP |
| Coleta incremental diária | 51 s, 69 chamadas HTTP |
| Séries gravadas | 125 de 128 (as 3 restantes são do FRED e aguardam a chave) |
| Alertas na última coleta | 0 |
| Testes unitários | 40 de 40 passam |
| Teste de integração (coleta completa real em pasta vazia) | passa (69 s) |
| **Verificação externa, 1ª rodada** (semente 1796505358) | **30 de 30 conferem**, 11 fontes cobertas |
| **Verificação externa, 2ª rodada** (após as correções da §3) | **30 de 30 conferem** — resultado em `data/verificacao.json` |

A verificação externa não reutiliza os conectores: tem leitura própria para cada fonte. Metade dos
sorteios cai no valor mais recente e metade no histórico (o sorteio pegou, por exemplo, a meta Selic
de 02/05/2013 e o Treasury de 5 anos de 10/09/2015).

## 3. Erros encontrados e corrigidos durante a fase

1. **Focus devolvia erro 400.** A biblioteca HTTP trocava espaços por "+" no filtro, que o serviço
   do BCB não aceita. A URL passou a ser montada à mão. Há teste para isso.
2. **Curva da Anbima lia a coluna errada** (índice deslocado em uma posição). Pego na primeira
   execução real; corrigido e coberto por teste.
3. **Calendário do IBGE saía com três horas de erro.** A API devolve a hora em UTC (12:00 = 09:00
   de Brasília) e eu tratava como hora local. Corrigido e coberto por teste.
4. **IPCA-15 só tinha histórico desde 2020.** A tabela testada na Fase 1 (SIDRA 7062) começa em
   fev/2020. Foi o teste de integração que acusou. Troquei pela tabela 3065 (desde 2000).
   O catálogo da Fase 1 (`02-fontes.csv`) ainda cita a 7062 para o IPCA-15.
5. **Dois títulos do Tesouro Direto não existem desde 2013** (NTN-F 2031 e 2037). É limite real da
   fonte; ficou registrado no campo `historico`.

## 4. O que ficou de fora

| Item | Situação |
|---|---|
| **Disparo pelo cron** | O workflow rodou duas vezes por disparo manual (ver §6). O disparo automático das 06:30 e a rede de segurança das 09:30 de Brasília ainda não aconteceram: conferir na manhã de 06/12. |
| Dessazonalização do IPCA e Copom implícito (decisão D5) | Não implementados nesta fase. A matéria-prima do Copom implícito (curva de DI por vencimento) já é coletada. |
| Séries do FRED | Resolvido depois: chave configurada, três séries coletadas desde 2013 e nomes conferidos no cadastro do FRED. O verificador externo ainda não sorteia séries do FRED. |
| Núcleos EX3 e P55; média dos cinco núcleos | Os códigos continuam sem nome confirmado; não entraram. Entraram EX0, EX2, MS, MA e DP. |
| Novo CAGED direto do MTE | Segue pelo espelho do BCB (estoque) e o saldo é calculado por diferença. Marcado `pendente`. |
| Resultado do Tesouro, perfil da dívida, Brent, preços da ANP | Sem conector (planilhas XLS/XLSX). |
| Calendário do Copom, BLS, Tesouro e FOMC | Só IBGE, BEA e a regra do Focus alimentam `proxima_divulgacao`. |
| Cartão do Brent na faixa | Substituído pela dívida bruta, por falta de conector da EIA. |
| Ibovespa desde 2013 | A série começa 45 dias antes da primeira coleta. |

## 5. Riscos

- **Seis séries estão marcadas `pendente`** (IGP-M, CAGED estoque e saldo, três do FRED). O saldo
  do CAGED está na faixa de indicadores; o valor calculado para outubro (+3.271) é a diferença do
  estoque publicado pelo BCB, não o saldo divulgado pelo MTE, e pode não coincidir com ele.
- **Licença de Anbima e B3** continua sem leitura dos termos (decisão D1 aceitou como oficiais).
- **Cota do BLS sem chave**: 25 consultas por dia. A coleta usa 1 ou 2 e a verificação até 4. Sobra
  folga, mas rodadas manuais repetidas no mesmo dia podem esgotar.
- **Limiar de salto (z robusto 12)** foi escolhido por julgamento, não calibrado. Pode barrar um
  choque real (ex.: decisão extraordinária de juros) e exigir liberação manual, ou deixar passar um
  erro moderado.
- **Todo dia o commit regrava ~130 arquivos**, porque `coletado_em` muda. Mantém o repositório
  ativo, mas o histórico do git cresce alguns MB por mês.
- **Uma coleta por dia** (decisão D3): se a execução das 06:30 e a rede de segurança das 09:30 de
  Brasília falharem, o site fica um dia parado.

## 6. Execução no GitHub Actions (05/12/2026)

| Execução | Resultado |
|---|---|
| 1ª (manual) | Testes 40/40; coleta com **3 erros no FRED** (o segredo tinha sido gravado com quebra de linha no fim); verificação externa 30/30; commit do robô feito; página publicada; **issue de alerta aberta automaticamente** (nº 1). |
| 2ª (manual, segredo corrigido) | 129 itens sem novidade, 0 alertas; verificação externa 30/30; duração 1 min 41 s. |

Conferido de fora: a página e `data/latest.json` respondem HTTP 200, com os 12 cartões preenchidos.
A falha da 1ª execução serviu de teste real do alerta. Ainda não testado: o disparo pelo cron, a
rede de segurança, a carga completa de domingo e a rejeição de um dado inválido em produção (só nos
testes unitários).
## 7. Como rodar

```
.venv\Scripts\python -m pytest tests -q                      # testes unitários
.venv\Scripts\python -m pipeline.executar                    # coleta incremental
.venv\Scripts\python -m pipeline.executar --completo         # carga desde 2013
.venv\Scripts\python tests\verify_sources.py --n 30          # verificação externa
```
