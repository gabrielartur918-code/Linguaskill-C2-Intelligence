import json
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT / "Automation" / "agent_workspace"
LOG = WORKSPACE / "agent_log.jsonl"

MODEL = "qwen2.5:3b"
API = "http://localhost:11434/api/generate"

EXCLUDED = {
    ".git", "__pycache__", "agent_workspace",
    "Research Vault", "Database", "proposals"
}

PRIORITY_FILES = [
    "app.py",
    "Automation/ai_bridge.py",
    "Automation/analyze_article.py",
    "Automation/analyze_relationships.py",
    "Automation/verify_article.py",
    "Engine/analyzer.py",
    "Database/init_db.py",
]

def inventory():
    files = []

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in {".py", ".html", ".js", ".css", ".md"}:
            files.append(str(path.relative_to(ROOT)))

    return sorted(files)

def collect_context():
    manifest = inventory()
    sections = [
        "INVENTARIO REAL DE ARQUIVOS:",
        *manifest,
        "",
        "CONTEUDO DOS ARQUIVOS PRIORITARIOS:"
    ]

    total = 0

    for relative in PRIORITY_FILES:
        path = ROOT / relative

        if not path.is_file():
            continue

        try:
            content = path.read_text(encoding="utf-8-sig")
        except Exception as error:
            sections.append(f"\nARQUIVO: {relative}\nERRO DE LEITURA: {error}")
            continue

        content = content[:1200]
        block = f"\nARQUIVO: {relative}\n{content}\n"

        if total + len(block) > 4800:
            break

        sections.append(block)
        total += len(block)

    return "\n".join(sections)

def ask_model(prompt):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 8192,
            "num_predict": 450
        }
    }

    request = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=240) as response:
        result = json.loads(response.read().decode("utf-8"))
        return result.get("response", "O modelo retornou uma resposta vazia.")

def save_log(task, result):
    WORKSPACE.mkdir(parents=True, exist_ok=True)

    entry = {
        "time": datetime.now().isoformat(),
        "task": task,
        "result": result
    }

    with LOG.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")

def main():
    print("\nLINGUASKILL PROJECT AGENT")
    print("Projeto:", ROOT)
    print("Modelo:", MODEL)
    print("Modo: somente leitura")
    print("Digite SAIR para encerrar.")

    while True:
        task = input("\nTAREFA > ").strip()

        if task.upper() == "SAIR":
            break

        if not task:
            continue

        try:
            print("\nConstruindo inventario...")
            context = collect_context()

            print("Contexto:", len(context), "caracteres.")
            print("Consultando modelo local...")

            prompt = f"""
Voce e um auditor tecnico de software.

Analise exclusivamente as evidencias fornecidas.
Nao invente arquivos, funcoes, tabelas, dependencias ou comportamentos.

Se uma informacao nao estiver nos arquivos fornecidos, escreva:
NAO FOI POSSIVEL VERIFICAR.

Nao confunda nomes presentes no inventario com codigo efetivamente analisado.

CONTEXTO DO PROJETO:
{context}

TAREFA:
{task}

REGRAS:
- Cite somente caminhos presentes no inventario.
- Diferencie fatos observados de hipoteses.
- Nao invente exemplos de implementacao.
- Nao proponha alteracoes sem apontar a evidencia correspondente.
- Seja objetivo e priorize os problemas mais importantes.
- Nao execute comandos nem altere arquivos ou banco de dados.

FORMATO:
1. Resultado
2. Evidencias encontradas
3. Problemas confirmados
4. Pontos que nao foi possivel verificar
5. Proximo passo recomendado

Responda em portugues.
"""

            result = ask_model(prompt)
            print("\n" + result)
            save_log(task, result)

        except urllib.error.URLError as error:
            print("\nERRO DE CONEXAO COM O OLLAMA:", error)
        except Exception as error:
            print("\nERRO:", repr(error))

if __name__ == "__main__":
    main()
