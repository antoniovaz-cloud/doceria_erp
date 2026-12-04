"""Tela: Estoque."""
import streamlit as st
from componentes.tema import abas, kpis, moeda
from componentes.ui import exe, mostrar, nomes, selos
from repositorios import estoque as repo
from servicos import estoque as svc

def render(usuario):
    s = repo.saldos()
    if not s.empty:
        s["valor"] = s.saldo.astype(float) * s.custo_medio.astype(float)
        kpis([("Itens cadastrados", str(len(s)), None), ("Abaixo do mínimo", str(int(s.abaixo_minimo.sum())), None),
              ("Valor em estoque", moeda(s.valor.sum()), None)])
    t = abas("estoque", [("saldos", "Saldos"), ("ajuste_inventario", "Ajuste de inventário"), ("movimentacoes", "Movimentações")])
    with t[0]:
        if s.empty: st.info("Nenhum item cadastrado.")
        else:
            v = s.copy()
            v["situacao"] = v.abaixo_minimo.map({True: "Repor", False: "OK"})
            v["tipo"] = v.tipo.str.capitalize()
            mostrar(v[["nome", "tipo", "unidade", "saldo", "estoque_minimo", "custo_medio", "valor", "situacao"]],
                    moeda_=["custo_medio", "valor"],
                    rotulos={"nome": "Item", "tipo": "Tipo", "unidade": "Un.", "saldo": "Saldo", "estoque_minimo": "Mínimo",
                             "custo_medio": "Custo médio", "valor": "Valor em estoque", "situacao": "Situação"}, icones=["situacao"])
    with t[1]:
        if s.empty: st.info("Nenhum item cadastrado.")
        else:
            with st.container(border=True):
                st.caption("Informe a quantidade contada; o sistema lança a diferença como ajuste (nada é sobrescrito).")
                c = st.columns(3)
                i = int(c[0].selectbox("Item", s["id"], format_func=lambda x: nomes(s)[x]))
                n = c[1].number_input("Quantidade contada", 0.0, step=1.0)
                c[2].write("")
                if c[2].button("Ajustar estoque", key="ico_sincronizar_ajuste", type="primary", width="stretch"): exe(svc.ajustar_estoque, i, n, usuario)
    with t[2]:
        m = repo.movimentacoes()
        mostrar(selos(m, ["tipo"]) if not m.empty else m, dt=["data"],
                rotulos={"id": "Nº", "data": "Data", "item": "Item", "tipo": "Tipo", "qtd": "Qtd",
                         "origem": "Origem", "origem_id": "Doc.", "usuario": "Responsável"}, icones=["tipo"])
