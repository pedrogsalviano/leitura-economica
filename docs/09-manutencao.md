# 09 — Guia de manutenção

Para quem cuida da Leitura Econômica no dia a dia. Não é preciso saber programar para a rotina; para
adicionar uma série, é preciso editar dois arquivos.

## 1. Rotina

| Quando | O que olhar | Onde |
|---|---|---|
| Todo dia (opcional) | Se a página de status diz "Tudo dentro do prazo". | https://pedrogsalviano.github.io/leitura-economica/status/ |
| Quando chegar e-mail do GitHub | Um workflow falhou ou uma issue abriu. Veja a seção 2. | aba Issues e aba Actions do repositório |
| Uma vez por ano (dezembro) | Preencher o calendário oficial do Copom do ano seguinte em `analise/config/copom_calendario.json`. Sem isso, as reuniões além da próxima aparecem como "data estimada". | site do Banco Central |
| Uma vez por ano | Conferir se a meta de inflação mudou (o texto de abertura da seção Inflação cita 3%). | `site/index.html` |
| A cada 60 dias sem atividade | Nada a fazer: a coleta diária grava no repositório e os workflows se reativam sozinhos. | — |

O que roda sozinho (horários de Brasília):

| Horário | Workflow | Faz |
|---|---|---|
| ~06:25 | `coleta.yml` | Coleta, valida, calcula as análises, confere 30 valores na fonte, grava os JSON e publica o site. |
| ~09:25 | `coleta.yml` (rede de segurança) | Só coleta se a das 06:25 não rodou. |
| ~12:13 | `monitor.yml` | Não coleta. Lê os JSON e falha, abrindo issue, se algo passou do prazo. |
| A cada envio de código em `site/` | `publicar.yml` | Republica o site sem coletar. |
| Domingo | `coleta.yml` | A coleta do dia recarrega todo o histórico e refaz os testes de desempenho dos modelos. |

O agendador do GitHub é "melhor esforço": atrasos de alguns minutos são normais e uma execução
pode, raramente, ser pulada. É por isso que existem a rede de segurança e o monitor.

## 2. Quando um aviso abre

Há dois tipos de issue automática.

**Etiqueta `alerta-dados`** (aberta pela coleta). A mensagem diz a série e o motivo:

| Motivo | O que significa | O que fazer |
|---|---|---|
| `erro_fonte` | A fonte não respondeu depois de 4 tentativas. | Normalmente se resolve sozinho na coleta seguinte. Se repetir por 3 dias, abra o endereço da série (campo `url` do JSON) no navegador: a fonte pode ter mudado de endereço. |
| `validacao` — salto implausível | O dado novo está muito longe do padrão da série. O site manteve o valor anterior. | Confira o número na fonte. Se for real (um choque de verdade), libere acrescentando `sem_teste_salto=True` à série em `pipeline/catalogo.py`, rode a coleta manualmente e depois remova a liberação. |
| `validacao` — revisão ampla | Mais da metade do histórico mudou de uma vez: provável troca de base ou de unidade na fonte. | Confira na fonte. Se a mudança for legítima, acrescente `revisao_ampla_ok=True` à série. |
| `desatualizada` | O último dado é mais velho que o limite da frequência. | Ver se a fonte atrasou a divulgação ou descontinuou a série. A Selic do ano corrente no Focus (`br.focus.selic.ano0`) para todo ano após o último Copom e volta em janeiro: só alerta se não voltar até 15/01 ou se a do ano seguinte também parar. |
| Verificação externa falhou | Um valor publicado não bate com a fonte. | É o caso mais sério. A issue lista série, data, valor publicado e valor da fonte. Em geral é revisão da fonte entre a coleta e a conferência; se persistir no dia seguinte, o conector está lendo errado. |

**Etiqueta `monitor`** (aberta pelo monitor de prazos). Lista o que está fora do prazo. Se o item for
"coleta diária", a coleta não rodou: abra a aba Actions, escolha "Coleta diária" e clique em
"Run workflow". O monitor fecha a própria issue quando tudo volta ao normal.

Para rodar qualquer workflow à mão: aba **Actions** → escolha o workflow → **Run workflow**.

## 3. Como adicionar uma série nova em 5 passos

Exemplo: acrescentar a taxa de câmbio do euro (PTAX) publicada pelo Banco Central.

**Passo 1 — Confirmar a série na fonte oficial.** Ache o código e teste o endereço no navegador.
Confirme o nome do código numa fonte oficial de metadados (para o SGS:
`https://dadosabertos.bcb.gov.br/api/3/action/package_search?q=codigo_sgs:CODIGO`; para o SIDRA:
`https://servicodados.ibge.gov.br/api/v3/agregados/TABELA/metadados`). Série cujo nome não foi
confirmado entra com `verificacao="pendente"` e aparece no site com o selo "não confirmado".

**Passo 2 — Registrar no catálogo.** Em `pipeline/catalogo.py`, acrescente uma linha usando o
atalho da fonte. Para uma série do SGS:

```python
sgs("br.cambio.euro", "Euro PTAX (venda)", 21619, secao="mercados", unidade="R$/EUR",
    freq="diaria", verificacao="pendente", minimo=0.5, maximo=30)
```

Para o SIDRA use `sidra(id, nome, tabela, variavel, periodo, secao=..., unidade=...)`. O `id` segue
o padrão `país.tema.variante` e nunca muda depois de publicado. Se a fonte for nova (não existe
conector), crie `connectors/nova_fonte.py` com a função
`coletar(http, series, inicio, fim)` copiando o formato de um conector pequeno, como
`connectors/nyfed.py`, registre-o em `connectors/__init__.py` e escreva um teste em
`tests/test_conectores.py`.

**Passo 3 — Coletar e conferir.** Rode:

```
.venv\Scripts\python -m pipeline.executar --serie br.cambio.euro --completo
.venv\Scripts\python -m pytest tests -q
```

Abra `data/series/br.cambio.euro.json` e confira o primeiro e o último valor contra a fonte. Para a
série entrar no sorteio da verificação externa, a fonte precisa ter um leitor em
`tests/verify_sources.py` (as fontes atuais já têm; o FRED não).

**Passo 4 — Mostrar no site.** Em `site/assets/secoes.js`, na função da seção desejada, acrescente
o `id` à lista de `S([...])` e uma linha de tabela:

```js
linhaUA(s["br.cambio.euro"], tx("Euro PTAX (R$)", "Euro PTAX (R$)"), 4)
```

Todo texto novo vai nas duas línguas, com `tx("português", "inglês")`. Para um gráfico, copie um
bloco `grafico({...})` da mesma seção. Veja o resultado com
`.venv\Scripts\python tests\servidor_local.py` em http://localhost:8765/site/.

**Passo 5 — Enviar.** Faça o commit do catálogo, do site e do JSON novo e envie para o GitHub. O
workflow de testes roda sozinho; o site é republicado pelo `publicar.yml`; a partir da coleta
seguinte a série é atualizada todo dia. Acrescente a linha correspondente em `docs/02-fontes.csv`.

Para **remover** uma série: tire-a do catálogo e do site e apague `data/series/<id>.json`. Para
colocá-la na faixa de indicadores do topo, edite a lista `FAIXA` no fim de `pipeline/catalogo.py`
e o dicionário `FAIXA` no começo de `site/assets/secoes.js` (são 12 cartões).

## 4. Segredos e acessos

| Item | Onde fica | Observação |
|---|---|---|
| `FRED_API_KEY` | Settings → Secrets and variables → Actions | Chave gratuita do FRED. Só existe no GitHub; não há cópia local. Para trocar: gere outra no site do FRED e edite o segredo. |
| `BLS_API_KEY` (opcional) | mesmo lugar | Não está configurada. Sem ela o BLS permite 25 consultas por dia, suficientes para a rotina. |
| GitHub Pages | Settings → Pages | Origem: "GitHub Actions". |

Nunca coloque chaves em arquivos do repositório nem no código do site.

## 5. Limites conhecidos do ambiente

- **Ações do Pages**: `upload-pages-artifact` e `deploy-pages` estão fixadas nas versões v3 e v4. As
  versões v5 falharam no deploy em 06/12/2026 ("Deployment failed"); não atualizar sem testar.
- **Anbima**: o site aberto guarda só ~5 dias úteis. Se a coleta ficar parada por mais de uma
  semana, os dias perdidos da curva não podem ser recuperados por esta fonte.
- **BLS**: bloqueia clientes sem identificação e limita consultas; rodadas manuais repetidas no mesmo
  dia podem esgotar a cota.
- **Coleta local sem a chave do FRED**: as séries do FRED ficam como `sem_chave`. Evite enviar ao
  GitHub um `data/` gerado localmente; deixe a coleta do GitHub gravar os dados.

## 6. Página Gente (dados congelados)

A página Gente não entra na coleta diária nem no monitor: os dados foram coletados uma vez, em 08/12/2026, e
só mudam quando alguém roda a atualização à mão. Decisão do Pedro; detalhes em docs/11 a docs/14.

Para atualizar (por exemplo, quando sair uma PNAD nova):

1. `.venv\Scripts\python -m pipeline.gente` regrava `data/gente/*.json` (cerca de 20 segundos, 21 chamadas ao IBGE).
2. `.venv\Scripts\python tests\verify_gente.py` confere todos os valores no IBGE. Tem de dar 100%.
3. Subir o servidor local (`tests\servidor_local.py`), abrir `http://localhost:8765/site/gente.html?lang=pt` e,
   no console do navegador: `await fetch("/__tela", {method: "POST", body: JSON.stringify([rbTelaGente()])})`.
4. `.venv\Scripts\python tests\verify_gente.py --tela .cache\tela.json` confere o que está na tela.
5. Ler os títulos das seções: eles são frases com números calculados e podem deixar de fazer sentido se o
   dado mudar de lado (por exemplo, "metade", "a mais").
6. Commit de `data/gente/` e push. Aqui o `data/` gerado na máquina é o que vale, ao contrário do resto.

O que muda e o que não muda: Censo 2022 (população, sexo, idade, cor, urbano e rural, escolaridade, religião,
cidades) só muda por revisão do IBGE; PNAD trimestral (trabalho, setores, vínculo) e anual (renda, internet)
ganham período novo. A unidade do desenho (200 mil) é a constante `UNIDADE` em `pipeline/gente.py`.

Logo e endereço nos PNG: `site/assets/graficos.js` (gráficos do painel) e `site/assets/gente.js` (mapa). As
medidas oficiais estão no CLAUDE.md, seção Marca.
