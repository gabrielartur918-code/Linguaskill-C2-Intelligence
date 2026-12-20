import json
import urllib.request
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "Automation" / "proposals"
OUTPUT.mkdir(exist_ok=True)

print("LINGUASKILL AI BRIDGE")
print("Modelo: qwen2.5:3b")
task = input("\nDescreva a tarefa: ").strip()

if not task:
    print("Nenhuma tarefa informada.")
    raise SystemExit

prompt = f"""
Você é um engenheiro de software trabalhando no projeto
Linguaskill-C2-Intelligence.

TAREFA:
{task}

REGRAS:
- Preserve os dados existentes.
- Não execute comandos.
- Não apague arquivos ou tabelas.
- Não invente estruturas existentes.
- Gere código Python completo.
- Inclua tratamento de erros.
- Responda somente com o código ou explique se faltar contexto.
"""

payload = json.dumps({
    "model": "qwen2.5:3b",
    "prompt": prompt,
    "stream": False
}).encode("utf-8")

request = urllib.request.Request(
    "http://localhost:11434/api/generate",
    data=payload,
    headers={"Content-Type": "application/json"}
)

try:
    with urllib.request.urlopen(request, timeout=600) as response:
        result = json.loads(response.read().decode("utf-8"))

    code = result.get("response", "").strip()

    if not code:
        raise RuntimeError("O modelo não retornou conteúdo.")

    filename = f"proposal_{datetime.now():%Y%m%d_%H%M%S}.txt"
    destination = OUTPUT / filename
    destination.write_text(code, encoding="utf-8")

    print("\nPROPOSTA GERADA")
    print(destination)
    print("\n--- INÍCIO ---")
    print(code[:5000])
    print("\n--- FIM ---")

except Exception as error:
    print(f"ERRO: {error}")
