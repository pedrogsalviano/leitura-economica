# Página Gente: Fase 3 (página completa)

Data: 08/12/2026. Situação: página completa rodando só no servidor local. Nada commitado nem publicado.

Ver: `.venv\Scripts\python tests\servidor_local.py` e abrir http://localhost:8765/site/gente.html

## Decisões do Pedro para esta fase

- Recortes com muitos grupos: tinta e tinta fina alternadas, com rótulo; clicar na legenda destaca o grupo
  no mapa. Sempre legível.
- Renda: do mais claro ao mais escuro; aberto a outra solução gráfica.
- Todo PNG baixado leva o endereço **leituraeconomica.com**, também nos gráficos do painel econômico.
- Gente ganha destaque próprio: o site passa a ter áreas (Painel e Gente hoje; outras depois, como um
  fiscal didático), e Gente tem o seu menu de temas, como o painel tem o de seções.
- Sem chamada dentro do painel; só o botão no topo. Download em PNG já nesta versão.

## O que foi feito

### Cabeçalho do site (muda o que está no ar, mas só localmente)
- Ao lado da marca, as **áreas do site**: Painel e Gente, com o lápis vermelho marcando onde o leitor
  está. Aparece em `index.html`, `sobre.html`, `status/index.html` e `gente.html`; nas duas páginas de apoio
  substitui o "← Voltar ao painel".
- Em Gente, a segunda linha do topo é o menu **Temas** (12 itens), igual ao menu Seções do painel: aberto
  em tela larga, recolhido no celular, com o tema atual marcado.
- Acrescentar uma área nova no futuro é uma linha no bloco `<nav class="areas">` de cada página.

### As 12 seções
População, sexo, idade, cor ou raça, cidade ou campo, trabalho, setores, renda, escolaridade, internet,
religião e cidades. Cada uma com assunto, título que diz a conclusão, texto curto, lista de grupos, nota de
fonte e referência, em português e inglês.

- **Idade:** as crianças (0 a 14) são desenhadas menores.
- **Escolaridade, internet e religião:** quem está fora da base (menores de 25 ou de 10 anos) sai para o
  mar, apagado, como no setor.
- **Cores:** até 4 grupos, as quatro séries do estilo; 5 grupos (cor ou raça), as quatro mais a tinta fina;
  acima disso (religião), tinta e tinta fina alternadas, e quem identifica o grupo é o rótulo.

### Renda
Cinco faixas da população em fila, da menor para a maior renda por pessoa do domicílio, da mais clara à mais
escura: os 10% de menor renda, de 10% a 50%, de 50% a 90%, de 90% a 99% e o 1% do topo. No mapa, em vez de
um rótulo por faixa, uma **régua**: o valor em reais em cada divisa (R$ 451, R$ 1.490, R$ 4.609, R$ 15.214),
acima do desenho e ligado por um risco. Só a divisa da metade é a lápis vermelho; as outras são tinta fina.
A primeira tentativa, com um rótulo dentro de cada faixa, ficou ilegível e foi descartada.

### Destaque pela legenda
Cada linha da lista de grupos é um botão. Clicar apaga os outros grupos no mapa (ficam a 14% de opacidade),
mantém só o rótulo do escolhido e marca a linha; clicar de novo desfaz. Funciona por teclado. Trocar de
seção desfaz o destaque.

### Download em PNG
- **Mapa:** botão "Baixar PNG" no palco. Sai em papel branco, na vista que está na tela (giro, aproximação e
  destaque incluídos), com assunto, título, legenda, fonte, a marca e **leituraeconomica.com**.
- **Gráficos do painel:** o PNG de todo gráfico passou a levar leituraeconomica.com sob a marca
  (`site/assets/graficos.js`).

### Acabamentos
- Tabela "Todos os números desta página" no fim: tema, grupo, valor, percentual da base, tabela do IBGE e
  referência, com as 22 cidades de mais de 800 mil habitantes.
- Grupo que existe mas ficou sem pessoa desenhada (cor sem declaração, atividades mal definidas): boneco
  tracejado na lista e o aviso "sem pessoa no desenho".
- Teclado no mapa: setas giram (na abertura e nas cidades), "+" e "−" aproximam, "0" volta.
- Saíram o aviso de protótipo e o `noindex`.

## O que foi conferido no navegador

- Tela larga: cabeçalho com áreas e menu de temas; idade, renda (régua) e religião (destaque de
  "Evangélicas" pela legenda); 12 seções e 132 números marcados para conferência.
- PNG do mapa: gerado sem erro (2400 x 2360 px), com título, legenda, fonte, marca e endereço; o estado da
  tela volta ao que era depois do download.
- Celular (375 px): sem rolagem horizontal no painel e em Gente; o tema muda quando o título entra na área
  de texto.
- Testes automatizados: 76 passaram, 1 pulado.

## O que não foi conferido

- O PNG dos gráficos do painel com o endereço novo: a mudança é de três linhas e não abri um gráfico para
  baixar.
- Fluidez, toque, pinça e duplo toque em celular de verdade (mesma limitação do navegador de teste).
- Leitor de tela e movimento reduzido.
- Cada número da tela contra o IBGE: é a Fase 4.

## Problemas conhecidos e pontos de atenção

1. **O endereço leituraeconomica.com.** Hoje o site está em pedrogsalviano.github.io/leitura-economica. Os
   PNG já saem com o domínio novo; ele precisa estar apontando para o site antes de publicar.
2. **Topo alto no celular.** Com as áreas, o topo ocupa três linhas (123 px). Cabe, mas tira espaço do mapa.
3. **Texto do Sobre.** Ainda diz que os dados são coletados todo dia. Falta uma frase dizendo que a Gente
   tem dados congelados. Não mexi no texto do Sobre sem você ver.
4. **Sete rótulos na religião.** Os três grupos menores empilham rótulos pequenos no canto leste; quando não
   há espaço, o rótulo some e fica só na lista.
5. **Rodapé das páginas antigas.** Não ganhou link para Gente; o acesso é pelo topo.

## O que falta (fases seguintes)

- **Fase 4, conferência:** `verify_gente.py --tela` (comparar os 132 números marcados na tela com o IBGE),
  revisão cética de cada seção, teste em celular de verdade.
- **Fase 5, publicação:** ler os termos de uso das malhas do IBGE, apontar o domínio, commit e push (o
  `data/gente/` local vai junto, por decisão de coleta única).
