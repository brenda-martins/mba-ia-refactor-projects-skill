"""Persistência e consultas agregadas do agregado Pedido."""

from .base import LIMIARES_DESCONTO, item_para_dict, pedido_para_dict


PEDIDOS_QUERY = """
SELECT pe.id, pe.usuario_id, pe.status, pe.total, pe.criado_em,
       ip.produto_id AS item_produto_id,
       ip.quantidade AS item_quantidade,
       ip.preco_unitario AS item_preco_unitario,
       pr.nome AS produto_nome
FROM pedidos pe
LEFT JOIN itens_pedido ip ON ip.pedido_id = pe.id
LEFT JOIN produtos pr ON pr.id = ip.produto_id
"""


class ProdutoNaoEncontrado(Exception):
    pass


class EstoqueInsuficiente(Exception):
    pass


class PedidoRepository:
    def __init__(self, db):
        self._db = db

    def criar(self, usuario_id, itens):
        connection = self._db.get_connection()
        connection.execute("BEGIN")
        try:
            total = 0.0
            produtos = []
            for item in itens:
                row = connection.execute(
                    "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?",
                    (item["produto_id"],),
                ).fetchone()
                if row is None:
                    raise ProdutoNaoEncontrado(f"Produto {item['produto_id']} não encontrado")
                if row["estoque"] < item["quantidade"]:
                    raise EstoqueInsuficiente(f"Estoque insuficiente para {row['nome']}")
                total += row["preco"] * item["quantidade"]
                produtos.append((row, item))

            cursor = connection.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
                (usuario_id, total),
            )
            pedido_id = cursor.lastrowid

            for produto, item in produtos:
                connection.execute(
                    """INSERT INTO itens_pedido
                       (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)""",
                    (pedido_id, produto["id"], item["quantidade"], produto["preco"]),
                )
                connection.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                    (item["quantidade"], produto["id"]),
                )
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        return {"pedido_id": pedido_id, "total": round(total, 2)}

    def _listar(self, where="", parametros=()):
        connection = self._db.get_connection()
        rows = connection.execute(PEDIDOS_QUERY + where + " ORDER BY pe.id, ip.id", parametros).fetchall()
        pedidos = {}
        for row in rows:
            pedido = pedidos.setdefault(row["id"], pedido_para_dict(row))
            if row["item_produto_id"] is not None:
                pedido["itens"].append(item_para_dict(row))
        return list(pedidos.values())

    def listar_todos(self):
        return self._listar()

    def listar_por_usuario(self, usuario_id):
        return self._listar(" WHERE pe.usuario_id = ?", (usuario_id,))

    def atualizar_status(self, pedido_id, status):
        connection = self._db.get_connection()
        connection.execute("UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id))
        connection.commit()

    def relatorio_vendas(self):
        connection = self._db.get_connection()
        row = connection.execute(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COALESCE(SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END), 0) AS pendentes,
                   COALESCE(SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END), 0) AS aprovados,
                   COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END), 0) AS cancelados
            FROM pedidos
            """
        ).fetchone()

        total_pedidos = row["total_pedidos"]
        faturamento = row["faturamento"]
        desconto = next(
            (faturamento * taxa for limite, taxa in LIMIARES_DESCONTO if faturamento > limite),
            0.0,
        )
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": row["pendentes"],
            "pedidos_aprovados": row["aprovados"],
            "pedidos_cancelados": row["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos else 0,
        }
