"""Identidade visual: paleta caramelo, ícones ilustrados (assets/icones), CSS global e componentes de cabeçalho, KPIs e fluxo."""
import base64, functools, io
from pathlib import Path
import streamlit as st
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
ICONES = RAIZ / "assets" / "icones"
LOGO = RAIZ / "assets" / "logo.png"
BOTOES = ["carrinho", "doce", "bolsa_seta", "bolsa_entrada", "bolsa_saida", "lapis", "sincronizar"]
STATUS_ICONES = {"Pendente": "circulo_amarelo", "Pago": "circulo_verde", "Recebido": "circulo_verde", "Vencida": "circulo_vermelho",
                 "Entrada": "caixa_entrada", "Saída": "caixa_saida", "Repor": "alerta", "OK": "circulo_verde",
                 "Suficiente": "circulo_verde", "Falta insumo": "circulo_vermelho"}
NAV = ["inicio", "cadastros", "compras", "producao", "vendas", "estoque", "financeiro", "bi"]

@functools.lru_cache(maxsize=None)
def icone_uri(nome, altura=96):
    """Ícone PNG (assets/icones/<nome>.png) como data URI, reduzido para a altura indicada."""
    im = Image.open(ICONES / f"{nome}.png").convert("RGBA")
    if im.height > altura: im = im.resize((round(im.width * altura / im.height), altura), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1250px;}
#MainMenu, footer {visibility: hidden;}

/* ---------- Barra lateral (caramelo) ---------- */
[data-testid="stSidebar"] {background: linear-gradient(180deg, #BD7D33 0%, #D49049 100%);}
[data-testid="stSidebar"] * {color: #FFF8EE !important;}
[data-testid="stSidebar"] [data-testid="stElementToolbar"] {display: none;}
[data-testid="stSidebar"] [data-testid="stImage"] img {border-radius: 0;}
.nav-secao {font-weight: 700; font-size: 1.05rem; margin: 14px 0 2px 6px; text-shadow: 0 1px 2px rgba(78,52,46,0.35);}
[class*="st-key-nav_"] button {
    width: 100%; min-height: 56px; justify-content: flex-start; padding: 6px 12px 6px 66px;
    background-color: transparent !important; background-repeat: no-repeat; background-position: 14px center;
    background-size: auto 38px; border: 0; border-radius: 14px; box-shadow: none; transition: background-color .15s;}
[class*="st-key-nav_"] button > div {justify-content: flex-start; width: 100%;}
[class*="st-key-nav_"] button p {font-size: 1.04rem; font-weight: 600; text-align: left; margin: 0;
    text-shadow: 0 1px 2px rgba(78,52,46,0.35);}
[class*="st-key-nav_"] button:hover {background-color: rgba(255,255,255,0.18) !important;}
[class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] {
    background-color: rgba(255,255,255,0.28) !important; box-shadow: inset 0 0 0 1px rgba(255,255,255,0.40);}
[data-testid="stSidebar"] .st-key-sair button {background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.45);
    border-radius: 12px; font-weight: 600;}
__ICONES__

/* ---------- Cabeçalho de página ---------- */
.hero {display: flex; align-items: center; gap: 20px; padding: 20px 28px; margin-bottom: 1.4rem;
    border-radius: 22px; background: linear-gradient(120deg, #BD7D33 0%, #DDA060 100%);
    box-shadow: 0 8px 22px rgba(181,101,29,0.28);}
.hero-ico {width: 78px; height: 78px; border-radius: 20px; background: rgba(255,255,255,0.24);
    display: flex; align-items: center; justify-content: center;}
.hero-ico img {height: 56px; width: auto;}
.hero h1 {margin: 0; padding: 0; font-size: 1.9rem; color: #FFFFFF; line-height: 1.15; font-weight: 700;}
.hero p {margin: 4px 0 0 0; color: #FFF3E0; font-size: 1.02rem;}

/* ---------- Cartões e componentes ---------- */
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #EAD7C0; border-left: 6px solid #C68A47;
    border-radius: 16px; padding: 16px 20px; box-shadow: 0 3px 10px rgba(78,52,46,0.08);}
[data-testid="stMetricLabel"] {color: #8D6E63; font-weight: 600;}
[data-testid="stMetricValue"] {color: #3E2723; font-weight: 800; font-size: 1.7rem;}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {overflow: visible !important; text-overflow: clip !important; white-space: nowrap;}
.st-key-kpis3 [data-testid="stMetricValue"] {font-size: 1.9rem;}
.st-key-kpis4 [data-testid="stMetricValue"] {font-size: 1.5rem;}
.st-key-kpis5 [data-testid="stMetricValue"] {font-size: 1.15rem;}
.st-key-kpis5 [data-testid="stMetric"] {padding: 14px 12px;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 16px; background: #FFFFFF;}
[data-testid="stDataFrame"] {border: 1px solid #EAD7C0; border-radius: 14px; overflow: hidden;}
.stButton > button {border-radius: 12px; font-weight: 600;}
.stTabs [data-baseweb="tab-list"] {gap: 6px;}
.stTabs [data-baseweb="tab"] {border-radius: 12px 12px 0 0; padding: 8px 16px;}
.stTabs [aria-selected="true"] {background: #F6E7D3;}
h4 {color: #4E342E; margin-top: 0.4rem;}

/* ---------- Títulos, alertas e botões com ícone ---------- */
.titulo {display: flex; align-items: center; gap: 10px; margin: 0.7rem 0 0.5rem 0; font-size: 1.35rem; font-weight: 700; color: #4E342E;}
.titulo img {height: 40px; width: auto;}
.alerta {display: flex; align-items: center; gap: 12px; padding: 12px 16px; border-radius: 14px; margin: 6px 0; border: 1px solid; font-size: 0.98rem;}
.alerta img {height: 30px; width: auto; flex: none;}
.alerta.erro {background: #FDECEA; border-color: #F3B8B2; color: #7A1F1A;}
.alerta.aviso {background: #FFF6DC; border-color: #F0D58A; color: #6B4A00;}
.alerta.ok {background: #E9F5E7; border-color: #B7DDB0; color: #1F5C1A;}
.alerta.info {background: #EEF4FB; border-color: #BFD5EE; color: #1F3F66;}
.nota {display: flex; align-items: center; gap: 8px; color: #8D6E63; font-size: 0.88rem; margin-top: 0.7rem;}
.nota img {height: 20px; width: auto;}
[class*="st-key-ico_"] button {padding-left: 56px !important; background-repeat: no-repeat; background-position: 14px center; background-size: auto 28px;}
__BOTOES__

/* ---------- Abas com ícone ilustrado (as abas do Streamlit têm role="tab") ---------- */
[class*="st-key-abas_"] [role="tab"] {display: inline-flex; align-items: center; gap: 8px;
    height: auto; padding: 6px 18px 6px 10px;}
[class*="st-key-abas_"] [role="tab"]::before {content: ""; flex: none; width: 38px; height: 38px;
    background-repeat: no-repeat; background-position: center; background-size: contain;}
[class*="st-key-abas_"] [role="tab"] p {font-size: 1rem; font-weight: 600;}
.icone-card img {height: 58px; width: auto; margin-bottom: 4px;}

/* ---------- Fluxo do negócio ---------- */
.fluxo {display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-around; gap: 4px; margin: 0.8rem 0 1.2rem 0;}
.etapa {display: flex; flex-direction: column; align-items: center; gap: 8px; min-width: 100px;
    font-weight: 600; color: #3E2723; font-size: 1.05rem;}
.etapa img {height: 78px; width: auto;}
.seta {color: #D49049; font-size: 2.1rem; font-weight: 700; margin-top: 18px;}

/* ---------- Login ---------- */
.login-sub {text-align: center; color: #8D6E63; margin: 4px 0 14px 0; font-size: 1.05rem;}
</style>
"""

def aplicar():
    regras = "\n".join(
        f'.st-key-nav_{n} button {{background-image: url("{icone_uri(n, 80)}");}}' for n in NAV)
    botoes = "\n".join(f'[class*="st-key-ico_{n}"] button {{background-image: url("{icone_uri(n, 64)}");}}' for n in BOTOES)
    st.markdown(CSS.replace("__ICONES__", regras).replace("__BOTOES__", botoes), unsafe_allow_html=True)

def abas(chave, itens):
    """st.tabs com ícone ilustrado em cada aba. itens = [(nome_do_icone, rótulo)]."""
    regras = "".join(
        f'.st-key-abas_{chave} [role="tab"][data-key="{i}"]::before, '
        f'.st-key-abas_{chave} button[data-baseweb="tab"]:nth-of-type({i + 1})::before '
        f'{{background-image: url("{icone_uri(n, 80)}");}}' for i, (n, _) in enumerate(itens))
    st.markdown(f"<style>{regras}</style>", unsafe_allow_html=True)
    with st.container(key=f"abas_{chave}"):
        return st.tabs([r for _, r in itens])

def titulo(icone, texto):
    """Título de seção com ícone ilustrado (no lugar de emoji)."""
    st.markdown(f'<div class="titulo"><img src="{icone_uri(icone, 80)}"><span>{texto}</span></div>', unsafe_allow_html=True)

def alerta(tipo, texto, icone):
    """Aviso colorido com ícone ilustrado. tipo: erro | aviso | ok | info."""
    st.markdown(f'<div class="alerta {tipo}"><img src="{icone_uri(icone, 64)}"><span>{texto}</span></div>', unsafe_allow_html=True)

def nota(icone, texto):
    st.markdown(f'<div class="nota"><img src="{icone_uri(icone, 40)}"><span>{texto}</span></div>', unsafe_allow_html=True)

def icone_html(nome, altura=58):
    return f'<div class="icone-card"><img src="{icone_uri(nome, 96)}" style="height:{altura}px"></div>'

def moeda(v):
    """Formata em reais no padrão brasileiro: R$ 1.234,56."""
    v = float(v)
    txt = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {txt}" if v < 0 else f"R$ {txt}"

def cabecalho(icone, titulo, subtitulo=""):
    st.markdown(f'<div class="hero"><div class="hero-ico"><img src="{icone_uri(icone)}"></div>'
                f'<div><h1>{titulo}</h1><p>{subtitulo}</p></div></div>', unsafe_allow_html=True)

def kpis(itens):
    """itens = [(rótulo, valor, detalhe_opcional)] exibidos lado a lado como cartões."""
    with st.container(key=f"kpis{len(itens)}"):     # a classe st-key-kpisN ajusta o tamanho da fonte ao nº de cartões
        for col, (rotulo, valor, detalhe) in zip(st.columns(len(itens)), itens):
            if detalhe: col.metric(rotulo, valor, delta=detalhe, delta_color="off")
            else: col.metric(rotulo, valor)

def fluxo(etapas):
    """etapas = [(nome_do_icone, rótulo)] exibidas com setas entre elas."""
    blocos = [f'<div class="etapa"><img src="{icone_uri(i)}"><span>{r}</span></div>' for i, r in etapas]
    st.markdown('<div class="fluxo">' + '<span class="seta">➜</span>'.join(blocos) + '</div>', unsafe_allow_html=True)
