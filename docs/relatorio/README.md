# Relatório (LaTeX)

Relatório do trabalho, escrito em LaTeX e organizado em capítulos separados.

## Estrutura

```
docs/relatorio/
├── relatorio.tex          # arquivo principal: só a capa + \input de cada capítulo
├── relatorio.pdf          # PDF compilado
├── pages/                 # um arquivo .tex por capítulo (conteúdo do relatório)
│   ├── 01-introducao.tex
│   ├── 02-conjunto-dados.tex
│   ├── 03-pre-processamento.tex
│   ├── 04-deteccao.tex
│   ├── 05-classificacao.tex
│   ├── 06-segmentacao.tex
│   ├── 07-reconhecimento.tex
│   ├── 08-avaliacao.tex
│   ├── 09-saida.tex
│   ├── 10-resultados.tex
│   ├── 11-analise-erros.tex
│   └── 12-execucao.tex
├── style/
│   ├── main.sty           # configuração do documento + comando de capa (padrão UEL)
│   └── python.sty         # ambiente `codpy` para blocos de código Python destacados
└── img/                   # logos da UEL e a figura das etapas do pipeline
```

## Como compilar

Requer uma distribuição LaTeX com o pacote `cascadia-code` (usado em `python.sty`):

```bash
cd docs/relatorio
pdflatex relatorio.tex   # rodar duas vezes para gerar o sumário/links
```

## Como editar

- Para mexer no **conteúdo** de um capítulo, edite o arquivo correspondente em `pages/`.
- Para **adicionar** um capítulo, crie o `.tex` em `pages/` e acrescente um
  `\input{pages/...}` em `relatorio.tex`, na ordem desejada.
- O `relatorio.tex` não contém texto do relatório — serve apenas como índice
  que monta o documento a partir dos capítulos.
