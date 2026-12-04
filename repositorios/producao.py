"""SQL de produção e fichas técnicas."""
from core.db import df, leitura

def ficha(cur, produto_id):
    cur.execute("select r.insumo_id, r.qtd, i.nome, i.custo_medio from receita r "
                "join item i on i.id=r.insumo_id where r.produto_id=%s", (produto_id,))
    return cur.fetchall()

def inserir(cur, produto_id, qtd, custo_total, usuario, quando=None):
    cur.execute("insert into producao(produto_id,qtd,custo_total,usuario,data) values(%s,%s,%s,%s,coalesce(%s, now())) returning id",
                (produto_id, qtd, custo_total, usuario, quando))
    return cur.fetchone()["id"]

@leitura
def necessidade(produto_id, qtd):
    return df("select i.nome insumo, r.qtd*%s necessario, s.saldo disponivel from receita r "
              "join item i on i.id=r.insumo_id join v_saldo s on s.id=i.id where r.produto_id=%s",
              (qtd, produto_id))

@leitura
def listar(limite=100):
    return df("select p.id, p.data, i.nome produto, p.qtd, p.custo_total, p.usuario from producao p "
              "join item i on i.id=p.produto_id order by p.id desc limit %s", (limite,))
