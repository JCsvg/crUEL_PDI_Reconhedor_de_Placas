import cv2
import numpy as np
import os
from config import PRE_PROCESSAMENTO_TEST_PATH, Filtro


def carregar_imagem(caminho_imagem: str):
  """
  Carrega uma imagem do disco.

  Args:
      caminho_imagem (str): caminho do arquivo de imagem.

  Returns:
      np.ndarray: imagem em BGR (H x W x 3).

  Raises:
      FileNotFoundError: arquivo inexistente ou ilegível.
  """
  img = cv2.imread(caminho_imagem)
  if img is None:
      raise FileNotFoundError(f"Não foi possível carregar a imagem: {caminho_imagem}")
  return img


def reduzir_ruido(imagem_original, filtro: Filtro = Filtro.GAUSSIANO_3x3):
  """
  Aplica filtro de suavização para redução de ruído.

  Args:
      imagem_original (np.ndarray): imagem BGR (H x W x 3).
      filtro (Filtro): kernel a aplicar. Default: GAUSSIANO_3x3.

  Returns:
      np.ndarray: imagem filtrada, mesmo formato da entrada.

  Raises:
      ValueError: filtro inválido ou falha na operação do OpenCV.
  """

  match filtro:
      case Filtro.GAUSSIANO_3x3:
        img_gauss_3x3 = cv2.GaussianBlur(imagem_original, (3, 3), 0)
        if img_gauss_3x3 is None:
          raise ValueError("Erro ao aplicar filtro Gaussiano 3x3.")
        return img_gauss_3x3

      case Filtro.GAUSSIANO_5x5:
        img_gauss_5x5 = cv2.GaussianBlur(imagem_original, (5, 5), 0)
        if img_gauss_5x5 is None:
          raise ValueError("Erro ao aplicar filtro Gaussiano 5x5.")
        return img_gauss_5x5
      
      case Filtro.MEDIANA_3x3:
        img_mediana_3x3 = cv2.medianBlur(imagem_original, 3)
        if img_mediana_3x3 is None:
          raise ValueError("Erro ao aplicar filtro de mediana 3x3.")
        return img_mediana_3x3

      case Filtro.MEDIANA_5x5:
        img_mediana_5x5 = cv2.medianBlur(imagem_original, 5)
        if img_mediana_5x5 is None:
          raise ValueError("Erro ao aplicar filtro de mediana 5x5.")
        return img_mediana_5x5
      
      case _:
          raise ValueError(f"Filtro desconhecido: {filtro}")


def equalizar_histograma(imagem_sem_ruido):
  """
  Equaliza contraste via CLAHE, aplicado somente no canal de luminância
  (Y do espaço YCrCb), preservando os canais de cor (Cr, Cb).

  Args:
      imagem_sem_ruido (np.ndarray): imagem BGR (H x W x 3).

  Returns:
      np.ndarray: imagem BGR (H x W x 3) com contraste equalizado.

  Raises:
      ValueError: falha na conversão de espaço de cor.
  """

  # Conversão de BGR -> YcrCb
  img_convertida = cv2.cvtColor(imagem_sem_ruido, cv2.COLOR_BGR2YCrCb)

  if img_convertida is None:
      raise ValueError("Erro ao converter imagem para YCrCb.")
  
  # Separação dos canais Y, Cr e Cb
  y, cr, cb = cv2.split(img_convertida)
  
  # Aplicação do CLAHE no canal Y
  clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
  canal_equalizado = clahe.apply(y)

  # Recombinação dos canais
  img_equalizada = cv2.merge((canal_equalizado, cr, cb))
  
  img_final = cv2.cvtColor(img_equalizada, cv2.COLOR_YCrCb2BGR)
  return img_final


def aplicar_nitidez(imagem_equalizada, filtro: Filtro = Filtro.GAUSSIANO_3x3):
  """
  Aplica aguçamento via unsharp masking (blur, subtração, soma
  amplificada).

  Args:
      imagem_equalizada (np.ndarray): imagem BGR (H x W x 3).
      filtro (Filtro): kernel de blur usado na máscara. Default: GAUSSIANO_3x3.

  Returns:
      np.ndarray: imagem BGR (H x W x 3) com bordas realçadas.

  Raises:
      ValueError: filtro inválido ou falha na operação do OpenCV.
  """
  # Aplicação do filtro de nitidez (sharpening)
  match filtro:
    case Filtro.GAUSSIANO_3x3:
      img_filtrada = cv2.GaussianBlur(imagem_equalizada, (3, 3), 0)
      if img_filtrada is None:
        raise ValueError("Erro ao aplicar filtro Gaussiano 3x3 para nitidez.")

    case Filtro.GAUSSIANO_5x5:
      img_filtrada = cv2.GaussianBlur(imagem_equalizada, (5, 5), 0)
      if img_filtrada is None:
        raise ValueError("Erro ao aplicar filtro Gaussiano 5x5 para nitidez.")
    
    case Filtro.GAUSSIANO_7x7:
      img_filtrada = cv2.GaussianBlur(imagem_equalizada, (7, 7), 0)
      if img_filtrada is None:
        raise ValueError("Erro ao aplicar filtro Gaussiano 7x7 para nitidez.")
    
    case Filtro.GAUSSIANO_9x9:
      img_filtrada = cv2.GaussianBlur(imagem_equalizada, (9, 9), 0)
      if img_filtrada is None:
        raise ValueError("Erro ao aplicar filtro Gaussiano 9x9 para nitidez.")
    
    case _:
      raise ValueError(f"Filtro desconhecido para nitidez: {filtro}")

  # Calculando a máscara de nitidez
  mascara_nitidez = cv2.subtract(imagem_equalizada, img_filtrada)

  # Ajustando a intensidade da nitidez
  aplha = 1.0     # Fator de intensidade da nitidez
  beta = 0.5    # Valor adicionado (bias)

  # resultado[pixel] = src1[pixel] * alpha + src2[pixel] * beta + gamma
  imagem_com_nitidez = cv2.addWeighted(imagem_equalizada, aplha, mascara_nitidez, beta, 0)
  return imagem_com_nitidez


def normalizar_intensidade(imagem_com_nitidez):
    """
    Normaliza a intensidade para a faixa 0-255 (min-max scaling).

    Args:
        imagem_com_nitidez (np.ndarray): imagem BGR (H x W x 3).

    Returns:
        np.ndarray: imagem BGR (H x W x 3) com intensidade normalizada.

    Raises:
        ValueError: falha na operação do OpenCV.
    """
    alpha = 0
    beta = 255
    img_processada = cv2.normalize(imagem_com_nitidez, None, alpha, beta, cv2.NORM_MINMAX, cv2.CV_8U)
    if img_processada is None:
     raise ValueError("Erro ao normalizar a imagem.")
    return img_processada
    



def pre_processar(caminho_imagem: str):
  """
  Orquestra a Etapa B: carrega a imagem e aplica, em sequência, redução
  de ruído, equalização de histograma, aguçamento e normalização de
  intensidade. Salva também as variações de parâmetros testadas em
  src/output/pre_processamento/<etapa>/.

  Args:
      caminho_imagem (str): caminho do arquivo de imagem a processar.

  Returns:
      tuple[np.ndarray, np.ndarray]: (imagem original, imagem
      pré-processada final).
  """
  nome = os.path.basename(caminho_imagem)
  nome_sem_ext = os.path.splitext(nome)[0]
  print(f"Pré-processando imagem: {nome}")
  img_carregada = carregar_imagem(caminho_imagem)

  # Aplicação de 4 filtros de redução para teste visual
  # (será usado somente 1 (GAUSSIANO_3x3))
  img_filtro_g3 = reduzir_ruido(img_carregada, filtro=Filtro.GAUSSIANO_3x3)
  img_filtro_g5 = reduzir_ruido(img_carregada, filtro=Filtro.GAUSSIANO_5x5)
  img_filtro_m3 = reduzir_ruido(img_carregada, filtro=Filtro.MEDIANA_3x3)
  img_filtro_m5 = reduzir_ruido(img_carregada, filtro=Filtro.MEDIANA_5x5)

  # Salva as imagens em uma pasta para comparar depois
  # para eu decidir qual filtro irei utilizar (GAUSSIANO_3x3 venceu)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/reduzir_ruido/{nome_sem_ext}_g3.jpg", img_filtro_g3)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/reduzir_ruido/{nome_sem_ext}_g5.jpg", img_filtro_g5)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/reduzir_ruido/{nome_sem_ext}_m3.jpg", img_filtro_m3)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/reduzir_ruido/{nome_sem_ext}_m5.jpg", img_filtro_m5)


  # Aplicação do filtro de equalização de histograma
  print(f"Aplicando equalização de histograma na imagem: {nome}")
  img_equalizada = equalizar_histograma(img_filtro_g3)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/equalizar_histograma/{nome_sem_ext}_equalizada.jpg", img_equalizada)

  # Aplicando Nitidez
  print(f"Aplicando nitidez na imagem: {nome}")
  img_nitidez_3x3 = aplicar_nitidez(img_equalizada)
  img_nitidez_5x5 = aplicar_nitidez(img_equalizada,Filtro.GAUSSIANO_5x5)
  img_nitidez_7x7 = aplicar_nitidez(img_equalizada,Filtro.GAUSSIANO_7x7)
  img_nitidez_9x9 = aplicar_nitidez(img_equalizada, Filtro.GAUSSIANO_9x9)

  # Salva as imagens em uma pasta para comparar depois
  # para eu decidir qual filtro irei utilizar (GAUSSIANO_3x3 venceu)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/aplicar_nitidez/{nome_sem_ext}_g3.jpg", img_nitidez_3x3)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/aplicar_nitidez/{nome_sem_ext}_g5.jpg", img_nitidez_5x5)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/aplicar_nitidez/{nome_sem_ext}_g7.jpg", img_nitidez_7x7)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/aplicar_nitidez/{nome_sem_ext}_g9.jpg", img_nitidez_9x9)

  # Normalizando
  print(f"Normalizando a intensidade da imagem: {nome}")
  img_processada = normalizar_intensidade(img_nitidez_3x3)
  cv2.imwrite(f"{PRE_PROCESSAMENTO_TEST_PATH}/normalizar_intensidade/{nome_sem_ext}.jpg", img_processada)

  return img_carregada, img_processada

