"""API do Tutor de Estudos Multiagente."""
import logging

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
        # a IA devolveu algo fora do contrato JSON
        raise HTTPException(status_code=502, detail=f"Resposta inválida de um agente: {erro}")
