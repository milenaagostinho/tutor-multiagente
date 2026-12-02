"""Contrato JSON combinado pela equipe (entrada e saída da rota /estudar)."""
from typing import List, Literal

from pydantic import BaseModel, Field

Nivel = Literal["iniciante", "intermediario", "avancado"]


class PedidoEstudo(BaseModel):
    tema: str = Field(..., min_length=2, max_length=120, examples=["Fotossíntese"])
    nivel: Nivel = Field(..., examples=["iniciante"])
    qtd_perguntas: int = Field(5, ge=1, le=10)


class Pergunta(BaseModel):
    pergunta: str
    opcoes: List[str] = Field(..., min_length=2, max_length=5)
    correta: str  # letra: "A", "B", "C"...
    explicacao: str = ""


class Revisao(BaseModel):
    aprovado: bool
    tentativas: int = 1
    observacoes: List[str] = []


class RespostaEstudo(BaseModel):
    tema: str
    nivel: Nivel
    resumo: str
    topicos_chave: List[str] = []
    quiz: List[Pergunta]
    revisao: Revisao
