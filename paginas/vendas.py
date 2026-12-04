"""Tela: Vendas."""
import streamlit as st
from componentes.tema import titulo
from componentes.ui import carrinho, exe, limpar, mostrar, nomes
from repositorios import cadastros as cad, estoque, vendas as repo
from servicos import vendas as svc

def _registrar(cliente, cart, forma, usuario):
    svc.registrar_venda(cliente, cart, forma, usuario); limpar("cv")

def render(usuario):
    prods, cli = estoque.produtos_disponiveis(), cad.nomes("cliente")
    if prods.empty:
        st.info("Sem produtos em estoque. Registre uma produção.")
    else:
        with st.container(border=True):
            titulo("bolsa_seta", "Nova venda")
            c1, c2 = st.columns(2)
            opcoes = [None] + ([] if cli.empty else list(cli["id"]))
            c = c1.selectbox("Cliente", opcoes, format_func=lambda x: "Balcão (sem cadastro)" if x is None else nomes(cli)[x])
            forma = c2.selectbox("Forma de pagamento", svc.FORMAS)
            cart = carrinho("cv", prods, usa_preco_cadastro=True)
            if st.button("Finalizar venda", key="ico_bolsa_seta_venda", type="primary"): exe(_registrar, c, cart, forma, usuario)
    titulo("recibo", "Histórico de vendas")
    mostrar(repo.listar(), moeda_=["total"], dt=["data"],
            rotulos={"id": "Nº", "data": "Data", "cliente": "Cliente", "forma_pgto": "Pagamento", "total": "Total", "usuario": "Responsável"})
