"""Busca métodos offline na web (Tavily) e guarda o texto original no banco.

Chamado por run_methods.py. As buscas não levam nenhum dado pessoal.
"""

import os

import requests

SEARCH_URL = "https://api.tavily.com/search"
SCOPE = "metodos_offline"
MIN_CHARS = 400  # páginas menores que isso costumam ser só menu ou aviso

TEST_QUERIES = [
    "C2 Proficiency reading practice method with pen and paper examiner advice",
    "offline dictation method to improve advanced English listening C1 C2",
    "Cambridge examiner advice how to improve C1 C2 writing by hand notebook technique",
]

FULL_QUERIES = TEST_QUERIES + [
    "r/CPE how I passed C2 Proficiency reading study routine notebook",
    "r/CPE C2 listening preparation technique that worked",
    "r/CPE C2 writing improvement method feedback rewriting",
    "polyglot technique advanced reading vocabulary notebook offline",
    "polyglot shadowing transcription method listening without apps",
    "copywork technique improve advanced English writing by hand",
    "reverse translation method advanced writing practice",
    "paraphrasing and summarising practice technique C1 C2 learners",
    "gap fill word formation self made flashcards paper method C2",
    "error log notebook method advanced English learners",
    "delayed dictation dictogloss research advanced learners listening",
    "handwriting retrieval practice second language research",
    "reading aloud and note taking strategy research L2 comprehension",
    "Cambridge C2 writing examiner report common weaknesses advice",
]


def normalize_url(url):
    url = url.strip().split("#")[0].rstrip("/")
    return url.replace("http://", "https://").replace("://www.", "://").casefold()


def search(query, max_results, api_key):
    response = requests.post(
        SEARCH_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"query": query, "search_depth": "basic", "max_results": max_results,
              "include_raw_content": "markdown", "include_usage": True},
        timeout=60,
    )
    if response.status_code != 200:
        # só o código: a mensagem nunca deve carregar a chave
        raise RuntimeError(f"Tavily respondeu {response.status_code}")
    data = response.json()
    return data.get("results", []), data.get("usage", {}).get("credits", 0)


def save_results(conn, results):
    """Grava páginas novas em sources e source_contents. Devolve os ids."""
    known = {normalize_url(url): source_id for source_id, url in
             conn.execute("SELECT id, url FROM sources WHERE url IS NOT NULL")}
    saved = []
    for result in results:
        url, content = result.get("url"), (result.get("raw_content") or "").strip()
        if not url or len(content) < MIN_CHARS or normalize_url(url) in known:
            continue
        cursor = conn.execute(
            """INSERT INTO sources (title, source_type, url, project_scope)
               VALUES (?, 'web_tavily', ?, ?)""",
            (result.get("title") or url, url, SCOPE),
        )
        conn.execute(
            """INSERT INTO source_contents (source_id, content_type, content, retrieval_method)
               VALUES (?, 'tavily_raw', ?, 'tavily')""",
            (cursor.lastrowid, content),
        )
        known[normalize_url(url)] = cursor.lastrowid
        saved.append(cursor.lastrowid)
    return saved


def collect(conn, queries, max_results):
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise SystemExit("TAVILY_API_KEY não encontrada no .env")
    saved, credits = [], 0
    for query in queries:
        try:
            results, used = search(query, max_results, api_key)
        except (RuntimeError, requests.RequestException) as error:
            print(f"  FALHOU: {query} ({type(error).__name__}: {error})")
            continue
        credits += used
        new = save_results(conn, results)
        conn.commit()
        saved += new
        print(f"  {len(results)} resultados, {len(new)} novos: {query}")
    return saved, credits
