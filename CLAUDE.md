# Correção de Provas — Magistério

## Objetivo

Corrigir automaticamente provas de múltipla escolha digitalizadas em PDF, extraindo as respostas de cada aluno via visão computacional (Claude Vision API) e calculando as notas com base em um gabarito.

## Estrutura de Diretórios

```
Correcoes/
├── CLAUDE.md                        # este arquivo
├── 1A - Provas 1 série /            # PDFs digitalizados da turma 1A
│   ├── *.pdf                        # cada PDF pode conter N alunos (1 página por aluno)
│   ├── tmp/                         # imagens extraídas dos PDFs (geradas automaticamente)
│   │   └── <nome_pdf>/
│   │       ├── pagina_01.png
│   │       ├── pagina_02.png
│   │       └── ...
│   ├── corrigir.py                  # script principal de correção
│   └── resultados/                  # CSVs de resultado por PDF
│       └── <nome_pdf>_resultados.csv
└── 2A - Provas 2 série /            # mesma estrutura para turma 2A
```

## Formato das Folhas de Resposta

Cada página de PDF corresponde a **um aluno**. O layout é padronizado:

- **Cabeçalho**: nome da escola, professores, matrícula, nome do aluno, disciplina, turma, data
- **20 questões de múltipla escolha** com alternativas A, B, C, D (círculos — preenchido = marcado)
- Questões dispostas em 4 colunas de 5 questões (Q1–5, Q6–10, Q11–15, Q16–20)

## Pipeline de Correção

### 1. Extração de imagens (`pdf → png`)

- Ferramenta: **PyMuPDF** (`pip3 install --user pymupdf`)
- Zoom: 1.5x para boa resolução de leitura
- Saída: `tmp/<nome_do_pdf>/pagina_NN.png`

### 2. Leitura por Claude Vision

- Modelo: `claude-sonnet-4-6` (via API Anthropic)
- Para cada imagem, extrair em JSON:
  - `nome`: nome completo do aluno
  - `matricula`: número de matrícula
  - `turma`: turma (ex: 1A)
  - `data`: data da prova
  - `respostas`: dict `{"1": "A", "2": "C", ..., "20": "B"}`
- Prompt deve pedir resposta **exclusivamente em JSON** sem texto extra

### 3. Aplicação do Gabarito

- Gabarito fornecido pelo professor como dict: `{"1": "B", "2": "A", ...}`
- Cada questão vale `10 / total_questoes` pontos (padrão: 20 questões = 0.5 pt cada)
- Nota final de 0 a 10

### 4. Exportação de Resultados

- Arquivo CSV por PDF processado: `resultados/<nome_pdf>_resultados.csv`
- Colunas: `nome`, `matricula`, `turma`, `data`, `q1`…`q20`, `acertos`, `nota`

## Dependências

```bash
pip3 install --user pymupdf anthropic
```

Variável de ambiente necessária:
```bash
export ANTHROPIC_API_KEY="sua-chave-aqui"
```

## Gabarito — 1º Bimestre (Informática — Turma 1A)

Disciplinas e respostas corretas:

| Questão | Disciplina                                    | Gabarito |
|---------|-----------------------------------------------|----------|
| 1       | Educação Tecnológica e Midiática              | A        |
| 2       | Educação Tecnológica e Midiática              | C        |
| 3       | Educação Tecnológica e Midiática              | C        |
| 4       | Educação Tecnológica e Midiática              | D        |
| 5       | Educação Tecnológica e Midiática              | D        |
| 6       | Fundamentos da Computação                     | C        |
| 7       | Fundamentos da Computação                     | D        |
| 8       | Fundamentos da Computação                     | B        |
| 9       | Fundamentos da Computação                     | A        |
| 10      | Fundamentos da Computação                     | C        |
| 11      | Arquitetura e Organização de Computadores     | C        |
| 12      | Arquitetura e Organização de Computadores     | D        |
| 13      | Arquitetura e Organização de Computadores     | C        |
| 14      | Arquitetura e Organização de Computadores     | C        |
| 15      | Arquitetura e Organização de Computadores     | B        |
| 16      | Lógica de Programação                         | A        |
| 17      | Lógica de Programação                         | C        |
| 18      | Lógica de Programação                         | C        |
| 19      | Lógica de Programação                         | B        |
| 20      | Lógica de Programação                         | A        |

```json
{"1":"A","2":"C","3":"C","4":"D","5":"D","6":"C","7":"D","8":"B","9":"A","10":"C",
 "11":"C","12":"D","13":"C","14":"C","15":"B","16":"A","17":"C","18":"C","19":"B","20":"A"}
```

## Execução

```bash
cd "1A - Provas 1 série "
python3 corrigir.py "Digitalização em 17 de abr. de 2026, 11:56:44.pdf"
```

Ou para processar todos os PDFs da pasta:
```bash
python3 corrigir.py --todos
```

## Observações

- Um PDF pode conter múltiplos alunos (uma página por aluno)
- A pasta `tmp/` é gerada automaticamente e pode ser apagada depois — os PNGs são temporários
- Se a API não conseguir ler um aluno com confiança, o script deve marcar `respostas: null` e logar o aviso
- O PDF `Digitalização em 17 de abr. de 2026, 11:56:44.pdf` foi usado como teste inicial (2 alunos: Sofia Silva Cruz e Willyan Guedes da Silva)
