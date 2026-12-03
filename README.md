# Tutor de Estudos Multiagente

> Projeto do curso IA para Devs.

## 1. Apresentação da Ideia

## 2. Problema Escolhido

## 3. Solução Proposta

## 4. Tecnologias Utilizadas

| Tecnologia | Para quê |
|---|---|
| Python 3.10+ | Linguagem da API |
| FastAPI | Framework da API (`POST /estudar`, `/health`, Swagger em `/docs`) |
| Pydantic | Contrato JSON de entrada e saída (`app/schemas.py`) |
| Google Gemini | Modelo dos 3 agentes (Resumidor, Criador de Quiz e Revisor), via SDK OpenAI compatível |
| n8n | Automação entre a tela do Tutor, a API, o Telegram e o Google Sheets (`n8n/fluxo-tutor.json`) |
| Telegram Bot API | Cópia do resultado entregue ao aluno |
| Google Sheets | Registro de cada execução: data, tema, nivel, aprovado, tentativas |
| Docker / Docker Compose | (Opcional) Rodar API + n8n com um comando |
| pytest | Testes automatizados (`tests/`) |

## 5. Funcionamento do Sistema

1. A tela do Tutor (front-end) envia `tema` e `nivel` para o Webhook do n8n.
2. O n8n chama a API com um HTTP Request: `POST /estudar`.
3. A API valida a entrada (Pydantic) e entrega o pedido ao **Agente Orquestrador** (`app/orchestrator.py`).
4. O Orquestrador coordena os agentes especialistas, passando o resultado de um para o outro:
   - **Resumidor** recebe tema + nível e devolve `resumo` + `topicos_chave`;
   - **Criador de Quiz** recebe **o resumo** e devolve as perguntas;
   - **Revisor** recebe resumo + quiz e devolve `aprovado` + `observacoes`.
5. Se o Revisor reprovar, o Orquestrador devolve o quiz ao Criador junto com as observações (até 2 refações).
6. A API devolve o JSON final ao n8n, que envia para o Telegram, salva no Google Sheets e responde à tela.

Todos os agentes respondem em JSON, sempre no mesmo formato (contrato em `app/schemas.py`).

## 6. Como Executar

Requisitos: Python 3.10 a 3.15. Recomendamos Python 3.15, a versão mais recente validada para este projeto.

```bash
git clone <url-do-repositorio>
cd tutor-multiagente
# macOS/Linux:
python3.15 -m venv .venv
# Windows:
py -3.15 -m venv .venv
# Windows: .venv\Scripts\activate   |   Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env        # no Windows: copy .env.example .env
python -m uvicorn app.main:app --reload --host 0.0.0.0
```

O `--host 0.0.0.0` é o que deixa o n8n rodando no Docker enxergar a API.

Os testes desta atualização foram executados com Python 3.13 e 3.15; a versão mínima 3.10 não foi revalidada.

- Documentação interativa (Swagger): http://localhost:8000/docs
- Teste rápido: `GET http://localhost:8000/health`
- Testes automáticos: `pytest`

A API usa o Google Gemini. Antes de rodar, crie uma chave em https://aistudio.google.com/apikey e coloque em `GOOGLE_API_KEY` no `.env`. O modelo fica em `LLM_MODEL`.

Os testes (`pytest`) chamam o Gemini de verdade, então também precisam da chave e usam a cota da conta. Os testes do fluxo n8n/Docker são offline e rodam sem chave:

```bash
pytest tests/test_fluxo_n8n.py -v
```

### Rodar com Docker Compose (opcional)

```bash
cp .env.example .env   # com GOOGLE_API_KEY preenchida
docker compose up --build
```

- API: http://localhost:8000/docs · n8n: http://localhost:5678
- Rodando o n8n pelo Compose, a URL do nó HTTP Request pode ser `http://api:8000/estudar`; a `http://host.docker.internal:8000/estudar` do `n8n/fluxo-tutor.json` também funciona porque o `docker-compose.yml` declara `extra_hosts: host.docker.internal:host-gateway`.

## 7. Documentação do fluxo n8n

Fluxo entregue: [`n8n/fluxo-tutor.json`](n8n/fluxo-tutor.json)

```
Tela do Tutor ─► [Webhook] ─► [HTTP Request: API /estudar] ─► [Respond to Webhook]
                                                                             │
                                                          [IF revisão aprovada?]
                                                            ├─ sim ─► Telegram + Google Sheets
                                                            └─ não ─► Google Sheets
```

### Como importar e configurar

1. Suba o n8n: `docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n` ou `npx n8n`.
2. No n8n: **⋯ → Import from File** → selecione `n8n/fluxo-tutor.json`.
3. Configure as credenciais (o arquivo exportado leva só o **nome** delas, nunca senhas):
   - **Telegram**: crie um bot com o [@BotFather](https://t.me/BotFather), adicione a credencial e coloque o seu Chat ID no nó `Telegram`;
   - **Google Sheets**: adicione a credencial e o ID da planilha com as colunas `data`, `tema`, `nivel`, `aprovado`, `tentativas`.
4. Rode o teste (abaixo) e, quando ficar verde, ative o workflow (botão **Active**).

### Nós e configuração

| Nó | Configuração |
|---|---|
| Webhook | HTTP Method: **POST** · Path: `estudar` · Respond: **Using 'Respond to Webhook' Node** · Allowed Origins (CORS): `*` |
| HTTP Request | Method: **POST** · URL: `http://host.docker.internal:8000/estudar` (Docker) ou `http://localhost:8000/estudar` (npx) · Send Body: JSON com `tema`, `nivel` e `qtd_perguntas \|\| 5` · Timeout: **120000 ms** |
| Respond to Webhook | Respond With: **First Incoming Item** — devolve o JSON da API para a tela sem esperar Telegram/Sheets |
| IF | Condição Boolean: `{{ $json.revisao.aprovado }}` **is true** |
| Telegram (saída true) | Send Message com tema, nível e resumo (`{{ $json.tema }}`, `{{ $json.nivel }}`, `{{ $json.resumo }}`) |
| Google Sheets | Append Row com `data`, `tema`, `nivel`, `aprovado`, `tentativas` — ligado nas **duas** saídas do IF, registrando também os reprovados |

### Testar o fluxo

Clique em **Execute workflow** no n8n (o Webhook fica esperando) e, num terminal:

```bash
curl -X POST http://localhost:5678/webhook-test/estudar \
  -H 'Content-Type: application/json' \
  -d '{"tema": "Fotossíntese", "nivel": "iniciante", "qtd_perguntas": 3}'
```

O curl devolve o JSON com resumo e quiz e cada nó fica verde. Com o workflow ativo, a URL da tela do Eriel é `http://localhost:5678/webhook/estudar` (sem o `-test`).

### Solução de problemas

| Problema | O que fazer |
|---|---|
| HTTP Request: `ECONNREFUSED` | API não está rodando, falta o `--host 0.0.0.0` ou a URL está errada para o seu jeito de rodar o n8n |
| HTTP Request: erro 502 | O Gemini respondeu fora do formato — avise o Eriel |
| HTTP Request: timeout | Aumente o Timeout nas Options do nó |
| Tela com erro de CORS | Confira o Allowed Origins no Webhook (`*`) e o CORS da API |

### Prints

Os 4 tipos de print exigidos pelo desafio ficam documentados em [`docs/prints/`](docs/prints/README.md).
