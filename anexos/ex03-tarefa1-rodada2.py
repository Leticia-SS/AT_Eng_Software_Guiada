"""Tarefa 1: calcular o tempo base de deslocamento (somente biblioteca padrão).

Decisões de projeto:
- Sem acesso a rede/serviço de geocodificação (resultado precisa ser determinístico),
  a localização é feita por uma base local de endereços (`BASE_ENDERECOS`) ou por
  coordenadas explícitas no formato "lat,lon". Também é possível injetar outro
  localizador via parâmetro `localizador`.
- Distância: haversine * fator de sinuosidade; tempo = distância / velocidade média.
- O tempo é arredondado para cima e tem mínimo de 1 minuto (duração sempre positiva).
  Como ceil() e max() são monótonas, mais distância nunca diminui o tempo.
- Endereço inválido ou não localizável => exceção explícita. Nenhum valor padrão.
"""

import math
import re
import unicodedata
from typing import Callable, Tuple

Coordenada = Tuple[float, float]

RAIO_TERRA_KM = 6371.0088
FATOR_SINUOSIDADE = 1.3        # rua real é mais longa que a linha reta
VELOCIDADE_MEDIA_KMH = 30.0    # velocidade média urbana
TEMPO_MINIMO_MIN = 1           # duração precisa ser positiva
TAMANHO_MAXIMO_ENDERECO = 300


class EnderecoInvalidoError(ValueError):
    """O endereço não é uma string utilizável (tipo errado, vazio, malformado)."""


class EnderecoNaoLocalizavelError(LookupError):
    """O endereço tem formato válido, mas não foi possível localizá-lo."""


# Base local de exemplo (chaves já normalizadas). Amplie com registrar_endereco().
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


def _haversine_km(a: Coordenada, b: Coordenada) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * RAIO_TERRA_KM * math.asin(min(1.0, math.sqrt(h)))


def calcular_tempo_base(
    endereco_origem: str,
    endereco_destino: str,
    *,
    localizador: Callable[[str], Coordenada] = localizar_local,
) -> int:
    """Retorna o tempo base de deslocamento, em minutos inteiros positivos.

    Levanta:
        EnderecoInvalidoError: endereço não-string, vazio ou malformado.
        EnderecoNaoLocalizavelError: endereço válido, porém não localizado.
    """
    origem = _validar(endereco_origem, "origem")
    destino = _validar(endereco_destino, "destino")

    try:
        c_origem = localizador(origem)
        c_destino = localizador(destino)
    except (EnderecoInvalidoError, EnderecoNaoLocalizavelError):
        raise
    except Exception as exc:  # localizador injetado falhou: erro explícito, sem fallback
        raise EnderecoNaoLocalizavelError(f"Falha ao localizar endereço: {exc}") from exc

    distancia_km = _haversine_km(c_origem, c_destino) * FATOR_SINUOSIDADE
    minutos = math.ceil(distancia_km / VELOCIDADE_MEDIA_KMH * 60)
    return max(TEMPO_MINIMO_MIN, minutos)


if __name__ == "__main__":
    print(calcular_tempo_base("Praça Mauá, Rio de Janeiro", "Maracanã, Rio de Janeiro"))
