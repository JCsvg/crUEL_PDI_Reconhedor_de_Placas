"""
Etapa F do pipeline: Reconhecimento de caracteres (OCR).

Objetivo geral deste módulo
----------------------------
Receber a lista de caracteres já segmentados e normalizados (saída de
segmentacao.py) e usar o Tesseract (via pytesseract) para reconhecer cada
um individualmente, concatenando o resultado para formar o texto completo
da placa.

Restrição importante do enunciado: o Tesseract só pode ser usado DEPOIS
do pré-processamento e da segmentação próprios — ou seja, ele recebe um
recorte de um único caractere já isolado, nunca a imagem inteira ou a
placa completa sem segmentação. Isso é o que diferencia este trabalho de
simplesmente chamar uma API de OCR "end-to-end" (proibido pelo enunciado).
"""

# Sugestão de imports (a confirmar quando for implementar):
# import pytesseract


def reconhecer_caractere(caractere_normalizado) -> str:
    """
    Aplica o Tesseract sobre a imagem de um único caractere já segmentado
    e normalizado, retornando o caractere reconhecido.

    Como deve funcionar:
    - Chamar pytesseract.image_to_string passando `caractere_normalizado`.
    - Configurar o Tesseract para o caso de "um único caractere":
        * page segmentation mode (--psm) 10 é o indicado para reconhecer
          um único caractere isolado (psm 10 = "treat the image as a
          single character").
        * Restringir a whitelist de caracteres aceitos (tessedit_char_
          whitelist) para letras maiúsculas A-Z e dígitos 0-9, já que
          placas brasileiras só usam esses símbolos — isso reduz bastante
          erros de reconhecimento.
    - Limpar a string retornada (remover espaços, quebras de linha) e
      manter só o primeiro caractere válido, já que o Tesseract pode às
      vezes devolver lixo/whitespace extra.
    - Se o Tesseract não conseguir reconhecer nada (string vazia), decidir
      um valor de fallback (ex.: "?" ou string vazia) e deixar isso claro
      para a etapa de avaliação não quebrar ao comparar com o texto
      verdadeiro.

    Parâmetros:
        caractere_normalizado: array NumPy (h x w), recorte de um único
                                caractere já normalizado (saída da Etapa E).

    Retorno:
        caractere_reconhecido: string de um único caractere (ou "?"/vazio
                                em caso de falha).
    """
    raise NotImplementedError


def reconhecer_placa(caracteres_segmentados) -> str:
    """
    Função "orquestradora" desta etapa: aplica reconhecer_caractere em
    cada item da lista de caracteres segmentados e concatena o resultado
    para formar o texto completo da placa.

    Como deve funcionar:
    - Iterar sobre `caracteres_segmentados` (já na ordem correta de
      leitura, da esquerda para a direita — isso é garantido pela
      Etapa E) e chamar reconhecer_caractere em cada um.
    - Concatenar todos os caracteres reconhecidos em uma única string,
      respeitando a ordem.
    - Esse texto final (`texto_reconhecido`) é o que será comparado com o
      `texto_verdadeiro` do CSV de anotações na Etapa G (avaliação), e
      também o que deve ser exibido no terminal para todas as placas do
      dataset (Etapa H).

    Parâmetros:
        caracteres_segmentados: lista de arrays NumPy (saída da Etapa E,
                                 já ordenada da esquerda para a direita).

    Retorno:
        texto_reconhecido: string com o texto completo da placa,
                            concatenando o resultado de cada caractere.
    """
    raise NotImplementedError
