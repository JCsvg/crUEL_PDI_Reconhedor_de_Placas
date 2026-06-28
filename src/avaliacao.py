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
    Calcula o IoU (Intersection over Union) entre a caixa detectada
    (Etapa C) e a caixa anotada no CSV.

    Args:
        caixa_detectada: tupla (x, y, w, h) ou None.
        caixa_anotada: tupla (x, y, w, h).

    Returns:
        float: IoU entre 0 e 1 (0 se caixa_detectada for None ou não
        houver intersecção).
    """
    if caixa_detectada is None:
        return 0.0

    xd, yd, wd, hd = caixa_detectada
    xa, ya, wa, ha = caixa_anotada

    x1_d, y1_d, x2_d, y2_d = xd, yd, xd + wd, yd + hd
    x1_a, y1_a, x2_a, y2_a = xa, ya, xa + wa, ya + ha

    x1_inter = max(x1_d, x1_a)
    y1_inter = max(y1_d, y1_a)
    x2_inter = min(x2_d, x2_a)
    y2_inter = min(y2_d, y2_a)

    if x2_inter <= x1_inter or y2_inter <= y1_inter:
        return 0.0

    area_intersecao = (x2_inter - x1_inter) * (y2_inter - y1_inter)
    area_detectada = wd * hd
    area_anotada = wa * ha
    area_uniao = area_detectada + area_anotada - area_intersecao

    return area_intersecao / area_uniao


def calcular_acuracia_caractere(texto_reconhecido: str, texto_verdadeiro: str) -> float:
    """
    Calcula a fração de caracteres corretos entre o texto reconhecido e o
    verdadeiro, posição a posição.

    A comparação é feita até o comprimento do texto verdadeiro; caracteres
    a mais ou a menos no texto reconhecido contam como erro (a divisão é
    sempre pelo comprimento do texto verdadeiro).

    Args:
        texto_reconhecido (str): texto retornado pelo OCR (Etapa F).
        texto_verdadeiro (str): rótulo verdadeiro da placa.

    Returns:
        float: acurácia entre 0 e 1 para essa placa.
    """
    if not texto_verdadeiro:
        return 0.0

    acertos = sum(
        1
        for i in range(len(texto_verdadeiro))
        if i < len(texto_reconhecido) and texto_reconhecido[i] == texto_verdadeiro[i]
    )
    return acertos / len(texto_verdadeiro)


def calcular_acuracia_geral(resultados_por_placa) -> float:
    """
    Calcula a fração de placas cujo texto reconhecido bate exatamente com
    o texto verdadeiro.

    Args:
        resultados_por_placa (list[dict]): um dict por imagem, com as
            chaves "texto_reconhecido" e "texto_verdadeiro".

    Returns:
        float: acurácia geral entre 0 e 1.
    """
    if not resultados_por_placa:
        return 0.0

    acertos = sum(
        1
        for r in resultados_por_placa
        if r["texto_reconhecido"] == r["texto_verdadeiro"]
    )
    return acertos / len(resultados_por_placa)


def calcular_precisao_deteccao(resultados_por_placa, limiar_iou: float = 0.5) -> float:
    """
    Calcula a fração de imagens cuja detecção tem IoU >= limiar.

    Args:
        resultados_por_placa (list[dict]): um dict por imagem, com a
            chave "iou".
        limiar_iou (float): IoU mínimo para considerar acerto (o
            enunciado define 0,5).

    Returns:
        float: precisão de detecção entre 0 e 1.
    """
    if not resultados_por_placa:
        return 0.0

    acertos = sum(1 for r in resultados_por_placa if r["iou"] >= limiar_iou)
    return acertos / len(resultados_por_placa)


def gerar_relatorio_metricas(resultados_por_placa) -> dict:
    """
    Agrega as métricas do dataset inteiro (Etapa G) para exibição.

    Args:
        resultados_por_placa (list[dict]): um dict por imagem, já com
            "iou", "acuracia_caractere", "texto_reconhecido" e
            "texto_verdadeiro" preenchidos.

    Returns:
        dict: com "precisao_deteccao", "acuracia_caractere_media",
        "acuracia_geral" e a lista "resultados_por_placa".
    """
    if resultados_por_placa:
        acuracia_caractere_media = sum(
            r["acuracia_caractere"] for r in resultados_por_placa
        ) / len(resultados_por_placa)
    else:
        acuracia_caractere_media = 0.0

    return {
        "precisao_deteccao": calcular_precisao_deteccao(resultados_por_placa),
        "acuracia_caractere_media": acuracia_caractere_media,
        "acuracia_geral": calcular_acuracia_geral(resultados_por_placa),
        "resultados_por_placa": resultados_por_placa,
    }
