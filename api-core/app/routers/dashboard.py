from pathlib import Path
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verificar_senha, criar_token_acesso, decodificar_token
from app.models.models import Organization, User, Monitor, NotificationChannel

router = APIRouter()
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def get_usuario_logado(request: Request, db: Session) -> User | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    dados = decodificar_token(token)
    if not dados:
        return None
    return db.query(User).filter(User.id == int(dados["sub"])).first()


@router.get("/login", response_class=HTMLResponse)
def tela_login(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@router.post("/login")
def fazer_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verificar_senha(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"erro": "E-mail ou senha inválidos."},
        )

    token = criar_token_acesso(user_id=user.id, organization_id=user.organization_id)
    resposta = RedirectResponse(url="/dashboard", status_code=303)
    resposta.set_cookie(key="access_token", value=token, httponly=True)
    return resposta


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_usuario_logado(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    org = db.query(Organization).filter(Organization.id == user.organization_id).first()
    monitor = db.query(Monitor).filter(Monitor.organization_id == user.organization_id).first()
    canal = db.query(NotificationChannel).filter(NotificationChannel.organization_id == user.organization_id).first()

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={"user": user, "org": org, "monitor": monitor, "canal": canal},
    )


@router.post("/monitor/atualizar")
def atualizar_monitor(
    request: Request,
    url: str = Form(...),
    warning_latency_ms: int = Form(...),
    db: Session = Depends(get_db),
):
    user = get_usuario_logado(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    monitor = db.query(Monitor).filter(Monitor.organization_id == user.organization_id).first()
    if monitor:
        monitor.url = url
        monitor.warning_latency_ms = max(1500, warning_latency_ms)  # Nunca permite menos que 1.5s
        db.commit()

    return RedirectResponse(url="/dashboard", status_code=303)


@router.post("/monitor/toggle")
def alternar_monitor(request: Request, db: Session = Depends(get_db)):
    user = get_usuario_logado(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    monitor = db.query(Monitor).filter(Monitor.organization_id == user.organization_id).first()
    if monitor:
        monitor.is_active = not monitor.is_active
        db.commit()

    return RedirectResponse(url="/dashboard", status_code=303)


@router.get("/logout")
def logout():
    resposta = RedirectResponse(url="/login", status_code=303)
    resposta.delete_cookie("access_token")
    return resposta
@router.post("/canal/atualizar")
def atualizar_canal(
      request: Request,
      channel_type: str = Form(...),
      channel_target: str = Form(...),
      db: Session = Depends(get_db),
 ):
    user = get_usuario_logado(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
 
    canal = db.query(NotificationChannel).filter(NotificationChannel.organization_id == user.organization_id).first()
    if canal:
        canal.type = channel_type
        canal.target = channel_target
        db.commit()
 
    return RedirectResponse(url="/dashboard", status_code=303)
 