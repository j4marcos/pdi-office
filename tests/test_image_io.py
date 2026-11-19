"""Testes de leitura e escrita de PNG (`core/image_io.py`)."""

import struct
import zlib

import cv2
import numpy as np
import pytest

from pdi.core.image_io import load_image, save_image
from pdi.core.utils import image_kind


def _rgb():
    return np.random.default_rng(0).integers(0, 256, (12, 17, 3), dtype=np.uint8)


def _escreve(path, img):
    ok, buf = cv2.imencode(".png", img)
    assert ok
    path.write_bytes(buf.tobytes())


def test_ida_e_volta_cinza(tmp_path):
    img = np.random.default_rng(1).integers(0, 256, (10, 14), dtype=np.uint8)
    destino = save_image(tmp_path / "saida.png", img)
    lida, avisos = load_image(destino)
    assert np.array_equal(lida, img) and avisos == [] and image_kind(lida) == "gray"


def test_ida_e_volta_rgb_preserva_a_ordem_dos_canais(tmp_path):
    img = _rgb()
    lida, avisos = load_image(save_image(tmp_path / "saida.png", img))
    assert np.array_equal(lida, img) and avisos == [] and image_kind(lida) == "rgb"


def test_vermelho_puro_fica_em_rgb(tmp_path):
    img = np.zeros((2, 2, 3), np.uint8)
    img[..., 0] = 255  # R
    lida, _ = load_image(save_image(tmp_path / "v.png", img))
    assert lida[0, 0].tolist() == [255, 0, 0]


def test_caminho_com_acento_e_espaco(tmp_path):
    pasta = tmp_path / "Imagens Médicas ção"
    pasta.mkdir()
    img = _rgb()
    destino = save_image(pasta / "ré sultado.png", img)
    assert np.array_equal(load_image(destino)[0], img)


def test_save_acrescenta_extensao_png(tmp_path):
    destino = save_image(tmp_path / "semextensao", _rgb())
    assert destino.name == "semextensao.png" and destino.exists()


def test_save_nao_sobrescreve_dtype_invalido(tmp_path):
    with pytest.raises(ValueError):
        save_image(tmp_path / "x.png", np.zeros((4, 4), np.float64))
    with pytest.raises(ValueError):
        save_image(tmp_path / "x.png", np.zeros((4, 4, 4), np.uint8))


def test_rgba_descarta_alfa_com_aviso(tmp_path):
    bgra = np.dstack([cv2.cvtColor(_rgb(), cv2.COLOR_RGB2BGR), np.full((12, 17), 128, np.uint8)])
    _escreve(tmp_path / "a.png", bgra)
    lida, avisos = load_image(tmp_path / "a.png")
    assert np.array_equal(lida, _rgb()) and any("alfa" in a for a in avisos)


def test_cinza_com_alfa_vira_rgb_sem_alfa(tmp_path):
    caminho = tmp_path / "ga.png"
    cinza = np.arange(20, dtype=np.uint8).reshape(4, 5)
    # PNG cinza+alfa montado à mão (o OpenCV não grava 2 canais)
    bruto = b"".join(b"\x00" + b"".join(bytes([v, 255]) for v in linha) for linha in cinza)
    caminho.write_bytes(_png(5, 4, 8, 4, bruto))
    lida, avisos = load_image(caminho)
    # o OpenCV expande cinza + alfa para BGRA; sem o alfa fica uma imagem RGB com canais iguais
    assert image_kind(lida) == "rgb" and all(np.array_equal(lida[..., c], cinza) for c in range(3))
    assert any("alfa" in a for a in avisos)


def test_16_bits_vira_8_com_aviso(tmp_path):
    img16 = np.full((4, 4), 65535, np.uint16)
    img16[0, 0] = 0
    _escreve(tmp_path / "d.png", img16)
    lida, avisos = load_image(tmp_path / "d.png")
    assert lida.dtype == np.uint8 and lida[0, 0] == 0 and lida[1, 1] == 255 and any("16 bits" in a for a in avisos)


def test_paleta_vira_rgb(tmp_path):
    caminho = tmp_path / "p.png"
    paleta = bytes([255, 0, 0, 0, 255, 0])  # índice 0 vermelho, 1 verde
    bruto = b"\x00\x00\x00\x01" + b"\x00\x01\x00\x00"  # 2 linhas: filtro 0 + 3 índices
    caminho.write_bytes(_png(3, 2, 8, 3, bruto, plte=paleta))
    lida, _ = load_image(caminho)
    assert image_kind(lida) == "rgb" and lida[0, 0].tolist() == [255, 0, 0] and lida[0, 2].tolist() == [0, 255, 0] and lida[1, 0].tolist() == [0, 255, 0]


def test_arquivo_invalido_e_inexistente(tmp_path):
    ruim = tmp_path / "ruim.png"
    ruim.write_bytes(b"isto nao e uma imagem")
    with pytest.raises(ValueError):
        load_image(ruim)
    with pytest.raises(ValueError):
        load_image(tmp_path / "nao_existe.png")


def _png(w, h, profundidade, tipo_cor, bruto, plte=None):
    """PNG mínimo (um IDAT) para testar formatos que o OpenCV não grava."""

    def chunk(tag, dados):
        corpo = tag + dados
        return struct.pack(">I", len(dados)) + corpo + struct.pack(">I", zlib.crc32(corpo))

    cabeca = chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, profundidade, tipo_cor, 0, 0, 0))
    meio = chunk(b"PLTE", plte) if plte else b""
    return b"\x89PNG\r\n\x1a\n" + cabeca + meio + chunk(b"IDAT", zlib.compress(bruto)) + chunk(b"IEND", b"")
