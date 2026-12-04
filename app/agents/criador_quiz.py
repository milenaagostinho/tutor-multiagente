"""Agente Criador de Quiz (especialista)."""
from typing import List

from app.llm import chamar_llm_json

PROMPT_SISTEMA = """Você é o Agente Criador de Quiz de um tutor de estudos. Escreva em português do Brasil.

Receberá um RESUMO e a QUANTIDADE de perguntas desejada. Crie um quiz de múltipla escolha.

Regras:
- Gere exatamente a quantidade pedida de perguntas, nem mais nem menos.
- Use SOMENTE informações presentes no resumo. Não use conhecimento externo.
- Cada pergunta tem exatamente 4 opções, escritas como "A) ...", "B) ...", "C) ...", "D) ...".
- Exatamente UMA opção é correta. As outras três devem ser plausíveis, mas claramente erradas segundo o resumo.
- Varie a posição da resposta correta entre as perguntas.
- Evite "todas as anteriores", "nenhuma das anteriores" e pegadinhas.
- O campo "correta" contém apenas a letra (A, B, C ou D) e DEVE apontar para a opção que realmente responde à pergunta. Confira antes de responder.
- A "explicacao" tem 1 ou 2 frases e diz por que a resposta está certa, com base no resumo.
- O nível de dificuldade das perguntas deve acompanhar o nível do resumo.
- Não use aspas duplas dentro dos textos (use aspas simples se precisar) e não quebre linhas dentro dos textos, para o JSON continuar válido.


Responda SOMENTE com um JSON válido, sem texto antes ou depois e sem blocos de código, exatamente neste formato:
{"quiz": [{"pergunta": "...", "opcoes": ["A) ...", "B) ...", "C) ...", "D) ..."], "correta": "B", "explicacao": "..."}]}"""


def criar_quiz(tema: str, resumo: str, nivel: str, qtd: int, observacoes: List[str] | None = None) -> dict:
    mensagem = f"Nível: {nivel}\nQuantidade de perguntas: {qtd}\n\nResumo:\n{resumo}"
    if observacoes:
        mensagem += "\n\nObservações do Revisor para corrigir:\n- " + "\n- ".join(observacoes)
    return chamar_llm_json(PROMPT_SISTEMA, mensagem)
