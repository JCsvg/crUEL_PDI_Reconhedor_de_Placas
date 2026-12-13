# Reconhecedor de Placas Veiculares (ALPR)

Trabalho final de Processamento de Imagens da UEL. O programa localiza a placa na foto, separa os caracteres e usa o Tesseract para lê-los. Em 44 imagens, localizou 27 placas e acertou a leitura completa de 17.

| Placa localizada | Etapas do processamento |
| :---: | :---: |
| ![Placa localizada](imagens/readme/alpr-placa.webp) | ![Etapas do processamento](imagens/readme/alpr-etapas.webp) |

## Ferramentas usadas

| Ferramenta | Uso no projeto |
| --- | --- |
| Python, OpenCV e NumPy | Detecção de bordas, análise de contornos e separação dos caracteres. |
| Tesseract e pytesseract | Leitura dos caracteres depois da segmentação. |
| Matplotlib | Visualização das etapas do processamento. |
| pytest | Testes das métricas, do formato da placa e da leitura. |

## Pipeline

| Etapa | Módulo | O que faz |
|---|---|---|
| B | `src/pre_processamento.py` | Redução de ruído, CLAHE, aguçamento, normalização |
| C | `src/deteccao.py` | Localização da placa (ROI) via Sobel + Otsu + morfologia |
| D | `src/classificacao.py` | Layout Antigo vs. Mercosul (proporção de azul em HSV) |
| E | `src/segmentacao.py` | Segmentação de caracteres (componentes conexos) |
| F | `src/reconhecimento.py` | OCR por caractere e conferência da linha segmentada (Tesseract) |
| G | `src/avaliacao.py` | Métricas: IoU, acurácia por caractere e geral |
| H | `src/main.py` | Orquestra tudo e gera a saída (terminal + visualização) |

Todos os parâmetros calibráveis ficam em `src/config.py`.

## Resultados (44 imagens)

| Métrica | Valor |
|---|---|
| Precisão de detecção (IoU ≥ 0,5) | **61,4%** (27/44) |
| IoU médio | **0,510** |
| Acurácia por caractere | **52,6%** |
| Acurácia geral (placa exata) | **38,6%** (17/44) |

[Relatório da disciplina 1COP034](docs/relatorio/relatorio.pdf)

## Estrutura do projeto

```
.
├── src/                 # código-fonte do pipeline (um módulo por etapa)
│   ├── config.py        # parâmetros centralizados + limpeza de saídas
│   ├── pre_processamento.py
│   ├── deteccao.py
│   ├── classificacao.py
│   ├── segmentacao.py
│   ├── reconhecimento.py
│   ├── avaliacao.py
│   ├── main.py          # ponto de entrada
│   └── output/          # imagens de depuração (recriadas a cada execução)
├── dataset/
│   ├── images/          # 44 imagens (22 Antigas, 22 Mercosul)
│   ├── anotacoes.csv    # bounding boxes + texto verdadeiro
│   └── placas.csv       # resultado por imagem (gerado pelo main.py)
├── tests/               # testes unitários (pytest)
├── output/
│   └── conjunto_dados/  # entregável: dataset anotado (imagens + CSV)
├── docs/
│   ├── Trabalho Final.pdf   # enunciado
│   └── relatorio/           # relatório em LaTeX (ver docs/relatorio/README.md)
└── requirements.txt
```

## Como executar

1. Instalar o Tesseract (binário do sistema):
   ```bash
   sudo apt-get install tesseract-ocr
   ```
2. Instalar as dependências Python:
   ```bash
   pip install -r requirements.txt
   ```
3. Rodar o pipeline completo:
   ```bash
   cd src
   python3 main.py
   ```

A execução imprime a tabela de resultados no terminal, salva a visualização
das etapas em `src/output/etapas_placa_exemplo.png`, a detecção em `src/output/placa_detectada.png` (ambas com 1200 × 1200 px) e grava o resultado por
imagem em `dataset/placas.csv`.

## Testes

```bash
pytest
```

Os testes cobrem as funções determinísticas (métricas de avaliação,
classificação de layout e a lógica do OCR), que são as que têm saída exata
verificável.

## Relatório

O relatório completo (LaTeX) está em [`docs/relatorio/`](docs/relatorio/),
com um capítulo por etapa do pipeline, justificativas de cada decisão de PDI
e análise de erros. Veja [`docs/relatorio/README.md`](docs/relatorio/README.md)
para a estrutura e como compilar.
