# Tutor de Estudos Multiagente

> Projeto do curso IA para Devs.

## 1. Apresentação da Ideia

O Tutor de Estudos Multiagente transforma qualquer tema em um material de estudo pronto. O aluno digita o tema, escolhe o seu nível (iniciante, intermediário ou avançado) e recebe duas coisas:

- um **resumo** escrito para aquele nível, com os tópicos-chave do assunto;
- um **quiz de múltipla escolha** sobre o resumo, com gabarito e explicação de cada resposta.

Em vez de um único prompt fazendo tudo, o trabalho é dividido entre agentes de IA com funções diferentes. Um agente escreve, outro cria as perguntas e um terceiro revisa. Assim, cada etapa pode ser conferida pela seguinte.

## 2. Problema Escolhido

Estudar um assunto novo costuma esbarrar em três dificuldades:

| Dificuldade | O que acontece |
|---|---|
| Excesso de material | Artigos e vídeos longos demais para entender o básico de um tema |
| Linguagem fora do nível | O conteúdo é simples demais para quem já conhece o assunto, ou técnico demais para quem está começando |
| Falta de prática | Sem exercícios, o aluno não tem um jeito rápido de saber se realmente entendeu |

Usar um chatbot comum ajuda, mas não resolve tudo. Nada garante que as perguntas geradas tenham uma única resposta certa, ou que estejam de acordo com o texto que o aluno acabou de ler.

## 3. Solução Proposta

Um sistema com **quatro agentes**, coordenados por uma API em FastAPI e integrados a uma automação no n8n:

| Agente | Tipo | Função | Recebe | Devolve |
|---|---|---|---|---|
| **Orquestrador** | Principal | Valida o pedido, chama os especialistas na ordem certa e monta a resposta final | tema + nível | JSON final |
| **Resumidor** | Especialista | Escreve o resumo com tamanho e vocabulário adequados ao nível | tema + nível | `resumo` + `topicos_chave` |
| **Criador de Quiz** | Especialista | Cria perguntas de múltipla escolha usando **apenas** o conteúdo do resumo | resumo + nível | `quiz` |
| **Revisor** | Especialista | Confere se cada pergunta tem uma única resposta correta e se ela está no resumo | resumo + quiz | `aprovado` + `observacoes` |

**Como os agentes se comunicam:** o resultado de um agente é a entrada do próximo. O Criador de Quiz não recebe só o tema, ele recebe o resumo escrito pelo Resumidor. Por isso, as perguntas sempre correspondem ao que o aluno leu. O Revisor recebe o resumo e o quiz juntos. Se ele reprovar, o Orquestrador devolve o quiz ao Criador com as observações, para ser refeito (até 2 vezes). Todos os agentes trocam informações em JSON, sempre no mesmo formato, definido em `app/schemas.py`.

**Como o aluno usa:** pela tela do Tutor (`frontend/index.html`), onde digita o tema, escolhe o nível e responde o quiz na hora, vendo se acertou. O n8n faz a ponte entre a tela e a API, avisa pelo Telegram e registra cada execução no Google Sheets.

**Resultado no Telegram:** quando o aluno termina o quiz, a tela envia o desempenho dele para uma segunda entrada do mesmo workflow do n8n, que manda uma mensagem para o Telegram **do próprio aluno**. Quem acertou 70% ou mais recebe "Você foi bem!" com a sugestão de tentar o próximo nível. Quem ficou abaixo recebe "Vale estudar mais um pouco", com as perguntas que errou e o resumo para reler.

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
6. A API devolve o JSON final ao n8n, que responde à tela, avisa o chat da equipe no Telegram e salva no Google Sheets.
7. O aluno responde o quiz na tela. Na última pergunta, a tela calcula o placar e envia o resultado para a segunda entrada do workflow (`/webhook/resultado`).
8. O n8n confere se o aluno acertou 70% ou mais e manda para o Telegram **dele** a mensagem "Você foi bem!" ou "Vale estudar mais um pouco", com as perguntas que errou.

Todos os agentes respondem em JSON, sempre no mesmo formato (contrato em `app/schemas.py`).

## 6. Como Executar

O sistema tem três partes, e cada uma roda num terminal separado:

| Terminal | Parte | Endereço |
|---|---|---|
| 1 | API (FastAPI + agentes) | http://localhost:8000/docs |
| 2 | n8n (automação) | http://localhost:5678 |
| 3 | Tela do Tutor (front-end) | http://localhost:5500 |

### Requisitos

- Python 3.10 ou mais novo, Git e Docker Desktop (para o n8n; sem Docker dá para usar `npx n8n`, que precisa de Node.js)
- Uma chave do Google Gemini, criada em https://aistudio.google.com/apikey

### Passo 1: baixar o projeto e configurar

```bash
git clone https://github.com/milenaagostinho/tutor-multiagente.git
cd tutor-multiagente
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```

Abra o `.env` e insira a sua chave do Gemini em `GOOGLE_API_KEY=`. O modelo usado fica em `LLM_MODEL`. O `.env` não vai para o GitHub.

### Passo 2: subir a API (terminal 1)

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0
```

Confira em http://localhost:8000/docs: abra **POST /estudar › Try it out** e envie `{"tema": "Fotossíntese", "nivel": "iniciante", "qtd_perguntas": 3}`. O `--host 0.0.0.0` deixa o n8n rodando no Docker enxergar a API.

### Passo 3: subir o n8n e importar o fluxo (terminal 2)

```bash
docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
```

1. Abra http://localhost:5678 e crie a conta local (só na primeira vez).
2. Importe `n8n/fluxo-tutor.json` (**⋯ › Import from File**). Esse único workflow tem as duas partes: gerar o quiz e enviar o resultado.
3. Configure as credenciais do Telegram e do Google Sheets. O Telegram está explicado logo abaixo e a planilha, na seção 7.
4. **Ative o workflow.** Ele passa a responder em duas URLs:

   | URL | Para quê |
   |---|---|
   | `http://localhost:5678/webhook/estudar` | A tela pede o resumo e o quiz |
   | `http://localhost:5678/webhook/resultado` | A tela envia o resultado do aluno ao terminar o quiz |

### Configurar o Telegram

O projeto usa um bot do Telegram para duas mensagens: um aviso com o resumo, sempre para o mesmo chat (o da equipe), e o resultado do quiz, para o chat do aluno que respondeu.

**1. Criar o bot e pegar o token**

1. No Telegram, procure **@BotFather** e envie `/newbot`.
2. Escolha um nome e um usuário para o bot. O usuário precisa terminar em `bot` (por exemplo, `tutor_estudos_bot`).
3. O BotFather responde com o **token**, parecido com `7123456789:AAH...`. Guarde: ele é a senha do bot e não vai para o GitHub.
4. No n8n, abra qualquer nó do Telegram, em **Credential** escolha **Create new credential**, cole o token em **Access Token** e salve com o nome `Telegram Bot`. Selecione essa mesma credencial nos três nós do Telegram (`Telegram`, `Telegram - Foi bem` e `Telegram - Estudar mais`).

**2. Pegar o Chat ID**

O Chat ID é o número que identifica quem recebe a mensagem. Ele não é o token nem o usuário do bot.

1. Abra o seu bot no Telegram e envie `/start`. Sem isso, o bot não tem permissão para mandar mensagens para você.
2. Descubra o seu Chat ID de um destes jeitos:
   - procure **@userinfobot** no Telegram e envie `/start`: o número ao lado de **Id** é o seu Chat ID; ou
   - abra no navegador `https://api.telegram.org/botSEU_TOKEN/getUpdates` (troque `SEU_TOKEN` pelo token do bot) e procure `"chat":{"id":123456789`. Se aparecer só `"result":[]`, mande outra mensagem para o bot e recarregue a página.

**3. Onde colocar o Chat ID**

| Onde | Para quê |
|---|---|
| No n8n, campo **Chat ID** do nó `Telegram` | Chat fixo que recebe o aviso com o resumo de cada quiz gerado (o da equipe) |
| Na tela do Tutor, campo **Seu Chat ID do Telegram** | Chat do aluno, que recebe o resultado quando termina o quiz |

Cada aluno que quiser receber o resultado precisa enviar `/start` para o bot uma vez e digitar o próprio Chat ID na tela.

### Passo 4: abrir a tela do Tutor (terminal 3)

1. Confira as URLs no começo do `<script>` em `frontend/index.html`:

   ```js
   const WEBHOOK_URL = "http://localhost:5678/webhook/estudar";
   const RESULTADO_URL = "http://localhost:5678/webhook/resultado";
   const META_ACERTO = 70;
   ```

   `WEBHOOK_URL` gera o quiz, `RESULTADO_URL` envia o resultado ao Telegram e `META_ACERTO` é a porcentagem mínima para o aluno ser considerado bem (a mesma usada no nó `Foi bem?` do n8n). Se o n8n estiver em outra porta, troque `5678` nas duas URLs.

2. Sirva a pasta `frontend`:

   ```bash
   cd frontend
   python3 -m http.server 5500
   ```

3. Abra http://localhost:5500 no navegador.

Abra sempre pelo endereço `http://localhost:5500`. Abrir o `index.html` com dois cliques (`file://`) faz o navegador bloquear a chamada ao n8n.

### Como usar a tela

1. Digite um **tema** (por exemplo, "Fotossíntese").
2. Escolha o **nível**: Iniciante, Intermediário ou Avançado.
3. Escolha o **número de perguntas** (de 1 a 10).
4. Para receber o resultado no Telegram, preencha **Seu Chat ID do Telegram**. Antes, envie `/start` para o bot do Tutor (sem isso o bot não pode te mandar mensagens) e descubra o seu ID com o **@userinfobot**. A tela lembra o ID nas próximas vezes.
5. Clique em **Gerar resumo e quiz** e aguarde de 10 a 30 segundos, enquanto os agentes trabalham.
6. Leia o resumo e os tópicos-chave. Depois, clique numa opção de cada pergunta: a tela mostra se você acertou e a explicação.
7. Ao responder a última pergunta, a tela mostra o placar e se você foi bem (70% ou mais) ou se vale estudar mais, e envia esse resultado para o seu Telegram.

Quando o quiz é gerado, o n8n também envia um aviso com o resumo para o chat fixo da equipe e registra a execução no Google Sheets.

Sem Chat ID preenchido, tudo funciona normalmente: só o resultado não é enviado ao Telegram.

Para ver a tela sem o n8n e a API no ar (por exemplo, para tirar prints), abra http://localhost:5500/?demo. Nesse modo, a tela mostra um resultado de exemplo fixo.

### Alternativa: Docker Compose

Sobe a API e o n8n com um comando só, no lugar dos passos 2 e 3:

```bash
docker compose up --build
```

- API: http://localhost:8000/docs · n8n: http://localhost:5678
- Dentro do Compose, a URL do nó HTTP Request pode ser `http://api:8000/estudar`. A `http://host.docker.internal:8000/estudar` do `n8n/fluxo-tutor.json` também funciona, porque o `docker-compose.yml` declara `extra_hosts: host.docker.internal:host-gateway`.

Depois siga o passo 3 a partir do item 1 (importar e ativar o fluxo) e o passo 4 (tela).

### Testes

```bash
pytest -v                               # todos os testes (precisa da chave do Gemini)
pytest tests/test_fluxo_n8n.py -v       # só o fluxo n8n e o Docker, sem chave
```

Os testes de `tests/test_api.py` chamam o Gemini de verdade (cerca de 6 chamadas por rodada) e usam a cota da conta.

### Problemas comuns

| Mensagem na tela | O que fazer |
|---|---|
| "A URL do webhook do n8n ainda não foi configurada" | Faça o item 1 do passo 4 |
| "Não consegui falar com o n8n" | Confira se o n8n está no ar e se o workflow está **ativo**. Se o console (F12) mostrar erro de CORS, confira o Allowed Origins do nó Webhook |
| "A resposta demorou demais" | Confira se a API está rodando no terminal 1 |
| "erro 502" | Um agente respondeu fora do formato JSON. Gere de novo |
| A tela abre, mas nada acontece | Confira se abriu pelo `http://localhost:5500`, e não pelo arquivo com dois cliques |
| "Não consegui enviar ao Telegram" | Confira o Chat ID, se você enviou `/start` para o bot e se o workflow `Tutor de Estudos` está ativo |
| "Preencha o seu Chat ID do Telegram…" | O campo do Chat ID ficou vazio. Preencha e gere um novo quiz |

## 7. Documentação do fluxo n8n

Fluxo entregue: [`n8n/fluxo-tutor.json`](n8n/fluxo-tutor.json). É um único workflow, `Tutor de Estudos`, com **duas entradas** (dois nós Webhook):

```
Entrada 1: gerar o quiz
Tela do Tutor ─► [Webhook /estudar] ─► [HTTP Request: API /estudar] ─► [Respond to Webhook]
                                                                             │
                                                          [IF revisão aprovada?]
                                                            ├─ sim ─► Telegram (chat da equipe) + Google Sheets
                                                            └─ não ─► Google Sheets

Entrada 2: enviar o resultado
Tela (quiz respondido) ─► [Webhook Resultado /resultado] ─► [Foi bem? percentual ≥ 70]
                                                              ├─ sim ─► Telegram - Foi bem ───────┐
                                                              └─ não ─► Telegram - Estudar mais ──┴─► [Respond Resultado]
```

### Como importar e configurar

1. Suba o n8n: `docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n` ou `npx n8n`.
2. No n8n: **⋯ → Import from File** → selecione `n8n/fluxo-tutor.json`.
3. Configure as credenciais (o arquivo exportado leva só o **nome** delas, nunca senhas):
   - **Telegram**: siga a seção **Configurar o Telegram**, na seção 6. A mesma credencial vale para os três nós do Telegram;
   - **Google Sheets**: adicione a credencial e o ID da planilha com as colunas `data`, `tema`, `nivel`, `aprovado`, `tentativas`.
4. Rode os testes (abaixo) e, quando ficarem verdes, ative o workflow (botão **Active** ou **Publish**).

### Nós e configuração

| Nó | Configuração |
|---|---|
| Webhook | HTTP Method: **POST** · Path: `estudar` · Respond: **Using 'Respond to Webhook' Node** · Allowed Origins (CORS): `*` |
| HTTP Request | Method: **POST** · URL: `http://host.docker.internal:8000/estudar` (Docker) ou `http://localhost:8000/estudar` (npx) · Send Body: JSON com `tema`, `nivel` e `qtd_perguntas \|\| 5` · Timeout: **120000 ms** |
| Respond to Webhook | Respond With: **First Incoming Item** — devolve o JSON da API para a tela sem esperar Telegram/Sheets |
| IF | Condição Boolean: `{{ $json.revisao.aprovado }}` **is true** |
| Telegram (saída true) | Send Message com tema, nível e resumo (`{{ $json.tema }}`, `{{ $json.nivel }}`, `{{ $json.resumo }}`) |
| Google Sheets | Append Row com `data`, `tema`, `nivel`, `aprovado`, `tentativas` — ligado nas **duas** saídas do IF, registrando também os reprovados |
| Webhook Resultado | HTTP Method: **POST** · Path: `resultado` · Respond: **Using 'Respond to Webhook' Node** · Allowed Origins (CORS): `*` |
| Foi bem? (IF) | Condição Number: `{{ $json.body.percentual }}` **is greater than or equal to** `70` |
| Telegram - Foi bem | Chat ID: `{{ $json.body.chat_id }}` (o ID que o aluno digitou na tela) · mensagem "Você foi bem!" com o placar, a sugestão de tentar o próximo nível e as perguntas que errou |
| Telegram - Estudar mais | Chat ID: `{{ $json.body.chat_id }}` · mensagem "Vale estudar mais um pouco" com o placar, as perguntas que errou com a resposta certa e o resumo para reler |
| Respond Resultado | Responde `{"enviado": true}` depois do envio, para a tela confirmar que a mensagem saiu |

Na entrada 2, a tela envia: `chat_id`, `tema`, `nivel`, `acertos`, `total`, `percentual`, `desempenho`, `erros_texto` e `resumo`.

### Testar o fluxo

Clique em **Execute workflow** no n8n (o Webhook fica esperando) e, num terminal:

```bash
curl -X POST http://localhost:5678/webhook-test/estudar \
  -H 'Content-Type: application/json' \
  -d '{"tema": "Fotossíntese", "nivel": "iniciante", "qtd_perguntas": 3}'
```

O curl devolve o JSON com resumo e quiz e cada nó fica verde. Com o workflow ativo, a URL usada pela tela é `http://localhost:5678/webhook/estudar` (sem o `-test`).

Para testar a entrada 2, troque `SEU_CHAT_ID` pelo seu Chat ID. Com o workflow ativo, a mensagem chega no seu Telegram:

```bash
curl -X POST http://localhost:5678/webhook/resultado \
  -H 'Content-Type: application/json' \
  -d '{"chat_id": "SEU_CHAT_ID", "tema": "Fotossíntese", "nivel": "iniciante", "acertos": 1, "total": 3, "percentual": 33, "erros_texto": "• Onde ocorre a fotossíntese?", "resumo": "..."}'
```

### Solução de problemas

| Problema | O que fazer |
|---|---|
| HTTP Request: `ECONNREFUSED` | API não está rodando, falta o `--host 0.0.0.0` ou a URL está errada para o seu jeito de rodar o n8n |
| HTTP Request: erro 502 | O Gemini respondeu fora do formato JSON. Tente de novo ou ajuste o prompt do agente |
| HTTP Request: timeout | Aumente o Timeout nas Options do nó |
| Tela com erro de CORS | Confira o Allowed Origins nos dois Webhooks (`*`) e o CORS da API |
| Telegram: "chat not found" | O aluno não enviou `/start` para o bot, ou o Chat ID está errado |
| Telegram: "Unauthorized" | Token do bot errado na credencial `Telegram Bot` |

### Prints

Os 4 tipos de print exigidos pelo desafio ficam documentados em [`docs/prints/`](docs/prints/README.md).
