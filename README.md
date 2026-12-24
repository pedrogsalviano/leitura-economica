# Leitura Econômica

A Leitura Econômica é um painel público e gratuito da economia brasileira, com um resumo dos
Estados Unidos, feito só com dados de fontes oficiais. Bilíngue (português e inglês).

**Site:** https://pedrogsalviano.github.io/leitura-economica/ ·
[Sobre](https://pedrogsalviano.github.io/leitura-economica/sobre.html) ·
[Status dos dados](https://pedrogsalviano.github.io/leitura-economica/status/)

Além do painel, o site tem a página **Gente**: quem são os brasileiros por trás dos números (população,
trabalho, renda, escolaridade e onde moram), com dados do Censo 2022 e da PNAD Contínua do IBGE,
coletados uma vez e conferidos um a um.

A página **Vieses** é um guia ilustrado de 14 vieses cognitivos e 10 conceitos do mundo moderno. É conteúdo
editorial, sem dados oficiais.

O código, os testes e os textos foram produzidos por IA, sob direção e revisão humanas. Não é
recomendação de investimento.

## Como funciona

```
fontes oficiais ──► connectors/ ──► pipeline/ ──► data/*.json ──► analise/ ──► data/analise/*.json
                                        │                                            │
                                        └── validação (rejeita dado suspeito)        ▼
                                                                          site/ (só lê os JSON)
```

1. Uma vez por dia (por volta das 06:30 de Brasília) o GitHub Actions roda a coleta.
2. Cada conector lê uma fonte oficial; o pipeline valida e grava JSON em `data/`.
3. As análises próprias (ajuste sazonal, estimativa do PIB, curvas de juros, Copom implícito, regra
   de Taylor, dívida) são recalculadas a partir desses JSON.
4. Trinta valores sorteados são conferidos de novo direto na fonte, por um programa independente.
5. O site estático é publicado no GitHub Pages. Ele nunca chama uma API oficial: só lê os JSON.
6. Ao meio-dia, um monitor confere se algum dado passou do prazo e abre um aviso se passou.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `connectors/` | Um módulo por fonte: BCB (SGS, Focus, PTAX), IBGE (SIDRA), Tesouro, Anbima, B3, FRED, BLS, BEA, U.S. Treasury, NY Fed. |
| `pipeline/` | Catálogo de séries, orquestração, validação, calendário de divulgações, monitor de prazos. |
| `analise/` | Indicadores próprios, um módulo por método. |
| `data/` | JSON publicados (séries, seções, análises, status). Gravados pelo robô da coleta. |
| `site/` | Páginas estáticas: painel, Gente, Vieses, Sobre e Status. Sem biblioteca externa além das fontes tipográficas. |
| `tests/` | Testes unitários, teste de integração e verificações independentes contra as fontes. |
| `docs/` | Pesquisa de fontes, esquema dos dados, notas metodológicas, relatórios de cada fase e o guia de manutenção. |
| `.github/workflows/` | `coleta.yml` (diária), `monitor.yml` (prazos), `publicar.yml` (site sem coleta), `testes.yml`. |

## Rodar no seu computador

Requer Python 3.12.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt        # no Linux/macOS: .venv/bin/pip

.venv\Scripts\python -m pytest tests -q               # testes (sem rede)
.venv\Scripts\python -m pipeline.executar             # coleta incremental
.venv\Scripts\python -m pipeline.executar --completo  # histórico desde 2013
.venv\Scripts\python -m analise.executar              # análises próprias
.venv\Scripts\python -m pipeline.monitor              # prazos
.venv\Scripts\python tests\verify_sources.py          # 30 valores conferidos na fonte
.venv\Scripts\python tests\servidor_local.py          # site em http://localhost:8765/site/
```

As séries do FRED precisam da variável de ambiente `FRED_API_KEY` (chave gratuita). Sem ela, são
puladas sem erro. No GitHub, a chave fica em Settings → Secrets and variables → Actions.

## Regras do projeto

- Só fontes oficiais. Onde não há fonte oficial gratuita, o site declara a ausência.
- Todo número mostra fonte, código da série e período de referência.
- Cálculo próprio leva a etiqueta "cálculo proprietário" e tem nota metodológica em `docs/metodologia/`.
- Dado novo que falha na validação não é publicado: o último valor válido é mantido e um aviso é aberto.
- Uma coleta por dia, uma chamada por dado.

## Documentação

- [Guia de manutenção](docs/09-manutencao.md) — rotina, o que fazer quando um aviso abre e como adicionar uma série em 5 passos.
- [Esquema dos JSON](docs/04-esquema.md)
- [Catálogo de fontes](docs/02-fontes.md) e [horários de divulgação](docs/03-horarios.md)
- [Notas metodológicas](docs/metodologia/)
- [Relatório final e melhorias futuras](docs/08-relatorio-final.md)

## Licenças dos dados

Os dados pertencem às fontes citadas em cada série (campo `licenca` dos JSON). BCB e Tesouro
Nacional publicam sob ODbL; os dados do governo dos EUA são de domínio público. Os termos de uso de
Anbima e B3 ainda não foram revisados formalmente (ver o relatório final).

## Quem faz

A Leitura Econômica é feita pela Rio Brembo, um projeto de vibecoding de Pedro Salviano.
