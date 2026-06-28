import os
import csv
import cv2
import matplotlib.pyplot as plt

from config import IMAGE_PATH, OUTPUT_PATH, CSV_PLACAS_PATH
from pre_processamento import pre_processar
from deteccao import detectar_placa
from classificacao import classificar_layout
from segmentacao import segmentar_caracteres
from reconhecimento import reconhecer_placa, corrigir_formato_placa
from avaliacao import calcular_iou, calcular_acuracia_caractere, gerar_relatorio_metricas


CAMINHO_ANOTACOES = os.path.join(os.path.dirname(IMAGE_PATH), "anotacoes.csv")

# Imagem escolhida para a visualização detalhada da Etapa H.
PLACA_EXEMPLO_PARA_VISUALIZACAO = "A0150LTP-3486.jpg"


def carregar_anotacoes(caminho_csv: str):
  """
  Lê o CSV de anotações (caminho_imagem,x,y,w,h,texto_placa).

  Args:
      caminho_csv (str): caminho até dataset/anotacoes.csv.

  Returns:
      list[dict]: uma entrada por imagem, com "nome_arquivo",
      "caminho_imagem", "caixa_anotada" (x, y, w, h) e "texto_verdadeiro".
  """
  anotacoes = []
  with open(caminho_csv, newline="", encoding="utf-8") as f:
    for linha in csv.DictReader(f):
      nome_arquivo = os.path.basename(linha["caminho_imagem"])
      caixa_anotada = (
          int(linha["x"]), int(linha["y"]), int(linha["w"]), int(linha["h"])
      )
      anotacoes.append({
          "nome_arquivo": nome_arquivo,
          "caminho_imagem": os.path.join(IMAGE_PATH, nome_arquivo),
          "caixa_anotada": caixa_anotada,
          "texto_verdadeiro": linha["texto_placa"],
      })
  return anotacoes


def processar_uma_placa(anotacao: dict) -> dict:
  """
  Executa o pipeline completo (Etapas B a F) para uma imagem e calcula as
  métricas individuais (parte da Etapa G).

  Args:
      anotacao (dict): entrada de carregar_anotacoes.

  Returns:
      dict: resultado com as imagens intermediárias, a caixa detectada, o
      layout, os caracteres segmentados, o texto reconhecido e as métricas
      (iou, acuracia_caractere).
  """
  caminho = anotacao["caminho_imagem"]
  print(f"Processando {anotacao['nome_arquivo']}")

  imagem_original, imagem_pre_processada = pre_processar(caminho)
  roi_placa, caixa_detectada = detectar_placa(imagem_pre_processada, caminho)

  resultado = {
      "nome_arquivo": anotacao["nome_arquivo"],
      "imagem_original": imagem_original,
      "imagem_pre_processada": imagem_pre_processada,
      "roi_placa": roi_placa,
      "caixa_detectada": caixa_detectada,
      "caixa_anotada": anotacao["caixa_anotada"],
      "texto_verdadeiro": anotacao["texto_verdadeiro"],
      "layout_placa": None,
      "caracteres_segmentados": [],
      "caixas_caracteres": [],
      "texto_reconhecido": "",
  }

  if roi_placa is None or roi_placa.size == 0:
    resultado["iou"] = 0.0
    resultado["acuracia_caractere"] = 0.0
    return resultado

  layout_placa = classificar_layout(roi_placa)
  resultado["layout_placa"] = layout_placa

  caracteres_segmentados, caixas_caracteres = segmentar_caracteres(roi_placa)
  resultado["caracteres_segmentados"] = caracteres_segmentados
  resultado["caixas_caracteres"] = caixas_caracteres

  # OCR + correção pelas regras posicionais do formato de placa brasileira.
  texto_reconhecido = reconhecer_placa(caracteres_segmentados)
  texto_reconhecido = corrigir_formato_placa(texto_reconhecido, layout_placa)
  resultado["texto_reconhecido"] = texto_reconhecido

  resultado["iou"] = calcular_iou(caixa_detectada, anotacao["caixa_anotada"])
  resultado["acuracia_caractere"] = calcular_acuracia_caractere(
      texto_reconhecido, anotacao["texto_verdadeiro"]
  )

  return resultado


def exibir_visualizacao_etapa_h(resultado: dict):
  """
  Exibe e salva a sequência de imagens da Etapa H para a placa de exemplo:
  original -> pré-processada -> ROI -> caracteres segmentados (cada um com
  uma cor/label).

  Args:
      resultado (dict): saída de processar_uma_placa para a placa exemplo.
  """
  roi_placa = resultado["roi_placa"]

  # Painel 4: caracteres segmentados, cada um com uma cor e o índice de leitura.
  cores = [
      (0, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 255),
      (255, 0, 255), (255, 165, 0), (128, 0, 128),
  ]
  img_caracteres = roi_placa.copy() if roi_placa is not None else None
  if img_caracteres is not None:
    for indice, (x, y, w, h) in enumerate(resultado["caixas_caracteres"]):
      cor = cores[indice % len(cores)]
      cv2.rectangle(img_caracteres, (x, y), (x + w, y + h), cor, 1)
      cv2.putText(img_caracteres, str(indice), (x, max(0, y - 2)),
                  cv2.FONT_HERSHEY_SIMPLEX, 0.4, cor, 1)

  paineis = [
      ("Original", resultado["imagem_original"]),
      ("Pré-processada", resultado["imagem_pre_processada"]),
      ("ROI da placa", roi_placa),
      ("Caracteres segmentados", img_caracteres),
  ]

  figura, eixos = plt.subplots(1, 4, figsize=(16, 4))
  for eixo, (titulo, imagem) in zip(eixos, paineis):
    eixo.set_title(titulo)
    eixo.axis("off")
    if imagem is not None and imagem.size > 0:
      eixo.imshow(cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB))

  figura.suptitle(
      f"{resultado['nome_arquivo']} | real: {resultado['texto_verdadeiro']} | "
      f"OCR: {resultado['texto_reconhecido']} | layout: {resultado['layout_placa']}"
  )
  figura.tight_layout()

  caminho_saida = os.path.join(OUTPUT_PATH, "etapas_placa_exemplo.png")
  figura.savefig(caminho_saida)
  print(f"\nVisualização da Etapa H salva em {caminho_saida}")
  plt.show()


def exibir_resultados_terminal(resultados_por_placa, metricas_finais: dict):
  """
  Imprime no terminal o resultado por placa e as métricas agregadas
  (Etapa H).

  Args:
      resultados_por_placa (list[dict]): saída de processar_uma_placa.
      metricas_finais (dict): saída de gerar_relatorio_metricas.
  """
  print("\n" + "=" * 78)
  print(f"{'Arquivo':<22} {'Real':<9} {'OCR':<11} {'Layout':<9} {'IoU':>6} {'Acc':>6}")
  print("-" * 78)
  for r in resultados_por_placa:
    layout = r["layout_placa"] or "-"
    print(f"{r['nome_arquivo']:<22} {r['texto_verdadeiro']:<9} "
          f"{r['texto_reconhecido']:<11} {layout:<9} "
          f"{r['iou']:>6.2f} {r['acuracia_caractere'] * 100:>5.0f}%")

  print("=" * 78)
  print(f"Precisão de detecção (IoU >= 0,5) : {metricas_finais['precisao_deteccao'] * 100:.1f}%")
  print(f"Acurácia média por caractere      : {metricas_finais['acuracia_caractere_media'] * 100:.1f}%")
  print(f"Acurácia geral (placa exata)      : {metricas_finais['acuracia_geral'] * 100:.1f}%")
  print("=" * 78)


def escrever_placas_csv(resultados_por_placa):
  """
  Grava dataset/placas.csv com os resultados do pipeline por imagem:
  nome_do_arquivo, placa_real, tipo, x, y, w, h, texto_lido, correto.

  Args:
      resultados_por_placa (list[dict]): saída de processar_uma_placa.
  """
  with open(CSV_PLACAS_PATH, "w", newline="", encoding="utf-8") as f:
    escritor = csv.writer(f)
    escritor.writerow([
        "nome_do_arquivo", "placa_real", "tipo",
        "x", "y", "w", "h", "texto_lido", "correto",
    ])
    for r in resultados_por_placa:
      caixa = r["caixa_detectada"]
      x, y, w, h = caixa if caixa is not None else ("", "", "", "")
      correto = r["texto_reconhecido"] == r["texto_verdadeiro"]
      escritor.writerow([
          r["nome_arquivo"], r["texto_verdadeiro"], r["layout_placa"] or "",
          x, y, w, h, r["texto_reconhecido"], correto,
      ])


def main():
  """
  Ponto de entrada: roda o pipeline para todas as imagens do dataset e
  produz as saídas da Etapa H (terminal + visualização da placa exemplo).
  """
  anotacoes = carregar_anotacoes(CAMINHO_ANOTACOES)

  resultados_por_placa = [processar_uma_placa(a) for a in anotacoes]

  metricas_finais = gerar_relatorio_metricas(resultados_por_placa)
  exibir_resultados_terminal(resultados_por_placa, metricas_finais)
  escrever_placas_csv(resultados_por_placa)

  resultado_exemplo = next(
      (r for r in resultados_por_placa if r["nome_arquivo"] == PLACA_EXEMPLO_PARA_VISUALIZACAO),
      None,
  )
  if resultado_exemplo is not None:
    exibir_visualizacao_etapa_h(resultado_exemplo)


if __name__ == "__main__":
  main()
