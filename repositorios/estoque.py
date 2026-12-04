"""SQL do estoque: livro-razão (mov_estoque), saldos e custo médio."""
from core.db import df, leitura

def saldo(cur, item_id):
    cur.execute("select coalesce(sum(case when tipo='entrada' then qtd else -qtd end),0) s "
                "from mov_estoque where item_id=%s", (item_id,))
    return cur.fetchone()["s"]

def lancar(cur, item_id, tipo, qtd, origem, origem_id, usuario, quando=None):
    """quando=None usa a data/hora atual do banco; informe um datetime para registrar operação retroativa."""
    cur.execute("insert into mov_estoque(item_id,tipo,qtd,origem,origem_id,usuario,data) "
                "values(%s,%s,%s,%s,%s,%s,coalesce(%s, now()))",
                (item_id, tipo, qtd, origem, origem_id, usuario, quando))

def custo_medio(cur, item_id):
    cur.execute("select custo_medio from item where id=%s for update", (item_id,))
    return cur.fetchone()["custo_medio"]

def definir_custo_medio(cur, item_id, valor):
    cur.execute("update item set custo_medio=%s where id=%s", (valor, item_id))

@leitura
def saldos():
    return df("select id, nome, tipo, unidade, saldo, estoque_minimo, custo_medio, saldo<estoque_minimo as abaixo_minimo "
              "from v_saldo order by tipo, nome")

@leitura
def produtos_disponiveis():
    return df("select id, nome, preco_venda, saldo from v_saldo where tipo='produto' and saldo>0 order by nome")

@leitura
def movimentacoes(limite=200):
    return df("select m.id, m.data, i.nome item, m.tipo, m.qtd, m.origem, m.origem_id, m.usuario "
              "from mov_estoque m join item i on i.id=m.item_id order by m.id desc limit %s", (limite,))

@leitura
def abaixo_do_minimo():
    return df("select nome, tipo, unidade, saldo, estoque_minimo from v_saldo "
              "where saldo < estoque_minimo order by nome")
