# 06 — Regra de Taylor (Brasil e EUA)

Código: `analise/taylor.py` · Saída: `data/analise/taylor.json`

## Brasil
Forma prospectiva (o BCB reage à inflação esperada, não à passada; Minella et al., 2003), com os coeficientes
de Taylor (1993):

`i = r* + π_e + 0,5 (π_e − meta) + 0,5 × hiato`

- **π_e**: mediana Focus do IPCA 12 meses à frente (suavizada).
- **meta**: meta do CMN (SGS 13521), ponderada pelos meses do horizonte de 12 meses que caem em cada ano.
- **Juro neutro r\*** — três variantes, todas de dados oficiais (nenhuma constante escolhida a dedo):
  1. *Focus de longo prazo*: (1 + Selic Focus t+3)/(1 + IPCA Focus t+3) − 1;
  2. *média histórica do juro real ex-ante* (Selic / Focus 12m) desde 2013 até a data;
  3. *juro real de 10 anos de mercado* (curva IPCA+ da nota 04) — inclui prêmio de prazo, é o teto natural.
- **Hiato** — duas variantes:
  1. *HP unilateral* (λ = 1600) no log do PIB dessaz. desde 1996 (SIDRA 1621): em cada trimestre, o ponto
     final de um HP estimado só com dados até ali (evita olhar o futuro, mas tem viés de ponta);
  2. *hiato pelo desemprego*: desvio da desocupação de sua tendência HP unilateral, convertido em hiato do
     produto pelo **coeficiente de Okun estimado** nos próprios dados (−1,0 hoje).
- Publicamos as 6 combinações, a **mediana** e a faixa; e uma versão **com suavização**
  `i_t = 0,85 × Selic_{t−1} + 0,15 × regra_t` (Clarida, Galí e Gertler, 2000), que descreve melhor o ritmo
  de ajuste de bancos centrais.
- Aproximação: a regra soma juro real e inflação (forma linear de Taylor); com juros de 15% o erro contra
  Fisher composto é < 1 p.p. e foi mantido por comparabilidade com a literatura.

## EUA
`i = r* + π + 0,5 (π − 2) + b × hiato`, π = PCE núcleo 12m (BEA), hiato = 2 × (u* − u) (lei de Okun, como
no Monetary Policy Report do Fed), u* = taxa natural de longo prazo do CBO (FRED NROU; nas execuções sem
chave do FRED cai para tendência HP unilateral, registrado em `origem_u_estrela`).
- b = 0,5 (Taylor, 1993) e b = 1,0 ("balanced approach", Yellen, 2012).
- r* = 2,0 (valor original de Taylor, 1993) e r* = 0,5 (baixo, refletindo a queda do juro neutro estimada
  pela literatura — Holston, Laubach e Williams, 2017). São **hipóteses explícitas**, não estimativas nossas.

## Limites (revisor cético)
- O HP tem problemas conhecidos (Hamilton, 2018), sobretudo na ponta; por isso há uma segunda medida de hiato
  e a faixa entre variantes é publicada.
- Regras de Taylor descrevem, não prescrevem: o site deve chamar de "referência", nunca de "Selic correta".

## Referências
- Taylor, J. B. (1993). Discretion versus policy rules in practice. *Carnegie-Rochester Conference Series on
  Public Policy*, 39, 195–214.
- Clarida, R., Galí, J. e Gertler, M. (2000). Monetary policy rules and macroeconomic stability: Evidence and
  some theory. *Quarterly Journal of Economics*, 115(1), 147–180.
- Minella, A., Freitas, P. S., Goldfajn, I. e Muinhos, M. K. (2003). Inflation targeting in Brazil:
  Constructing credibility under exchange rate volatility. *Journal of International Money and Finance*,
  22(7), 1015–1040.
- Holston, K., Laubach, T. e Williams, J. C. (2017). Measuring the natural rate of interest: International
  trends and determinants. *Journal of International Economics*, 108, S59–S75.
- Hodrick, R. J. e Prescott, E. C. (1997). Postwar U.S. business cycles: An empirical investigation.
  *Journal of Money, Credit and Banking*, 29(1), 1–16.
- Hamilton, J. D. (2018). Why you should never use the Hodrick-Prescott filter. *Review of Economics and
  Statistics*, 100(5), 831–843.
- Okun, A. M. (1962). Potential GNP: Its measurement and significance. *Proceedings of the Business and
  Economic Statistics Section*, American Statistical Association, 98–104.
- Yellen, J. L. (2012). Perspectives on monetary policy. Discurso no Boston Economic Club, 6 jun. 2012.
