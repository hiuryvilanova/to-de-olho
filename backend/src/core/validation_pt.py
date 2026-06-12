"""Tradução de erros de validação para português."""

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_MENSAGENS: dict[str, str] = {
    "missing": "Campo obrigatório",
    "string_too_short": "Texto muito curto",
    "string_too_long": "Texto muito longo",
    "value_error": "Valor inválido",
    "type_error": "Tipo de dado inválido",
}


def _traduzir_erro(err: dict) -> str:
    tipo = err.get("type", "")
    if tipo == "string_too_short":
        ctx = err.get("ctx") or {}
        min_len = ctx.get("min_length")
        if min_len:
            return f"Deve ter pelo menos {min_len} caracteres"
        return "Texto muito curto"
    if tipo == "value_error.email" or "email" in tipo:
        return "Informe um e-mail válido"
    if tipo == "missing":
        loc = err.get("loc", [])
        campo = loc[-1] if loc else "campo"
        return f"O campo '{campo}' é obrigatório"
    return _MENSAGENS.get(tipo.split(".")[0], "Dados inválidos")


async def validation_exception_handler(_request, exc: RequestValidationError):
    erros = []
    for err in exc.errors():
        erros.append({"campo": ".".join(str(x) for x in err.get("loc", [])), "mensagem": _traduzir_erro(err)})
    return JSONResponse(status_code=422, content={"detail": "Verifique os dados enviados", "erros": erros})
