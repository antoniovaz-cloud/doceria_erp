"""Vendas → Estoque → Financeiro."""
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from core.db import tx
from repositorios import vendas as repo, financeiro as fin
from servicos import estoque

FORMAS = ["Pix", "Dinheiro", "Cartão", "Fiado"]
PRAZO_FIADO_DIAS = 15

def registrar_venda(cliente_id, itens, forma, usuario, quando=None):
    """itens = [(item_id, qtd, preco_unit)]. Baixa estoque e gera conta a receber, atomicamente.

    `quando` (datetime com fuso) permite registrar uma venda retroativa; None usa o momento atual.
    Devolve o id da venda.
    """
    if not itens: raise ValueError("Adicione ao menos um item.")
    if forma not in FORMAS: raise ValueError("Forma de pagamento inválida.")
    if forma == "Fiado" and not cliente_id: raise ValueError("Venda fiada exige cliente.")
    dia = quando.date() if quando else date.today()
    with tx() as cur:
        total = sum(D(str(q)) * D(str(p)) for _, q, p in itens)
        vid = repo.inserir_venda(cur, cliente_id, total, forma, usuario, quando)
        for item_id, q, p in itens:
            q = D(str(q))
            estoque.saida(cur, item_id, q, "venda", vid, usuario, quando=quando)
            repo.inserir_item(cur, vid, item_id, q, D(str(p)))
        if forma == "Fiado":
            fin.inserir_conta_receber(cur, vid, total, dia + timedelta(days=PRAZO_FIADO_DIAS), False)
        else:
            fin.inserir_conta_receber(cur, vid, total, dia, True, quando)
    return vid
