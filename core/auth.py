"""Autenticação com conta Google (OIDC do Streamlit) e controle de acesso por e-mail."""
from pathlib import Path
import streamlit as st

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.png"

def exigir_login():
    """Bloqueia a página até haver login válido. Devolve o e-mail do usuário autenticado."""
    if not st.user.is_logged_in:
        _, centro, _ = st.columns([1, 1.1, 1])
        with centro:
            if LOGO.exists(): st.image(str(LOGO), width="stretch")
            st.markdown('<div class="login-sub">Sistema de gestão da doceria</div>', unsafe_allow_html=True)
            if st.button("Entrar com Google", type="primary", width="stretch"): st.login("google")
        st.stop()
    permitidos = st.secrets.get("acesso", {}).get("emails", [])
    if permitidos and st.user.email not in permitidos:
        st.error("Acesso não autorizado.")
        st.button("Sair", on_click=st.logout); st.stop()
    return st.user.email
