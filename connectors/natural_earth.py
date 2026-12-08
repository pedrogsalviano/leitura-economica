"""Natural Earth — contorno dos continentes (terra, escala 1:110 milhões).

NÃO é fonte oficial de dado. É desenho de fundo do globo da página Gente, exceção decidida pelo
Pedro em 08/12/2026: a malha do IBGE só cobre o Brasil. Natural Earth é domínio público
(https://www.naturalearthdata.com/about/terms-of-use/). Nenhum número do site sai daqui.

A versão é fixa (etiqueta do repositório oficial) para o contorno não mudar sem aviso.
"""
from __future__ import annotations

from .base import ErroFonte, Http

VERSAO = "v5.1.2"
URL = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{VERSAO}/geojson/ne_110m_land.geojson"
DIA = 24 * 3600


def continentes(http: Http, casas: int = 2) -> list[list[list[float]]]:
    """Anéis externos dos polígonos de terra, com as coordenadas arredondadas."""
    geo = http.json(URL, timeout=180, ttl=90 * DIA)
    aneis = []
    for f in geo.get("features", []):
        g = f["geometry"]
        poligonos = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in poligonos:
            anel, anterior = [], None
            for lon, lat in p[0]:
                ponto = [round(lon, casas), round(lat, casas)]
                if ponto != anterior:
                    anel.append(ponto)
                anterior = ponto
            if len(anel) >= 4:
                aneis.append(anel)
    if len(aneis) < 50:
        raise ErroFonte(f"Natural Earth: vieram so {len(aneis)} poligonos de terra")
    return aneis
