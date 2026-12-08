# Página Gente: Fase 4 (conferência) e logo oficial

Data: 08/12/2026. Situação: tudo local. Nada commitado nem publicado.

## 1. Logo oficial (decisão do Pedro, 08/12/2026)

Depois de quatro rodadas de desenho (docs/esbocos/14-logo.html guarda todas), ficou o logo que já existia,
com dois ajustes:
- **Linha 5 px mais abaixo**, para o laço não tocar no "m" de "Econômica". Forma e posição do laço iguais.
- **Endereço centrado sob o nome** (leituraeconomica.com), em vez de alinhado à direita.
- **Ícone da aba:** como estava, sem circunflexo.

Onde foi aplicado:
| Lugar | Arquivo | O que mostra |
|---|---|---|
| Topo das quatro páginas | `index.html`, `sobre.html`, `status/index.html`, `gente.html` (`.marca` + `svg.marca-linha`) e `estilo.css` | nome e a linha com o laço, sem o endereço |
| PNG dos gráficos do painel | `site/assets/graficos.js` | nome, linha com o laço saindo pela direita, endereço centrado |
| PNG do mapa da Gente | `site/assets/gente.js` | o mesmo, com as mesmas medidas |

Medidas de referência (letra de 24 px nos PNG): laço de raio 6 px, centro a 36 px do fim do nome, linha 21 px
abaixo da base das letras, endereço em Figtree 15 px, 24 px abaixo da linha. No topo do site a mesma
proporção, na escala de 21/24.

**Topo no celular:** marca, áreas (Painel, Gente), tema e idioma agora cabem numa linha. Para isso os
botões encolhem e o de idioma mostra só a sigla (EN ou PT); o nome completo continua no rótulo para leitor
de tela. O topo passou de 123 px (três linhas) para 89 px, já contando a linha do menu.

## 2. Conferência dos números

### O que o verificador passou a cobrir
`tests/verify_gente.py` ganhou o modo `--tela`. Com o servidor local no ar, a página entrega o que está na
tela (`rbTelaGente()`), o servidor grava em `.cache/tela.json` e o verificador confere contra o IBGE, pela
API `servicodados`, sem importar nada do pipeline. Uma cópia da captura está em
`docs/verificacao-gente-tela.json`.

| Camada | O que é conferido | Conferências |
|---|---|---|
| Dados | todos os valores de `recortes.json` e `cidades.json`, bases, somas, percentuais, pessoas desenhadas, posição de 25 municípios | 339 |
| Tela: números marcados | cada um dos 132 números com `data-gente`: o valor marcado contra o oficial e o texto exibido contra o valor (arredondamento) | 264 |
| Tela: títulos | o número calculado no título de cada uma das 12 seções, refeito a partir dos valores oficiais | 12 |
| Tela: texto corrido | 12 números calculados que aparecem nos parágrafos (percentuais, milhões, contagens de municípios) | 12 |
| **Total** | | **627** |

**Resultado: 627 de 627 conferências passaram, 0 avisos.** Relatório em `docs/verificacao-gente.json`.

### Teste de sabotagem da tela
Numa cópia da captura plantei cinco erros: mulheres com 109 milhões (o número do vídeo), o texto da
agropecuária como "19,0", Manaus com 2,9 milhões, o título da religião com 86,0% e um número marcado que não
existe. O verificador acusou os cinco e saiu com código 1.

### Testes automatizados
76 passaram, 1 pulado (o pulado já existia antes da página Gente).

## 3. Revisão cética: o que conferi à mão e o que encontrei

1. **PNG dos gráficos do painel.** Na Fase 3 eu não tinha aberto um gráfico para baixar. Agora baixei o do
   termômetro: sai sem erro, com o nome, a linha com o laço sem tocar no "m" e o endereço centrado.
2. **Marca alargando o topo.** A primeira versão da linha no topo deixava a marca com 400 px de largura,
   empurrando as áreas para a linha de baixo. Corrigido (a linha agora acompanha a largura do nome).
3. **Números somados de percentuais já arredondados.** "Pardos e pretos somam 55,5%" e "católicos e
   evangélicos somam 83,6%" somam dois percentuais de duas casas. Refazendo pela soma dos valores absolutos
   dá 55,51% e 83,60%: mesma resposta com uma casa. O verificador refaz essa conta.
4. **Legenda da renda.** Os valores de cada faixa (R$ 451, R$ 1.490, R$ 4.609, R$ 15.214) aparecem duas
   vezes na tela, na lista e na tabela final; as duas ocorrências estão marcadas e conferem.
5. **Tabela final.** Repete os números das seções com as mesmas marcas; por isso a tela tem 132 números
   marcados para cerca de 70 valores distintos. Todos conferem.

## 4. O que esta fase não cobre

- **Inglês.** A conferência da tela foi feita em português. Os números são os mesmos objetos nas duas
  línguas, mas o formato inglês (ponto decimal) não passou pelo verificador.
- **O desenho.** O verificador confere quantas pessoas cada grupo deve ter; não confere se o canvas desenhou
  essa quantidade. A conta é a mesma função, mas não há teste que conte os bonecos na tela.
- **Celular de verdade.** Toque, pinça, duplo toque e fluidez continuam sem teste: o navegador usado roda a
  página em segundo plano.
- **Leitor de tela e movimento reduzido:** implementados, não testados.
- **Rótulos sobrepostos:** dependem do tamanho da tela e do giro; não há teste automático.

## 5. Pendências para a publicação (Fase 5)

1. Ler os termos de uso das malhas e da API de localidades do IBGE.
2. Apontar o domínio leituraeconomica.com para o site (os PNG já saem com ele).
3. Decidir o que vai no commit: `data/gente/` gerado nesta máquina entra, por decisão de coleta única.
4. O `publicar.yml` republica o site quando `site/` muda; o cabeçalho novo, o logo e os PNG do painel vão
   junto com a página Gente no mesmo envio.
5. Ver a página num celular de verdade antes de publicar.
