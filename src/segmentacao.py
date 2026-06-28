import cv2
import numpy as np
from config import (
    SEGMENTACAO_FATOR_UPSCALE,
    SEGMENTACAO_ALTURA_MINIMA_RELATIVA,
    SEGMENTACAO_ALTURA_MAXIMA_RELATIVA,
    SEGMENTACAO_RAZAO_MINIMA,
    SEGMENTACAO_RAZAO_MAXIMA,
    SEGMENTACAO_AREA_MINIMA,
    CARACTERE_ALTURA_NORMALIZADA,
    CARACTERE_PADDING,
)


def binarizar_placa(roi_placa):
  """
  Binariza o recorte da placa, destacando os caracteres (brancos) sobre
  o fundo (preto).

  Args:
      roi_placa (np.ndarray): recorte da placa (BGR, H x W x 3).

  Returns:
      np.ndarray: imagem binária (H x W), caracteres em branco (255)
      sobre fundo preto (0).
  """
  # Upscale antes da binarização: a ROI detectada é pequena (~50-150px de
  # largura) e caracteres adjacentes ficam "colados" pelo borramento da
  # Etapa B; aumentar a resolução antes do threshold separa melhor os
  # caracteres do que binarizar direto na escala original.
  roi_grande = cv2.resize(
      roi_placa, None, fx=SEGMENTACAO_FATOR_UPSCALE, fy=SEGMENTACAO_FATOR_UPSCALE,
      interpolation=cv2.INTER_CUBIC,
  )
  img_cinza = cv2.cvtColor(roi_grande, cv2.COLOR_BGR2GRAY)

  # THRESH_BINARY_INV porque os caracteres são mais escuros que o fundo
  # da placa (tanto no layout Antigo quanto no Mercosul); Otsu calcula o
  # limiar automaticamente a partir do histograma da imagem.
  _, placa_binarizada = cv2.threshold(
      img_cinza, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
  )
  return placa_binarizada


def rotular_componentes_conexos(placa_binarizada):
  """
  Rotula cada região conexa (blob) da imagem binarizada.

  Args:
      placa_binarizada (np.ndarray): imagem binária (H x W).

  Returns:
      list[dict]: um dict por componente (exclui o rótulo 0, o fundo),
      com chaves "x", "y", "w", "h", "area".
  """
  num_labels, _, stats, _ = cv2.connectedComponentsWithStats(placa_binarizada, connectivity=8)

  componentes = []
  for rotulo in range(1, num_labels):
    x, y, w, h, area = stats[rotulo]
    componentes.append({"x": x, "y": y, "w": w, "h": h, "area": area})

  return componentes


def filtrar_componentes_validos(componentes, placa_binarizada):
  """
  Filtra os componentes conexos compatíveis com um caractere de placa.

  Args:
      componentes (list[dict]): saída de rotular_componentes_conexos.
      placa_binarizada (np.ndarray): imagem binária (H x W), usada para
          calcular a altura de referência da placa.

  Returns:
      list[dict]: subconjunto de `componentes` aprovado pelos filtros.
  """
  altura_placa = placa_binarizada.shape[0]

  componentes_validos = []
  for comp in componentes:
    w, h, area = comp["w"], comp["h"], comp["area"]

    if area < SEGMENTACAO_AREA_MINIMA:
      continue

    altura_relativa = h / altura_placa
    if altura_relativa < SEGMENTACAO_ALTURA_MINIMA_RELATIVA or altura_relativa > SEGMENTACAO_ALTURA_MAXIMA_RELATIVA:
      continue

    razao = w / h
    if razao < SEGMENTACAO_RAZAO_MINIMA or razao > SEGMENTACAO_RAZAO_MAXIMA:
      continue

    componentes_validos.append(comp)

  return componentes_validos


def ordenar_e_recortar_caracteres(componentes_validos, placa_binarizada):
  """
  Ordena os componentes da esquerda para a direita e recorta cada um.

  Args:
      componentes_validos (list[dict]): componentes já filtrados.
      placa_binarizada (np.ndarray): imagem binária (H x W).

  Returns:
      tuple[list[np.ndarray], list[tuple]]: (lista de recortes de
      caractere, lista de caixas (x, y, w, h) na mesma ordem).
  """
  componentes_ordenados = sorted(componentes_validos, key=lambda c: c["x"])

  caracteres_recortados = []
  caixas = []
  for comp in componentes_ordenados:
    x, y, w, h = comp["x"], comp["y"], comp["w"], comp["h"]
    caracteres_recortados.append(placa_binarizada[y:y + h, x:x + w])
    caixas.append((x, y, w, h))

  return caracteres_recortados, caixas


def normalizar_caractere(imagem_caractere):
  """
  Normaliza o recorte de um caractere para altura fixa (mantendo a
  proporção) e adiciona uma margem de fundo preto ao redor.

  Args:
      imagem_caractere (np.ndarray): recorte binário (h x w) de um
          caractere.

  Returns:
      np.ndarray: recorte redimensionado e com margem.
  """
  altura_atual, largura_atual = imagem_caractere.shape[:2]
  escala = CARACTERE_ALTURA_NORMALIZADA / altura_atual
  largura_nova = max(1, int(round(largura_atual * escala)))

  caractere_redimensionado = cv2.resize(
      imagem_caractere, (largura_nova, CARACTERE_ALTURA_NORMALIZADA), interpolation=cv2.INTER_CUBIC
  )

  caractere_normalizado = cv2.copyMakeBorder(
      caractere_redimensionado,
      CARACTERE_PADDING, CARACTERE_PADDING, CARACTERE_PADDING, CARACTERE_PADDING,
      cv2.BORDER_CONSTANT, value=0,
  )
  return caractere_normalizado


def segmentar_caracteres(roi_placa):
  """
  Orquestra a Etapa E: binariza a placa, rotula e filtra os componentes
  conexos, ordena/recorta cada caractere e normaliza para o OCR.

  Args:
      roi_placa (np.ndarray): recorte da placa (BGR, H x W x 3).

  Returns:
      tuple[list[np.ndarray], list[tuple]]: (caracteres segmentados e
      normalizados, na ordem de leitura; caixas (x, y, w, h)
      correspondentes, na mesma ordem).
  """
  placa_binarizada = binarizar_placa(roi_placa)

  # O Otsu às vezes escolhe a polaridade errada (fundo, não os
  # caracteres, vira o blob conectado) — sintoma: poucos ou nenhum
  # componente sobrevive ao filtro geométrico. Nesse caso, tenta de novo
  # com a imagem invertida e usa o resultado que produzir mais
  # candidatos válidos.
  componentes = rotular_componentes_conexos(placa_binarizada)
  componentes_validos = filtrar_componentes_validos(componentes, placa_binarizada)

  placa_invertida = cv2.bitwise_not(placa_binarizada)
  componentes_inv = rotular_componentes_conexos(placa_invertida)
  componentes_validos_inv = filtrar_componentes_validos(componentes_inv, placa_invertida)

  if len(componentes_validos_inv) > len(componentes_validos):
    placa_binarizada = placa_invertida
    componentes_validos = componentes_validos_inv

  caracteres_recortados, caixas = ordenar_e_recortar_caracteres(componentes_validos, placa_binarizada)

  caracteres_segmentados = [normalizar_caractere(c) for c in caracteres_recortados]

  return caracteres_segmentados, caixas
