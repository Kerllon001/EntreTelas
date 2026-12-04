"""Segmentação de diferenças visuais em capturas alinhadas de uma interface."""

from dataclasses import dataclass
from io import BytesIO
from numbers import Integral
from pathlib import Path
from time import perf_counter
from typing import BinaryIO

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, UnidentifiedImageError


MAX_PIXELS = 4_000_000
MAX_LADO = 8192
MAX_BYTES = 32 * 1024 * 1024
LIMIAR_PADRAO = 24
AREA_MINIMA_PADRAO = 40

Caixa = tuple[int, int, int, int]


@dataclass
class Resultado:
    """As caixas usam (x inicial, y inicial, x final exclusivo, y final exclusivo)."""

    caixas: list[Caixa]
    mascara: Image.Image
    anotada: Image.Image
    pixels_alterados: int
    tempo_ms: float


def _validar_dimensoes(imagem: Image.Image) -> None:
    largura, altura = imagem.size
    if min(largura, altura) < 1 or max(largura, altura) > MAX_LADO or largura * altura > MAX_PIXELS:
        raise ValueError("Use imagens de até 4 milhões de pixels e até 8192 pixels em cada lado.")


def _preparar_rgb(imagem: Image.Image) -> Image.Image:
    _validar_dimensoes(imagem)
    if imagem.getexif().get(274, 1) != 1:
        imagem = ImageOps.exif_transpose(imagem)
    if "A" in imagem.getbands() or "transparency" in imagem.info:
        camada = imagem.convert("RGBA")
        fundo = Image.new("RGB", camada.size, "white")
        fundo.paste(camada, mask=camada.getchannel("A"))
        return fundo
    return imagem.convert("RGB")


def abrir_imagem(origem: str | Path | bytes | BinaryIO) -> Image.Image:
    """Valida o formato pelo conteúdo e devolve a imagem decodificada em RGB."""
    try:
        if isinstance(origem, bytes):
            tamanho = len(origem)
            origem = BytesIO(origem)
        elif isinstance(origem, (str, Path)):
            tamanho = Path(origem).stat().st_size
        else:
            origem.seek(0, 2)
            tamanho = origem.tell()
            origem.seek(0)
        if tamanho > MAX_BYTES:
            raise ValueError("Cada arquivo deve ter até 32 MiB.")
        with Image.open(origem, formats=("PNG", "JPEG")) as imagem:
            _validar_dimensoes(imagem)
            if getattr(imagem, "n_frames", 1) != 1:
                raise ValueError("Selecione uma imagem estática. PNG animado não é aceito.")
            imagem.load()
            return _preparar_rgb(imagem)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, EOFError) as erro:
        raise ValueError("Não foi possível ler a imagem. Escolha um PNG ou JPEG válido e acessível.") from erro


def _inteiro_no_intervalo(valor: int, minimo: int, maximo: int, nome: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, Integral) or not minimo <= valor <= maximo:
        raise ValueError(f"{nome} deve ser um inteiro de {minimo} a {maximo}.")
    return int(valor)


def _rotular(grupos: np.ndarray) -> np.ndarray:
    """Rotula componentes de 8 vizinhos comparando faixas entre linhas adjacentes."""
    altura, largura = grupos.shape
    rotulos = np.zeros((altura, largura), dtype=np.int32)
    pais = [0]  # O rótulo zero identifica o fundo.

    def raiz(rotulo: int) -> int:
        while pais[rotulo] != rotulo:
            pais[rotulo] = pais[pais[rotulo]]
            rotulo = pais[rotulo]
        return rotulo

    anterior = []
    linha_com_bordas = np.zeros(largura + 2, dtype=bool)
    for y, linha in enumerate(grupos):
        linha_com_bordas[1:-1] = linha
        extremos = np.flatnonzero(linha_com_bordas[1:] != linha_com_bordas[:-1]).tolist()
        atual = []
        indice = 0
        for inicio, fim in zip(extremos[::2], extremos[1::2]):
            while indice < len(anterior) and anterior[indice][1] < inicio:
                indice += 1
            vizinho = indice
            rotulo = 0
            # Extremos iguais também se conectam: os pixels se tocam na diagonal.
            while vizinho < len(anterior) and anterior[vizinho][0] <= fim:
                outro = raiz(anterior[vizinho][2])
                if rotulo:
                    pais[outro] = rotulo
                else:
                    rotulo = outro
                vizinho += 1
            if not rotulo:
                rotulo = len(pais)
                pais.append(rotulo)
            rotulos[y, inicio:fim] = rotulo
            atual.append((inicio, fim, rotulo))
        anterior = atual
    raizes = np.array([raiz(i) for i in range(len(pais))], dtype=np.int32)
    return raizes[rotulos]


def _filtrar_regioes(bruta: np.ndarray, area_minima: int) -> tuple[np.ndarray, list[Caixa]]:
    if not bruta.any():
        return bruta, []
    # O fechamento reúne traços próximos. Só pixels detectados na imagem
    # original de diferenças entram na área, na caixa e na máscara de saída.
    binaria = Image.fromarray(bruta.astype(np.uint8) * 255)
    fechada = binaria.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    rotulos = _rotular(np.asarray(fechada, dtype=bool) | bruta)
    rotulos[~bruta] = 0
    areas = np.bincount(rotulos.ravel())
    aceitos = areas >= area_minima
    aceitos[0] = False
    mascara = aceitos[rotulos]
    indices = np.flatnonzero(aceitos)
    if not indices.size:
        return mascara, []

    altura, largura = mascara.shape
    x0 = np.full(areas.size, largura, dtype=np.int32)
    y0 = np.full(areas.size, altura, dtype=np.int32)
    x1 = np.zeros(areas.size, dtype=np.int32)
    y1 = np.zeros(areas.size, dtype=np.int32)
    # Processar uma linha por vez limita a memória auxiliar nas imagens grandes.
    for y in np.flatnonzero(mascara.any(axis=1)):
        xs = np.flatnonzero(mascara[y])
        ids = rotulos[y, xs]
        np.minimum.at(x0, ids, xs)
        np.maximum.at(x1, ids, xs)
        y0[ids] = np.minimum(y0[ids], y)
        y1[ids] = y
    caixas = [(int(x0[i]), int(y0[i]), int(x1[i] + 1), int(y1[i] + 1)) for i in indices]
    caixas.sort(key=lambda caixa: (caixa[1], caixa[0], caixa[3], caixa[2]))
    return mascara, caixas


def _anotar(imagem: Image.Image, mascara: Image.Image, caixas: list[Caixa]) -> Image.Image:
    if not caixas:
        return imagem.copy()
    # Opacidade de 38% nos pixels segmentados, sobre a captura atual.
    rosa = Image.new("RGB", imagem.size, (241, 57, 105))
    anotada = Image.composite(rosa, imagem, mascara.point(lambda valor: round(valor * 0.38)))
    desenho = ImageDraw.Draw(anotada)
    tinta = (147, 16, 62)
    for numero, (x0, y0, x1, y1) in enumerate(caixas, 1):
        desenho.rectangle((x0, y0, x1 - 1, y1 - 1), outline=tinta, width=2)
        texto = str(numero)
        esquerda, topo, direita, base = desenho.textbbox((0, 0), texto)
        largura, altura = direita - esquerda + 6, base - topo + 4
        tx = max(0, min(x0, imagem.width - largura))
        ty = y0 - altura if y0 >= altura else y0
        desenho.rectangle((tx, ty, tx + largura - 1, ty + altura - 1), fill=tinta)
        desenho.text((tx + 3 - esquerda, ty + 2 - topo), texto, fill="white")
    return anotada


def analisar(referencia: Image.Image, atual: Image.Image, limiar: int = LIMIAR_PADRAO,
             area_minima: int = AREA_MINIMA_PADRAO) -> Resultado:
    """Compara capturas alinhadas e mede o tempo do preparo à anotação, sem E/S."""
    inicio = perf_counter()
    limiar = _inteiro_no_intervalo(limiar, 1, 255, "O limiar")
    area_minima = _inteiro_no_intervalo(area_minima, 1, MAX_PIXELS, "A área mínima")
    referencia, atual = _preparar_rgb(referencia), _preparar_rgb(atual)
    if referencia.size != atual.size:
        raise ValueError("As capturas precisam ter a mesma largura e altura. Confira o zoom e a janela.")
    suavizacao = ImageFilter.GaussianBlur(radius=0.8)
    a = np.asarray(referencia.filter(suavizacao), dtype=np.int16)
    b = np.asarray(atual.filter(suavizacao), dtype=np.int16)
    # O tipo com sinal evita o estouro de 8 bits ao subtrair canais RGB.
    diferenca = np.abs(a - b).max(axis=2)
    mascara, caixas = _filtrar_regioes(diferenca >= limiar, area_minima)
    pixels = int(np.count_nonzero(mascara))
    camada = Image.fromarray(mascara.astype(np.uint8) * 255)
    anotada = _anotar(atual, camada, caixas)
    return Resultado(caixas, camada, anotada, pixels, (perf_counter() - inicio) * 1000)
