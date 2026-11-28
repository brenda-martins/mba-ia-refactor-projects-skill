"""Validação de borda, compartilhada por criação e atualização."""

from middlewares.error_handler import ApiError
from models.base import CATEGORIAS_VALIDAS


def _inteiro(value, campo):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ApiError(f"{campo} deve ser um número inteiro", 400)


def validar_produto(payload, parcial=False):
    if not isinstance(payload, dict):
        raise ApiError("Dados inválidos", 400)

    erros = []
    campos = ("nome", "preco", "estoque") if not parcial else tuple(
        campo for campo in ("nome", "preco", "estoque") if campo in payload
    )
    for campo in campos:
        if campo not in payload:
            erros.append(f"{campo.capitalize()} é obrigatório")

    if "nome" in payload:
        nome = payload["nome"]
        if not isinstance(nome, str) or not 2 <= len(nome) <= 200:
            erros.append("Nome deve ter entre 2 e 200 caracteres")
    if "preco" in payload:
        try:
            if float(payload["preco"]) < 0:
                erros.append("Preço não pode ser negativo")
        except (TypeError, ValueError):
            erros.append("Preço inválido")
    if "estoque" in payload:
        if _inteiro(payload["estoque"], "Estoque") < 0:
            erros.append("Estoque não pode ser negativo")
    if "categoria" in payload and payload["categoria"] not in CATEGORIAS_VALIDAS:
        erros.append("Categoria inválida. Válidas: " + ", ".join(CATEGORIAS_VALIDAS))

    if erros:
        raise ApiError("; ".join(erros), 400)

    return {
        "nome": payload.get("nome", ""),
        "descricao": payload.get("descricao", ""),
        "preco": float(payload["preco"]) if "preco" in payload else None,
        "estoque": _inteiro(payload["estoque"], "Estoque") if "estoque" in payload else None,
        "categoria": payload.get("categoria", "geral"),
    }


def validar_usuario(payload):
    if not isinstance(payload, dict):
        raise ApiError("Dados inválidos", 400)
    nome = payload.get("nome")
    email = payload.get("email")
    senha = payload.get("senha")
    if not nome or not email or not senha:
        raise ApiError("Nome, email e senha são obrigatórios", 400)
    if "@" not in email:
        raise ApiError("Email inválido", 400)
    return {"nome": nome, "email": email, "senha": senha}


def validar_itens_pedido(payload):
    if not isinstance(payload, dict):
        raise ApiError("Dados inválidos", 400)
    usuario_id = payload.get("usuario_id")
    itens = payload.get("itens")
    if not usuario_id:
        raise ApiError("Usuario ID é obrigatório", 400)
    if not isinstance(itens, list) or not itens:
        raise ApiError("Pedido deve ter pelo menos 1 item", 400)

    itens_validados = []
    for item in itens:
        if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
            raise ApiError("Cada item precisa de produto_id e quantidade", 400)
        quantidade = _inteiro(item["quantidade"], "Quantidade")
        if quantidade <= 0:
            raise ApiError("Quantidade deve ser maior que zero", 400)
        itens_validados.append({
            "produto_id": _inteiro(item["produto_id"], "Produto ID"),
            "quantidade": quantidade,
        })
    return _inteiro(usuario_id, "Usuario ID"), itens_validados
