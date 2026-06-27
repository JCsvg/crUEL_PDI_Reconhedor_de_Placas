"""
Etapa D do pipeline: Classificação do layout da placa.

Objetivo geral deste módulo
----------------------------
Receber o recorte da placa (roi_placa, saída da Etapa C) e decidir se o
layout é "antigo" (fundo cinza/prata, caracteres pretos, formato
ABC-1234) ou "mercosul" (faixa azul no topo, formato ABC1D23).

Essa classificação é só estrutural/visual — não estamos lendo o texto
ainda (isso é a Etapa F). É só "que tipo de moldura/layout é essa placa".

Por que isso importa para o pipeline:
- O layout pode mudar a forma como segmentamos os caracteres (Etapa E),
  já que a posição da faixa azul do Mercosul ocupa parte do espaço da
  placa e não deve ser confundida com um caractere.
- O enunciado pede explicitamente essa classificação como parte da nota.

Pistas sugeridas pelo enunciado (escolher uma ou combinar mais de uma):
1. Histograma HSV — proporção de pixels azuis no recorte (placas Mercosul
   têm uma faixa azul characterística no topo; placas antigas não têm
   faixa colorida, é tudo cinza/prata neutro).
2. Densidade de caracteres / espaçamento médio entre eles.
3. Razão largura/altura do recorte (ambos os formatos são parecidos, mas
   pode haver pequenas diferenças dependendo de como a ROI foi recortada).
4. Contagem de componentes conexos (relacionado à Etapa E).
"""

# Sugestão de imports (a confirmar quando for implementar):
# import cv2
# import numpy as np


def calcular_proporcao_azul(roi_placa):
    """
    Calcula a proporção de pixels "azuis" dentro do recorte da placa,
    usada como principal indício de layout Mercosul (que tem uma faixa
    azul no topo, geralmente ocupando ~10-15% da altura da placa).

    Como deve funcionar:
    - Converter `roi_placa` de BGR para HSV (cv2.cvtColor com
      COLOR_BGR2HSV) — em HSV é mais fácil definir uma faixa de cor "azul"
      de forma robusta a variações de iluminação do que em BGR/RGB puro.
    - Definir um intervalo de matiz (H), saturação (S) e valor (V) que
      corresponda à cor azul da faixa Mercosul (precisa calibrar olhando
      exemplos reais do seu dataset — ex.: H entre ~100-130 graus, em
      escala do OpenCV 0-179).
    - Criar uma máscara binária (cv2.inRange) com os pixels dentro dessa
      faixa de cor.
    - Calcular a proporção = (pixels azuis na máscara) / (total de pixels
      do recorte).

    Parâmetros:
        roi_placa: array NumPy (H x W x 3), recorte da placa (BGR).

    Retorno:
        proporcao_azul: float entre 0 e 1, fração de pixels azuis no
                         recorte.
    """
    raise NotImplementedError


def calcular_razao_aspecto(roi_placa):
    """
    Calcula a razão largura/altura do recorte da placa.

    Como deve funcionar:
    - Obter altura e largura de `roi_placa` (roi_placa.shape).
    - Retornar razao = largura / altura.
    - Esse valor sozinho provavelmente não diferencia bem Antigo de
      Mercosul (ambos têm proporção parecida ~3:1), mas pode ajudar como
      critério auxiliar/desempate combinado com a proporção de azul.

    Parâmetros:
        roi_placa: array NumPy (H x W x 3).

    Retorno:
        razao_aspecto: float, largura dividida por altura do recorte.
    """
    raise NotImplementedError


def classificar_layout(roi_placa) -> str:
    """
    Função "orquestradora" desta etapa: decide se o layout da placa é
    "antigo" ou "mercosul".

    Como deve funcionar:
    - Chamar calcular_proporcao_azul(roi_placa).
    - Definir um limiar (threshold) de proporção de azul — calibrado a
      partir de testes no dataset (ex.: "se >= 8% dos pixels são azuis,
      é Mercosul; senão é Antigo"). Esse limiar e a justificativa de como
      foi escolhido devem ir para o relatório.
    - Opcionalmente, combinar com calcular_razao_aspecto ou outras pistas
      (densidade de caracteres) se o critério de cor isolado não for
      suficiente/confiável no seu dataset.
    - Retornar uma string fixa: "antigo" ou "mercosul" (usar exatamente
      esses valores para manter consistência com avaliacao.py e
      main.py).

    Parâmetros:
        roi_placa: array NumPy (H x W x 3), recorte da placa (saída da
                   Etapa C).

    Retorno:
        layout_placa: string, "antigo" ou "mercosul".
    """
    raise NotImplementedError
