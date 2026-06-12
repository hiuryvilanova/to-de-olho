"""
Radar Reputacional — Auth Router
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.cookies import clear_auth_cookie, set_auth_cookie
from src.auth.models import Usuario
from src.auth.password_reset_service import request_password_reset, reset_password_with_token
from src.auth.rate_limit import auth_rate_limiter
from src.auth.schemas import (
    EsqueciSenhaRequest,
    EsqueciSenhaResponse,
    LoginRequest,
    RedefinirSenhaRequest,
    RegistroRequest,
    TokenResponse,
    UsuarioResponse,
    UsuarioUpdate,
)
from src.auth.service import authenticate_user, create_user, generate_token, get_user_by_email, update_password
from src.core.config import get_settings
from src.core.csrf import generate_csrf_token, set_csrf_cookie
from src.core.database import get_db
from src.core.dependencies import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Autenticação"])
settings = get_settings()


def _token_response(response: Response, user: Usuario) -> TokenResponse:
    token = generate_token(user)
    set_auth_cookie(response, token)
    return TokenResponse(
        access_token="" if settings.is_production else token,
        usuario=UsuarioResponse.model_validate(user),
    )


@router.get("/csrf")
async def obter_csrf(request: Request, response: Response):
    """Retorna e renova cookie CSRF (double-submit)."""
    token = request.cookies.get(settings.csrf_cookie_name) or generate_csrf_token()
    set_csrf_cookie(response, token)
    return {"csrf_token": token}


@router.post("/esqueci-senha", response_model=EsqueciSenhaResponse)
async def esqueci_senha(
    data: EsqueciSenhaRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    if not auth_rate_limiter.check(f"reset:{ip}", 5, 300):
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde.")

    dev_token = await request_password_reset(db, data.email)
    return EsqueciSenhaResponse(
        message="Se o e-mail existir, enviamos instruções de recuperação.",
        dev_token=dev_token,
    )


@router.post("/redefinir-senha")
async def redefinir_senha(data: RedefinirSenhaRequest, db: AsyncSession = Depends(get_db)):
    ok = await reset_password_with_token(db, data.token, data.senha_nova)
    if not ok:
        raise HTTPException(status_code=400, detail="Código inválido ou expirado")
    return {"message": "Senha redefinida com sucesso"}


@router.post("/registro", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def registro(
    data: RegistroRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    if not settings.allow_public_registration:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registro público desabilitado. Contate o administrador.",
        )
    ip = request.client.host if request.client else "unknown"
    allowed = auth_rate_limiter.check(
        key=f"registro:{ip}",
        max_attempts=settings.auth_rate_limit_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de registro. Tente novamente em instantes.",
        )
    existing = await get_user_by_email(db, data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="E-mail já cadastrado",
        )

    user = await create_user(db, data.nome, data.email, data.senha)
    return _token_response(response, user)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    allowed = auth_rate_limiter.check(
        key=f"login:{ip}",
        max_attempts=settings.auth_rate_limit_attempts,
        window_seconds=settings.auth_rate_limit_window_seconds,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente novamente em instantes.",
        )

    user = await authenticate_user(db, data.email, data.senha)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
        )

    return _token_response(response, user)


@router.post("/logout")
async def logout(response: Response):
    clear_auth_cookie(response)
    return {"message": "Sessão encerrada"}


@router.get("/me", response_model=UsuarioResponse)
async def get_me(user: Usuario = Depends(get_current_user)):
    return UsuarioResponse.model_validate(user)


@router.put("/me", response_model=UsuarioResponse)
async def update_me(
    data: UsuarioUpdate,
    user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if data.nome is not None:
        user.nome = data.nome
    if data.email is not None:
        existing = await get_user_by_email(db, data.email)
        if existing and existing.id != user.id:
            raise HTTPException(status_code=409, detail="E-mail já em uso")
        user.email = data.email
    if data.senha_nova:
        if not data.senha_atual:
            raise HTTPException(status_code=400, detail="Informe a senha atual")
        if not update_password(user, data.senha_atual, data.senha_nova):
            raise HTTPException(status_code=400, detail="Senha atual incorreta")

    await db.flush()
    await db.refresh(user)
    return UsuarioResponse.model_validate(user)
