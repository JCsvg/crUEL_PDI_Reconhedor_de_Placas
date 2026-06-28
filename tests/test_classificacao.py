import cv2
import numpy as np
import pytest

from classificacao import calcular_proporcao_azul, calcular_razao_aspecto, classificar_layout


def _imagem_solida_hsv(h, s, v, altura=40, largura=120):
    """Cria uma imagem BGR sólida a partir de um pixel HSV (garante que o
    valor de matiz/saturação desejado sobreviva à conversão de espaço de
    cor feita dentro de calcular_proporcao_azul)."""
    pixel_hsv = np.uint8([[[h, s, v]]])
    pixel_bgr = cv2.cvtColor(pixel_hsv, cv2.COLOR_HSV2BGR)[0, 0]
    img = np.zeros((altura, largura, 3), dtype=np.uint8)
    img[:, :] = pixel_bgr
    return img


def test_razao_aspecto_placa_padrao():
    roi = np.zeros((20, 60, 3), dtype=np.uint8)  # largura=60, altura=20
    assert calcular_razao_aspecto(roi) == 3.0


def test_razao_aspecto_quadrado():
    roi = np.zeros((50, 50, 3), dtype=np.uint8)
    assert calcular_razao_aspecto(roi) == 1.0


def test_proporcao_azul_imagem_totalmente_azul():
    # H=110 (dentro da faixa 85-140), S=200 (saturado) -> deve dar ~1.0
    roi = _imagem_solida_hsv(h=110, s=200, v=180)
    proporcao = calcular_proporcao_azul(roi)
    assert proporcao > 0.95


def test_proporcao_azul_imagem_cinza():
    # cinza puro tem saturação ~0, não deve contar como azul
    roi = np.full((40, 120, 3), 150, dtype=np.uint8)
    proporcao = calcular_proporcao_azul(roi)
    assert proporcao == pytest.approx(0.0, abs=0.01)


def test_proporcao_azul_imagem_vermelha():
    # H=0 (vermelho), fora da faixa de azul -> proporção ~0
    roi = _imagem_solida_hsv(h=0, s=200, v=180)
    proporcao = calcular_proporcao_azul(roi)
    assert proporcao == pytest.approx(0.0, abs=0.01)


def test_classificar_layout_mercosul():
    roi = _imagem_solida_hsv(h=110, s=200, v=180)
    assert classificar_layout(roi) == "mercosul"


def test_classificar_layout_antigo():
    roi = np.full((40, 120, 3), 150, dtype=np.uint8)  # cinza, sem azul
    assert classificar_layout(roi) == "antigo"
