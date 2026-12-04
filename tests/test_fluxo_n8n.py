import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.schemas import PedidoEstudo, RespostaEstudo

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO_FLUXO = RAIZ / "n8n" / "fluxo-tutor.json"

URLS_API_PERMITIDAS = {
    "http://host.docker.internal:8000/estudar",
    "http://localhost:8000/estudar",
    "http://api:8000/estudar",
}
COLUNAS_PLANILHA = {"data", "tema", "nivel", "aprovado", "tentativas"}


@pytest.fixture(scope="module")
def fluxo() -> dict:
    assert ARQUIVO_FLUXO.exists(), "Falta o n8n/fluxo-tutor.json exportado"
    return json.loads(ARQUIVO_FLUXO.read_text(encoding="utf-8"))


def _nos(fluxo: dict, tipo: str) -> list[dict]:
    return [n for n in fluxo["nodes"] if n["type"] == tipo]


NOS_DO_QUIZ = {
    "n8n-nodes-base.webhook": "Webhook",
    "n8n-nodes-base.httpRequest": "HTTP Request",
    "n8n-nodes-base.respondToWebhook": "Respond to Webhook",
    "n8n-nodes-base.if": "IF",
    "n8n-nodes-base.telegram": "Telegram",
    "n8n-nodes-base.googleSheets": "Google Sheets",
}


def _no(fluxo: dict, tipo: str) -> dict:
    nos = [n for n in _nos(fluxo, tipo) if n["name"] == NOS_DO_QUIZ[tipo]]
    assert len(nos) == 1, f"Esperava o nó {NOS_DO_QUIZ[tipo]} do tipo {tipo}"
    return nos[0]


def _destinos(fluxo: dict, origem: str, saida: int = 0) -> set[str]:
    conexoes = fluxo["connections"].get(origem, {}).get("main", [])
    if saida >= len(conexoes):
        return set()
    return {c["node"] for c in conexoes[saida]}


def _expressoes(no: dict) -> str:
    return json.dumps(no.get("parameters", {}), ensure_ascii=False)


def test_fluxo_e_json_valido_com_nome_do_workflow(fluxo):
    assert fluxo["name"] == "Tutor de Estudos"
    assert len(fluxo["nodes"]) >= 6


def test_fluxo_tem_os_seis_nos_do_passo_a_passo(fluxo):
    tipos = {n["type"] for n in fluxo["nodes"]}
    assert tipos == {
        "n8n-nodes-base.webhook",
        "n8n-nodes-base.httpRequest",
        "n8n-nodes-base.respondToWebhook",
        "n8n-nodes-base.if",
        "n8n-nodes-base.telegram",
        "n8n-nodes-base.googleSheets",
    }


def test_webhook_e_post_estudar_com_resposta_e_cors(fluxo):
    params = _no(fluxo, "n8n-nodes-base.webhook")["parameters"]
    assert params["httpMethod"] == "POST"
    assert params["path"] == "estudar"
    assert params["responseMode"] == "responseNode"
    assert "*" in params["options"]["allowedOrigins"]


def test_http_request_chama_a_api_com_corpo_e_timeout(fluxo):
    params = _no(fluxo, "n8n-nodes-base.httpRequest")["parameters"]
    assert params["method"] == "POST"
    assert params["url"] in URLS_API_PERMITIDAS
    corpo = params["jsonBody"]
    assert corpo.startswith("="), "jsonBody do n8n deve ser uma expressão (=...)"
    assert '"tema"' in corpo and '"nivel"' in corpo and '"qtd_perguntas"' in corpo
    assert "|| 5" in corpo, "qtd_perguntas precisa do padrão || 5 do passo a passo"
    assert params["options"]["timeout"] == 120000


def test_respond_to_webhook_devolve_o_primeiro_item(fluxo):
    params = _no(fluxo, "n8n-nodes-base.respondToWebhook")["parameters"]
    assert params["respondWith"] == "firstIncomingItem"


def test_if_decide_por_revisao_aprovado(fluxo):
    condicoes = _no(fluxo, "n8n-nodes-base.if")["parameters"]["conditions"]["conditions"]
    assert len(condicoes) == 1
    condicao = condicoes[0]
    assert condicao["leftValue"] == "={{ $json.revisao.aprovado }}"
    assert condicao["operator"] == {"type": "boolean", "operation": "true", "singleValue": True}


def test_telegram_envia_tema_nivel_e_resumo(fluxo):
    params = _no(fluxo, "n8n-nodes-base.telegram")["parameters"]
    assert params["resource"] == "message"
    assert params["operation"] == "sendMessage"
    texto = params["text"]
    for referencia in ("$json.tema", "$json.nivel", "$json.resumo"):
        assert referencia in texto, f"Texto do Telegram não usa {referencia}"
    credencial = _no(fluxo, "n8n-nodes-base.telegram")["credentials"]["telegramApi"]
    assert credencial["name"] == "Telegram Bot"


def test_google_sheets_grava_as_colunas_do_passo_a_passo(fluxo):
    params = _no(fluxo, "n8n-nodes-base.googleSheets")["parameters"]
    assert params["operation"] == "append"
    colunas = set(params["columns"]["value"])
    assert colunas == COLUNAS_PLANILHA
    assert params["columns"]["mappingMode"] == "defineBelow"
    mapeamento = params["columns"]["value"]
    assert mapeamento["aprovado"] == "={{ $json.revisao.aprovado }}"
    assert mapeamento["tentativas"] == "={{ $json.revisao.tentativas }}"


def test_topologia_webhook_para_respond_para_if(fluxo):
    assert _destinos(fluxo, "Webhook") == {"HTTP Request"}
    assert _destinos(fluxo, "HTTP Request") == {"Respond to Webhook"}
    assert _destinos(fluxo, "Respond to Webhook") == {"IF"}


def test_if_liga_nas_duas_saidas(fluxo):
    assert _destinos(fluxo, "IF", saida=0) == {"Telegram", "Google Sheets"}
    assert _destinos(fluxo, "IF", saida=1) == {"Google Sheets"}


def test_todos_os_nos_estao_conectados(fluxo):
    usados = set(fluxo["connections"])
    for destino in fluxo["connections"].values():
        for saida in destino.get("main", []):
            usados.update(c["node"] for c in saida)
    nomes = {n["name"] for n in fluxo["nodes"]}
    assert usados == nomes


def test_corpo_enviado_ao_estudar_valida_no_pedido_estudo(fluxo):
    corpo = _no(fluxo, "n8n-nodes-base.httpRequest")["parameters"]["jsonBody"]
    campos = set(re.findall(r"\$json\.body\.(\w+)", corpo))
    assert campos == set(PedidoEstudo.model_fields)

    pedido = PedidoEstudo(tema="Fotossíntese", nivel="iniciante")
    assert pedido.qtd_perguntas == 5
    assert PedidoEstudo(**{"tema": "Fotossíntese", "nivel": "iniciante", "qtd_perguntas": 3}).qtd_perguntas == 3


def test_referencias_de_resposta_existem_na_resposta_estudo(fluxo):
    for no in fluxo["nodes"]:
        if no["name"] not in {"IF", "Telegram", "Google Sheets"}:
            continue
        for ref in re.findall(r"\$json\.((?:\w+\.)?\w+)", _expressoes(no)):
            partes = ref.split(".")
            modelo = RespostaEstudo
            for parte in partes:
                assert parte in modelo.model_fields, f"{no['name']} usa $json.{ref}, ausente em {modelo.__name__}"
                tipo = modelo.model_fields[parte].annotation
                modelo = getattr(tipo, "__model__", None) or getattr(tipo, "__pydantic_model__", None) or tipo


def test_resposta_de_exemplo_passa_no_contrato_da_api():
    resposta = RespostaEstudo(
        tema="Fotossíntese",
        nivel="iniciante",
        resumo="As plantas usam luz do sol para produzir alimento.",
        topicos_chave=["clorofila", "luz solar"],
        quiz=[{"pergunta": "O que a planta absorve?", "opcoes": ["Luz", "Água", "Som"],
               "correta": "B", "explicacao": "Água e luz."}],
        revisao={"aprovado": True, "tentativas": 1, "observacoes": []},
    )
    assert resposta.revisao.aprovado is True
    assert resposta.revisao.tentativas == 1


def test_fluxo_nao_contem_chaves_ni_tokens(fluxo):
    texto = json.dumps(fluxo, ensure_ascii=False)
    for padrao in (r"AIza[0-9A-Za-z_\-]{30,}", r"sk-[0-9A-Za-z]{20,}",
                   r"ghp_[0-9A-Za-z]{30,}", r"GOOGLE_API_KEY\s*=\s*\S+"):
        assert not re.search(padrao, texto), f"Segredo encontrado no fluxo: {padrao}"
    for no in fluxo["nodes"]:
        for credencial in no.get("credentials", {}).values():
            assert set(credencial) <= {"id", "name"}, f"Credencial de {no['name']} com valor"


def test_dockerfile_segue_o_passo_a_passo():
    dockerfile = (RAIZ / "Dockerfile").read_text(encoding="utf-8")
    linhas_esperadas = [
        "FROM python:3.12-slim",
        "WORKDIR /app",
        "COPY requirements.txt .",
        "RUN pip install --no-cache-dir -r requirements.txt",
        "COPY app ./app",
        'CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]',
    ]
    for linha in linhas_esperadas:
        assert linha in dockerfile, f"Dockerfile sem: {linha}"
    assert ".env" not in dockerfile, "Dockerfile não deve copiar o .env"


def test_docker_compose_sobe_api_e_n8n():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    trechos = [
        "api:", "build: .", "env_file: .env", '"8000:8000"',
        "n8n:", "image: docker.n8n.io/n8nio/n8n", '"5678:5678"',
        "n8n_data:/home/node/.n8n", "volumes:", "n8n_data:",
        "host.docker.internal:host-gateway",
    ]
    for trecho in trechos:
        assert trecho in compose, f"docker-compose.yml sem: {trecho}"


def test_readme_tem_secao_4_e_7_preenchidas():
    readme = (RAIZ / "README.md").read_text(encoding="utf-8")
    secao_4 = readme.split("## 4.")[1].split("## 5.")[0]
    secao_7 = readme.split("## 7.")[1]
    for palavra in ("FastAPI", "Gemini", "n8n", "Telegram", "Google Sheets"):
        assert palavra in secao_4, f"Seção 4 sem: {palavra}"
    for palavra in ("n8n/fluxo-tutor.json", "docs/prints", "curl"):
        assert palavra in secao_7, f"Seção 7 sem: {palavra}"


def test_prints_exigidos_estao_documentados():
    doc_prints = (RAIZ / "docs" / "prints" / "README.md").read_text(encoding="utf-8")
    for tipo_print in ("Fluxo completo", "Execução bem-sucedida", "Configuração", "Resultados"):
        assert tipo_print in doc_prints


def test_api_responde_health_com_cors_liberado():
    from app.main import app

    cliente = TestClient(app)
    r = cliente.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}

    preflight = cliente.options(
        "/estudar",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.headers.get("access-control-allow-origin") in ("*", "http://localhost:5500")
