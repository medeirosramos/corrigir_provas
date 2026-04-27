# Correção Automática de Provas

Ferramenta Python para corrigir provas de múltipla escolha digitalizadas em PDF usando visão computacional via API Claude (Anthropic).

## Como funciona

1. Extrai cada página do PDF como imagem
2. Envia cada imagem para o Claude Vision, que lê o nome, matrícula e respostas do aluno
3. Compara as respostas com o gabarito e calcula a nota
4. Exporta os resultados em CSV

## Instalação

### Requisitos
- Python 3.9 ou superior
- Chave de API Anthropic ([console.anthropic.com](https://console.anthropic.com))

### Passos

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/correcao-provas.git
cd correcao-provas

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure a chave da API
cp config.example.json config.json
# Edite config.json e cole sua chave da API
```

## Uso

```bash
python3 corrigir.py <arquivo.pdf> --gabarito <gabarito.json>
```

### Exemplos

```bash
# Corrigir prova da turma 1A
python3 corrigir.py "1A - Provas 1 série/prova.pdf" --gabarito gabaritos/1A_1bimestre.json

# Corrigir prova da turma 2A com pasta de saída personalizada
python3 corrigir.py "2A - Provas 2 série/prova.pdf" --gabarito gabaritos/2A_1bimestre.json --saida resultados/2A/
```

O CSV é salvo automaticamente em `resultados/` na mesma pasta do PDF.

## Estrutura do projeto

```
correcao-provas/
├── corrigir.py              # script principal
├── requirements.txt         # dependências Python
├── config.example.json      # modelo de configuração (copie para config.json)
├── config.json              # sua chave da API (não vai para o GitHub)
├── gabaritos/               # gabaritos por turma e bimestre
│   ├── 1A_1bimestre.json
│   └── 2A_1bimestre.json
├── 1A - Provas 1 série/     # PDFs da turma 1A (não vão para o GitHub)
│   ├── resultados/          # CSVs gerados
│   └── tmp/                 # imagens temporárias (geradas automaticamente)
└── 2A - Provas 2 série/     # PDFs da turma 2A
    ├── resultados/
    └── tmp/
```

## Formato do gabarito

Crie um arquivo JSON em `gabaritos/` seguindo este modelo:

```json
{
  "turma": "1A",
  "bimestre": "1",
  "disciplinas": {
    "Nome da Disciplina": [1, 2, 3, 4, 5],
    "Outra Disciplina":   [6, 7, 8, 9, 10]
  },
  "gabarito": {
    "1": "A", "2": "C", "3": "B", "4": "D", "5": "A",
    "6": "C", "7": "D", "8": "B", "9": "A", "10": "C"
  }
}
```

## Formato do CSV gerado

| Campo | Descrição |
|---|---|
| `nome` | Nome completo do aluno |
| `matricula` | Número de matrícula |
| `turma` | Turma |
| `data` | Data da prova |
| `q1` … `q20` | Resposta marcada pelo aluno em cada questão |
| `acertos` | Total de acertos |
| `nota` | Nota de 0 a 10 |
| `acertos_<disciplina>` | Acertos por disciplina |

## Dependências

| Biblioteca | Uso |
|---|---|
| [PyMuPDF](https://pymupdf.readthedocs.io) | Extração de páginas do PDF como imagem |
| [anthropic](https://github.com/anthropics/anthropic-sdk-python) | API Claude Vision para leitura das folhas |
