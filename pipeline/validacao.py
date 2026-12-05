"""Validação antes de gravar. Se houver erro, o pipeline mantém o último JSON válido e abre alerta.

Regras:
1. tipos: data ISO válida, valor numérico finito;
2. datas em ordem estritamente crescente, sem repetição e sem data futura;
3. limites absolutos opcionais do catálogo (`minimo`, `maximo`);
4. salto implausível: para cada ponto NOVO (data posterior à última gravada), a variação contra o
   ponto anterior é comparada com a distribuição das variações históricas da própria série, em
   escore-z robusto (mediana e desvio absoluto mediano). Acima de `limiar_salto` (padrão 12) = erro;
5. comparação com o valor anterior: pontos já gravados cujo valor mudou são contados como revisão
   (aviso). Se mais da metade do trecho sobreposto mudou de uma vez, é erro (sinal de troca de
   base ou de unidade), a menos que o catálogo marque `revisao_ampla_ok`.
"""
from __future__ import annotations

import math
import statistics
from datetime import date, timedelta

LIMIAR_SALTO_PADRAO = 12.0
MIN_HISTORICO = 30
TOLERANCIA_REVISAO = 1e-9


def _escala_robusta(variacoes: list[float]) -> float:
    mediana = statistics.median(variacoes)
    mad = statistics.median(abs(v - mediana) for v in variacoes)
    escala = 1.4826 * mad
    if escala == 0:  # série em degraus (ex.: meta Selic): usa a média dos módulos não nulos
        nao_nulos = [abs(v) for v in variacoes if v != 0]
        escala = statistics.mean(nao_nulos) if nao_nulos else 0.0
    return escala


def validar(spec: dict, novas: list[tuple[str, float]], antigas: list[tuple[str, float]],
            hoje: date | None = None) -> tuple[list[str], list[str]]:
    """Devolve (erros, avisos). `novas` é a série completa já mesclada; `antigas`, a gravada."""
    erros: list[str] = []
    avisos: list[str] = []
    hoje = hoje or date.today()
    if not novas:
        return ["serie vazia"], avisos

    # 1 e 2: tipos e ordem
    anterior = ""
    for d, v in novas:
        try:
            date.fromisoformat(d)
        except (TypeError, ValueError):
            erros.append(f"data invalida: {d!r}")
            continue
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
            erros.append(f"valor nao numerico em {d}: {v!r}")
        if d <= anterior:
            erros.append(f"datas fora de ordem ou repetidas: {anterior} -> {d}")
        anterior = d
    if erros:
        return erros[:5], avisos
    if novas[-1][0] > (hoje + timedelta(days=1)).isoformat():
        erros.append(f"data futura: {novas[-1][0]}")

    # 3: limites absolutos
    for chave, teste in (("minimo", lambda v, lim: v < lim), ("maximo", lambda v, lim: v > lim)):
        if spec.get(chave) is not None:
            fora = [(d, v) for d, v in novas if teste(v, spec[chave])]
            if fora:
                erros.append(f"{len(fora)} valor(es) alem do {chave} {spec[chave]}: ex. {fora[-1]}")

    # 4: salto implausível nos pontos novos
    ultima_gravada = antigas[-1][0] if antigas else None
    if ultima_gravada and not spec.get("sem_teste_salto"):
        valores = [v for _, v in novas]
        datas = [d for d, _ in novas]
        base = [valores[i] - valores[i - 1] for i in range(1, len(valores)) if datas[i] <= ultima_gravada]
        if len(base) >= MIN_HISTORICO:
            escala = _escala_robusta(base)
            mediana = statistics.median(base)
            limiar = spec.get("limiar_salto", LIMIAR_SALTO_PADRAO)
            for i in range(1, len(valores)):
                if datas[i] > ultima_gravada and escala > 0:
                    z = abs((valores[i] - valores[i - 1]) - mediana) / escala
                    if z > limiar:
                        erros.append(f"salto implausivel em {datas[i]}: {valores[i - 1]} -> {valores[i]} "
                                     f"(z robusto = {z:.1f}, limite {limiar})")

    # 5: comparação com o que já estava gravado
    if antigas:
        mapa = dict(novas)
        comuns = [(d, v) for d, v in antigas if d in mapa]
        sumiram = len(antigas) - len(comuns)
        if sumiram:
            erros.append(f"{sumiram} observacao(oes) gravada(s) desapareceram")
        revisadas = [(d, v, mapa[d]) for d, v in comuns
                     if abs(mapa[d] - v) > TOLERANCIA_REVISAO * max(1.0, abs(v))]
        if revisadas:
            d, velho, novo = revisadas[-1]
            avisos.append(f"{len(revisadas)} valor(es) revisado(s); ultimo: {d} {velho} -> {novo}")
            if (len(comuns) >= 12 and len(revisadas) > 0.5 * len(comuns)
                    and not spec.get("revisao_ampla_ok")):
                erros.append(f"revisao ampla: {len(revisadas)} de {len(comuns)} valores mudaram "
                             "(possivel troca de base ou unidade)")
    return erros, avisos
