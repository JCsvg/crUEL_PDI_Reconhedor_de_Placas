import re
import cv2
import pytesseract
from collections import Counter
from config import OCR_WHITELIST, OCR_PSMS, OCR_OEM, OCR_FALLBACK

# Mapas de correção de confusões clássicas do OCR, usados pelas regras
# posicionais do formato de placa brasileira.
PARA_LETRA = {"0": "O", "1": "I", "2": "Z", "4": "A", "5": "S", "6": "G", "7": "T", "8": "B"}
PARA_DIGITO = {"O": "0", "I": "1", "Z": "2", "A": "4", "S": "5", "G": "6", "T": "7", "B": "8", "D": "0", "Q": "0"}


def reconhecer_caractere(caractere_normalizado) -> str:
  """
  Reconhece um único caractere com o Tesseract.

  Args:
      caractere_normalizado (np.ndarray): recorte de um caractere já
          segmentado e normalizado (saída da Etapa E), em branco sobre
          fundo preto.

  Returns:
      str: um único caractere (A-Z ou 0-9), ou OCR_FALLBACK ("?") se o
      Tesseract não reconhecer nada válido.
  """
  # A Etapa E entrega o caractere em branco sobre fundo preto, mas o
  # Tesseract foi treinado em texto escuro sobre fundo claro — inverter
  # antes do OCR melhora muito a taxa de acerto.
  caractere_para_ocr = cv2.bitwise_not(caractere_normalizado)

  # Ensemble: lê o caractere com cada PSM e decide por voto majoritário.
  votos = []
  for psm in OCR_PSMS:
    config = f"--oem {OCR_OEM} --psm {psm} -c tessedit_char_whitelist={OCR_WHITELIST}"
    texto = pytesseract.image_to_string(caractere_para_ocr, config=config)
    texto_limpo = re.sub(r"[^A-Z0-9]", "", texto.upper())
    if texto_limpo:
      votos.append(texto_limpo[0])

  if not votos:
    return OCR_FALLBACK
  return Counter(votos).most_common(1)[0][0]


def reconhecer_placa(caracteres_segmentados) -> str:
  """
  Orquestra a Etapa F: reconhece cada caractere segmentado e concatena o
  resultado na ordem de leitura.

  Args:
      caracteres_segmentados (list[np.ndarray]): caracteres já ordenados
          da esquerda para a direita (saída da Etapa E).

  Returns:
      str: texto completo da placa.
  """
  return "".join(reconhecer_caractere(c) for c in caracteres_segmentados)


def corrigir_formato_placa(texto: str, layout: str) -> str:
  """
  Aplica as regras posicionais do formato de placa brasileira para
  corrigir confusões clássicas do OCR (O↔0, I↔1, B↔8, etc.).

  Formatos:
    - Antigo:   LLL NNNN  (0-2 letras, 3-6 dígitos)
    - Mercosul: LLL N L NN (0-2 letras, 3 dígito, 4 letra, 5-6 dígitos)

  As posições 0-2 (letras), 3 (dígito) e 5-6 (dígitos) são iguais nos dois
  formatos, então são corrigidas sempre. A posição 4 difere entre os
  formatos: só é corrigida se o `layout` for conhecido, evitando quebrar
  uma leitura correta caso a classificação (Etapa D) tenha errado.

  Args:
      texto (str): texto reconhecido pelo OCR.
      layout (str): "antigo", "mercosul" ou None.

  Returns:
      str: texto corrigido (inalterado se não tiver 7 caracteres).
  """
  if len(texto) != 7:
    return texto

  p = list(texto)
  for i in range(3):
    p[i] = PARA_LETRA.get(p[i], p[i])
  p[3] = PARA_DIGITO.get(p[3], p[3])
  p[5] = PARA_DIGITO.get(p[5], p[5])
  p[6] = PARA_DIGITO.get(p[6], p[6])

  if layout == "mercosul":
    p[4] = PARA_LETRA.get(p[4], p[4])
  elif layout == "antigo":
    p[4] = PARA_DIGITO.get(p[4], p[4])

  return "".join(p)


def completar_leitura(caracteres, texto, layout):
  """Confere os sete glifos alinhados como linha e como palavra."""
  if len(caracteres) != 7:
    return texto
  padrao = r"[A-Z]{3}[0-9][A-Z][0-9]{2}" if layout == "mercosul" else r"[A-Z]{3}[0-9]{4}"
  linha = cv2.bitwise_not(cv2.hconcat(caracteres))
  linha = cv2.copyMakeBorder(linha, 10, 10, 10, 10, cv2.BORDER_CONSTANT, value=255)
  leituras = []
  for modo in (7, 8):
    config = f"--psm {modo} --oem {OCR_OEM} -c tessedit_char_whitelist={OCR_WHITELIST}"
    bruto = pytesseract.image_to_string(linha, config=config)
    candidato = corrigir_formato_placa(re.sub("[^A-Z0-9]", "", bruto.upper()), layout)
    if not re.fullmatch(padrao, candidato):
      return texto
    leituras.append(candidato)
  return leituras[0] if leituras[0] == leituras[1] else texto
