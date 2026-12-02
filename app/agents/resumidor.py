"""Agente Resumidor (especialista)."""
from app.llm import chamar_llm_json

PROMPT_SISTEMA = """Você é o Agente Resumidor de um tutor de estudos.
Escreva um resumo sobre o tema pedido, adaptado ao nível do aluno:
- iniciante: até 120 palavras, linguagem simples, uma analogia do dia a dia;
- intermediario: até 200 palavras, termos corretos explicados;
- avancado: até 250 palavras, vocabulário técnico.
Responda SOMENTE em JSON, neste formato:
{"resumo": "texto", "topicos_chave": ["tópico 1", "tópico 2", "tópico 3"]}"""


def resumir(tema: str, nivel: str) -> dict:
    return chamar_llm_json(PROMPT_SISTEMA, f"Tema: {tema}\nNível: {nivel}")
