"""SQL dos cadastros (cliente, fornecedor, item) e das receitas. Nomes de tabela/coluna em lista branca."""
from core.db import df, tx, leitura

CAMPOS = {"cliente": ["nome", "telefone", "email"],
          "fornecedor": ["nome", "contato"],
          "item": ["nome", "tipo", "unidade", "preco_venda", "estoque_minimo"]}

def _checar(tabela, valores=None):
    if tabela not in CAMPOS: raise ValueError("Tabela inválida.")
    if valores is not None and not set(valores) <= set(CAMPOS[tabela]): raise ValueError("Campo inválido.")

@leitura
def listar(tabela):
    _checar(tabela); return df(f"select * from {tabela} order by id")

@leitura
def nomes(tabela):
    _checar(tabela); return df(f"select id, nome from {tabela} order by nome")

@leitura
def itens_por_tipo(tipo):
    return df("select id, nome, unidade, preco_venda from item where tipo=%s order by nome", (tipo,))

def inserir(tabela, v):
    _checar(tabela, v)
    with tx() as cur:
        cur.execute(f"insert into {tabela}({','.join(v)}) values({','.join(['%s'] * len(v))})", list(v.values()))

def atualizar(tabela, id_, v):
    _checar(tabela, v)
    with tx() as cur:
        cur.execute(f"update {tabela} set {','.join(c + '=%s' for c in v)} where id=%s", list(v.values()) + [id_])

def remover(tabela, id_):
    _checar(tabela)
    with tx() as cur: cur.execute(f"delete from {tabela} where id=%s", (id_,))

@leitura
def receita_listar(produto_id):
    return df("select i.nome insumo, r.qtd, i.unidade from receita r join item i on i.id=r.insumo_id "
              "where r.produto_id=%s order by i.nome", (produto_id,))

def receita_salvar(produto_id, insumo_id, qtd):
    with tx() as cur:
        cur.execute("insert into receita values(%s,%s,%s) on conflict(produto_id,insumo_id) "
                    "do update set qtd=excluded.qtd", (produto_id, insumo_id, qtd))

def receita_remover(produto_id, insumo_id):
    with tx() as cur:
        cur.execute("delete from receita where produto_id=%s and insumo_id=%s", (produto_id, insumo_id))
