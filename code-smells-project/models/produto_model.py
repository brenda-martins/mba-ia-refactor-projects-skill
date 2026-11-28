"""Persistência do agregado Produto (sem regras HTTP)."""

from .base import produto_para_dict


PRODUTO_COLUMNS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


class ProdutoRepository:
    def __init__(self, db):
        self._db = db

    def listar_todos(self):
        connection = self._db.get_connection()
        rows = connection.execute(f"SELECT {PRODUTO_COLUMNS} FROM produtos ORDER BY id").fetchall()
        return [produto_para_dict(row) for row in rows]

    def buscar_por_id(self, produto_id):
        connection = self._db.get_connection()
        row = connection.execute(
            f"SELECT {PRODUTO_COLUMNS} FROM produtos WHERE id = ?", (produto_id,)
        ).fetchone()
        return produto_para_dict(row) if row else None

    def criar(self, produto):
        connection = self._db.get_connection()
        cursor = connection.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (produto["nome"], produto["descricao"], produto["preco"], produto["estoque"], produto["categoria"]),
        )
        connection.commit()
        return cursor.lastrowid

    def atualizar(self, produto_id, produto):
        connection = self._db.get_connection()
        connection.execute(
            """UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ?
               WHERE id = ?""",
            (
                produto["nome"],
                produto["descricao"],
                produto["preco"],
                produto["estoque"],
                produto["categoria"],
                produto_id,
            ),
        )
        connection.commit()

    def deletar(self, produto_id):
        connection = self._db.get_connection()
        connection.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
        connection.commit()

    def buscar(self, termo="", categoria=None, preco_min=None, preco_max=None):
        condicoes = []
        parametros = []
        if termo:
            condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros.extend([f"%{termo}%", f"%{termo}%"])
        if categoria:
            condicoes.append("categoria = ?")
            parametros.append(categoria)
        if preco_min is not None:
            condicoes.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max is not None:
            condicoes.append("preco <= ?")
            parametros.append(preco_max)

        where = " WHERE " + " AND ".join(condicoes) if condicoes else ""
        connection = self._db.get_connection()
        rows = connection.execute(
            f"SELECT {PRODUTO_COLUMNS} FROM produtos{where} ORDER BY id", parametros
        ).fetchall()
        return [produto_para_dict(row) for row in rows]
