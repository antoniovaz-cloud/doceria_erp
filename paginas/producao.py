"""Tela: Produção (módulo operacional)."""
import streamlit as st
from componentes.tema import titulo
from componentes.ui import exe, mostrar, nomes
from repositorios import cadastros as cad, producao as repo
from servicos import producao as svc

def render(usuario):
    prods = cad.itens_por_tipo("produto")
    if prods.empty:
        st.info("Cadastre produtos e receitas.")
    else:
        with st.container(border=True):
            titulo("doce", "Nova produção")
            p = int(st.selectbox("Produto", prods["id"], format_func=lambda x: nomes(prods)[x]))
            q = st.number_input("Quantidade produzida", 0.0, step=1.0)
            n = repo.necessidade(p, q)
            if n.empty:
                st.warning("Este produto não tem ficha técnica. Cadastre a receita em Cadastros.")
            else:
                n["situacao"] = (n.disponivel.astype(float) >= n.necessario.astype(float)).map(
                    {True: "Suficiente", False: "Falta insumo"})
                st.caption("Insumos necessários (receita × quantidade):")
                mostrar(n, rotulos={"insumo": "Insumo", "necessario": "Necessário", "disponivel": "Disponível", "situacao": "Situação"}, icones=["situacao"])
            if st.button("Registrar produção", key="ico_doce_producao", type="primary"): exe(svc.registrar_producao, p, q, usuario)
    titulo("pergaminho", "Histórico de produção")
    mostrar(repo.listar(), moeda_=["custo_total"], dt=["data"],
            rotulos={"id": "Nº", "data": "Data", "produto": "Produto", "qtd": "Qtd", "custo_total": "Custo do lote", "usuario": "Responsável"})
