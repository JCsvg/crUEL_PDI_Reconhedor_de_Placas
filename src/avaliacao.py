"""
Etapa G do pipeline: Métricas de avaliação.

Objetivo geral deste módulo
----------------------------
Calcular, para o dataset inteiro, as três métricas exigidas pelo
enunciado:
1. IoU (Intersection over Union) entre a caixa detectada (Etapa C) e a
   caixa anotada (dataset/anotacoes.csv) — considerar acerto se IoU >= 0,5
   — e a precisão geral de detecção (% de imagens com IoU >= 0,5).
2. Acurácia por caractere no OCR — comparar texto_reconhecido com
   texto_verdadeiro, caractere a caractere.
3. Acurácia geral da placa completa — % de placas cujo texto_reconhecido
   é EXATAMENTE igual ao texto_verdadeiro.

Referências citadas no enunciado sobre como calcular IoU:
- https://pyimagesearch.com/2016/11/07/intersection-over-union-iou-for-object-detection/
- https://medium.com/analytics-vidhya/iou-intersection-over-union-705a39e7acef
"""


def calcular_iou(caixa_detectada, caixa_anotada) -> float:
    """
    Calcula o Intersection over Union (IoU) entre duas bounding boxes:
    a detectada pelo pipeline (Etapa C) e a anotada manualmente no CSV.

    Como deve funcionar:
    - Cada caixa é uma tupla (x, y, w, h), onde (x, y) é o canto superior
      esquerdo e (w, h) são largura e altura.
    - Converter cada caixa para coordenadas (x1, y1, x2, y2) — canto
      superior esquerdo e canto inferior direito — para facilitar o
      cálculo da intersecção.
    - Calcular a área de intersecção: a interseção dos dois retângulos é
      o retângulo definido por
        x1_inter = max(x1_a, x1_b), y1_inter = max(y1_a, y1_b)
        x2_inter = min(x2_a, x2_b), y2_inter = min(y2_a, y2_b)
      Se x2_inter <= x1_inter ou y2_inter <= y1_inter, não há
      intersecção (IoU = 0).
    - Calcular a área de união: área(caixa_detectada) + área(caixa_anotada)
      - área_intersecção.
    - IoU = área_intersecção / área_união.
    - Tratar o caso `caixa_detectada is None` (quando a Etapa C falhou em
      detectar qualquer candidato) retornando IoU = 0.

    Parâmetros:
        caixa_detectada: tupla (x, y, w, h) ou None.
        caixa_anotada: tupla (x, y, w, h), vinda do CSV de anotações.

    Retorno:
        iou: float entre 0 e 1.
    """
    raise NotImplementedError


def calcular_acuracia_caractere(texto_reconhecido: str, texto_verdadeiro: str) -> float:
    """
    Calcula a porcentagem de caracteres corretos entre o texto reconhecido
    pelo OCR e o texto verdadeiro (rótulo do CSV), posição a posição.

    Como deve funcionar:
    - Comparar caractere a caractere nas mesmas posições de
      `texto_reconhecido` e `texto_verdadeiro`.
    - Decidir como tratar strings de tamanhos diferentes (ex.: se o OCR
      reconheceu mais ou menos caracteres do que o esperado — uma
      abordagem simples é comparar só até o comprimento de
      `texto_verdadeiro` e contar os caracteres "faltantes" ou "extras"
      como erro). Documentar essa decisão no relatório.
    - acuracia = (número de posições corretas) / (comprimento de
      texto_verdadeiro).

    Parâmetros:
        texto_reconhecido: string retornada por reconhecimento.py para
                            uma placa.
        texto_verdadeiro: string do rótulo verdadeiro (coluna
                           `texto_placa` do CSV de anotações).

    Retorno:
        acuracia_caractere: float entre 0 e 1, para essa placa específica.
    """
    raise NotImplementedError


def calcular_acuracia_geral(resultados_por_placa) -> float:
    """
    Calcula a acurácia geral do dataset: a fração de placas cujo texto
    reconhecido bate EXATAMENTE (100%) com o texto verdadeiro.

    Como deve funcionar:
    - Iterar sobre `resultados_por_placa` (uma entrada por imagem do
      dataset) e contar quantas têm `texto_reconhecido == texto_verdadeiro`
      (comparação exata de string).
    - acuracia_geral = (placas com acerto total) / (total de placas no
      dataset).

    Parâmetros:
        resultados_por_placa: lista de dicts, um por imagem processada,
                               contendo pelo menos as chaves
                               "texto_reconhecido" e "texto_verdadeiro".

    Retorno:
        acuracia_geral: float entre 0 e 1.
    """
    raise NotImplementedError


def calcular_precisao_deteccao(resultados_por_placa, limiar_iou: float = 0.5) -> float:
    """
    Calcula a precisão geral da etapa de detecção: a fração de imagens do
    dataset em que IoU(caixa_detectada, caixa_anotada) >= limiar_iou.

    Como deve funcionar:
    - Iterar sobre `resultados_por_placa` e contar quantas têm
      `resultado["iou"] >= limiar_iou`.
    - precisao = (imagens com IoU >= limiar) / (total de imagens).

    Parâmetros:
        resultados_por_placa: lista de dicts, um por imagem processada,
                               contendo pelo menos a chave "iou".
        limiar_iou: valor mínimo de IoU para considerar a detecção como
                    acerto (o enunciado define 0,5 como padrão).

    Retorno:
        precisao_deteccao: float entre 0 e 1.
    """
    raise NotImplementedError


def gerar_relatorio_metricas(resultados_por_placa) -> dict:
    """
    Função "orquestradora" desta etapa: agrega todas as métricas
    calculadas para o dataset inteiro, no formato esperado para exibição
    no terminal (Etapa H do enunciado).

    Como deve funcionar:
    - Calcular a precisão de detecção (calcular_precisao_deteccao) sobre
      todo `resultados_por_placa`.
    - Calcular a média da acurácia por caractere entre todas as placas
      (média simples de `resultado["acuracia_caractere"]` de cada item).
    - Calcular a acurácia geral (calcular_acuracia_geral).
    - Montar um dicionário resumo com essas três métricas agregadas, além
      de manter acesso aos resultados individuais por placa (útil para
      `main.py` imprimir o detalhe de cada imagem: texto reconhecido,
      IoU individual, etc., como pede a Etapa H).

    Parâmetros:
        resultados_por_placa: lista de dicts, um por imagem do dataset,
                               já contendo "iou", "acuracia_caractere",
                               "texto_reconhecido" e "texto_verdadeiro"
                               (calculados previamente em main.py
                               para cada imagem, antes de chamar esta
                               função).

    Retorno:
        metricas_finais: dict com, por exemplo:
            {
                "precisao_deteccao": float,
                "acuracia_caractere_media": float,
                "acuracia_geral": float,
                "resultados_por_placa": resultados_por_placa,
            }
    """
    raise NotImplementedError
