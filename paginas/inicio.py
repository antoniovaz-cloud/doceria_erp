"""Tela: Início (painel operacional do dia, não é o BI da 2ª VA)."""
import streamlit as st
from componentes.tema import alerta, fluxo, kpis, moeda, nota, titulo
from componentes.ui import mostrar
from repositorios import estoque, financeiro as fin_repo, manutencao, vendas
from servicos import financeiro as fin

def render(usuario):
    r, h, v = fin.resumo(), vendas.resumo_hoje(), fin_repo.vencidas()
    kpis([("Vendas hoje", moeda(h["total"]), f"{h['n']} venda(s)"), ("Saldo de caixa", moeda(r["saldo"]), None),
          ("A receber", moeda(r["a_receber"]), None), ("A pagar", moeda(r["a_pagar"]), None)])

    baixo = estoque.abaixo_do_minimo()
    ha_alerta = bool(v["receber_n"] or v["pagar_n"] or not baixo.empty)
    titulo("sino_tocando" if ha_alerta else "sino", "Atenção")
    if v["receber_n"]:
        alerta("erro", f"{v['receber_n']} conta(s) a receber vencida(s), somando {moeda(v['receber_v'])}.", "circulo_vermelho")
    if v["pagar_n"]:
        alerta("erro", f"{v['pagar_n']} conta(s) a pagar vencida(s), somando {moeda(v['pagar_v'])}.", "circulo_vermelho")
    if not baixo.empty:
        alerta("aviso", "Itens abaixo do estoque mínimo:", "alerta")
        mostrar(baixo, rotulos={"nome": "Item", "tipo": "Tipo", "unidade": "Un.", "saldo": "Saldo", "estoque_minimo": "Mínimo"})
    if not ha_alerta:
        alerta("ok", "Tudo em dia: sem contas vencidas e sem itens abaixo do mínimo.", "circulo_verde")

    titulo("sincronizar", "Fluxo do negócio")
    fluxo([("compras", "Compra"), ("estoque", "Estoque"), ("producao", "Produção"), ("vendas", "Venda"), ("financeiro", "Financeiro")])
    st.caption("Painel operacional do dia. Indicadores e gráficos analíticos ficam no módulo BI (2ª VA).")
    ultima = manutencao.ultima_execucao()
    if ultima is not None:
        nota("circulo_verde", f"Rotina de manutenção do banco: última execução em {ultima.tz_convert('America/Recife'):%d/%m/%Y %H:%M}.")
