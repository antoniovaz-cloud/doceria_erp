"""Tela: Início (painel operacional do dia, não é o BI da 2ª VA)."""
import streamlit as st
from componentes.tema import fluxo, kpis, moeda
from componentes.ui import mostrar
from repositorios import estoque, financeiro as fin_repo, manutencao, vendas
from servicos import financeiro as fin

def render(usuario):
    r, h, v = fin.resumo(), vendas.resumo_hoje(), fin_repo.vencidas()
    kpis([("Vendas hoje", moeda(h["total"]), f"{h['n']} venda(s)"), ("Saldo de caixa", moeda(r["saldo"]), None),
          ("A receber", moeda(r["a_receber"]), None), ("A pagar", moeda(r["a_pagar"]), None)])

    st.markdown("#### 🔔 Atenção")
    baixo, tudo_ok = estoque.abaixo_do_minimo(), True
    if v["receber_n"]:
        tudo_ok = False; st.warning(f"🔴 {v['receber_n']} conta(s) a receber vencida(s), somando {moeda(v['receber_v'])}.")
    if v["pagar_n"]:
        tudo_ok = False; st.warning(f"🔴 {v['pagar_n']} conta(s) a pagar vencida(s), somando {moeda(v['pagar_v'])}.")
    if not baixo.empty:
        tudo_ok = False; st.warning("⚠️ Itens abaixo do estoque mínimo:")
        mostrar(baixo, rotulos={"nome": "Item", "tipo": "Tipo", "unidade": "Un.", "saldo": "Saldo", "estoque_minimo": "Mínimo"})
    if tudo_ok: st.success("Tudo em dia: sem contas vencidas e sem itens abaixo do mínimo ✅")

    st.markdown("#### 🔄 Fluxo do negócio")
    fluxo([("compras", "Compra"), ("estoque", "Estoque"), ("producao", "Produção"), ("vendas", "Venda"), ("financeiro", "Financeiro")])
    st.caption("Painel operacional do dia. Indicadores e gráficos analíticos ficam no módulo BI (2ª VA).")
    ultima = manutencao.ultima_execucao()
    if ultima is not None:
        st.caption(f"🛡️ Rotina de manutenção do banco: última execução em {ultima.tz_convert('America/Recife'):%d/%m/%Y %H:%M}.")
