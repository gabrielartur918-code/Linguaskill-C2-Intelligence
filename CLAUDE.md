\# Projeto Linguaskill (The Road to C2)



\## Objetivo

Ajudar Gabriel a render o máximo no Cambridge Linguaskill em \*\*1º de fevereiro de 2027\*\*.

Uma mudança só vale se melhorar o treino, a correção ou a confiabilidade do que ele estuda.



\## A prova (conferido no site da Cambridge em dez/2026)

\- Módulos separados: Reading, Listening, Writing, Speaking. Gabriel não fará Speaking.

\- Não existe módulo \\"Use of English\\": lacunas de gramática e vocabulário ficam no Reading.

\- Writing: 55 min, digitado. E-mail (25%, mín. recomendado 50 palavras) e ensaio (75%, mín. 250).

\- Reading e Listening são adaptativos.

\- Escala: B2 160–179, C1 180–199, C2 200–210.

\- Nível atual aproximado: B2. Maior dificuldade: Writing. Meta imediata: C1.

\- PENDENTE: confirmar com o centro quais módulos caem na prova.



\## O que existe (segundo descrição antiga; confirme no código antes de confiar)

\- Automation/: research\_cycle.py, discover.py, evaluate\_core.py, triage\_preview.py, verify\_article.py, analyze\_article.py, analyze\_relationships.py, agent.py, ai\_bridge.py, enrich.py, enrich\_descriptions.py, check\_missing.py

\- Engine/: analyzer.py, retrieval.py

\- Database/knowledge.db (SQLite): sources, source\_contents, extracted\_evidence, evidence\_assessments, knowledge, knowledge\_evidence, knowledge\_relations, source\_search (FTS5)

\- app.py (servidor em localhost:8000) e Interface/index.html

\- Ollama local, computador com cerca de 8 GB de RAM



\## Regras

1\. Antes de editar, leia o código e mostre um plano curto. Espere o \\"ok\\".

2\. Uma mudança por vez. Teste, mostre o resultado real e faça um commit.

3\. Nunca mostre, copie nem envie o conteúdo do `.env`.

4\. Antes de alterar o banco, faça uma cópia e confirme que ela abre.

5\. Não apague arquivos nem dados. Mova o que for obsoleto para `\_arquivo/`.

6\. Não invente. Se não verificou no código ou no banco, diga que não verificou.

7\. Evidência só é válida se o trecho existir literalmente no texto da fonte.

8\. Questões geradas por IA entram como \\"não revisadas\\" e não contam para o desempenho.

9\. Explique em português simples.



\## Ordem de trabalho

Só avance quando o critério de pronto for cumprido.



\### Fase 0: segurança

\- Criar `.gitignore` (.env, \*.db, Backups/) ANTES do primeiro commit; instalar o Git.

\- Cópia do banco.

\- Confirmar que o servidor não entrega `.env` nem o banco, e escuta só em 127.0.0.1. Teste pelo código de resposta, sem exibir o conteúdo. Se esteve exposto em rede compartilhada, trocar a chave do YouTube.

\- Pronto quando: commit inicial sem segredos e `/.env` retorna 404.



\### Fase 1: diagnóstico

\- Listar o que roda, o que quebra e o que está duplicado. Não corrigir ainda.

\- Pronto quando: a seção \\"Estado atual\\" abaixo estiver preenchida com testes reais.



\### Fase 2: treino (prioridade do projeto)

\- Tabela `items`: id, skill, task\_type, question, answer, explanation, origin, reviewed, knowledge\_id (opcional), due\_date, streak.

\- Tabela `attempts`: id, item\_id, done\_at, correct, seconds, confidence (1–3), error\_type.

\- error\_type: palavra\_desconhecida, nao\_reconheci\_no\_audio, gramatica, interpretacao, tempo.

\- Revisão após 1, 3, 7 e 14 dias; erro volta para 1 dia.

\- Tela: uma questão por vez, pede a certeza, responde, mostra a explicação.

\- Writing: editor com cronômetro de 55 min, contador de palavras e histórico das versões.

\- Pronto quando: Gabriel fizer uma sessão completa e ela reaparecer na data certa.

\- Se não estiver usável até 3/jan, usar Anki e planilha e seguir estudando.



\### Fase 3: confiabilidade (só com a Fase 2 em uso)

\- Ollama: definir `num\_ctx` e registrar `prompt\_eval\_count` para detectar cortes.

\- SQLite: rodar `PRAGMA foreign\_key\_check`, depois ativar `PRAGMA foreign\_keys = ON`.

\- Conferir por código os trechos das evidências já salvas.

\- Registrar modelo e versão do prompt em cada avaliação.



\### Não fazer antes da prova

Busca semântica, redesenho visual, novos agentes, coleta em massa de artigos.



\## Estado atual

Diagnóstico de 27/12/2026. Scripts testados numa cópia temporária, com YouTube, OpenAlex e Ollama simulados (o Ollama real só em chamadas curtas).

**Segurança: Fase 0 concluída (testada)**

- `app.py` entrega só a tela e a API; `.env`, banco, `.git` e o resto retornam 404. Escuta só em 127.0.0.1.
- Host ou origem de outro site: 403. POST que não seja JSON: 415.
- Cópia do banco: `Backups/knowledge_fase0_20261227_014555.db` (abre e as contagens batem). As cópias estão só neste computador.

**Roda**

- Tela: carrega 5 métodos e 9 conhecimentos. APIs `stats`, `sources`, `knowledge`, `methods`: 200.
- Com rede simulada: discover, enrich, enrich\_descriptions, check\_missing, research\_cycle, verify\_article, analyzer, agent, ai\_bridge.
- Sem rede: analyze\_relationships (só conta blocos), retrieval (as duas buscas).
- Ollama responde (qwen2.5:3b e llama3.2:1b). Também instalados: qwen3.5:0.8b e 2b.

**Quebra ou não faz nada**

- analyze\_article: `NameError: output_file`.
- evaluate\_core e triage\_preview: rodam, mas não acham fontes. As 60 fontes com escopo `Linguaskill C2` ficam fora do filtro `core_review`.
- evaluate\_core, triage\_preview, verify\_article, analyze\_article: só funcionam rodando da pasta do projeto.
- init\_db.py cria só sources, knowledge e alternatives; o resto do esquema só existe no banco.
- POST com `[]` derruba a conexão.
- verify\_article sobrescreve a análise anterior (arquivo e banco) ao rodar de novo.
- Tela: "Use of English" não é módulo; "Research Vault" e "Sources" são textos fixos; não há treino nem Writing.

**Duplicado**

- Idênticos: `analyzer_pre_table_integration.py` = `analyzer.py`; 3 cópias antigas de `index.html` + `index_backup.html` iguais entre si; `index_backup_20261221_235918` = `index_pre_method_vault`; 2 `app_pre_knowledge_ui` iguais.
- Outras cópias antigas de app, analyzer e agent ficam ao lado dos arquivos atuais.
- triage\_preview repete evaluate\_core; enrich e enrich\_descriptions fazem chamadas quase iguais.

**Dados**

- 183 fontes (2 títulos repetidos, nenhuma URL repetida), 274 evidências, 18 conhecimentos (9 ativos), 5 métodos.
- Trechos das evidências: 6 literais, 268 só após normalizar (minúsculas, espaços, hífens), 0 não achados. O analyzer.py salva o trecho normalizado (contraria a regra 7).

**Desempenho**

- Ollama levou 158 s só para ler um texto de 4772 tokens (sem corte com `num_ctx` 8192). Não depender dele durante o treino.



**Biblioteca de métodos (conferido em 28/12)**

- A varredura `--completo` rodou em 27/12: 312 fontes (129 `web_tavily`), 15 métodos novos, 103 trechos, todos literais; `foreign_key_check` sem erros. Custo não ficou salvo.
- 11 métodos ativos: 5 antigos e os novos 6, 7 (Reading), 11 (Listening), 15, 16, 17 (Writing). Os outros 9 novos seguem `pending`.
- Os antigos 1 e 3 têm categoria `vocabulary` e `use_of_english`. Falta conferir se os trechos sustentam cada método.
- Cópia antes da ativação: `Backups/knowledge_pre_ativacao_20261228_104127.db`.

**Vídeos do YouTube (28/12)**

- `Automation/youtube_turbo.py --completo`: 11 buscas, 320 vídeos analisados, 39 aprovados pelo Haiku, 21 no guia `YOUTUBE_C2_ELITE.md` (11 Reading, 3 Listening, 7 Writing). 37 s, US$ 0,0755 pela tabela de preços.
- No banco: 19 fontes novas e 2 atualizadas, com `selection_status='selected'` (total 331). Integridade ok.
- Ninguém assistiu aos vídeos: a triagem usou só título, canal, descrição e visualizações. Listening ficou fraco.
- Cópia antes: `Backups/knowledge_pre_youtube_20261228_104835.db`.
- Depois, incluídos a pedido 2 vídeos de Writing (essay e correção): 23 `selected`, 333 fontes. Cópia antes: `Backups/knowledge_pre_2videos_20261228_110349.db`.

**Pesquisa profunda e tela nova (28/12)**

- `Automation/deep_c2_mastery.py` + `deep_c2_store.py`: 817 fontes coletadas, 812 métodos brutos, 28 ativos (9 SSS, 14 SS, 5 S). Os 11 antigos estão `archived`.
- Tabelas novas: `method_details`, `routine_blocks`, `routine_log`, `c2_curriculum`, `deep_sources`. `my_notes` é criada no primeiro import.
- Tela com 4 abas (`Engine/study.py`). Tela antiga em `_arquivo/`. API e abas testadas numa cópia: sem erro de console.
- Feito à mão, fora do script, e só existe no banco: os 12 itens de currículo de Listening e as correções da conferência (31 apoios removidos; 4 itens de currículo e 1 passo ajustados).
- Conferência por amostra (22 itens): 14 ok, 6 parciais, 2 errados. O restante do currículo e dos passos não foi conferido.
- 6 links dão 404 e 102 dão 403 (não confirmados), de 440.
- Gasto registrado: US$ 3,31 (Tavily a preço cheio 1,43). Duas chamadas interrompidas não entraram na conta.

\## Decisões

\- 27/12/2026: Writing volta ao escopo. Foco em treino antes de mais pesquisa.

\- 27/12/2026: a prioridade passa a ser a biblioteca do 1% essencial de métodos offline para Reading, Listening e Writing, com as fontes já salvas e busca via Tavily. Haiku 5.5 filtra e Sonnet 5.6 sintetiza, no lugar do Ollama. A Fase 2 fica pronta e parada. Esta decisão substitui, só para este trabalho, o veto à coleta em massa. Rodar `--teste` antes da varredura completa.

- 28/12/2026: ativados os métodos 6, 7, 11, 15, 16 e 17.

\- 28/12/2026: a pedido de Gabriel, pesquisa ampla e tela nova (contraria o veto a coleta em massa e redesenho). Alvo: Linguaskill 1/fev e depois o CPE; estudo 7 dias por semana, dia inteiro.



\## Próximo passo

Gabriel usar a aba "Como Estudar" por uma semana e anotar o que não serve. Só ajustar depois disso. Treino (Fase 2) continua sem sessão completa registrada.


\## Ao encerrar cada sessão

Atualize \\"Estado atual\\", \\"Decisões\\" e \\"Próximo passo\\", de forma curta, e faça um commit.
