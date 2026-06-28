import numpy as np
import pytest

import reconhecimento


@pytest.fixture
def caractere_falso():
    # imagem pequena qualquer; o conteúdo não importa porque o Tesseract
    # é mockado nos testes que usam esta fixture.
    return np.zeros((64, 32), dtype=np.uint8)


def _mock_tesseract(monkeypatch, retorno):
    """Substitui pytesseract.image_to_string por uma função que devolve
    `retorno`, evitando depender do binário do Tesseract nos testes."""
    monkeypatch.setattr(
        reconhecimento.pytesseract, "image_to_string", lambda *a, **k: retorno
    )


def test_reconhecer_caractere_limpa_whitespace(monkeypatch, caractere_falso):
    _mock_tesseract(monkeypatch, "A\n")
    assert reconhecimento.reconhecer_caractere(caractere_falso) == "A"


def test_reconhecer_caractere_minuscula_vira_maiuscula(monkeypatch, caractere_falso):
    _mock_tesseract(monkeypatch, "b ")
    assert reconhecimento.reconhecer_caractere(caractere_falso) == "B"


def test_reconhecer_caractere_pega_primeiro_valido(monkeypatch, caractere_falso):
    _mock_tesseract(monkeypatch, "  7x  ")
    assert reconhecimento.reconhecer_caractere(caractere_falso) == "7"


def test_reconhecer_caractere_fallback_quando_vazio(monkeypatch, caractere_falso):
    _mock_tesseract(monkeypatch, "\n\n")
    assert reconhecimento.reconhecer_caractere(caractere_falso) == reconhecimento.OCR_FALLBACK


def test_reconhecer_caractere_fallback_quando_so_lixo(monkeypatch, caractere_falso):
    _mock_tesseract(monkeypatch, "@#$")
    assert reconhecimento.reconhecer_caractere(caractere_falso) == reconhecimento.OCR_FALLBACK


def test_reconhecer_placa_concatena_na_ordem(monkeypatch):
    # cada chamada devolve um caractere diferente, em sequência
    sequencia = iter(["A", "B", "C", "1", "2", "3", "4"])
    monkeypatch.setattr(
        reconhecimento, "reconhecer_caractere", lambda c: next(sequencia)
    )
    caracteres = [object()] * 7  # 7 recortes quaisquer
    assert reconhecimento.reconhecer_placa(caracteres) == "ABC1234"


def test_reconhecer_placa_lista_vazia(monkeypatch):
    monkeypatch.setattr(reconhecimento, "reconhecer_caractere", lambda c: "X")
    assert reconhecimento.reconhecer_placa([]) == ""


# --- correção posicional do formato de placa ---

def test_corrigir_formato_letras_iniciais():
    # OCR confunde letras das posições 0-2 com dígitos: 0->O, 1->I, 8->B
    assert reconhecimento.corrigir_formato_placa("01B1234", "antigo") == "OIB1234"


def test_corrigir_formato_digitos_finais_antigo():
    # posições 3-6 são dígitos no formato antigo: O->0, I->1, B->8, S->5
    assert reconhecimento.corrigir_formato_placa("ABCOIBS", "antigo") == "ABC0185"


def test_corrigir_formato_mercosul_posicao4_letra():
    # mercosul: posição 4 é letra (5->S), posições 5-6 dígitos
    assert reconhecimento.corrigir_formato_placa("ABC1523", "mercosul") == "ABC1S23"


def test_corrigir_formato_nao_altera_se_tamanho_diferente():
    assert reconhecimento.corrigir_formato_placa("ABC", "antigo") == "ABC"
    assert reconhecimento.corrigir_formato_placa("ABC12345", "antigo") == "ABC12345"


def test_corrigir_formato_layout_desconhecido_preserva_posicao4():
    # sem layout, a posição 4 (ambígua entre formatos) não é tocada
    resultado = reconhecimento.corrigir_formato_placa("ABC1A23", None)
    assert resultado[4] == "A"
    # mas as posições seguras continuam corrigidas (0-2 letras, 3 e 5-6 dígitos)
    assert resultado == "ABC1A23"


def test_corrigir_formato_nao_quebra_leitura_correta():
    # placa mercosul já correta permanece intacta
    assert reconhecimento.corrigir_formato_placa("GGC8H75", "mercosul") == "GGC8H75"
