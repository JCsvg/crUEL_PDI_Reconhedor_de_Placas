import cv2
import numpy as np
import os
from config import DETECCAO_TEST_PATH

def detectar_bordas(imagem_pre_processada):
  
  img_PeB = cv2.cvtColor(imagem_pre_processada, cv2.COLOR_BGR2GRAY)
  if img_PeB is None:
    raise TypeError(f"Não foi possivel colorir com cinza")

  lim_inferior = 150
  lim_superior = 300
  serPreciso = True
  img_canny = cv2.Canny(img_PeB, lim_inferior, lim_superior, L2gradient=serPreciso)
  if img_canny is None:
    raise TypeError(f"Não foi possivel calibrar com Canny na imgagem: {imagem_pre_processada}")
  return img_canny


def aplicar_morfologia(imagem_bordas):
    """
    Aplica operações morfológicas para conectar fragmentos de borda em
    blobs/regiões sólidas, facilitando a extração de contornos coerentes
    na próxima etapa.

    Como deve funcionar:
    - Definir um elemento estruturante (kernel), tipicamente retangular,
      com tamanho pequeno (ex.: 3x3 ou 5x5) — testar conforme o dataset.
    - Aplicar fechamento (cv2.morphologyEx com MORPH_CLOSE): dilatação
      seguida de erosão, que ajuda a unir bordas próximas e preencher
      pequenos buracos dentro do contorno da placa.
    - Opcionalmente, aplicar dilatação adicional se os contornos ainda
      estiverem muito fragmentados, mas com cuidado para não unir a placa
      com elementos vizinhos (para-choque, grade do veículo, etc.).

    Parâmetros:
        imagem_bordas: array NumPy (H x W), saída de detectar_bordas.

    Retorno:
        imagem_morfologica: array NumPy (H x W), binária, com regiões mais
                             sólidas e conectadas.
    """
    raise NotImplementedError


def encontrar_contornos_candidatos(imagem_morfologica):
    """
    Encontra todos os contornos presentes na imagem processada e filtra os
    que têm potencial de ser uma placa, com base em critérios geométricos.

    Como deve funcionar:
    - Usar cv2.findContours para extrair todos os contornos externos.
    - Para cada contorno, calcular o bounding rect (cv2.boundingRect) e
      avaliar critérios típicos de placas brasileiras:
        * razão largura/altura (placas têm proporção aproximada de 3:1,
          tanto no padrão Antigo quanto Mercosul);
        * área mínima e máxima (descarta contornos muito pequenos — ruído
          — ou muito grandes — provavelmente não é a placa);
        * retangularidade (o contorno deve se aproximar bem de um
          retângulo — comparar área do contorno com área do bounding rect).
    - Retornar a lista de candidatos que passaram pelos filtros, cada um
      com sua caixa (x, y, w, h) e, se quiser, uma pontuação de quão bem
      ele atende aos critérios (para facilitar a escolha do melhor na
      próxima função).

    Parâmetros:
        imagem_morfologica: array NumPy (H x W), saída de aplicar_morfologia.

    Retorno:
        candidatos: lista de tuplas (x, y, w, h) [ou lista de dicts com
                     caixa + pontuação], representando possíveis regiões
                     de placa.
    """
    raise NotImplementedError


def selecionar_melhor_candidato(candidatos, imagem_pre_processada):
    """
    Dado a lista de candidatos filtrados, escolhe qual deles é mais
    provável de ser a placa real.

    Como deve funcionar:
    - Se houver apenas um candidato, retorná-lo diretamente.
    - Se houver mais de um, desempatar usando um critério adicional, por
      exemplo: densidade de bordas internas (uma placa real tem muitos
      caracteres, logo muita variação de intensidade dentro da caixa,
      diferente de uma grade do carro ou outro retângulo qualquer).
    - Se não houver nenhum candidato, decidir como o pipeline deve se
      comportar (ex.: retornar None e deixar o `main.py`/avaliacao.py
      registrar essa imagem como "detecção falhou", o que vai impactar a
      métrica de IoU/precisão da Etapa G).

    Parâmetros:
        candidatos: lista de candidatos retornada por
                     encontrar_contornos_candidatos.
        imagem_pre_processada: array NumPy (H x W x 3), usada para
                                calcular critérios adicionais de desempate.

    Retorno:
        caixa_detectada: tupla (x, y, w, h) da região escolhida como
                          placa, ou None se nenhum candidato for aceitável.
    """
    raise NotImplementedError


def recortar_roi(imagem_pre_processada, caixa_detectada):
    """
    Recorta a região da imagem correspondente à caixa detectada.

    Como deve funcionar:
    - Usar slicing de array NumPy (imagem[y:y+h, x:x+w]) para extrair a
      sub-imagem correspondente à `caixa_detectada`.
    - Validar limites (a caixa não pode ultrapassar os limites da imagem).

    Parâmetros:
        imagem_pre_processada: array NumPy (H x W x 3).
        caixa_detectada: tupla (x, y, w, h).

    Retorno:
        roi_placa: array NumPy, recorte da imagem contendo apenas a placa.
    """
    raise NotImplementedError


def detectar_placa(imagem_pre_processada, caminho_imagem):

  nome = os.path.basename(caminho_imagem)
  nome_sem_ext = os.path.splitext(nome)[0]

  # Defetcção de Bordas
  print(f"Detectando bornas na imgaem {nome_sem_ext}")
  img_com_bordas = detectar_bordas(imagem_pre_processada)
  cv2.imwrite(f"{DETECCAO_TEST_PATH}/detectar_bordas/{nome_sem_ext}.jpg", img_com_bordas)

