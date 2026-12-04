"""Tela: Financeiro."""
import streamlit as st
from componentes.tema import abas, kpis, moeda
from componentes.ui import exe, mostrar, situacao_conta
from repositorios import financeiro as repo
from servicos import financeiro as svc

ROTULOS = {"id": "Nº", "venda_id": "Venda", "compra_id": "Compra", "valor": "Valor", "vencimento": "Vencimento",
           "status": "Situação", "recebido_em": "Recebido em", "pago_em": "Pago em"}

def render(usuario):
    r = svc.resumo()
    kpis([("Saldo de caixa", moeda(r["saldo"]), None), ("Recebido", moeda(r["recebido"]), None), ("Pago", moeda(r["pago"]), None),
          ("A receber", moeda(r["a_receber"]), None), ("A pagar", moeda(r["a_pagar"]), None)])
    guias = abas("financeiro", [("faturamento", "Contas a receber"), ("contas_pagar", "Contas a pagar")])
    for aba, tabela, rotulo in zip(guias, ["conta_receber", "conta_pagar"], ["Receber", "Pagar"]):
        with aba:
            d = repo.listar(tabela)
            mostrar(situacao_conta(d) if not d.empty else d, moeda_=["valor"], data=["vencimento"],
                    dt=["recebido_em", "pago_em"], rotulos=ROTULOS, icones=["status"])
            pend = d[d.status == "pendente"] if not d.empty else d
            if not pend.empty:
                with st.container(border=True):
                    c = st.columns([2, 1])
                    i = int(c[0].selectbox("Conta pendente (nº)", pend["id"], key=tabela))
                    c[1].write("")
                    if c[1].button(f"Dar baixa ({rotulo})", key=("ico_bolsa_entrada_" if tabela == "conta_receber" else "ico_bolsa_saida_") + tabela,
                                   type="primary", width="stretch"):
                        exe(svc.dar_baixa, tabela, i)
