"""Regras do financeiro."""
from core.db import tx
from repositorios import financeiro as repo

def dar_baixa(tabela, id_, quando=None):
    """Baixa uma conta pendente. `quando` permite registrar a baixa em data retroativa."""
    with tx() as cur:
        if repo.baixar(cur, tabela, id_, quando) == 0:
            raise ValueError("Conta não encontrada ou já baixada.")

def resumo():
    t = repo.totais()
    return {**t, "saldo": t["recebido"] - t["pago"]}
