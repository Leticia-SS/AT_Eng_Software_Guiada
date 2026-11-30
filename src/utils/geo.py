"""Funções geográficas compartilhadas: localização de endereço e distância haversine.

Consolidado na Rodada 5 do Exercício 5 para evitar duplicação com o
calcular_tempo_base do Exercício 3.
"""

import math
import re
import unicodedata
from typing import Tuple

Coordenada = Tuple[float, float]

RAIO_TERRA_KM = 6371.0088
TAMANHO_MAXIMO_ENDERECO = 300


class EnderecoInvalidoError(ValueError):
    """O endereço não é uma string utilizável (tipo errado, vazio, malformado)."""


class EnderecoNaoLocalizavelError(LookupError):
    """O endereço tem formato válido, mas não foi possível localizá-lo."""


BASE_ENDERECOS = {
    "praca maua, rio de janeiro": (-22.8964, -43.1800),
    "cristo redentor, rio de janeiro": (-22.9519, -43.2105),
    "pao de acucar, rio de janeiro": (-22.9493, -43.1566),
    "maracana, rio de janeiro": (-22.9121, -43.2302),
    "praia de copacabana, rio de janeiro": (-22.9711, -43.1822),
    "aeroporto santos dumont, rio de janeiro": (-22.9105, -43.1631),
    "avenida paulista, 1000, sao paulo": (-23.5614, -46.6559),
}

_RE_COORDENADA = re.compile(
    r"^\s*([+-]?\d{1,3}(?:\.\d+)?)\s*,\s*([+-]?\d{1,3}(?:\.\d+)?)\s*$"
)


def _normalizar(endereco: str) -> str:
    """Minúsculas, sem acentos, espaços colapsados."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", endereco)
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sem_acento).strip().casefold()


def _validar(endereco, rotulo: str) -> str:
    if not isinstance(endereco, str):
        raise EnderecoInvalidoError(f"{rotulo}: esperado str, recebido {type(endereco).__name__}.")
    texto = endereco.strip()
    if not texto:
        raise EnderecoInvalidoError(f"{rotulo}: endereço vazio.")
    if len(texto) > TAMANHO_MAXIMO_ENDERECO:
        raise EnderecoInvalidoError(f"{rotulo}: endereço excede {TAMANHO_MAXIMO_ENDERECO} caracteres.")
    if not any(c.isalnum() for c in texto):
        raise EnderecoInvalidoError(f"{rotulo}: endereço sem letras ou números.")
    return texto


def registrar_endereco(endereco: str, latitude: float, longitude: float) -> None:
    """Adiciona um endereço à base local."""
    texto = _validar(endereco, "endereço")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise EnderecoInvalidoError("Coordenadas fora do intervalo válido.")
    BASE_ENDERECOS[_normalizar(texto)] = (float(latitude), float(longitude))


def localizar_local(endereco: str) -> Coordenada:
    """Localizador padrão: coordenada explícita 'lat,lon' ou consulta à base local."""
    m = _RE_COORDENADA.match(endereco)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise EnderecoInvalidoError(f"Coordenadas fora do intervalo válido: {endereco!r}.")
        return lat, lon

    coord = BASE_ENDERECOS.get(_normalizar(endereco))
    if coord is None:
        raise EnderecoNaoLocalizavelError(f"Endereço não localizável: {endereco!r}.")
    return coord


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distância em km entre dois pontos, assinatura de 4 floats (Rodada 2)."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.asin(math.sqrt(min(1.0, a)))
    return RAIO_TERRA_KM * c
