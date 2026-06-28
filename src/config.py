import os
import enum

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_PATH = os.path.join(BASE_DIR, "dataset", "images")

# Testes Visuais
PRE_PROCESSAMENTO_TEST_PATH = os.path.join(BASE_DIR, "src", "test", "output", "pre_processamento")
DETECCAO_TEST_PATH = os.path.join(BASE_DIR, "src", "test", "output", "deteccao")

# Classes de Apoio
class Filtro(enum.Enum):
  GAUSSIANO_3x3 = "g3"
  GAUSSIANO_5x5 = "g5"
  GAUSSIANO_7x7 = "g7"
  GAUSSIANO_9x9 = "g9"
  MEDIANA_3x3 = "m3"
  MEDIANA_5x5 = "m5"
