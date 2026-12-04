"""Tela: Compras de insumos."""
from datetime import date, timedelta
import streamlit as st
from componentes.tema import titulo
from componentes.ui import carrinho, exe, limpar, mostrar, nomes
from repositorios import cadastros as cad, compras as repo
from servicos import compras as svc

def _registrar(fornecedor, cart, venc, usuario):
    svc.registrar_compra(fornecedor, cart, venc, usuario); limpar("cc")

def render(usuario):
    forn, ins = cad.nomes("fornecedor"), cad.itens_por_tipo("insumo")
    if forn.empty or ins.empty:
        st.info("Cadastre fornecedores e insumos primeiro.")
    else:
        with st.container(border=True):
            titulo("carrinho", "Nova compra")
            f = int(st.selectbox("Fornecedor", forn["id"], format_func=lambda x: nomes(forn)[x]))
            cart = carrinho("cc", ins)
            venc = st.date_input("Vencimento do pagamento", date.today() + timedelta(days=7), format="DD/MM/YYYY")
            if st.button("Registrar compra", key="ico_carrinho_compra", type="primary"): exe(_registrar, f, cart, venc, usuario)
    titulo("recibo", "Histórico de compras")
    mostrar(repo.listar(), moeda_=["total"], dt=["data"],
            rotulos={"id": "Nº", "data": "Data", "fornecedor": "Fornecedor", "total": "Total", "usuario": "Responsável"})
