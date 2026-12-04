"""Produção (módulo operacional): consome insumos pela ficha técnica e gera produto acabado."""
from decimal import Decimal as D
from core.db import tx
from repositorios import producao as repo
from servicos import estoque

def registrar_producao(produto_id, qtd, usuario, quando=None):
    """Consome os insumos da receita e dá entrada no produto. `quando` permite registro retroativo. Devolve o id."""
    qtd = D(str(qtd))
    if qtd <= 0: raise ValueError("Informe uma quantidade maior que zero.")
    with tx() as cur:
        ficha = repo.ficha(cur, produto_id)
        if not ficha: raise ValueError("Produto sem ficha técnica (receita).")
        custo = sum(r["qtd"] * qtd * r["custo_medio"] for r in ficha)
        pid = repo.inserir(cur, produto_id, qtd, custo, usuario, quando)
        for r in ficha:
            estoque.saida(cur, r["insumo_id"], r["qtd"] * qtd, "producao", pid, usuario, r["nome"], quando)
        estoque.entrada_com_custo(cur, produto_id, qtd, custo / qtd, "producao", pid, usuario, quando)
    return pid
