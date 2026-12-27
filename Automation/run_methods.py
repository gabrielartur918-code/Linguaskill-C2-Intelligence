"""Biblioteca de métodos offline.

python Automation/run_methods.py --teste     poucas buscas, grava só numa CÓPIA do banco
python Automation/run_methods.py --completo  varredura completa no banco (faz cópia antes)
"""

import argparse
import sys
from contextlib import closing

from dotenv import load_dotenv

import collect_tavily
import method_db
import synthesize_methods

TEST_OLD_SOURCES = 5
SKILL_WORDS = ("Reading", "Listening", "Writing")


def pick_test_sources(sources):
    """Cinco fontes antigas, variando entre os três módulos pelo título."""
    chosen = []
    for word in SKILL_WORDS * 2:
        for source in sources:
            if word.casefold() in source["title"].casefold() and source not in chosen:
                chosen.append(source)
                break
        if len(chosen) == TEST_OLD_SOURCES:
            break
    return chosen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--teste", action="store_true")
    mode.add_argument("--completo", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(method_db.BASE_DIR / ".env")

    if args.teste:
        db_path = method_db.copy_db("teste_metodos")
    else:
        print("Cópia de segurança:", method_db.copy_db("knowledge_pre_varredura"))
        db_path = method_db.DB_PATH
    method_db.create_tables(db_path)
    print("Banco usado:", db_path)

    with closing(method_db.connect(db_path)) as conn:
        old = synthesize_methods.load_sources(conn)
        if args.teste:
            old = pick_test_sources(old)
        print("\nBuscando na web:")
        new_ids, credits = collect_tavily.collect(
            conn,
            collect_tavily.TEST_QUERIES if args.teste else collect_tavily.FULL_QUERIES,
            5 if args.teste else 8,
        )
        new = synthesize_methods.load_sources(conn, set(new_ids)) if new_ids else []
        print(f"\nFiltrando {len(old)} fontes antigas e {len(new)} novas:")
        ids = {s["id"] for s in old}
        stats, cost = synthesize_methods.run(
            conn, old + [s for s in new if s["id"] not in ids], limit=3 if args.teste else 6)

    print("\n== RESUMO ==")
    print({k: v for k, v in stats.items() if k != "metodos"})
    print("métodos gravados como 'pending':", len(stats["metodos"]))
    print(f"créditos Tavily: {credits}")
    print(f"tokens (entrada, saída): {cost.tokens}")
    print(f"custo Anthropic estimado: US$ {cost.usd:.4f}")


if __name__ == "__main__":
    main()
