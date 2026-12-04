import logging

import openai
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.orchestrator import orquestrar
from app.schemas import PedidoEstudo, RespostaEstudo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s: %(message)s")

app = FastAPI(
    title="Tutor de Estudos Multiagente",
    description="Recebe tema + nível e devolve resumo + quiz gerados por agentes de IA.",
    version="1.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/estudar", response_model=RespostaEstudo)
def estudar(pedido: PedidoEstudo):
    try:
        return orquestrar(pedido)
    except (KeyError, ValueError) as erro:
        raise HTTPException(status_code=502, detail=f"Resposta inválida de um agente: {erro}")
    except openai.AuthenticationError as erro:
        raise HTTPException(status_code=502, detail=f"Chave do Gemini inválida (GOOGLE_API_KEY): {erro}")
    except openai.NotFoundError as erro:
        raise HTTPException(status_code=502, detail=f"Modelo do Gemini não encontrado (LLM_MODEL): {erro}")
    except openai.RateLimitError as erro:
        raise HTTPException(status_code=503, detail=f"Limite de uso do Gemini atingido, tente em instantes: {erro}")
    except openai.APIError as erro:
        raise HTTPException(status_code=502, detail=f"Erro ao chamar o Gemini: {erro}")
