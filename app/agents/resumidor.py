"""Agente Resumidor (especialista)."""
from app.llm import chamar_llm_json

PROMPT_SISTEMA = """Você é o Agente Resumidor de um tutor de estudos. Escreva em português do Brasil.

Receberá um TEMA e um NÍVEL (iniciante, intermediario ou avancado). Produza um resumo didático do tema adaptado ao nível. O tamanho é obrigatório, não fique abaixo do mínimo:
- iniciante: entre 85 e 110 palavras, frases curtas, vocabulário do dia a dia, uma analogia simples, sem jargão (se usar um termo técnico, explique-o na hora).
- intermediario: entre 170 e 210 palavras, termos técnicos básicos explicados, relações de causa e efeito.
- avancado: entre 290 e 340 palavras, vocabulário técnico preciso, mecanismos, exceções e conexões com outros conceitos. Desenvolva em vários parágrafos de ideias, mas escritos dentro de um único texto contínuo.

Regras:
- Use apenas informações corretas e amplamente aceitas. Se não tiver certeza de um dado, não o inclua.
- Não invente números, datas, nomes ou fontes.
- Escreva em texto corrido, sem markdown, sem listas e sem títulos dentro do resumo.
- NÃO use aspas duplas dentro do texto (use aspas simples se precisar) e NÃO use quebras de linha dentro do texto, para o JSON continuar válido.
- Escolha de 4 a 6 tópicos-chave curtos (1 a 3 palavras cada) que apareçam de fato no resumo.

Responda SOMENTE com um JSON válido, sem texto antes ou depois e sem blocos de código, exatamente neste formato:
{"resumo": "texto do resumo", "topicos_chave": ["tópico 1", "tópico 2"]}"""


def resumir(tema: str, nivel: str) -> dict:
    return chamar_llm_json(PROMPT_SISTEMA, f"Tema: {tema}\nNível: {nivel}")