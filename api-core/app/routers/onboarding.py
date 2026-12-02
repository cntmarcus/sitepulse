from pathlib import Path
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import httpx

from app.core.database import get_db
from app.core.security import gerar_hash_senha
from app.models.models import Organization, User, Monitor, NotificationChannel

router = APIRouter()

# Aponta exatamente para api-core/app/templates independente de onde o uvicorn rodar
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@router.get("/api/buscar-cnpj", response_class=HTMLResponse)
async def buscar_cnpj(cnpj: str = ""):
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))

    if len(cnpj_limpo) != 14:
        return """
        <label>Razão Social (preenchimento automático)
          <input type="text" name="company_name" placeholder="Digite os 14 números..." readonly required>
        </label>
        """

    # User-Agent simples (APIs bloqueiam 'Mozilla/5.0' sem cookies de navegador)
    headers = {"User-Agent": "curl/8.5.0", "Accept": "application/json"}
    nome = ""

    async with httpx.AsyncClient(timeout=8.0, headers=headers, follow_redirects=True) as client:
        # 1. Tenta BrasilAPI
        try:
            resp = await client.get(f"https://brasilapi.com.br{cnpj_limpo}")
            print("BrasilAPI:", resp.status_code)
            if resp.status_code == 200:
                nome = resp.json().get("razao_social", "")
        except Exception as e:
            print("Erro BrasilAPI:", repr(e))

        # 2. Fallback: Minha Receita (API aberta sem Cloudflare agressivo)
        if not nome:
            try:
                resp2 = await client.get(f"https://minhareceita.org{cnpj_limpo}")
                print("MinhaReceita:", resp2.status_code)
                if resp2.status_code == 200:
                    nome = resp2.json().get("razao_social", "")
            except Exception as e:
                print("Erro MinhaReceita:", repr(e))

        # 3. Fallback: Pública CNPJ.ws
        if not nome:
            try:
                resp3 = await client.get(f"https://cnpj.ws{cnpj_limpo}")
                print("CNPJ.ws:", resp3.status_code)
                if resp3.status_code == 200:
                    nome = resp3.json().get("razao_social", "")
            except Exception as e:
                print("Erro CNPJ.ws:", repr(e))

    if nome:
        return f"""
        <label>Razão Social (Validada na Receita ✅)
          <input type="text" name="company_name" value="{nome}" readonly required>
        </label>
        """

    return """
    <label>Razão Social (Consulta automática indisponível — digite manualmente)
      <input type="text" name="company_name" placeholder="Digite o nome da empresa..." required>
    </label>
    """

@router.post("/cadastrar", response_class=HTMLResponse)
def cadastrar(
    cnpj: str = Form(...),
    company_name: str = Form(...),
    user_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    url: str = Form(...),
    channel_type: str = Form(...),
    channel_target: str = Form(...),
    db: Session = Depends(get_db),
):
    cnpj_limpo = "".join(filter(str.isdigit, cnpj))

    try:
        # 1. Cria a Organização
        nova_org = Organization(cnpj=cnpj_limpo, name=company_name)
        db.add(nova_org)
        db.flush()  # Gera o nova_org.id sem fechar a transação ainda

        # 2. Cria o Usuário
        novo_user = User(
            organization_id=nova_org.id,
            name=user_name,
            email=email,
            password_hash=gerar_hash_senha(password),
        )
        db.add(novo_user)

        # 3. Cria o Monitor
        novo_monitor = Monitor(
            organization_id=nova_org.id,
            url=url,
        )
        db.add(novo_monitor)

        # 4. Cria o Canal de Notificação
        novo_canal = NotificationChannel(
            organization_id=nova_org.id,
            type=channel_type,
            target=channel_target,
        )
        db.add(novo_canal)

        # Salva tudo de uma vez no PostgreSQL
        db.commit()

        return f"""
        <main style="max-width: 550px; margin: 40px auto; font-family: sans-serif;">
          <h2>✅ Monitoramento Ativado!</h2>
          <p>A empresa <strong>{company_name}</strong> foi cadastrada com sucesso.</p>
          <p>O motor em Go já vai começar a monitorar <strong>{url}</strong>.</p>
          <a href="/">Voltar</a>
        </main>
        """

    except IntegrityError:
        db.rollback()
        return """
        <main style="max-width: 550px; margin: 40px auto; font-family: sans-serif;">
          <h2>❌ Erro no Cadastro</h2>
          <p>Este <strong>CNPJ</strong> ou <strong>E-mail</strong> já está cadastrado no sistema.</p>
          <a href="/">Tentar novamente</a>
        </main>
        """
