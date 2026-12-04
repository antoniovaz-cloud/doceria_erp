"""Compras → Estoque → Financeiro."""
from decimal import Decimal as D
from core.db import tx
from repositorios import compras as repo, financeiro as fin
from servicos import estoque

def registrar_compra(fornecedor_id, itens, vencimento, usuario, quando=None):
    """itens = [(item_id, qtd, custo_unit)]. Entrada de insumos, custo médio e conta a pagar, atomicamente.

    `quando` (datetime com fuso) permite registrar uma compra retroativa; None usa o momento atual.
    Devolve o id da compra.
    """
    if not itens: raise ValueError("Adicione ao menos um item.")
    with tx() as cur:
        total = sum(D(str(q)) * D(str(c)) for _, q, c in itens)
        cid = repo.inserir_compra(cur, fornecedor_id, total, usuario, quando)
        for item_id, q, c in itens:
            q, c = D(str(q)), D(str(c))
            repo.inserir_item(cur, cid, item_id, q, c)
            estoque.entrada_com_custo(cur, item_id, q, c, "compra", cid, usuario, quando)
        fin.inserir_conta_pagar(cur, cid, total, vencimento)
    return cid
