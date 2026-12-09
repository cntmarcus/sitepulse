import os
import json
import smtplib
from email.message import EmailMessage
import redis
import psycopg2
import requests
from dotenv import load_dotenv

load_dotenv(dotenv_path="../.env")

CANAL_REDIS = "sitepulse:alerts"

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

def conectar_postgres():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.getenv("POSTGRES_USER", "sitepulse_admin"),
        password=os.getenv("POSTGRES_PASSWORD", "03032009"),
        dbname=os.getenv("POSTGRES_DB", "sitepulse_db"),
    )

def buscar_canais_ativos(organization_id: int):
    conn = conectar_postgres()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT type, target
                FROM notification_channels
                WHERE organization_id = %s AND is_active = TRUE
                """,
                (organization_id,),
            )
            return cur.fetchall()
    finally:
        conn.close()

def enviar_discord_ou_webhook(url_destino: str, texto: str):
    resp = requests.post(url_destino, json={"content": texto}, timeout=10)
    resp.raise_for_status()

def enviar_email(email_destino: str, texto: str):
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASSWORD")
    if not smtp_user or not smtp_pass:
        print(f"   ⚠️ [E-mail] SMTP_USER/SMTP_PASSWORD não configurados no .env. Simulando envio para {email_destino}")
        return

    msg = EmailMessage()
    msg["Subject"] = "SitePulse - Alerta de Monitoramento"
    msg["From"] = smtp_user
    msg["To"] = email_destino
    msg.set_content(texto)

    servidor = "smtp." + "gmail.com"
    with smtplib.SMTP_SSL(servidor, 465) as server:
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)

def processar_notificacoes(organization_id: int, texto: str):
    canais = buscar_canais_ativos(organization_id)

    if not canais:
        print(f"   ℹ️ Organização {organization_id} não possui canais de alerta ativos cadastrados.")
        return

    for tipo, destino in canais:
        try:
            if tipo in ("discord", "webhook"):
                enviar_discord_ou_webhook(destino, texto)
                print(f"   ✅ Notificação enviada via {tipo.upper()} para {destino}")
            elif tipo == "email":
                enviar_email(destino, texto)
                print(f"   ✅ Notificação processada via E-MAIL para {destino}")
            else:
                print(f"   ⚠️ Canal '{tipo}' ainda não implementado (Destino: {destino})")
        except Exception as erro:
            print(f"   ❌ Falha ao enviar para {tipo} ({destino}): {erro}")

def iniciar_worker():
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))

    rdb = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
    pubsub = rdb.pubsub()
    pubsub.subscribe(CANAL_REDIS)

    print(f"✅ [Python Worker] Conectado ao Redis e escutando o canal '{CANAL_REDIS}'...")

    for mensagem in pubsub.listen():
        if mensagem["type"] != "message":
            continue

        try:
            evento = json.loads(mensagem["data"])
            print(f"\n📩 Evento recebido do Go: {evento}")

            texto = montar_mensagem(
                status=evento["status"],
                url=evento["url"],
                causa=evento["causa"],
                duracao_segundos=evento.get("duracao_segundos", 0),
            )
            print(f"📝 Mensagem gerada:\n{texto}")

            processar_notificacoes(evento["organization_id"], texto)

        except Exception as e:
            print(f"❌ Erro ao processar mensagem do Redis: {e}")

if __name__ == "__main__":
    iniciar_worker()
