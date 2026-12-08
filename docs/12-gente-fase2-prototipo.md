# Página Gente: Fase 2 (protótipo local)

Data: 08/12/2026. Situação: protótipo rodando só no servidor local. Nada commitado nem publicado; a página não
tem link no painel e leva `noindex`.

Ver: `.venv\Scripts\python tests\servidor_local.py` e abrir http://localhost:8765/site/gente.html

## Escolhas do Pedro para o protótipo

- Seções: população (abertura), sexo, trabalho, setor e cidades.
- Globo: a câmera muda sozinha a cada seção e a pessoa pode arrastar para girar, dentro de um limite.
- Layout: texto à esquerda e globo à direita no computador; no celular, globo preso em cima e texto por baixo.
- Data: nota de fonte e referência em cada seção, mais um aviso no fim dizendo que os dados foram coletados
  em 08/12/2026 e não se atualizam sozinhos.
- Coleta única: os dados ficam congelados (ver docs/11-gente-fase1-dados.md).

## O que foi feito

| Arquivo | O que é |
|---|---|
| `site/gente.html` | A página (topo igual ao do sobre.html, com link de volta ao painel) |
| `site/assets/gente.css` | Só o arranjo da página; usa as variáveis de cor de `estilo.css` |
| `site/assets/gente.js` | O motor: projeção, continentes, Brasil, pessoas, transições, rolagem, textos |

Como funciona:
- **Globo:** projeção ortográfica escrita à mão em canvas 2D, sem biblioteca. Latitudes e longitudes são as
  linhas de caneta; continentes em contorno fino (Natural Earth); Brasil e estados pela malha do IBGE.
- **Pessoas:** 1.015 traços (pernas e laço da cabeça), ancorados em longitude e latitude, então giram com o
  globo. As mesmas pessoas atravessam todas as seções.
- **Recortes:** os grupos ocupam o Brasil em faixas de oeste para leste, com divisa a lápis vermelho e o
  percentual sobre a faixa. Quem está fora da conta sai para o Atlântico, apagado, com a etiqueta "fora
  desta conta". É o que acontece do trabalho para o setor: 523 pessoas saem do mapa e as 492 ocupadas se
  redistribuem pelo país.
- **Cidades:** as 1.015 pessoas são repartidas pelas 133 regiões intermediárias. Os 152 municípios com
  200 mil habitantes ou mais viram torres; o resto de cada região fica no chão, espalhado pelos municípios
  menores na proporção da população. Dois botões de teste alternam o boneco do interior: menor ou em tinta
  fina.
- **Altura das torres:** sobe na tela, não para fora do globo. Assim a mesma população tem a mesma altura
  em qualquer latitude e as torres são comparáveis entre si.
- **Rolagem:** o passo ativo é o que cruza uma linha na área de texto visível. Nada se mexe sozinho depois
  de arrumado. Com movimento reduzido ligado no aparelho, cada seção aparece pronta.
- **Números na tela:** todos saem dos JSON e levam `data-gente` e `data-valor`, para a conferência da tela
  na Fase 4. A legenda de cada seção é uma lista HTML de verdade; o canvas é decorativo para leitor de tela.
- **Tema e idioma:** cores lidas das variáveis CSS; português e inglês em todos os textos.

## O que foi conferido no navegador

- Tela larga (1280 px) no tema claro: as cinco seções, com os estados finais corretos.
- Celular (375 px) no tema escuro e em inglês, e no tema claro em português: sem rolagem horizontal, globo
  preso em cima, seção trocando quando o título entra na área de texto.
- Rótulos que se sobrepõem: o segundo desce ou sobe; rótulo de torre sem espaço fica só com o laço.
- Console sem erros da página (o único 404 é a busca de `data/latest.json`, comportamento que o site já tem
  quando roda da raiz do repositório).

## O que não foi possível conferir

- **Fluidez real.** O painel de navegador usado no teste limita a animação a cerca de 2 quadros por segundo
  (roda em segundo plano), então não medi quadros por segundo. As transições são por tempo, não por quadro,
  e terminam no lugar certo; a fluidez precisa ser vista por você no navegador normal e num celular.
- **Toque.** O arrasto foi testado com evento de mouse simulado. No toque, só o eixo horizontal gira o
  globo, para não atrapalhar a rolagem; isso precisa de um celular de verdade.
- **Movimento reduzido e leitor de tela:** implementados, não testados.

## Problemas conhecidos

1. No celular, nas cidades, o rótulo do Rio encosta no laço de outra torre. Sudeste continua apertado.
2. O contorno dos continentes (1:110 milhões) não coincide exatamente com o litoral do IBGE; de perto
   aparecem duas linhas no litoral do Brasil.
3. Grupos com menos de 8% da base não ganham rótulo no mapa (agropecuária, desocupados); ficam só na lista.
4. O grupo "atividades mal definidas" (40 mil) aparece na lista sem pessoa desenhada. O boneco tracejado
   para "menos de uma unidade" ainda não foi feito.
5. As faixas de oeste para leste funcionam com até 4 grupos (as cores do estilo são quatro). Religião e
   vínculo têm 7 grupos e vão precisar de outra solução na Fase 3.

## Para a Fase 3 (página completa)

As outras sete seções (idade, cor ou raça, urbano x rural, renda, escolaridade, internet, religião), o botão
"Gente" no topo das páginas existentes, a tabela final com todos os números, o download em PNG, e a decisão
sobre o boneco do interior e a unidade de 200 mil.

## Revisão do Pedro (08/12/2026) e ajustes feitos

Decisões:
1. O movimento agradou; a câmera das cidades precisava ficar mais inteligível.
2. Interior: boneco menor **e** em tinta fina (os botões de teste saíram).
3. Unidade: 200 mil habitantes por pessoa, definitivo.
4. Contorno dos continentes: escondido onde coincide com o Brasil.

Ajustes no protótipo:
- **Rótulo dos grupos pequenos.** Faixa com menos de 8% da base (agropecuária no setor, desocupados no
  trabalho) ganha um rótulo menor acima dela, ligado por um risco.
- **Zoom.** Botões "+", "−" e "voltar" no canto do palco; Ctrl + roda do mouse (ou pinça no touchpad) também
  aproxima. A roda sozinha continua rolando a página. Aproximado, o arrasto move o mapa nos dois eixos, também
  no toque; ao trocar de seção a vista volta ao normal.
- **Cidades em vista aérea.** A câmera olha de sul para norte, com o chão deitado e o horizonte do globo ao
  fundo, deixando céu para as torres. As torres continuam subindo na vertical da tela, então a altura segue
  comparável entre cidades de qualquer latitude. O que está mais ao norte é desenhado antes, para as torres
  da frente cobrirem as de trás. Seis rótulos em vez de cinco.
- **Litoral.** Os vértices do contorno dos continentes que caem junto da malha do IBGE são cortados; no
  Brasil fica só a linha oficial.

Conferido no navegador em 1280 px e 375 px: rótulo da agropecuária, vista aérea, zoom por botão e litoral
sem linha dupla. Continuam sem conferência: fluidez real, toque e pinça num celular de verdade.

## Segunda revisão do Pedro (08/12/2026): girar, aproximar no ponto e nomes das cidades

- **O arrasto não girava nas cidades.** Ele só deslizava o mapa de lado. A câmera passou a ser orbital: mira
  um ponto do chão, gira em volta dele (azimute) e se inclina. Nas cidades, arrastar na horizontal gira em
  volta do Brasil e, na vertical, inclina (de 10 a 68 graus). Dá para olhar do leste ou do norte e tirar São
  Paulo da frente do Nordeste.
- **Onde se gira.** Só na abertura (o globo inteiro, livre) e nas cidades (órbita). Nos recortes de sexo,
  trabalho e setor o arrasto não gira; quando aproximado, move o mapa. A dica no canto do palco muda conforme
  a seção.
- **Aproximar onde se quer.** Duplo clique, Ctrl + roda e pinça de dois dedos aproximam no ponto sob o cursor
  (o que está debaixo dele continua debaixo). Shift + duplo clique afasta; Shift + arrasto move o mapa. Os
  botões "+" e "−" aproximam pelo centro; "voltar" desfaz giro e aproximação.
- **Nomes conforme a aproximação.** De longe aparecem as seis maiores cidades. Conforme se aproxima, entram
  os nomes dos 22 municípios com mais de 800 mil habitantes, em ordem de população, cada um só quando há
  espaço livre ao lado da torre.
- **Ordem de desenho.** As pessoas são desenhadas do fundo para a frente a cada quadro, então a torre mais
  próxima de quem olha cobre a de trás em qualquer ângulo.

Conferido no navegador de teste: órbita por arrasto, duplo clique aproximando no ponto e nomes novos
aparecendo (Curitiba, Porto Alegre, São Bernardo do Campo). Não conferido: pinça e duplo toque num celular
de verdade (no iPhone o duplo toque pode não disparar; a pinça e os botões cobrem esse caso).
