"""Agente Orquestrador (principal).

Recebe o pedido, chama os especialistas na ordem certa, passa o resultado
de um para o outro e monta a resposta final no formato do contrato JSON.
"""
import logging

from app.agents.criador_quiz import criar_quiz
from app.agents.resumidor import resumir
from app.agents.revisor import revisar
from app.schemas import PedidoEstudo, RespostaEstudo

log = logging.getLogger("orquestrador")

MAX_TENTATIVAS = 3  # 1 tentativa normal + até 2 refações pedidas pelo Revisor


def orquestrar(pedido: PedidoEstudo) -> RespostaEstudo:
    # 1) Resumidor recebe tema + nível
    log.info("Resumidor: gerando resumo de '%s' (%s)", pedido.tema, pedido.nivel)
    saida_resumo = resumir(pedido.tema, pedido.nivel)
    resumo = saida_resumo["resumo"]

    observacoes: list[str] = []
    for tentativa in range(1, MAX_TENTATIVAS + 1):
        # 2) Criador de Quiz recebe O RESUMO (comunicação entre agentes)
        log.info("Criador de Quiz: tentativa %d", tentativa)
        quiz = criar_quiz(pedido.tema, resumo, pedido.nivel, pedido.qtd_perguntas, observacoes)["quiz"]

        # 3) Revisor recebe resumo + quiz
        revisao = revisar(resumo, quiz)
        observacoes = revisao.get("observacoes", [])
        log.info("Revisor: aprovado=%s", revisao.get("aprovado"))

        if revisao.get("aprovado"):
            break
        # reprovado: volta ao passo 2 levando as observações

    return RespostaEstudo(
        tema=pedido.tema,
        nivel=pedido.nivel,
        resumo=resumo,
        topicos_chave=saida_resumo.get("topicos_chave", []),
        quiz=quiz,
        revisao={"aprovado": bool(revisao.get("aprovado")), "tentativas": tentativa, "observacoes": observacoes},
    )
