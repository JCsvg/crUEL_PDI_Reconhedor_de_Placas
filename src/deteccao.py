import cv2
import numpy as np
import os
from config import (
    DETECCAO_TEST_PATH,
    SOBEL_KSIZE,
    MORFOLOGIA_KERNELS_TESTE,
    MORFOLOGIA_KERNEL_PADRAO,
    MORFOLOGIA_ITERACOES,
    AREA_MINIMA_PERCENTUAL,
    AREA_MAXIMA_PERCENTUAL,
    RAZAO_ASPECTO_MINIMA,
    RAZAO_ASPECTO_MAXIMA,
    RETANGULARIDADE_MINIMA,
    DENSIDADE_MINIMA,
    MARGEM_BORDA,
)

def detectar_bordas(imagem_pre_processada):

  img_PeB = cv2.cvtColor(imagem_pre_processada, cv2.COLOR_BGR2GRAY)
  if img_PeB is None:
    raise TypeError(f"Não foi possivel colorir com cinza")

  # Sobel no eixo X: detecta bordas verticais, o padrão típico dos
  # traços de caracteres de texto (mais seletivo que Canny genérico).
  sobel_x = cv2.Sobel(img_PeB, cv2.CV_64F, 1, 0, ksize=SOBEL_KSIZE)
  sobel_abs = np.absolute(sobel_x)
  sobel_norm = np.uint8(255 * sobel_abs / (sobel_abs.max() + 1e-5))

  # Otsu: limiar automático a partir da bimodalidade do histograma.
  _, img_otsu = cv2.threshold(sobel_norm, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
  if img_otsu is None:
    raise TypeError(f"Não foi possivel binarizar com Otsu na imagem: {imagem_pre_processada}")
  return img_otsu


def aplicar_morfologia(imagem_bordas, kernel_size=MORFOLOGIA_KERNEL_PADRAO):

  kernel = cv2.getStructuringElement(cv2.MORPH_RECT, kernel_size)
  img_fechada = cv2.morphologyEx(imagem_bordas, cv2.MORPH_CLOSE, kernel, iterations=MORFOLOGIA_ITERACOES)
  if img_fechada is None:
    raise TypeError("Não foi possivel aplicar morfologia na imagem")
  return img_fechada


def encontrar_contornos_candidatos(imagem_morfologica):

  altura_img, largura_img = imagem_morfologica.shape[:2]
  area_imagem = altura_img * largura_img
  area_minima = AREA_MINIMA_PERCENTUAL * area_imagem
  area_maxima = AREA_MAXIMA_PERCENTUAL * area_imagem

  contornos, _ = cv2.findContours(imagem_morfologica, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

  candidatos = []
  for i, contorno in enumerate(contornos):
    x, y, w, h = cv2.boundingRect(contorno)
    if h == 0 or w == 0:
      continue

    area_caixa = w * h
    razao_aspecto = w / h
    retangularidade = cv2.contourArea(contorno) / area_caixa

    toca_borda = (
        x <= MARGEM_BORDA or y <= MARGEM_BORDA or
        (x + w) >= largura_img - MARGEM_BORDA or
        (y + h) >= altura_img - MARGEM_BORDA
    )

    mascara_caixa = imagem_morfologica[y:y + h, x:x + w]
    densidade = cv2.countNonZero(mascara_caixa) / area_caixa

    motivo = None
    if area_caixa < area_minima or area_caixa > area_maxima:
      motivo = f"area_caixa={area_caixa} fora de [{area_minima:.0f}, {area_maxima:.0f}]"
    elif razao_aspecto < RAZAO_ASPECTO_MINIMA or razao_aspecto > RAZAO_ASPECTO_MAXIMA:
      motivo = f"razao_aspecto={razao_aspecto:.2f} fora de [{RAZAO_ASPECTO_MINIMA}, {RAZAO_ASPECTO_MAXIMA}]"
    elif retangularidade < RETANGULARIDADE_MINIMA:
      motivo = f"retangularidade={retangularidade:.2f} < {RETANGULARIDADE_MINIMA}"
    elif toca_borda:
      motivo = "toca a borda da imagem"
    elif densidade < DENSIDADE_MINIMA:
      motivo = f"densidade={densidade:.2f} < {DENSIDADE_MINIMA}"

    if motivo is None:
      candidatos.append((x, y, w, h))

  return candidatos


def selecionar_melhor_candidato(candidatos, imagem_morfologica):

  if not candidatos:
    return None

  if len(candidatos) == 1:
    return candidatos[0]

  # Critério de desempate: maior área entre os candidatos já filtrados.
  # A densidade mínima de bordas já foi exigida em encontrar_contornos_
  # candidatos — usá-la de novo aqui como ranking favorece candidatos
  # minúsculos (mais fáceis de ficar "100% preenchidos"), descartando a
  # placa real, que tem densidade moderada por causa dos espaços entre
  # caracteres. Maior área é o critério usado nos projetos de referência.
  melhor_caixa = None
  melhor_area = -1
  for (x, y, w, h) in candidatos:
    area = w * h
    if area > melhor_area:
      melhor_area = area
      melhor_caixa = (x, y, w, h)

  return melhor_caixa


def recortar_roi(imagem_pre_processada, caixa_detectada):

  if caixa_detectada is None:
    return None

  x, y, w, h = caixa_detectada
  altura_img, largura_img = imagem_pre_processada.shape[:2]

  x = max(0, x)
  y = max(0, y)
  w = min(w, largura_img - x)
  h = min(h, altura_img - y)

  roi_placa = imagem_pre_processada[y:y + h, x:x + w]
  return roi_placa


def detectar_placa(imagem_pre_processada, caminho_imagem):

  nome = os.path.basename(caminho_imagem)
  nome_sem_ext = os.path.splitext(nome)[0]

  # Detecção de Bordas
  print(f"Detectando bordas na imagem {nome_sem_ext}")
  img_com_bordas = detectar_bordas(imagem_pre_processada)
  cv2.imwrite(f"{DETECCAO_TEST_PATH}/detectar_bordas/{nome_sem_ext}.jpg", img_com_bordas)

  # Aplicação dos kernels largo-e-baixo de morfologia, para teste visual
  print(f"Aplicando morfologia na imagem {nome_sem_ext}")
  for kernel_size in MORFOLOGIA_KERNELS_TESTE:
    img_morf_teste = aplicar_morfologia(img_com_bordas, kernel_size=kernel_size)
    sufixo = f"{kernel_size[0]}x{kernel_size[1]}"
    cv2.imwrite(f"{DETECCAO_TEST_PATH}/aplicar_morfologia/{nome_sem_ext}_{sufixo}.jpg", img_morf_teste)

  # Segue o pipeline com o kernel padrão (a confirmar após comparação visual)
  img_morfologica = aplicar_morfologia(img_com_bordas, kernel_size=MORFOLOGIA_KERNEL_PADRAO)

  # Contornos candidatos
  print(f"Procurando contornos candidatos na imagem {nome_sem_ext}")
  candidatos = encontrar_contornos_candidatos(img_morfologica)
  print(f"{len(candidatos)} candidato(s) encontrado(s) na imagem {nome_sem_ext}")

  # Salva, para análise, todos os candidatos encontrados: a imagem inteira
  # com todas as caixas numeradas, e o recorte de cada candidato isolado.
  pasta_candidatos = f"{DETECCAO_TEST_PATH}/candidatos/{nome_sem_ext}"
  os.makedirs(pasta_candidatos, exist_ok=True)

  img_todos_candidatos = imagem_pre_processada.copy()
  for indice, (x, y, w, h) in enumerate(candidatos):
    cv2.rectangle(img_todos_candidatos, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(img_todos_candidatos, str(indice), (x, max(0, y - 5)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

    recorte_candidato = imagem_pre_processada[y:y + h, x:x + w]
    cv2.imwrite(f"{pasta_candidatos}/candidato_{indice}.jpg", recorte_candidato)

  cv2.imwrite(f"{pasta_candidatos}/todos_candidatos.jpg", img_todos_candidatos)

  # Seleção do melhor candidato
  caixa_detectada = selecionar_melhor_candidato(candidatos, img_morfologica)

  if caixa_detectada is None:
    print(f"Nenhuma placa detectada na imagem {nome_sem_ext}")
    return None, None

  # Desenha a caixa escolhida sobre a imagem pré-processada, para inspeção visual
  x, y, w, h = caixa_detectada
  img_com_caixa = imagem_pre_processada.copy()
  cv2.rectangle(img_com_caixa, (x, y), (x + w, y + h), (0, 255, 0), 2)
  cv2.imwrite(f"{DETECCAO_TEST_PATH}/caixa_detectada/{nome_sem_ext}.jpg", img_com_caixa)

  # Recorte da ROI
  roi_placa = recortar_roi(imagem_pre_processada, caixa_detectada)
  cv2.imwrite(f"{DETECCAO_TEST_PATH}/roi_placa/{nome_sem_ext}.jpg", roi_placa)

  return roi_placa, caixa_detectada

