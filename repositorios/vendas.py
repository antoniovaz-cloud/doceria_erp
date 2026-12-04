"""SQL de vendas."""
from core.db import df, leitura

def inserir_venda(cur, cliente_id, total, forma, usuario, quando=None):
    cur.execute("insert into venda(cliente_id,total,forma_pgto,usuario,data) values(%s,%s,%s,%s,coalesce(%s, now())) returning id",
                (cliente_id, total, forma, usuario, quando))
    return cur.fetchone()["id"]

def inserir_item(cur, venda_id, item_id, qtd, preco_unit):
    cur.execute("insert into item_venda values(%s,%s,%s,%s)", (venda_id, item_id, qtd, preco_unit))

@leitura
def listar(limite=100):
    return df("select v.id, v.data, coalesce(c.nome,'Balcão') cliente, v.forma_pgto, v.total, v.usuario "
              "from venda v left join cliente c on c.id=v.cliente_id order by v.id desc limit %s", (limite,))

@leitura
def resumo_hoje():
    """Quantidade e total vendidos hoje (fuso de Recife)."""
    d = df("select count(*) n, coalesce(sum(total),0) total from venda "
           "where (data at time zone 'America/Recife')::date = (now() at time zone 'America/Recife')::date")
    return {"n": int(d.n[0]), "total": float(d.total[0])}
