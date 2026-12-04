"""Tela: Business Intelligence (reservada para a 2ª VA)."""
import streamlit as st
from componentes.tema import alerta, icone_html

PREVISTOS = [("faturamento", "Faturamento por período"), ("ticket_medio", "Ticket médio"), ("margem", "Margem por produto"),
             ("mais_vendidos", "Produtos mais vendidos"), ("giro_insumos", "Giro de insumos"),
             ("inadimplencia", "Inadimplência de fiado"), ("fluxo_caixa", "Fluxo de caixa")]

def render(usuario):
    alerta("info", "O módulo de Business Intelligence (dashboard e indicadores) será implementado na 2ª VA.", "grafico_barras")
    st.markdown("Ele usará **exclusivamente os dados gerados pelos módulos operacionais** deste sistema "
                "(compras, produção, vendas, estoque e financeiro), conectado diretamente ao banco de dados.")
    st.markdown("#### Indicadores previstos")
    for linha in range(0, len(PREVISTOS), 4):
        for col, (icone, nome) in zip(st.columns(4), PREVISTOS[linha:linha + 4]):
            with col, st.container(border=True):
                st.markdown(icone_html(icone), unsafe_allow_html=True)
                st.markdown(f"**{nome}**")
                st.caption("Em breve · 2ª VA")
