# Ponto de entrada: tema, login, menu lateral com ícones ilustrados e roteamento das páginas.
#
# A navegação usa botões e o parâmetro de URL `?p=` (em vez do menu multipágina do Streamlit): a tela
# muda sem recarregar a página e o endereço continua funcionando ao atualizar o navegador.
import streamlit as st
from PIL import Image
from componentes import tema
from core.auth import exigir_login
from paginas import bi, cadastros, compras, estoque, financeiro, inicio, producao, vendas

st.set_page_config(page_title="Alfajor da Dimi · ERP", page_icon=Image.open(tema.ICONES / "inicio.png"), layout="wide")
tema.aplicar()
usuario = exigir_login()

# chave: (módulo, título, subtítulo). O ícone tem o mesmo nome da chave (assets/icones/<chave>.png)
TELAS = {
    "inicio": (inicio, "Início", "Visão geral da operação de hoje"),
    "cadastros": (cadastros, "Cadastros", "Clientes, fornecedores, itens e receitas"),
    "compras": (compras, "Compras", "Aquisição de insumos, estoque e contas a pagar"),
    "producao": (producao, "Produção", "Transforma insumos em doces pela ficha técnica"),
    "vendas": (vendas, "Vendas", "Vendas, baixa de estoque e contas a receber"),
    "estoque": (estoque, "Estoque", "Saldos, inventário e movimentações"),
    "financeiro": (financeiro, "Financeiro", "Contas a pagar, contas a receber e caixa"),
    "bi": (bi, "BI (2ª VA)", "Indicadores e dashboard gerencial"),
}
SECOES = [("Visão geral", ["inicio"]),
          ("Operação", ["cadastros", "compras", "producao", "vendas", "estoque", "financeiro"]),
          ("Análise", ["bi"])]

atual = st.query_params.get("p", "inicio")
if atual not in TELAS: atual = "inicio"

def _ir(chave): st.query_params["p"] = chave

with st.sidebar:
    if tema.LOGO.exists(): st.image(str(tema.LOGO), width="stretch")
    for secao, chaves in SECOES:
        st.markdown(f'<div class="nav-secao">{secao}</div>', unsafe_allow_html=True)
        for c in chaves:
            st.button(TELAS[c][1], key=f"nav_{c}", on_click=_ir, args=(c,), width="stretch",
                      type="primary" if c == atual else "secondary")
    st.divider()
    st.caption(f"👤 {usuario}")
    st.button("Sair", key="sair", on_click=st.logout, width="stretch")

modulo, titulo, subtitulo = TELAS[atual]
tema.cabecalho(atual, titulo, subtitulo)
modulo.render(usuario)
