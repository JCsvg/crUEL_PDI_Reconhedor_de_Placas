import cv2
import numpy as np
from config import AZUL_H_MINIMO, AZUL_H_MAXIMO, AZUL_S_MINIMO, PROPORCAO_AZUL_LIMIAR


def calcular_proporcao_azul(roi_placa):
  """
  Calcula a proporção de pixels azuis no recorte da placa, em HSV.

  Args:
      roi_placa (np.ndarray): recorte da placa (BGR, H x W x 3).

  Returns:
      float: fração de pixels azuis (0 a 1).
  """
  img_hsv = cv2.cvtColor(roi_placa, cv2.COLOR_BGR2HSV)

  limite_inferior = np.array([AZUL_H_MINIMO, AZUL_S_MINIMO, 0])
  limite_superior = np.array([AZUL_H_MAXIMO, 255, 255])
  mascara_azul = cv2.inRange(img_hsv, limite_inferior, limite_superior)

  total_pixels = roi_placa.shape[0] * roi_placa.shape[1]
  pixels_azuis = cv2.countNonZero(mascara_azul)

  return pixels_azuis / total_pixels


def calcular_razao_aspecto(roi_placa):
  """
  Calcula a razão largura/altura do recorte da placa.

  Args:
      roi_placa (np.ndarray): recorte da placa (BGR, H x W x 3).

  Returns:
      float: largura dividida por altura.
  """
  altura, largura = roi_placa.shape[:2]
  return largura / altura


def classificar_layout(roi_placa) -> str:
  """
  Classifica o layout da placa como "antigo" ou "mercosul", com base na
  proporção de pixels azuis (faixa característica do Mercosul).

  Args:
      roi_placa (np.ndarray): recorte da placa (BGR, H x W x 3).

  Returns:
      str: "antigo" ou "mercosul".
  """
  proporcao_azul = calcular_proporcao_azul(roi_placa)

  if proporcao_azul >= PROPORCAO_AZUL_LIMIAR:
    return "mercosul"
  return "antigo"
