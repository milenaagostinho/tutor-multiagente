"""Cliente da API de IA, compartilhado por todos os agentes.

Usa o SDK da OpenAI apontando para o endpoint compatível do Google Gemini.
A chave fica em GOOGLE_API_KEY no .env.
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def chamar_llm_json(prompt_sistema: str, mensagem_usuario: str) -> dict:
    """Envia o prompt para a IA e devolve a resposta já convertida em dicionário."""
    cliente = OpenAI(
        api_key=os.environ["GOOGLE_API_KEY"],
        base_url=GEMINI_BASE_URL,
    )
    resposta = cliente.chat.completions.create(
        model=os.getenv("LLM_MODEL", "gemini-3.5-flash-lite"),
        response_format={"type": "json_object"},
        temperature=0.4,
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": mensagem_usuario},
        ],
    )
    texto = resposta.choices[0].message.content
    try:
        return json.loads(texto)
    except json.JSONDecodeError as erro:
        raise ValueError(f"A IA não devolveu um JSON válido: {texto[:200]}") from erro
