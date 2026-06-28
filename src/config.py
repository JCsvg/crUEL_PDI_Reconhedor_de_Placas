import os
import re
import csv
import shutil
import enum

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_PATH = os.path.join(BASE_DIR, "dataset", "images")
# Resultados do pipeline por imagem (preenchido por main.escrever_placas_csv):
# nome_do_arquivo, placa_real, tipo, x, y, w, h, texto_lido, correto.
CSV_PLACAS_PATH = os.path.join(BASE_DIR, "dataset", "placas.csv")

# Nome do arquivo no padrão {LETRA}0{NN}0{PLACA}.ext, ex.: A0010FUN0972.jpeg
PADRAO_NOME_ARQUIVO = re.compile(r"^[AN]0\d{2}0(.+)$")

# Caminho para os Testes Visuais
OUTPUT_PATH = os.path.join(BASE_DIR, "src", "output")
PRE_PROCESSAMENTO_TEST_PATH = os.path.join(OUTPUT_PATH, "pre_processamento")
DETECCAO_TEST_PATH = os.path.join(OUTPUT_PATH, "deteccao")

# Subpastas usadas pelos módulos para salvar imagens de teste/depuração.
# Recriadas do zero a cada execução por limpar_saidas().
SUBPASTAS_SAIDA = [
    os.path.join(PRE_PROCESSAMENTO_TEST_PATH, "reduzir_ruido"),
    os.path.join(PRE_PROCESSAMENTO_TEST_PATH, "equalizar_histograma"),
    os.path.join(PRE_PROCESSAMENTO_TEST_PATH, "aplicar_nitidez"),
    os.path.join(PRE_PROCESSAMENTO_TEST_PATH, "normalizar_intensidade"),
    os.path.join(DETECCAO_TEST_PATH, "detectar_bordas"),
    os.path.join(DETECCAO_TEST_PATH, "aplicar_morfologia"),
    os.path.join(DETECCAO_TEST_PATH, "candidatos"),
    os.path.join(DETECCAO_TEST_PATH, "caixa_detectada"),
    os.path.join(DETECCAO_TEST_PATH, "roi_placa"),
]


def limpar_saidas():
  """
  Remove tudo em src/output/ e recria as subpastas usadas pelo pipeline.

  Chamada a cada execução do programa, para que as imagens de teste/
  depuração nunca fiquem misturadas entre execuções diferentes.
  """
  if os.path.exists(OUTPUT_PATH):
    shutil.rmtree(OUTPUT_PATH)
  for subpasta in SUBPASTAS_SAIDA:
    os.makedirs(subpasta, exist_ok=True)


limpar_saidas()

# Classes de Apoio
class Filtro(enum.Enum):
  GAUSSIANO_3x3 = "g3"
  GAUSSIANO_5x5 = "g5"
  GAUSSIANO_7x7 = "g7"
  GAUSSIANO_9x9 = "g9"
  MEDIANA_3x3 = "m3"
  MEDIANA_5x5 = "m5"

# variaveis de Apoio

# Detecção de bordas: Sobel no eixo X (bordas verticais = traços dos
# caracteres) + Otsu, em vez de Canny genérico — mesma técnica usada nos
# 3 projetos de referência em .others/, bem mais seletiva para texto do
# que detecção de borda genérica sobre a cena inteira.
SOBEL_KSIZE = 3

# Kernel de fechamento morfológico "largo e baixo": une os traços
# verticais dos caracteres horizontalmente (formando a faixa da placa)
# sem unir verticalmente com o resto do carro. Várias opções para
# comparação visual antes de fixar a definitiva.
MORFOLOGIA_KERNELS_TESTE = [(11, 4), (15, 5), (19, 5), (25, 7)]
MORFOLOGIA_KERNEL_PADRAO = (15, 5)
MORFOLOGIA_ITERACOES = 1

# Área mínima/máxima do candidato, como percentual da área total da imagem.
AREA_MINIMA_PERCENTUAL = 0.0005
AREA_MAXIMA_PERCENTUAL = 0.20

RAZAO_ASPECTO_MINIMA = 1.5
RAZAO_ASPECTO_MAXIMA = 6.0
RETANGULARIDADE_MINIMA = 0.3

# Densidade mínima de pixels brancos (bordas Sobel/Otsu) dentro da caixa
# candidata — uma placa real tem muitos caracteres, logo muita densidade
# de borda vertical; fundo/textura de carroceria não tem esse padrão.
DENSIDADE_MINIMA = 0.15

# Margem (em pixels) para considerar um candidato "tocando a borda" da
# imagem — geralmente capô, teto ou grade, não a placa.
MARGEM_BORDA = 2

# Etapa D - Classificação do layout (classificacao.py)
# Faixa de matiz (H, escala 0-179 do OpenCV) e saturação mínima (S) para
# considerar um pixel como "azul" da faixa Mercosul, em HSV.
AZUL_H_MINIMO = 85
AZUL_H_MAXIMO = 140
AZUL_S_MINIMO = 100

# Proporção mínima de pixels azuis no recorte para classificar como
# Mercosul; abaixo disso, classifica como Antigo.
PROPORCAO_AZUL_LIMIAR = 0.08

# Etapa E - Segmentação de caracteres (segmentacao.py)
# Fator de upscale aplicado à ROI antes da binarização. As ROIs detectadas
# são muito pequenas (largura ~50-150px) — caracteres adjacentes ficam
# "colados" pelo borramento da Etapa B/captura. Aumentar a resolução
# antes do threshold separa melhor os caracteres na limiarização.
SEGMENTACAO_FATOR_UPSCALE = 4

# Altura do componente, como fração da altura da placa: um caractere
# ocupa uma faixa razoável da altura do recorte; componentes muito
# pequenos (ruído/parafusos) ou muito altos (moldura/tarja) são descartados.
SEGMENTACAO_ALTURA_MINIMA_RELATIVA = 0.35
SEGMENTACAO_ALTURA_MAXIMA_RELATIVA = 0.95

# Razão largura/altura plausível para um caractere (letras estreitas como
# "I" até largas como "M"/"W").
SEGMENTACAO_RAZAO_MINIMA = 0.05
SEGMENTACAO_RAZAO_MAXIMA = 1.2

# Área mínima absoluta (em pixels) — descarta ruído de poucos pixels.
SEGMENTACAO_AREA_MINIMA = 15

# Tamanho final do caractere normalizado (altura em pixels; largura
# escalada para manter a proporção) e margem de fundo adicionada.
CARACTERE_ALTURA_NORMALIZADA = 64
CARACTERE_PADDING = 8

# Etapa F - Reconhecimento de caracteres / OCR (reconhecimento.py)
# Caracteres permitidos em placas brasileiras (whitelist do Tesseract):
# restringir a A-Z e 0-9 reduz bastante erros de reconhecimento.
OCR_WHITELIST = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

# Ensemble de Page Segmentation Modes (--psm): cada caractere é lido com
# os 3 modos e decidido por voto majoritário. PSM 10 = único caractere,
# 8 = palavra única, 7 = linha única — modos diferentes erram de formas
# diferentes, e o voto cancela boa parte dos erros isolados. OEM 3 =
# engine padrão (LSTM + legado, conforme disponível).
OCR_PSMS = [10, 8, 7]
OCR_OEM = 3

# Caractere usado quando o Tesseract não reconhece nada num recorte.
OCR_FALLBACK = "?"
