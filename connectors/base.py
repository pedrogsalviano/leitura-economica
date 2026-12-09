"""Núcleo comum dos conectores: HTTP com novas tentativas, timeout, cache em disco e logs.

Contrato de todo conector (um módulo por fonte):

    coletar(http, series, inicio, fim) -> dict[id_da_serie, list[(data_iso, valor)] | Exception]

- `series` é a lista de entradas do catálogo (pipeline/catalogo.py) daquela fonte.
- `inicio` e `fim` são `datetime.date`. Carga histórica = inicio 2013-01-01; coleta incremental =
  inicio próximo da última data gravada (o pipeline decide).
- Uma série que falha devolve a exceção no lugar da lista; as outras séries seguem normalmente.
"""
from __future__ import annotations

import hashlib
import logging
import os
import random
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import requests

log = logging.getLogger("riobrembo")

INICIO_HISTORICO = date(2013, 1, 1)
AGENTE = "RioBrembo/0.1 (painel economico; coleta diaria)"


class ErroFonte(Exception):
    """A fonte respondeu algo inesperado (erro HTTP, formato novo, série inexistente)."""


class NaoPublicado(ErroFonte):
    """O dado do período pedido ainda não foi publicado. Não é falha: tenta-se na próxima coleta."""


class SemChave(ErroFonte):
    """A fonte exige uma chave de API que não está configurada (ex.: FRED_API_KEY)."""


class Http:
    """Cliente HTTP único do pipeline.

    - novas tentativas com espera exponencial (2 s, 4 s, 8 s… + ruído) em erro de rede, 429, 5xx,
      e em resposta vazia (o SGS do BCB às vezes devolve 304 sem corpo);
    - timeout em toda chamada;
    - cache em disco opcional (ttl em segundos) para arquivos grandes baixados mais de uma vez no
      mesmo dia (ZIP do BEA, CSV do Tesouro Direto, boletim da B3).
    """

    def __init__(self, cache_dir: str | os.PathLike | None = ".cache/http", tentativas: int = 4,
                 timeout: float = 60.0, espera_base: float = 2.0, dormir=time.sleep):
        self.sessao = requests.Session()
        self.sessao.headers["User-Agent"] = AGENTE
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.tentativas = tentativas
        self.timeout = timeout
        self.espera_base = espera_base
        self._dormir = dormir
        self.chamadas = 0

    # -- cache ---------------------------------------------------------------------------------
    def _caminho_cache(self, chave: str) -> Path | None:
        if not self.cache_dir:
            return None
        return self.cache_dir / (hashlib.sha1(chave.encode("utf-8")).hexdigest() + ".bin")

    def _ler_cache(self, chave: str, ttl: float) -> bytes | None:
        caminho = self._caminho_cache(chave)
        if ttl <= 0 or not caminho or not caminho.exists():
            return None
        if time.time() - caminho.stat().st_mtime > ttl:
            return None
        return caminho.read_bytes()

    def _gravar_cache(self, chave: str, corpo: bytes) -> None:
        caminho = self._caminho_cache(chave)
        if caminho:
            caminho.parent.mkdir(parents=True, exist_ok=True)
            tmp = caminho.with_suffix(".tmp")
            tmp.write_bytes(corpo)
            tmp.replace(caminho)

    # -- chamadas ------------------------------------------------------------------------------
    def bytes(self, url: str, *, metodo: str = "GET", params=None, dados=None, json=None,
              cabecalhos=None, ttl: float = 0, aceitar_vazio: bool = False,
              aceitar_status: tuple[int, ...] = (), timeout: float | None = None,
              tentativas: int | None = None) -> bytes:
        chave = f"{metodo} {url} {sorted((params or {}).items())} {dados} {json}"
        em_cache = self._ler_cache(chave, ttl)
        if em_cache is not None:
            log.debug("cache: %s", url)
            return em_cache
        ultimo_erro: Exception | None = None
        total = tentativas or self.tentativas
        for tentativa in range(1, total + 1):
            try:
                self.chamadas += 1
                r = self.sessao.request(metodo, url, params=params, data=dados, json=json,
                                        headers=cabecalhos, timeout=timeout or self.timeout)
                if r.status_code in aceitar_status:
                    return r.content
                if r.status_code == 429 or r.status_code >= 500:
                    raise ErroFonte(f"HTTP {r.status_code} em {url}")
                if r.status_code == 304 or (r.status_code == 200 and not r.content and not aceitar_vazio):
                    raise ErroFonte(f"resposta vazia (HTTP {r.status_code}) em {url}")
                if r.status_code >= 400:
                    # 4xx não melhora com nova tentativa
                    raise _ErroDefinitivo(f"HTTP {r.status_code} em {url}: {r.text[:200]!r}")
                if ttl > 0:
                    self._gravar_cache(chave, r.content)
                return r.content
            except _ErroDefinitivo as e:
                raise ErroFonte(str(e)) from None
            except (requests.RequestException, ErroFonte) as e:
                ultimo_erro = e
                if tentativa < total:
                    espera = self.espera_base * 2 ** (tentativa - 1) + random.uniform(0, 1)
                    log.warning("tentativa %d/%d falhou (%s); nova tentativa em %.0f s",
                                tentativa, total, e, espera)
                    self._dormir(espera)
        raise ErroFonte(f"falhou apos {total} tentativas: {ultimo_erro}")

    def texto(self, url: str, *, codificacao: str = "utf-8", **kw) -> str:
        return self.bytes(url, **kw).decode(codificacao, errors="replace")

    def json(self, url: str, **kw):
        import json as _json
        corpo = self.bytes(url, **kw)
        try:
            return _json.loads(corpo.decode("utf-8-sig"))
        except ValueError as e:
            raise ErroFonte(f"JSON invalido em {url}: {corpo[:120]!r}") from e


class _ErroDefinitivo(Exception):
    pass


# -- utilidades de data e número ------------------------------------------------------------------
def iso(d: date) -> str:
    return d.isoformat()


def de_br(texto: str) -> str:
    """'04/12/2026' -> '2026-12-04'."""
    return datetime.strptime(texto.strip(), "%d/%m/%Y").date().isoformat()


def numero_br(texto: str) -> float:
    """'1.234,56' -> 1234.56 ; '7,06E-02' -> 0.0706."""
    return float(texto.strip().replace(".", "").replace(",", "."))


def dias_uteis(inicio: date, fim: date) -> list[date]:
    """Segunda a sexta entre inicio e fim (feriados não são descontados: a fonte devolve vazio)."""
    dias, d = [], inicio
    while d <= fim:
        if d.weekday() < 5:
            dias.append(d)
        d += timedelta(days=1)
    return dias


def ordenar(obs: dict[str, float] | list[tuple[str, float]]) -> list[tuple[str, float]]:
    pares = obs.items() if isinstance(obs, dict) else obs
    return sorted(dict(pares).items())
