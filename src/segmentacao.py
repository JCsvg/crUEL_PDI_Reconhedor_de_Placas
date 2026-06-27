"""
Etapa E do pipeline: Segmentação de caracteres.

Objetivo geral deste módulo
----------------------------
Receber o recorte da placa (roi_placa, saída da Etapa C) e extrair, de
forma isolada, cada caractere presente nela — para que cada um possa ser
lido individualmente pelo OCR na Etapa F.

Conceitos de PDI esperados aqui: limiarização (binarização), rotulação de
componentes conexos (connected components) e filtros morfológicos/de
forma para descartar "blobs" que não são caracteres (ruído, parafusos,
moldura da placa, faixa azul do Mercosul, etc.).

Estratégia geral sugerida:
1. Converter a ROI para escala de cinza e binarizar (threshold), de modo
   que os caracteres fiquem brancos (ou pretos, dependendo da convenção)
   sobre um fundo da cor oposta.
2. Rotular os componentes conexos da imagem binarizada.
3. Para cada componente, calcular suas propriedades (bounding box, área,
   razão altura/largura) e filtrar os que não parecem caracteres (muito
   pequenos, muito grandes, proporção incompatível com uma letra/número).
4. Ordenar os componentes que sobraram da esquerda para a direita (ordem
   de leitura natural da placa).
5. Normalizar cada caractere recortado (tamanho/cor) para entrada
   uniforme no OCR da Etapa F.
"""

# Sugestão de imports (a confirmar quando for implementar):
# import cv2
# import numpy as np


def binarizar_placa(roi_placa):
    """
    Converte o recorte da placa para uma imagem binária (preto e branco),
    destacando os caracteres do fundo.

    Como deve funcionar:
    - Converter `roi_placa` para escala de cinza (cv2.cvtColor com
      COLOR_BGR2GRAY).
    - Aplicar limiarização. Duas abordagens possíveis:
        * Limiarização global (cv2.threshold) com Otsu (THRESH_OTSU), que
          calcula automaticamente um limiar ótimo com base no histograma
          da imagem — bom ponto de partida.
        * Limiarização adaptativa (cv2.adaptiveThreshold), mais robusta a
          variações de iluminação dentro da própria placa (ex.: reflexo
          de luz em parte da placa).
    - Garantir que os caracteres fiquem como o "objeto" (branco, valor
      255) e o fundo da placa como "fundo" (preto, valor 0) — usar
      THRESH_BINARY_INV se for necessário inverter, já que normalmente
      caracteres são escuros sobre fundo claro (o oposto do que
      `cv2.findContours`/conectividade espera por convenção).

    Parâmetros:
        roi_placa: array NumPy (H x W x 3), recorte da placa (BGR).

    Retorno:
        placa_binarizada: array NumPy (H x W), binária (0/255), com
                           caracteres em branco sobre fundo preto.
    """
    raise NotImplementedError


def rotular_componentes_conexos(placa_binarizada):
    """
    Identifica e rotula cada região conexa (blob) na imagem binarizada —
    cada caractere deve aparecer como um componente distinto.

    Como deve funcionar:
    - Usar cv2.connectedComponentsWithStats (ou cv2.findContours como
      alternativa) para obter, para cada componente: rótulo, bounding box
      (x, y, w, h), área e centroide.
    - Descartar o componente de rótulo 0 (que representa o fundo, não um
      caractere).

    Parâmetros:
        placa_binarizada: array NumPy (H x W), saída de binarizar_placa.

    Retorno:
        componentes: lista de dicts/tuplas, um por componente encontrado,
                     contendo pelo menos (x, y, w, h, area).
    """
    raise NotImplementedError


def filtrar_componentes_validos(componentes, placa_binarizada):
    """
    Filtra, entre todos os componentes conexos encontrados, apenas os que
    têm características geométricas compatíveis com um caractere de placa
    (descarta ruído, parafusos, bordas da moldura, faixa azul do Mercosul,
    etc.).

    Como deve funcionar:
    - Para cada componente em `componentes`, aplicar critérios como:
        * altura mínima e máxima relativa à altura da placa (um caractere
          ocupa uma fração razoável da altura da placa, ex.: entre 40% e
          90% da altura total do recorte);
        * razão altura/largura plausível para uma letra ou número (não
          pode ser um componente muito "achatado" ou muito "fino/alto");
        * área mínima (descarta ruído de poucos pixels).
    - Esses limiares precisam ser calibrados olhando exemplos reais do
      seu dataset e justificados no relatório.

    Parâmetros:
        componentes: lista retornada por rotular_componentes_conexos.
        placa_binarizada: array NumPy (H x W), usada para calcular
                           dimensões de referência (altura/largura da
                           placa).

    Retorno:
        componentes_validos: subconjunto filtrado de `componentes`,
                              contendo apenas os candidatos a caractere.
    """
    raise NotImplementedError


def ordenar_e_recortar_caracteres(componentes_validos, placa_binarizada):
    """
    Ordena os componentes válidos da esquerda para a direita (ordem de
    leitura da placa) e recorta a imagem de cada caractere individual.

    Como deve funcionar:
    - Ordenar `componentes_validos` pela coordenada x do bounding box
      (ordem crescente = esquerda para direita).
    - Para cada componente, na ordem definida, recortar a sub-imagem
      correspondente de `placa_binarizada` (ou da imagem em escala de
      cinza original, a depender do que o OCR da Etapa F espera receber).

    Parâmetros:
        componentes_validos: lista filtrada e ainda não ordenada.
        placa_binarizada: array NumPy (H x W).

    Retorno:
        caracteres_recortados: lista de arrays NumPy, um por caractere,
                                já na ordem correta de leitura.
    """
    raise NotImplementedError


def normalizar_caractere(imagem_caractere):
    """
    Normaliza o recorte de um único caractere para um tamanho/formato
    padrão, facilitando o trabalho do OCR na Etapa F.

    Como deve funcionar:
    - Redimensionar (cv2.resize) o recorte para um tamanho fixo (ex.: uma
      altura padrão de 32 ou 64 pixels, mantendo a proporção original ou
      não — decidir e justificar).
    - Opcionalmente adicionar uma margem/padding ao redor do caractere
      (Tesseract costuma funcionar melhor com uma margem de fundo em
      volta do caractere, em vez do caractere "colado" nas bordas da
      imagem).

    Parâmetros:
        imagem_caractere: array NumPy (h x w), recorte de um caractere.

    Retorno:
        caractere_normalizado: array NumPy, recorte redimensionado/
                                padronizado.
    """
    raise NotImplementedError


def segmentar_caracteres(roi_placa):
    """
    Função "orquestradora" desta etapa: a partir do recorte da placa,
    devolve a lista final de caracteres segmentados, ordenados e
    normalizados, prontos para o OCR.

    Como deve funcionar:
    - Chamar, em ordem: binarizar_placa -> rotular_componentes_conexos ->
      filtrar_componentes_validos -> ordenar_e_recortar_caracteres ->
      normalizar_caractere (aplicado a cada caractere da lista).
    - Esta é também a função que fornece os dados para a visualização
      pedida na Etapa H ("caracteres segmentados, cada um com uma
      cor/label") — pode ser interessante retornar também as bounding
      boxes de cada caractere, para desenhar essa visualização em
      main.py.

    Parâmetros:
        roi_placa: array NumPy (H x W x 3), recorte da placa (saída da
                   Etapa C).

    Retorno:
        caracteres_segmentados: lista de arrays NumPy normalizados, um
                                 por caractere, na ordem de leitura.
        caixas_caracteres: lista de tuplas (x, y, w, h) correspondentes a
                            cada caractere, na mesma ordem (para desenhar
                            a visualização da Etapa H).
    """
    raise NotImplementedError
