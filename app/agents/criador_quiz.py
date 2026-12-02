"""Agente Criador de Quiz (especialista)."""
from typing import List

from app.llm import chamar_llm_json

PROMPT_SISTEMA = """Você é o Agente Criador de Quiz de um tutor de estudos.
Crie perguntas de múltipla escolha usando APENAS informações do resumo recebido.
Cada pergunta tem 4 opções, exatamente uma correta, indicada pela letra (A, B, C ou D).
A dificuldade deve combinar com o nível do aluno.
Se receber observações de uma revisão anterior, corrija esses problemas.
Responda SOMENTE em JSON, neste formato:
{"quiz": [{"pergunta": "...", "opcoes": ["...", "...", "...", "..."], "correta": "B", "explicacao": "..."}]}"""


def criar_quiz(tema: str, resumo: str, nivel: str, qtd: int, observacoes: List[str] | None = None) -> dict:
    mensagem = f"Nível: {nivel}\nQuantidade de perguntas: {qtd}\n\nResumo:\n{resumo}"
    if observacoes:
        mensagem += "\n\nObservações do Revisor para corrigir:\n- " + "\n- ".join(observacoes)
    return chamar_llm_json(PROMPT_SISTEMA, mensagem)
