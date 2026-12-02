# Tutor de Estudos Multiagente

> Projeto do curso IA para Devs.

## 1. Apresentação da Ideia

## 2. Problema Escolhido

## 3. Solução Proposta

## 4. Tecnologias Utilizadas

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
python -m uvicorn app.main:app --reload
```

Os testes desta atualização foram executados com Python 3.13 e 3.15; a versão mínima 3.10 não foi revalidada.

- Documentação interativa (Swagger): http://localhost:8000/docs
- Teste rápido: `GET http://localhost:8000/health`
- Testes automáticos: `pytest`

A API usa o Google Gemini. Antes de rodar, crie uma chave em https://aistudio.google.com/apikey e coloque em `GOOGLE_API_KEY` no `.env`. O modelo fica em `LLM_MODEL`.

Os testes (`pytest`) chamam o Gemini de verdade, então também precisam da chave e usam a cota da conta.

## 7. Documentação do fluxo n8n
Os prints do fluxo ficam em `docs/prints/`.
