"""
Etapa C do pipeline: Detecção da placa (ROI).

Objetivo geral deste módulo
----------------------------
Receber a imagem pré-processada (saída de pre_processamento.py) e localizar
a região onde está a placa do veículo, devolvendo o recorte (ROI - Region
of Interest) dessa região, junto com as coordenadas da caixa detectada.

Restrição importante do enunciado: a detecção TEM que ser feita com
técnicas clássicas de PDI — limiarização, detecção de bordas, operações
morfológicas e/ou análise de contornos. Não pode usar nenhum modelo de
detecção pronto (ex.: Haar Cascade pré-treinado de terceiros, YOLO, etc.)
nem deep learning.

Estratégia geral sugerida (a ajustar conforme os testes no seu dataset):
1. Detectar bordas na imagem pré-processada (realça contornos de objetos,
   incluindo a moldura da placa).
2. Aplicar operações morfológicas para "fechar" as bordas e transformar
   contornos fragmentados em blobs sólidos e conectados.
3. Encontrar todos os contornos da imagem resultante.
4. Filtrar os contornos candidatos por critérios geométricos típicos de
   uma placa (proporção largura/altura, área mínima/máxima, retangularidade).
5. Escolher o melhor candidato (ex.: o que mais se aproxima da proporção
   esperada, ou o de maior densidade de bordas internas — já que uma placa
   tem muito "textura" por causa dos caracteres).
6. Recortar a região correspondente na imagem original para gerar a ROI.
"""

# Sugestão de imports (a confirmar quando for implementar):
# import cv2
# import numpy as np


def detectar_bordas(imagem_pre_processada):
    """
    Aplica detecção de bordas sobre a imagem pré-processada, destacando
    contornos de objetos (incluindo a moldura/retângulo da placa).

    Como deve funcionar:
    - Converter a imagem para escala de cinza, se ainda não estiver
      (cv2.cvtColor com COLOR_BGR2GRAY).
    - Aplicar um detector de bordas, como Canny (cv2.Canny) ou Sobel.
      Canny é geralmente mais indicado por já incluir supressão de não-
      máximos e limiarização por histerese.
    - Os limiares (thresholds) do Canny devem ser calibrados nos testes
      com o dataset — vale a pena calcular automaticamente (ex.: a partir
      da mediana de intensidade da imagem) em vez de fixar valores
      arbitrários, e justificar essa escolha no relatório.

    Parâmetros:
        imagem_pre_processada: array NumPy (H x W x 3), saída da Etapa B.

    Retorno:
        imagem_bordas: array NumPy (H x W), binária (0/255), com as bordas
                        detectadas.
    """
    raise NotImplementedError


def aplicar_morfologia(imagem_bordas):
    """
    Aplica operações morfológicas para conectar fragmentos de borda em
    blobs/regiões sólidas, facilitando a extração de contornos coerentes
    na próxima etapa.

    Como deve funcionar:
    - Definir um elemento estruturante (kernel), tipicamente retangular,
      com tamanho pequeno (ex.: 3x3 ou 5x5) — testar conforme o dataset.
    - Aplicar fechamento (cv2.morphologyEx com MORPH_CLOSE): dilatação
      seguida de erosão, que ajuda a unir bordas próximas e preencher
      pequenos buracos dentro do contorno da placa.
    - Opcionalmente, aplicar dilatação adicional se os contornos ainda
      estiverem muito fragmentados, mas com cuidado para não unir a placa
      com elementos vizinhos (para-choque, grade do veículo, etc.).

    Parâmetros:
        imagem_bordas: array NumPy (H x W), saída de detectar_bordas.

    Retorno:
        imagem_morfologica: array NumPy (H x W), binária, com regiões mais
                             sólidas e conectadas.
    """
    raise NotImplementedError


def encontrar_contornos_candidatos(imagem_morfologica):
    """
    Encontra todos os contornos presentes na imagem processada e filtra os
    que têm potencial de ser uma placa, com base em critérios geométricos.

    Como deve funcionar:
    - Usar cv2.findContours para extrair todos os contornos externos.
    - Para cada contorno, calcular o bounding rect (cv2.boundingRect) e
      avaliar critérios típicos de placas brasileiras:
        * razão largura/altura (placas têm proporção aproximada de 3:1,
          tanto no padrão Antigo quanto Mercosul);
        * área mínima e máxima (descarta contornos muito pequenos — ruído
          — ou muito grandes — provavelmente não é a placa);
        * retangularidade (o contorno deve se aproximar bem de um
          retângulo — comparar área do contorno com área do bounding rect).
    - Retornar a lista de candidatos que passaram pelos filtros, cada um
      com sua caixa (x, y, w, h) e, se quiser, uma pontuação de quão bem
      ele atende aos critérios (para facilitar a escolha do melhor na
      próxima função).

    Parâmetros:
        imagem_morfologica: array NumPy (H x W), saída de aplicar_morfologia.

    Retorno:
        candidatos: lista de tuplas (x, y, w, h) [ou lista de dicts com
                     caixa + pontuação], representando possíveis regiões
                     de placa.
    """
    raise NotImplementedError


def selecionar_melhor_candidato(candidatos, imagem_pre_processada):
    """
    Dado a lista de candidatos filtrados, escolhe qual deles é mais
    provável de ser a placa real.

    Como deve funcionar:
    - Se houver apenas um candidato, retorná-lo diretamente.
    - Se houver mais de um, desempatar usando um critério adicional, por
      exemplo: densidade de bordas internas (uma placa real tem muitos
      caracteres, logo muita variação de intensidade dentro da caixa,
      diferente de uma grade do carro ou outro retângulo qualquer).
    - Se não houver nenhum candidato, decidir como o pipeline deve se
      comportar (ex.: retornar None e deixar o `main.py`/avaliacao.py
      registrar essa imagem como "detecção falhou", o que vai impactar a
      métrica de IoU/precisão da Etapa G).

    Parâmetros:
        candidatos: lista de candidatos retornada por
                     encontrar_contornos_candidatos.
        imagem_pre_processada: array NumPy (H x W x 3), usada para
                                calcular critérios adicionais de desempate.

    Retorno:
        caixa_detectada: tupla (x, y, w, h) da região escolhida como
                          placa, ou None se nenhum candidato for aceitável.
    """
    raise NotImplementedError


def recortar_roi(imagem_pre_processada, caixa_detectada):
    """
    Recorta a região da imagem correspondente à caixa detectada.

    Como deve funcionar:
    - Usar slicing de array NumPy (imagem[y:y+h, x:x+w]) para extrair a
      sub-imagem correspondente à `caixa_detectada`.
    - Validar limites (a caixa não pode ultrapassar os limites da imagem).

    Parâmetros:
        imagem_pre_processada: array NumPy (H x W x 3).
        caixa_detectada: tupla (x, y, w, h).

    Retorno:
        roi_placa: array NumPy, recorte da imagem contendo apenas a placa.
    """
    raise NotImplementedError


def detectar_placa(imagem_pre_processada):
    """
    Função "orquestradora" desta etapa: executa toda a sequência de
    detecção sobre uma imagem pré-processada e devolve a ROI da placa.

    Como deve funcionar:
    - Chamar, em ordem: detectar_bordas -> aplicar_morfologia ->
      encontrar_contornos_candidatos -> selecionar_melhor_candidato ->
      recortar_roi.

    Parâmetros:
        imagem_pre_processada: array NumPy (H x W x 3), saída da Etapa B.

    Retorno:
        roi_placa: array NumPy, recorte da região da placa (ou None se a
                    detecção falhar).
        caixa_detectada: tupla (x, y, w, h) usada no cálculo do IoU na
                          Etapa G (ou None se a detecção falhar).
    """
    raise NotImplementedError
