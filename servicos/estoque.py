"""Regras de estoque, reutilizadas por compras, produção e vendas (sempre dentro da transação do chamador)."""
from decimal import Decimal as D
from core.db import tx
from repositorios import estoque as repo

def custo_medio_ponderado(saldo, custo_atual, qtd, custo_unit):
    return (saldo * custo_atual + qtd * custo_unit) / (saldo + qtd)

def entrada_com_custo(cur, item_id, qtd, custo_unit, origem, origem_id, usuario, quando=None):
    """Dá entrada no item e recalcula o custo médio ponderado."""
    novo = custo_medio_ponderado(repo.saldo(cur, item_id), repo.custo_medio(cur, item_id), qtd, custo_unit)
    repo.definir_custo_medio(cur, item_id, novo)
    repo.lancar(cur, item_id, "entrada", qtd, origem, origem_id, usuario, quando)

def saida(cur, item_id, qtd, origem, origem_id, usuario, nome=None, quando=None):
    """Dá saída no item, bloqueando saldo negativo."""
    if repo.saldo(cur, item_id) < qtd:
        raise ValueError(f"Estoque insuficiente de '{nome}'." if nome else "Estoque insuficiente para concluir a operação.")
    repo.lancar(cur, item_id, "saida", qtd, origem, origem_id, usuario, quando)

def ajustar_estoque(item_id, contado, usuario, quando=None):
    """Inventário: lança a diferença entre a contagem e o saldo (nada é sobrescrito)."""
    with tx() as cur:
        d = D(str(contado)) - repo.saldo(cur, item_id)
        if d != 0:
            repo.lancar(cur, item_id, "entrada" if d > 0 else "saida", abs(d), "ajuste", None, usuario, quando)
