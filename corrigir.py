#!/usr/bin/env python3
"""
corrigir.py — Correção automática de provas digitalizadas via Claude Vision.

Uso:
  python3 corrigir.py <arquivo.pdf> --gabarito <gabarito.json>
  python3 corrigir.py <arquivo.pdf> --gabarito <gabarito.json> --saida <pasta>

Exemplos:
  python3 corrigir.py "1A - Provas 1 série/prova.pdf" --gabarito gabaritos/1A_1bimestre.json
  python3 corrigir.py "2A - Provas 2 série/prova.pdf" --gabarito gabaritos/2A_1bimestre.json --saida resultados/

A chave da API Anthropic deve estar em config.json (veja config.example.json).
"""

import os
import sys
import json
import base64
import csv
import time
import argparse
from pathlib import Path

import fitz       # pip install pymupdf
import anthropic  # pip install anthropic

BASE_DIR = Path(__file__).parent

PROMPT_VISAO = """Analise esta folha de respostas de prova e extraia as informações em JSON.

A folha tem:
- Cabeçalho com nome do aluno, matrícula, turma e data
- 20 questões de múltipla escolha (A, B, C, D) dispostas em 4 colunas de 5 questões
- Círculo preenchido/escuro = resposta marcada pelo aluno

Retorne APENAS um JSON válido, sem texto antes ou depois, neste formato:
{
  "nome": "NOME COMPLETO DO ALUNO",
  "matricula": "número de matrícula",
  "turma": "turma",
  "data": "dd/mm/aaaa",
  "respostas": {
    "1": "A", "2": "B", "3": "C", "4": "D", "5": "A",
    "6": "B", "7": "C", "8": "D", "9": "A", "10": "B",
    "11": "C", "12": "D", "13": "A", "14": "B", "15": "C",
    "16": "D", "17": "A", "18": "B", "19": "C", "20": "D"
  }
}

Se não conseguir ler alguma resposta com confiança, use null para aquela questão."""


def carregar_api_key() -> str:
    config_path = BASE_DIR / "config.json"
    if config_path.exists():
        return json.loads(config_path.read_text(encoding="utf-8")).get("api_key", "")
    return os.environ.get("ANTHROPIC_API_KEY", "")


def carregar_gabarito(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    gabarito = data["gabarito"]
    disciplinas = {d: faixa for d, faixa in data["disciplinas"].items()}
    return gabarito, disciplinas


def extrair_imagens(pdf_path: Path) -> list:
    tmp_dir = pdf_path.parent / "tmp" / pdf_path.stem
    tmp_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    imagens = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=fitz.Matrix(1.0, 1.0))
        img_path = tmp_dir / f"pagina_{i + 1:02d}.jpg"
        pix.save(img_path, jpg_quality=85)
        imagens.append(img_path)
    doc.close()
    print(f"  {len(imagens)} página(s) extraída(s) → {tmp_dir}")
    return imagens


def chamar_api(client: anthropic.Anthropic, img_data: str) -> dict:
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img_data}},
                {"type": "text", "text": PROMPT_VISAO},
            ],
        }],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def ler_respostas(client: anthropic.Anthropic, img_path: Path, tentativas: int = 3) -> dict:
    img_data = base64.standard_b64encode(img_path.read_bytes()).decode("utf-8")
    for tentativa in range(1, tentativas + 1):
        try:
            return chamar_api(client, img_data)
        except Exception as e:
            if tentativa < tentativas and "timed out" in str(e).lower():
                print(f"(timeout, tentativa {tentativa}/{tentativas}) ", end="", flush=True)
                time.sleep(3)
            else:
                raise


def calcular_nota(respostas: dict, gabarito: dict, disciplinas: dict) -> dict:
    total_questoes = len(gabarito)
    acertos_total = 0
    por_disciplina = {disc: 0 for disc in disciplinas}

    for num_str, correta in gabarito.items():
        marcada = respostas.get(num_str)
        if marcada and str(marcada).upper() == correta:
            acertos_total += 1
            for disc, faixa in disciplinas.items():
                if int(num_str) in faixa:
                    por_disciplina[disc] += 1

    nota = round(acertos_total * (10 / total_questoes), 2)
    return {"acertos": acertos_total, "nota": nota, "por_disciplina": por_disciplina}


def corrigir_pdf(pdf_path: Path, gabarito: dict, disciplinas: dict, client: anthropic.Anthropic, saida_dir: Path):
    print(f"\nProcessando: {pdf_path.name}")
    imagens = extrair_imagens(pdf_path)
    resultados = []

    for i, img in enumerate(imagens, 1):
        print(f"  [{i}/{len(imagens)}] {img.name} ... ", end="", flush=True)
        try:
            dados = ler_respostas(client, img)
            respostas = dados.get("respostas") or {}
            resultado = calcular_nota(respostas, gabarito, disciplinas)

            linha = {
                "nome":      dados.get("nome", ""),
                "matricula": dados.get("matricula", ""),
                "turma":     dados.get("turma", ""),
                "data":      dados.get("data", ""),
            }
            for n in range(1, len(gabarito) + 1):
                linha[f"q{n}"] = respostas.get(str(n), "")

            linha["acertos"] = resultado["acertos"]
            linha["nota"]    = resultado["nota"]

            for disc, acertos in resultado["por_disciplina"].items():
                chave = "acertos_" + disc.lower() \
                    .replace(" ", "_").replace("ã", "a").replace("ç", "c") \
                    .replace("é", "e").replace("ó", "o").replace("ê", "e")
                linha[chave] = acertos

            resultados.append(linha)
            print(f"OK — {dados.get('nome', '?')}  →  {resultado['acertos']}/{len(gabarito)}  (nota {resultado['nota']})")

        except Exception as e:
            print(f"ERRO — {e}")
            resultados.append({"nome": f"ERRO pág.{i}", "matricula": "", "turma": "", "data": "", "acertos": "", "nota": ""})

    # Ordenar por nome e salvar CSV
    resultados.sort(key=lambda r: r.get("nome", ""))
    saida_dir.mkdir(parents=True, exist_ok=True)
    csv_path = saida_dir / f"{pdf_path.stem}_resultados.csv"

    if resultados:
        fieldnames = list(resultados[0].keys())
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(resultados)

    notas = [float(r["nota"]) for r in resultados if r.get("nota")]
    print(f"\n  {len(resultados)} aluno(s) | média {sum(notas)/len(notas):.2f} | "
          f"maior {max(notas)} | menor {min(notas)}")
    print(f"  CSV salvo em: {csv_path}")
    return resultados


def main():
    parser = argparse.ArgumentParser(description="Correção automática de provas digitalizadas.")
    parser.add_argument("pdf", help="Caminho para o arquivo PDF")
    parser.add_argument("--gabarito", required=True, help="Caminho para o arquivo JSON do gabarito")
    parser.add_argument("--saida", default=None, help="Pasta de saída para o CSV (padrão: mesma pasta do PDF/resultados/)")
    args = parser.parse_args()

    api_key = carregar_api_key()
    if not api_key:
        print("ERRO: chave da API não encontrada.")
        print("Crie um arquivo config.json com {\"api_key\": \"sk-ant-...\"} ou defina ANTHROPIC_API_KEY.")
        sys.exit(1)

    pdf_path     = Path(args.pdf)
    gabarito_path = Path(args.gabarito)
    saida_dir    = Path(args.saida) if args.saida else pdf_path.parent / "resultados"

    if not pdf_path.exists():
        print(f"ERRO: arquivo não encontrado: {pdf_path}")
        sys.exit(1)
    if not gabarito_path.exists():
        print(f"ERRO: gabarito não encontrado: {gabarito_path}")
        sys.exit(1)

    gabarito, disciplinas = carregar_gabarito(gabarito_path)
    client = anthropic.Anthropic(api_key=api_key)
    corrigir_pdf(pdf_path, gabarito, disciplinas, client, saida_dir)


if __name__ == "__main__":
    main()
