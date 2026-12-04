"""Tela: Cadastros (clientes, fornecedores, itens e receitas)."""
import streamlit as st
from componentes.tema import abas, titulo
from componentes.ui import crud, exe, mostrar, nomes
from repositorios import cadastros as repo
from servicos import cadastros as svc

def render(usuario):
    t = abas("cadastros", [("clientes", "Clientes"), ("fornecedores", "Fornecedores"), ("itens", "Itens (insumos e produtos)"), ("receitas", "Receitas")])
    with t[0]: crud("cliente", {"nome": "text", "telefone": "text", "email": "text"})
    with t[1]: crud("fornecedor", {"nome": "text", "contato": "text"})
    with t[2]: crud("item", {"nome": "text", "tipo": "insumo,produto", "unidade": "text",
                             "preco_venda": "num", "estoque_minimo": "num"})
    with t[3]:
        prods, ins = repo.itens_por_tipo("produto"), repo.itens_por_tipo("insumo")
        if prods.empty or ins.empty:
            st.info("Cadastre ao menos 1 produto e 1 insumo para montar receitas."); return
        p = int(st.selectbox("Produto", prods["id"], format_func=lambda x: nomes(prods)[x]))
        st.markdown("#### Ficha técnica (por unidade produzida)")
        mostrar(repo.receita_listar(p), rotulos={"insumo": "Insumo", "qtd": "Quantidade", "unidade": "Unidade"},
                vazio="Este produto ainda não tem receita.")
        with st.container(border=True):
            titulo("lapis", "Adicionar ou atualizar insumo")
            c = st.columns(3)
            i = int(c[0].selectbox("Insumo", ins["id"], format_func=lambda x: nomes(ins)[x]))
            q = c[1].number_input("Quantidade por unidade", 0.0, step=0.01, format="%.3f")
            c[2].write("")
            if c[2].button("Salvar insumo", key="ico_lapis_insumo", type="primary", width="stretch"): exe(svc.salvar_receita, p, i, q)
            if c[2].button("Remover insumo", width="stretch"): exe(svc.remover_receita, p, i)
