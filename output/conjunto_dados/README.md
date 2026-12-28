# Conjunto de Dados Anotado

Entregável do trabalho: imagens + CSV com as anotações (bounding boxes).

## Conteúdo

- `imagens/`: 41 fotos frontais de veículos com placas brasileiras
  (21 padrão Antigo, prefixo `A`; 20 padrão Mercosul, prefixo `N`). O trabalho
  foi entregue com 44; três saíram do repositório em 2026-12-28, por isso há
  saltos na numeração.
- `anotacoes.csv`: uma linha por imagem, no formato:
  `caminho_imagem,x,y,w,h,texto_placa`
  onde `(x,y,w,h)` é a bounding box da placa e `texto_placa` é o rótulo verdadeiro.

## Convenção de nomes

`{A|N}0{NN}0{PLACA}.ext`, ex.: `A0010FUN0972.jpeg` = placa Antiga nº 01, texto FUN0972.

## Origem

Imagens reunidas a partir de datasets públicos, reorganizadas e reanotadas
para este trabalho.
