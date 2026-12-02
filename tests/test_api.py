"""Testes reais: chamam o Google Gemini (precisam de GOOGLE_API_KEY no .env).

Rode com: pytest -v
Cada execução completa faz cerca de 6 chamadas ao Gemini.
"""
import os

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

load_dotenv()

if not os.getenv("GOOGLE_API_KEY"):
    pytest.exit("Preencha GOOGLE_API_KEY no .env antes de rodar os testes.", returncode=1)

from app.agents.criador_quiz import criar_quiz  # noqa: E402
from app.agents.resumidor import resumir  # noqa: E402
from app.agents.revisor import revisar  # noqa: E402
from app.main import app  # noqa: E402

cliente = TestClient(app)
LETRAS = {"A", "B", "C", "D", "E"}


def test_health():
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_nivel_invalido_e_recusado():
    r = cliente.post("/estudar", json={"tema": "Fotossíntese", "nivel": "expert"})
    assert r.status_code == 422


def test_resumidor_devolve_resumo_e_topicos():
    saida = resumir("Sistema Solar", "iniciante")
    assert isinstance(saida["resumo"], str) and len(saida["resumo"]) > 50
    assert len(saida["topicos_chave"]) >= 1


def test_criador_de_quiz_usa_o_resumo_recebido():
    resumo = ("A água ferve a 100 °C ao nível do mar. Em lugares mais altos, como montanhas, "
              "a pressão do ar é menor e a água ferve a uma temperatura mais baixa.")
    quiz = criar_quiz("Ebulição da água", resumo, "iniciante", 2)["quiz"]
    assert len(quiz) >= 1
    for q in quiz:
        assert q["correta"] in LETRAS
        assert len(q["opcoes"]) >= 2


def test_revisor_devolve_decisao():
    resumo = "O Brasil tem 26 estados e um Distrito Federal."
    quiz = [{"pergunta": "Quantos estados tem o Brasil?", "opcoes": ["20", "26", "30", "27"],
             "correta": "B", "explicacao": "São 26 estados."}]
    saida = revisar(resumo, quiz)
    assert isinstance(saida["aprovado"], bool)


def test_estudar_fluxo_completo_com_os_agentes():
    r = cliente.post("/estudar", json={"tema": "Fotossíntese", "nivel": "iniciante", "qtd_perguntas": 2})
    assert r.status_code == 200, r.text
    dados = r.json()
    assert dados["tema"] == "Fotossíntese"
    assert len(dados["resumo"]) > 50
    assert len(dados["quiz"]) >= 1
    assert all(q["correta"] in LETRAS for q in dados["quiz"])
    assert 1 <= dados["revisao"]["tentativas"] <= 3
