import json
# (futuramente aqui entrarão os imports do redis e dos seus senders)

def formatar_tempo(segundos: int) -> str:
    """Deixa o tempo mais amigável (ex: 130s -> 2m 10s)"""
    if segundos < 60:
        return f"{segundos} segundos"
    minutos, segs = divmod(segundos, 60)
    return f"{minutos}m {segs}s"

def montar_mensagem(status: str, url: str, causa: str, duracao_segundos: int = 0) -> str:
    if status == "critical":
        return (
            f"🚨 ALERTA CRÍTICO: Seu site {url} está FORA DO AR!\n"
            f"Motivo identificado: {causa}\n"
            f"Nossa equipe já registrou o incidente e seguimos monitorando."
        )

    elif status == "warning":
        return (
            f"⚠️ AVISO DE SOBRECARGA: O site {url} está respondendo com lentidão.\n"
            f"Detalhes: {causa}\n"
            f"Fique atento para evitar que o servidor caia."
        )

    elif status == "up":
        tempo_formatado = formatar_tempo(duracao_segundos)
        return (
            f"✅ TUDO NORMALIZADO: O site {url} voltou a operar normalmente!\n"
            f"Tempo total de instabilidade: {tempo_formatado}."
        )

    return f"ℹ️ Atualização no site {url}: status {status}."

# =====================================================================
# LOOP PRINCIPAL DO WORKER (Será implementado na Semana 4)
# =====================================================================
def iniciar_worker():
    print("Worker de notificações aguardando eventos do Redis...")
    # Na Semana 4, quando o Go publicar um evento no Redis, faremos algo assim:
    # evento = json.loads(mensagem_redis)
    # texto = montar_mensagem(
    #     status=evento["status"],
    #     url=evento["url"],
    #     causa=evento["causa"],
    #     duracao_segundos=evento.get("duracao_segundos", 0)
    # )
    # enviar_para_canais(evento["organization_id"], texto)

if __name__ == "__main__":
    iniciar_worker()
# Worker de notificacoes assincronas
