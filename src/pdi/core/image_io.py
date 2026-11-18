"""Leitura e escrita de PNG: cinza 8 bits ou RGB 24 bits, com caminhos que têm acento."""

from pathlib import Path

import cv2
import numpy as np


def load_image(path: str | Path) -> tuple[np.ndarray, list[str]]:
    """Carrega um PNG como imagem cinza (H, W) ou RGB (H, W, 3), sempre ``uint8``.

    O OpenCV lê em BGR e falha com acentos no caminho no Windows; por isso a leitura
    usa ``imdecode`` sobre os bytes do arquivo e a saída já vem em RGB. Formatos fora
    de cinza 8 bits e RGB 24 bits são convertidos e o motivo vai em ``avisos``:
    16 bits (reescalado para 8), canal alfa (descartado) e paleta (expandida para RGB).

    Args:
        path: Caminho do arquivo ``.png``.

    Returns:
        Tupla ``(imagem, avisos)``, com ``avisos`` uma lista de mensagens para a interface.

    Raises:
        ValueError: Se o arquivo não existir, não for uma imagem válida ou tiver formato
            que não dá para converter.
    """
    path = Path(path)
    try:
        dados = np.fromfile(path, np.uint8)
    except OSError as erro:
        raise ValueError(f"Não foi possível abrir o arquivo: {path}") from erro
    img = cv2.imdecode(dados, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise ValueError(f"O arquivo não é uma imagem PNG válida: {path.name}")

    avisos: list[str] = []
    if img.dtype == np.uint16:
        img = (img // 257).astype(np.uint8)  # 65535 -> 255
        avisos.append("Imagem de 16 bits convertida para 8 bits.")
    elif img.dtype != np.uint8:
        raise ValueError(f"Profundidade de cor não suportada: {img.dtype}")

    if img.ndim == 3 and img.shape[2] == 4:  # BGRA (o OpenCV também expande cinza + alfa para isso)
        img = img[..., :3]
        avisos.append("Canal alfa descartado.")
    if img.ndim == 3 and img.shape[2] == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    elif img.ndim != 2:
        raise ValueError(f"Formato de imagem não suportado: {img.shape}")
    return np.ascontiguousarray(img), avisos


def save_image(path: str | Path, img: np.ndarray) -> Path:
    """Salva a imagem (cinza ou RGB, ``uint8``) em um novo arquivo ``.png``.

    Args:
        path: Destino. Se não terminar em ``.png``, a extensão é acrescentada.
        img: Imagem ``uint8`` de shape (H, W) ou (H, W, 3), em RGB.

    Returns:
        O caminho efetivamente gravado (com ``.png``).

    Raises:
        ValueError: Se a imagem não for ``uint8`` cinza ou RGB.
    """
    if img.dtype != np.uint8 or not (img.ndim == 2 or (img.ndim == 3 and img.shape[2] == 3)):
        raise ValueError(f"Só é possível salvar uint8 cinza (H, W) ou RGB (H, W, 3); recebido {img.dtype} {img.shape}")
    path = Path(path)
    if path.suffix.lower() != ".png":
        path = path.with_name(path.name + ".png")
    bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if img.ndim == 3 else img
    ok, buf = cv2.imencode(".png", bgr)
    if not ok:
        raise ValueError("Falha ao codificar a imagem como PNG")
    path.write_bytes(buf.tobytes())
    return path
