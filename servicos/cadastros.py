"""Regras dos cadastros e receitas."""
import psycopg2.errors as pg
from repositorios import cadastros as repo

def _validar(tabela, v):
    if not str(v.get("nome", "")).strip(): raise ValueError("Informe o nome.")
    if tabela == "item" and v.get("tipo") == "produto" and float(v.get("preco_venda") or 0) <= 0:
        raise ValueError("Produto precisa de preço de venda maior que zero.")

def _executar(fn, *a):
    try: fn(*a)
    except pg.UniqueViolation: raise ValueError("Já existe um registro com esse nome.")
    except pg.ForeignKeyViolation: raise ValueError("Registro já usado em outras operações; não pode ser removido.")

def criar(tabela, v):
    _validar(tabela, v); _executar(repo.inserir, tabela, v)

def editar(tabela, id_, v):
    _validar(tabela, v); _executar(repo.atualizar, tabela, id_, v)

def remover(tabela, id_):
    _executar(repo.remover, tabela, id_)

def salvar_receita(produto_id, insumo_id, qtd):
    if qtd <= 0: raise ValueError("A quantidade por unidade deve ser maior que zero.")
    repo.receita_salvar(produto_id, insumo_id, qtd)

def remover_receita(produto_id, insumo_id):
    repo.receita_remover(produto_id, insumo_id)
