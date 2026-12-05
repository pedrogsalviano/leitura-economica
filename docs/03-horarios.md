# 03 — Horários de publicação e janela de atualização

Horários em Brasília (BRT = UTC−3, o ano todo). Os EUA mudam de horário: de novembro a março, ET =
BRT−2 (8:30 ET = 10:30 BRT); de março a novembro, ET = BRT−1 (8:30 ET = 9:30 BRT).

**Limite desta evidência:** tudo foi observado num único dia (sábado, 05/12/2026). Onde escrevo
"observado", vi um carimbo de data e hora no arquivo ou no cabeçalho `Last-Modified`. Onde escrevo "regra
geral", é o horário oficial conhecido, sem prova nesta sessão. Não foi possível testar em horários
diferentes de dias úteis; a §5 diz como fechar essa lacuna.

## 1. Quando cada fonte publica

### Brasil

| Fonte / dado | Horário | D0 ou D+1 | Evidência | Atraso frequente? |
|---|---|---|---|---|
| PTAX (BCB, Olinda) | Fechamento entre 13:03 e 13:09 | D0 | **Observado**: carimbos `dataHoraCotacao` de 01 a 04/12 (13:08, 13:03, 13:07, 13:09). Boletim de abertura às 10:11. | Não visto. |
| Meta Selic (Copom) | Quartas de reunião, após 18:30 | D0 | Regra geral. A API de comunicados devolveu a reunião 282 (04/11/2026). | — |
| Selic efetiva diária (SGS 11, 1178) | Manhã seguinte | D+1 | **Observado**: no sábado já havia o dado de sexta 04/12. Hora exata não medida. | — |
| CDI (SGS 12, 4389) | — | D+1 ou D+2 | **Observado**: no sábado o último dado era de quinta 03/12. | Sim, um dia atrás da Selic. |
| Reservas internacionais (SGS 13621) | — | D+2 | **Observado**: no sábado o último dado era de 03/12. | — |
| Focus (Olinda) | Segunda, 08:25 | Dados até a sexta anterior | **Observado**: no sábado 05/12 o dado mais recente era de 27/11, ou seja, a semana encerrada em 04/12 só sai na segunda 07/12. | — |
| Notas do BCB (crédito, fiscal, setor externo) e séries SGS ligadas | 08:30 | D0 | Regra geral. Séries de outubro já disponíveis em 05/12. | — |
| IBC-Br | 09:00 | D0 | Regra geral. Em 05/12 o último mês era setembro. | — |
| IBGE (IPCA, IPCA-15, PNAD, PIB, PIM, PMC, PMS) no SIDRA | 09:00 | D0 | Regra geral; a API de calendário do IBGE traz a hora de cada evento. Atualização do SIDRA no minuto da divulgação: **não medido**. | — |
| Espelhos do IBGE no SGS (433, 13522, 24369…) | Depois das 09:00 | D0 | Não medido. | Possível; por isso a fonte primária é o SIDRA. |
| Novo CAGED (MTE) | ~14:30 no dia de calendário | D0 | Regra geral. Página do MTE não localizada (404). | Datas mudam com frequência. |
| Resultado do Tesouro Nacional | ~14:30 no dia de calendário | D0 | Regra geral. | — |
| Tesouro Direto (CSV de preços e taxas) | 07:20 do dia seguinte | D+1 | **Observado**: `Last-Modified` sábado 10:20 GMT, com data-base máxima 04/12. | Chega 20 min depois da meta das 07:00. |
| Anbima — mercado secundário de títulos | 18:51 | D0 | **Observado**: `Last-Modified` sexta 21:51 GMT. | — |
| Anbima — ETTJ e IMA | Noite | D0 | **Observado**: dados de 04/12 disponíveis; hora exata não medida (página dinâmica, sem carimbo). | — |
| B3 — arquivo de preços (ajustes do DI) | 18:39, 19:17, 19:57 e **20:32** (versão final) | D0 | **Observado**: quatro versões dentro do ZIP, cada uma com carimbo `CreDtAndTm`. | A primeira versão pode mudar; usar a última. |
| B3 — cotações históricas | 20:22 | D0 | **Observado**: `Last-Modified` sexta 23:22 GMT. | — |

### Estados Unidos

| Fonte / dado | Horário (ET) | Em BRT (inverno / verão dos EUA) | Evidência | Atraso? |
|---|---|---|---|---|
| BEA (PIB, renda e gastos pessoais, PCE) | 8:30 | 10:30 / 9:30 | **Observado**: `FlatFiles.zip` com `Last-Modified` quarta 25/11 13:30:01 GMT, o segundo exato da divulgação. | Não. |
| BLS (emprego, CPI) | 8:30 | 10:30 / 9:30 | Regra geral; a API já trazia novembro (divulgado em 04/12). Minuto exato em que a API atualiza: não medido. | — |
| Curva par e real do Treasury | ~15:30 (regra geral) | 17:30 / 16:30 | **Observado, e contra a regra**: no sábado à noite o último dia era 03/12; `Last-Modified` sexta 17:10 GMT. O fechamento de sexta não estava lá. | **Sim, nesta medição.** |
| H.15 do Fed | 16:15 do dia útil seguinte | 18:15 / 17:15 | Regra geral; arquivo com `Last-Modified` de sábado. | — |
| EFFR e SOFR (NY Fed) | 9:00 e 8:00 do dia seguinte | 11:00 / 10:00 | **Observado**: no sábado o último dado era de quinta 03/12 (o de sexta sai na segunda). | — |
| FOMC | 14:00 nas quartas de reunião | 16:00 / 15:00 | Regra geral; calendário JSON oficial disponível. | — |
| Staff Nowcast (NY Fed) | Sexta, ~11:45 | 13:45 / 12:45 | Regra geral. | — |
| GDPNow (Atlanta Fed) | Após divulgações | — | Regra geral. | — |
| Curva zero-cupom do Fed | Semanal | — | **Observado**: `Last-Modified` terça 01/12 20:00 GMT. | Até uma semana. |
| Brent spot (EIA) | Semanal | — | **Observado**: `Last-Modified` quarta 02/12. | Até uma semana. |

## 2. As metas contra a realidade

| Meta do projeto | Dá para cumprir? | Como |
|---|---|---|
| Mercado do dia útil anterior no ar às 07:00 | **Sim para o Brasil**, com Anbima e B3 (prontos até 20:32 da véspera) e PTAX (13:10). **Não com o Tesouro Direto** (07:20). **Incerto para a curva dos EUA** (atraso observado). | Fechar o dia às 21:15 da véspera e repetir às 06:30. |
| Macro no site em até 30 min após a divulgação | **Provável, mas não garantido pelo GitHub Actions.** O agendador do GitHub é "melhor esforço": execuções marcadas para horários cheios costumam atrasar de minutos a dezenas de minutos e podem ser puladas sob carga (limitação documentada pelo GitHub; não medida aqui). | Três execuções escalonadas depois de cada horário de divulgação, em minutos "quebrados"; cada uma só grava se o dado mudou. Garantia de verdade exige um disparador externo (decisão D3). |
| Zero número sem fonte rastreável | Sim. | Cada valor no JSON leva fonte, código, URL, data de referência e hora da coleta. |

## 3. Agenda adotada (decisão D3, 05/12/2026): uma coleta por dia

Pedro decidiu começar com **uma única coleta diária, uma chamada por dado**.

| Cron (UTC) | BRT | O que coleta |
|---|---|---|
| `30 9 * * *` | 06:30, todos os dias | Tudo: fechamento de mercado da véspera (B3 versão final das 20:32, Anbima, PTAX, Selic), todas as séries macro do Brasil e dos EUA, Focus, calendário. Só faz commit se algo mudou. |

Consequências, aceitas com a decisão:

- A meta "mercado D-1 às 07:00" continua cumprida para o Brasil.
- A meta "macro em até 30 min após a divulgação" fica **suspensa**: IPCA, PIB, payroll etc. aparecem
  na manhã seguinte, com a data de referência visível.
- O Focus de segunda (08:25) entra na terça. A decisão do Copom de quarta à noite entra na quinta cedo.
- O CSV do Tesouro Direto (07:20) chega com um dia a mais de atraso; como Anbima e B3 foram aceitas
  como oficiais (D1), ele vira apenas conferência.
- O CDI e as reservas, que o BCB publica com D+1/D+2, aparecem com esse atraso.
- Se a execução das 06:30 falhar ou o GitHub pulá-la, o site fica um dia parado: o fluxo deve permitir
  disparo manual e avisar quando o dado mais novo estiver mais velho que o esperado.

## 3-B. Agenda de várias rodadas (referência para o futuro, NÃO adotada)

Princípios: um fluxo por família de fonte; minutos fora do horário cheio; toda execução é idempotente
(só faz commit se algo mudou); falha de uma fonte não derruba as outras.

### Rodadas fixas (dias úteis)

| Cron (UTC) | BRT | O que coleta |
|---|---|---|
| `30 9 * * 1-5` | 06:30 | Conferência do fechamento da véspera (B3 final, Anbima, PTAX, Selic); EFFR; curva dos EUA. Garante a meta das 07:00. |
| `35 10 * * 1-5` | 07:35 | Tesouro Direto (CSV das 07:20). |
| `32 11 * * 1` | Seg. 08:32 | Focus. Repetição: `47 11 * * 1`. |
| `37 11,12 * * 1-5` | 08:37 e 09:37 | Notas do BCB (08:30) e, na segunda passada, IBGE (09:00) e Selic/CDI do dia anterior. |
| `7,17,27 12 * * 1-5` | 09:07, 09:17, 09:27 | IBGE (SIDRA) e IBC-Br: três tentativas dentro da janela de 30 min. |
| `37 12 * * 1-5` e `37 13 * * 1-5` | 09:37 e 10:37 | EUA 8:30 ET (verão e inverno): BLS, BEA. Repetição 10 min depois. |
| `17 16 * * 1-5` | 13:17 | PTAX de fechamento. |
| `40 17 * * 1-5` | 14:40 | CAGED e Resultado do Tesouro (nos dias de calendário; nos demais, a execução termina sem mudança). |
| `10 18,19 * * 3` | Qua. 15:10 e 16:10 | FOMC, 14:00 ET (verão e inverno dos EUA). |
| `45 21 * * 3` | Qua. 18:45 | Copom (repetição `5 22 * * 3`). |
| `5 22 * * 1-5` | 19:05 | Anbima (mercado secundário, ETTJ, IMA). |
| `45 23 * * 1-5` | 20:45 | B3 versão final; curva dos EUA; H.15. |
| `15 0 * * 2-6` | 21:15 | Fechamento do dia: recalcula Copom implícito, inflação implícita, decomposição; roda os testes de conferência. |
| `0 5 * * 0` | Dom. 02:00 | Recarga completa do histórico desde 2013 e comparação com o que está publicado (pega revisões). |

São cerca de 20 execuções por dia útil. Em repositório público o GitHub Actions é gratuito; cada
execução leve dura 1–2 minutos.

### Rodadas extras nos dias de divulgação

Um arquivo `data/calendario.json`, gerado da API de calendário do IBGE, do calendário do Copom, do
`release_dates.json` do BEA e do `calendar.json` do Fed, marca os dias "quentes". Nesses dias, um fluxo
adicional roda a cada 5 minutos dentro da janela (por exemplo, 09:00–09:40 em dia de IPCA) e para assim
que o dado novo aparece. Como o cron do GitHub não aceita datas variáveis, o fluxo roda todo dia nessa
janela e **sai em segundos** quando o calendário diz que não há nada.

## 4. Lacunas: o que não existe de forma oficial e gratuita

| O que o econvitals tem | Por que não dá | Alternativa adotada |
|---|---|---|
| Ibovespa e juros **intraday** | Tempo real da B3 é pago. | Fechamento do dia útil anterior (D-1), com a data no cartão. |
| Ibovespa via BCB | SGS 7 parou em 2019 (verificado). | Arquivo de índices da B3 (a validar) — sujeito à decisão D1. |
| Probabilidades do **FedWatch** | Produto da CME. | Não mostrar probabilidades do Fed; mostrar meta, EFFR, medianas do SEP. (Cálculo próprio com futuros exigiria preços da CME, também não oficiais para nós.) |
| "FedWatch brasileiro" | Não existe produto oficial. | **Copom implícito próprio**, calculado dos ajustes do DI futuro (B3), D-1, com método publicado. |
| **PMI** | S&P Global, licenciado. | PIM-PF, PMC e PMS (IBGE). |
| Sondagens **FGV** (confiança) | Licenciadas. | Confiança do consumidor Fecomércio-SP via BCB (decisão D4) ou ficar sem. |
| **Consenso** de mercado para cada divulgação | Bloomberg/Nasdaq, não oficiais. | Focus do BCB (mediana mais recente antes da divulgação) para IPCA, PIB e Selic. Para os EUA, sem consenso. |
| **VIX, DXY, CDS, EMBI, ouro, cobre** | Índices e cotações privadas. | Dólar amplo do Fed; IC-Br do BCB; Brent da EIA. Sem VIX, CDS ou EMBI. |
| **JOLTS** brasileiro | Não existe. | Rotatividade do CAGED. |
| Nowcast oficial do PIB brasileiro | O BCB não publica em série. | IBC-Br + nowcast próprio + Focus trimestral. |
| IPCA **dessazonalizado** | O IBGE não publica. | Dessazonalização própria (X-13), marcada como cálculo do Rio Brembo. |
| Dot Plot | O Copom não publica. | Distribuição Focus da Selic por reunião. |
| Histórico diário da ETTJ desde 2013 | O site aberto da Anbima guarda poucos dias (a confirmar). | Reconstruir do CSV do Tesouro Direto (desde 2004) ou coletar daqui para frente. |
| Curva dos EUA no mesmo dia | Endpoint oficial apareceu atrasado. | H.15 do Fed como segunda via; mostrar sempre a data do fechamento. |
| S&P 500 | Série com direitos da S&P. | Fora da seção EUA, ou só com licença verificada no FRED. |

## 5. Como fechar as lacunas de evidência (primeira tarefa da Fase 2)

Um fluxo "sonda" no GitHub Actions, rodando a cada 10 minutos por duas semanas, que só registra para
cada endpoint: hora da consulta, `Last-Modified`, data do último dado e um resumo (hash) da resposta.
Com isso medimos de verdade: o minuto em que o SIDRA e o SGS atualizam depois das 09:00, o atraso real
da curva do Treasury, a hora da ETTJ da Anbima e o atraso do agendador do GitHub. A agenda da §3 é
ajustada com esses números antes de qualquer página ir ao ar.
