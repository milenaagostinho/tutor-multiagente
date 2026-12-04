import json
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "n8n" / "fluxo-tutor.json"
TELA = RAIZ / "frontend" / "index.html"


@pytest.fixture(scope="module")
def fluxo() -> dict:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


def _por_nome(fluxo: dict) -> dict:
    return {n["name"]: n for n in fluxo["nodes"]}


def _destinos(fluxo: dict, origem: str, saida: int = 0) -> set[str]:
    conexoes = fluxo["connections"].get(origem, {}).get("main", [])
    return {c["node"] for c in conexoes[saida]} if saida < len(conexoes) else set()


def test_webhook_recebe_post_em_resultado_com_cors(fluxo):
    params = _por_nome(fluxo)["Webhook Resultado"]["parameters"]
    assert params["httpMethod"] == "POST"
    assert params["path"] == "resultado"
    assert params["responseMode"] == "responseNode"
    assert "*" in params["options"]["allowedOrigins"]


def test_if_separa_quem_foi_bem_pela_meta_de_70(fluxo):
    condicao = _por_nome(fluxo)["Foi bem?"]["parameters"]["conditions"]["conditions"][0]
    assert "percentual" in condicao["leftValue"]
    assert condicao["operator"]["operation"] == "gte"
    assert condicao["rightValue"] == 70


def test_cada_saida_do_if_manda_uma_mensagem_diferente(fluxo):
    assert _destinos(fluxo, "Foi bem?", 0) == {"Telegram - Foi bem"}
    assert _destinos(fluxo, "Foi bem?", 1) == {"Telegram - Estudar mais"}
    nos = _por_nome(fluxo)
    assert "foi bem" in nos["Telegram - Foi bem"]["parameters"]["text"]
    assert "estudar mais" in nos["Telegram - Estudar mais"]["parameters"]["text"]


def test_mensagem_vai_para_o_chat_id_de_quem_respondeu(fluxo):
    for nome in ("Telegram - Foi bem", "Telegram - Estudar mais"):
        params = _por_nome(fluxo)[nome]["parameters"]
        assert params["chatId"] == "={{ $json.body.chat_id }}"
        for campo in ("tema", "acertos", "total", "percentual", "erros_texto"):
            assert f"$json.body.{campo}" in params["text"]


def test_responde_a_tela_depois_de_enviar(fluxo):
    for nome in ("Telegram - Foi bem", "Telegram - Estudar mais"):
        assert _destinos(fluxo, nome) == {"Respond Resultado"}


def test_tela_envia_os_campos_que_o_fluxo_usa():
    tela = TELA.read_text(encoding="utf-8")
    assert "/webhook/resultado" in tela
    for campo in ("chat_id", "tema", "nivel", "acertos", "total", "percentual", "erros_texto", "resumo"):
        assert campo in tela


def test_fluxo_nao_contem_token_do_bot(fluxo):
    assert not re.search(r"\d{6,}:[A-Za-z0-9_-]{20,}", json.dumps(fluxo))
