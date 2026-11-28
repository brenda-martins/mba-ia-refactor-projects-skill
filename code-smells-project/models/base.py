"""Constantes de domínio e funções puras de mapeamento de linhas."""

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
STATUS_VALIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")
LIMIARES_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))


def produto_para_dict(row):
    return {
        "id": row["id"],
        "nome": row["nome"],
        "descricao": row["descricao"],
        "preco": row["preco"],
        "estoque": row["estoque"],
        "categoria": row["categoria"],
        "ativo": row["ativo"],
        "criado_em": row["criado_em"],
    }


def usuario_para_dict(row, incluir_hash=False):
    dados = {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }
    if incluir_hash:
        dados["senha_hash"] = row["senha_hash"]
    return dados


def pedido_para_dict(row):
    return {
        "id": row["id"],
        "usuario_id": row["usuario_id"],
        "status": row["status"],
        "total": row["total"],
        "criado_em": row["criado_em"],
        "itens": [],
    }


def item_para_dict(row):
    return {
        "produto_id": row["item_produto_id"],
        "produto_nome": row["produto_nome"] or "Desconhecido",
        "quantidade": row["item_quantidade"],
        "preco_unitario": row["item_preco_unitario"],
    }
