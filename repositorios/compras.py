"""SQL de compras."""
from core.db import df, leitura

def inserir_compra(cur, fornecedor_id, total, usuario, quando=None):
    cur.execute("insert into compra(fornecedor_id,total,usuario,data) values(%s,%s,%s,coalesce(%s, now())) returning id",
                (fornecedor_id, total, usuario, quando))
    return cur.fetchone()["id"]

def inserir_item(cur, compra_id, item_id, qtd, custo_unit):
    cur.execute("insert into item_compra values(%s,%s,%s,%s)", (compra_id, item_id, qtd, custo_unit))

@leitura
def listar(limite=100):
    return df("select c.id, c.data, f.nome fornecedor, c.total, c.usuario from compra c "
              "join fornecedor f on f.id=c.fornecedor_id order by c.id desc limit %s", (limite,))
