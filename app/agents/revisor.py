"""Agente Revisor (especialista)."""
import json

from app.llm import chamar_llm_json

PROMPT_SISTEMA = """Você é o Agente Revisor de um tutor de estudos.
Você recebe um resumo e um quiz. Verifique, pergunta por pergunta:
1. existe exatamente uma opção correta;
2. a resposta correta pode ser confirmada pelo resumo;
3. a letra em "correta" aponta para a opção certa.
Responda SOMENTE em JSON, neste formato:
{"aprovado": true ou false, "observacoes": ["problema encontrado na pergunta X", "..."]}"""


def revisar(resumo: str, quiz: list) -> dict:
    mensagem = f"Resumo:\n{resumo}\n\nQuiz:\n{json.dumps(quiz, ensure_ascii=False)}"
    return chamar_llm_json(PROMPT_SISTEMA, mensagem)
