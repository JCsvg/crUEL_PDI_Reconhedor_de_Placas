from avaliacao import (
    calcular_iou,
    calcular_acuracia_caractere,
    calcular_acuracia_geral,
    calcular_precisao_deteccao,
    gerar_relatorio_metricas,
)


def test_iou_caixas_identicas():
    caixa = (10, 10, 20, 20)
    assert calcular_iou(caixa, caixa) == 1.0


def test_iou_sem_sobreposicao():
    caixa_a = (0, 0, 5, 5)
    caixa_b = (100, 100, 5, 5)
    assert calcular_iou(caixa_a, caixa_b) == 0.0


def test_iou_sobreposicao_parcial():
    # A: (0,0,10,10) area=100 ; B: (5,5,10,10) area=100
    # intersecao: (5,5,10,10) -> area=25 ; uniao=100+100-25=175
    caixa_a = (0, 0, 10, 10)
    caixa_b = (5, 5, 10, 10)
    esperado = 25 / 175
    assert calcular_iou(caixa_a, caixa_b) == esperado


def test_iou_caixa_detectada_none():
    assert calcular_iou(None, (0, 0, 10, 10)) == 0.0


def test_iou_caixas_encostadas_sem_sobreposicao():
    # caixas que se tocam na borda mas não se sobrepõem -> IoU = 0
    caixa_a = (0, 0, 10, 10)
    caixa_b = (10, 0, 10, 10)
    assert calcular_iou(caixa_a, caixa_b) == 0.0


def test_iou_caixa_contida_na_outra():
    # B está totalmente dentro de A
    caixa_a = (0, 0, 20, 20)
    caixa_b = (5, 5, 5, 5)
    area_a = 20 * 20
    area_b = 5 * 5
    esperado = area_b / area_a
    assert calcular_iou(caixa_a, caixa_b) == esperado


# --- acurácia por caractere ---

def test_acuracia_caractere_perfeita():
    assert calcular_acuracia_caractere("ABC1234", "ABC1234") == 1.0


def test_acuracia_caractere_parcial():
    # 3 de 7 posições corretas (ABC corretas, os 4 dígitos errados)
    assert calcular_acuracia_caractere("ABC0000", "ABC1234") == 3 / 7


def test_acuracia_caractere_texto_curto():
    # só 2 posições existem no reconhecido, ambas corretas -> 2/7
    assert calcular_acuracia_caractere("AB", "ABC1234") == 2 / 7


def test_acuracia_caractere_texto_longo_nao_infla():
    # extras além do comprimento verdadeiro são ignorados no denominador
    assert calcular_acuracia_caractere("ABC1234XYZ", "ABC1234") == 1.0


def test_acuracia_caractere_verdadeiro_vazio():
    assert calcular_acuracia_caractere("ABC", "") == 0.0


# --- acurácia geral ---

def test_acuracia_geral_metade():
    resultados = [
        {"texto_reconhecido": "ABC1234", "texto_verdadeiro": "ABC1234"},
        {"texto_reconhecido": "XYZ0000", "texto_verdadeiro": "XYZ9999"},
    ]
    assert calcular_acuracia_geral(resultados) == 0.5


def test_acuracia_geral_lista_vazia():
    assert calcular_acuracia_geral([]) == 0.0


# --- precisão de detecção ---

def test_precisao_deteccao_limiar_padrao():
    resultados = [{"iou": 0.6}, {"iou": 0.4}, {"iou": 0.5}]
    # 0.6 e 0.5 passam (>= 0.5); 0.4 não -> 2/3
    assert calcular_precisao_deteccao(resultados) == 2 / 3


def test_precisao_deteccao_limiar_customizado():
    resultados = [{"iou": 0.6}, {"iou": 0.4}, {"iou": 0.5}]
    assert calcular_precisao_deteccao(resultados, limiar_iou=0.55) == 1 / 3


# --- relatório agregado ---

def test_gerar_relatorio_metricas():
    resultados = [
        {"iou": 0.6, "acuracia_caractere": 1.0,
         "texto_reconhecido": "A", "texto_verdadeiro": "A"},
        {"iou": 0.3, "acuracia_caractere": 0.0,
         "texto_reconhecido": "B", "texto_verdadeiro": "C"},
    ]
    metricas = gerar_relatorio_metricas(resultados)
    assert metricas["precisao_deteccao"] == 0.5
    assert metricas["acuracia_caractere_media"] == 0.5
    assert metricas["acuracia_geral"] == 0.5
    assert metricas["resultados_por_placa"] is resultados
