"""
Etapa B do pipeline: Pré-processamento de imagem.

Objetivo geral deste módulo
----------------------------
Receber a imagem original (foto frontal do veículo) e devolver uma versão
"melhorada" que facilite a etapa de detecção da placa (Etapa C). Aqui é
onde entram os conceitos clássicos de filtragem e restauração de imagem
vistos em aula: redução de ruído, aguçamento, equalização de histograma,
normalização de intensidade e balanceamento de contraste.

Importante: nenhuma técnica de IA/deep learning aqui. Tudo deve ser
implementado com operações de PDI "manuais" (via OpenCV/NumPy), e cada
escolha de técnica precisa poder ser justificada no relatório (ex.: "usei
CLAHE porque as fotos têm variação de iluminação forte entre sol e sombra").

Não é obrigatório usar todas as técnicas abaixo — escolha as que fizerem
sentido para o seu dataset e justifique no relatório (docs/).
"""

# Sugestão de imports (a confirmar quando for implementar):
import cv2
import numpy as np
import os
import enum

class Filtro(enum.Enum):
    GAUSSIANO_3x3 = "g3"
    GAUSSIANO_5x5 = "g5"
    MEDIANA_3x3 = "m3"
    MEDIANA_5x5 = "m5"

def carregar_imagem(caminho_imagem: str):
    """
    Carrega uma imagem do disco a partir do caminho informado.

    Como deve funcionar:
    - Ler o arquivo de imagem (ex.: cv2.imread) a partir de `caminho_imagem`.
    - Validar que a imagem foi lida com sucesso (cv2.imread retorna None se
      o caminho estiver errado ou o arquivo não existir) — lançar um erro
      claro nesse caso, em vez de deixar o pipeline quebrar mais na frente.
    - Retornar a imagem no formato padrão do OpenCV (BGR, array NumPy).

    Parâmetros:
        caminho_imagem: caminho relativo ou absoluto até o arquivo de imagem
                         (ex.: "dataset/imagens/placa_01A.jpeg").

    Retorno:
        imagem_original: array NumPy (H x W x 3) no espaço de cor BGR.
    """
    img = cv2.imread(caminho_imagem)
    if img is None:
        raise FileNotFoundError(f"Não foi possível carregar a imagem: {caminho_imagem}")
    return img



def reduzir_ruido(imagem_original: str, filtro: Filtro = Filtro.GAUSSIANO_3x3):
    """
    Aplica um filtro de suavização para reduzir ruído de captura/compressão
    sem borrar demais os contornos da placa (que serão importantes na
    Etapa C).

    Como deve funcionar:
    - Avaliar entre filtro Gaussiano (cv2.GaussianBlur) e filtro de mediana
      (cv2.medianBlur) — mediana costuma preservar bordas melhor, mas
      Gaussiano é mais "suave". A escolha deve ser justificada no relatório
      com base em testes visuais no seu dataset.
    - O tamanho do kernel deve ser pequeno (ex.: 3x3 ou 5x5) para não
      destruir detalhes finos dos caracteres da placa, que serão
      recortados e lidos mais adiante.

    Parâmetros:
        imagem_original: array NumPy (H x W x 3), saída de carregar_imagem.

    Retorno:
        imagem_sem_ruido: array NumPy do mesmo formato, com ruído reduzido.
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
    Melhora o contraste da imagem realçando regiões muito claras/escuras,
    o que ajuda bastante quando a iluminação da foto é desigual (sol forte
    de um lado, sombra de outro, etc.).

    Como deve funcionar:
    - Converter a imagem para um espaço de cor onde dá pra equalizar só o
      canal de luminância (ex.: converter BGR -> YCrCb ou BGR -> LAB) e
      aplicar equalização (cv2.equalizeHist) ou CLAHE (cv2.createCLAHE)
      apenas no canal de luminância (Y ou L).
    - CLAHE é geralmente preferível a equalizeHist comum porque evita
      saturar regiões já bem iluminadas (equalização "local" em blocos).
    - Depois de equalizar o canal de luminância, converter de volta para
      BGR antes de retornar.

    Parâmetros:
        imagem_sem_ruido: array NumPy (H x W x 3), saída de reduzir_ruido.

    Retorno:
        imagem_equalizada: array NumPy (H x W x 3), com contraste melhorado.
    """
    raise NotImplementedError


def aplicar_nitidez(imagem_equalizada):
    """
    Aplica aguçamento (sharpening) para realçar bordas e detalhes finos,
    útil principalmente para destacar os contornos dos caracteres da placa
    antes da etapa de detecção/segmentação.

    Como deve funcionar:
    - Uma técnica clássica é o "unsharp masking": borrar a imagem
      (Gaussian blur), calcular a diferença entre a imagem original e a
      borrada, e somar essa diferença de volta à imagem original
      (amplificada por um fator de intensidade).
    - Alternativa: aplicar um kernel de convolução de aguçamento (ex.:
      cv2.filter2D com um kernel laplaciano de realce).
    - Cuidado para não exagerar — aguçamento demais amplifica ruído
      residual e pode prejudicar a etapa de detecção de bordas depois.

    Parâmetros:
        imagem_equalizada: array NumPy (H x W x 3), saída de
                            equalizar_histograma.

    Retorno:
        imagem_com_nitidez: array NumPy (H x W x 3), com bordas realçadas.
    """
    raise NotImplementedError


def normalizar_intensidade(imagem_com_nitidez):
    """
    Normaliza a faixa de intensidade dos pixels para um intervalo padrão
    (ex.: 0-255), garantindo que todas as imagens do dataset cheguem na
    etapa de detecção com contraste/brilho numa escala comparável.

    Como deve funcionar:
    - Usar cv2.normalize (ou equivalente manual) para espalhar os valores
      de intensidade entre o mínimo e máximo possíveis (min-max scaling).
    - Isso é especialmente importante se o dataset tiver fotos tiradas em
      condições de iluminação muito diferentes entre si.

    Parâmetros:
        imagem_com_nitidez: array NumPy (H x W x 3), saída de aplicar_nitidez.

    Retorno:
        imagem_pre_processada: array NumPy (H x W x 3) — resultado final
                                desta etapa, pronto para seguir para a
                                Etapa C (detecção da placa).
    """
    raise NotImplementedError


def pre_processar(caminho_imagem: str):
    """
    Função "orquestradora" desta etapa: aplica, em sequência, todas as
    operações de pré-processamento sobre uma imagem do dataset.

    Como deve funcionar:
    - Chamar, em ordem: carregar_imagem -> reduzir_ruido ->
      equalizar_histograma -> aplicar_nitidez -> normalizar_intensidade.
    - Retornar tanto a imagem original (sem alterações) quanto a imagem
      pré-processada final, pois `main.py` precisa exibir as duas
      para a placa de exemplo escolhida (Etapa H do enunciado).

    Parâmetros:
        caminho_imagem: caminho do arquivo de imagem a processar.

    Retorno:
        imagem_original: array NumPy, imagem como carregada do disco.
        imagem_pre_processada: array NumPy, resultado de todo o pipeline
                                de pré-processamento desta etapa.
    """
    nome = os.path.basename(caminho_imagem)
    nome_sem_ext = os.path.splitext(nome)[0]
    print(f"Pré-processando imagem: {nome}")
    img_carregada = carregar_imagem(caminho_imagem)

    # Aplica 4 filtros de redução para teste visual, será usado somente 1 (GAUSSIANO_3x3)
    img_filtro_g3 = reduzir_ruido(img_carregada, filtro=Filtro.GAUSSIANO_3x3)
    img_filtro_g5 = reduzir_ruido(img_carregada, filtro=Filtro.GAUSSIANO_5x5)
    img_filtro_m3 = reduzir_ruido(img_carregada, filtro=Filtro.MEDIANA_3x3)
    img_filtro_m5 = reduzir_ruido(img_carregada, filtro=Filtro.MEDIANA_5x5)

    cv2.imwrite(f"test/output/reduzir_ruido/{nome_sem_ext}_g3.jpg", img_filtro_g3)
    cv2.imwrite(f"test/output/reduzir_ruido/{nome_sem_ext}_g5.jpg", img_filtro_g5)
    cv2.imwrite(f"test/output/reduzir_ruido/{nome_sem_ext}_m3.jpg", img_filtro_m3)
    cv2.imwrite(f"test/output/reduzir_ruido/{nome_sem_ext}_m5.jpg", img_filtro_m5)


