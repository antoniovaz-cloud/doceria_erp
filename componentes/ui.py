"""Componentes de interface reutilizáveis (sem regra de negócio)."""
from datetime import date
from decimal import Decimal
import pandas as pd, streamlit as st
from componentes.tema import STATUS_ICONES, alerta, icone_uri, moeda, titulo
from core.db import limpar_cache
from repositorios import cadastros as repo
from servicos import cadastros as svc

TZ = "America/Recife"
SELOS = {"pendente": "Pendente", "pago": "Pago", "recebido": "Recebido", "entrada": "Entrada", "saida": "Saída"}

def exe(fn, *a):
    """Executa uma operação; mostra o erro de negócio ou confirma e recarrega a tela."""
    try: fn(*a)
    except Exception as e:
        alerta("erro", str(e), "alerta"); return
    limpar_cache()                       # dados mudaram: descarta as leituras em cache
    st.toast("Operação registrada com sucesso"); st.rerun()

def nomes(d): return d.set_index("id")["nome"]

def limpar(chave): st.session_state[chave] = []

def rotulo(coluna): return coluna.replace("_", " ").capitalize()

def selos(d, colunas):
    """Troca valores de status/tipo por rótulos com ícone."""
    d = d.copy()
    for c in colunas: d[c] = d[c].map(lambda x: SELOS.get(x, x))
    return d

def situacao_conta(d):
    """Status da conta com destaque para vencidas."""
    d, hoje = d.copy(), date.today()
    d["status"] = d.apply(lambda r: "Vencida" if r["status"] == "pendente" and r["vencimento"] < hoje
                          else SELOS.get(r["status"], r["status"]), axis=1)
    return d

def fmt_num(v):
    """Número no padrão brasileiro: 14.822 kg vira 14,822; milhar com ponto (1.234,5)."""
    if pd.isna(v): return ""
    if float(v).is_integer(): return f"{int(v):,}".replace(",", ".")
    return f"{v:,.3f}".rstrip("0").replace(",", "X").replace(".", ",").replace("X", ".")

def mostrar(d, moeda_=(), data=(), dt=(), rotulos=None, ocultar=(), vazio="Nenhum registro ainda.", icones=()):
    """Tabela formatada em pt-BR: moeda, datas (fuso de Recife) e títulos de coluna legíveis."""
    if d is None or d.empty:
        st.info(vazio); return
    d = d.drop(columns=[c for c in ocultar if c in d.columns]).copy()
    cfg = {}
    for c in d.columns:
        if c in dt: d[c] = pd.to_datetime(d[c], utc=True).dt.tz_convert(TZ).dt.strftime("%d/%m/%Y %H:%M").fillna("")
        elif c in data: d[c] = pd.to_datetime(d[c]).dt.strftime("%d/%m/%Y").fillna("")
        elif d[c].dtype == object and d[c].map(lambda x: isinstance(x, Decimal)).any(): d[c] = d[c].astype(float)
        if c not in moeda_ and c not in dt and c not in data and pd.api.types.is_float_dtype(d[c]): d[c] = d[c].map(fmt_num)
        nome = (rotulos or {}).get(c, rotulo(c))
        if c in moeda_:
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else moeda(v)); cfg[c] = st.column_config.TextColumn(nome)
        elif c in dt or c in data: cfg[c] = st.column_config.TextColumn(nome)
        else: cfg[c] = st.column_config.Column(nome)
    for c in icones:                        # coluna extra, ao lado do texto, com o ícone ilustrado do status
        if c in d.columns:
            nome_ic = f"_ic_{c}"
            d.insert(d.columns.get_loc(c), nome_ic, d[c].map(lambda v: icone_uri(STATUS_ICONES[v], 40) if v in STATUS_ICONES else None))
            cfg[nome_ic] = st.column_config.ImageColumn(" ", width="small")
    st.dataframe(d, column_config=cfg, hide_index=True, width="stretch")

def crud(tabela, campos):
    """Tela genérica de cadastro (listar, criar, editar, remover). campos: {coluna: 'text' | 'num' | 'a,b,c'}."""
    d = repo.listar(tabela)
    mostrar(d, moeda_=[c for c in ("preco_venda", "custo_medio") if c in d.columns],
            dt=["criado_em"], rotulos={"id": "Nº"}, vazio="Nenhum registro cadastrado ainda. Use o formulário abaixo.")

    def form(prefixo, base=None):
        v = {}
        for c, t in campos.items():
            b = (base or {}).get(c); b = None if b is None or pd.isna(b) else b
            k = f"{prefixo}{tabela}{c}"
            if t == "text": v[c] = st.text_input(rotulo(c), b or "", key=k)
            elif t == "num": v[c] = st.number_input(rotulo(c), 0.0, value=float(b or 0), key=k)
            else:
                o = t.split(","); v[c] = st.selectbox(rotulo(c), o, o.index(b) if b in o else 0, key=k)
        return v

    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        titulo("pergaminho", "Novo registro"); v = form("n")
        if st.button("Salvar", key=f"s{tabela}", type="primary", width="stretch"): exe(svc.criar, tabela, v)
    with c2, st.container(border=True):
        titulo("lapis", "Editar ou remover")
        if d.empty: st.caption("Nada para editar ainda."); return
        sel = int(st.selectbox("Registro", d["id"], format_func=lambda i: f"{i} · {nomes(d)[i]}", key=f"r{tabela}"))
        v = form(f"e{sel}", d[d.id == sel].iloc[0].to_dict())
        b1, b2 = st.columns(2)
        if b1.button("Atualizar", key=f"ico_lapis_{tabela}", width="stretch"): exe(svc.editar, tabela, sel, v)
        if b2.button("Remover", key=f"d{tabela}", width="stretch"): exe(svc.remover, tabela, sel)

def carrinho(chave, itens, usa_preco_cadastro=False):
    """Carrinho de itens em session_state. Devolve [(item_id, qtd, valor_unitario)]."""
    cart = st.session_state.setdefault(chave, [])
    c = st.columns([3, 1, 1, 1])
    i = c[0].selectbox("Item", itens["id"], format_func=lambda x: nomes(itens)[x], key=chave + "i")
    q = c[1].number_input("Qtd", 0.0, step=1.0, key=chave + "q")
    if usa_preco_cadastro:
        p = float(itens.set_index("id").loc[i, "preco_venda"] or 0); c[2].metric("Preço", moeda(p))
    else:
        p = c[2].number_input("Custo unit.", 0.0, step=0.5, key=chave + "p")
    c[3].write("")
    if c[3].button("Adicionar", key=chave + "a") and q > 0:
        cart.append((int(i), q, p)); st.rerun()
    if cart:
        t = pd.DataFrame(cart, columns=["id", "qtd", "unit"])
        t["item"] = t["id"].map(nomes(itens)); t["subtotal"] = t.qtd * t.unit
        mostrar(t[["item", "qtd", "unit", "subtotal"]], moeda_=["unit", "subtotal"],
                rotulos={"item": "Item", "qtd": "Qtd", "unit": "Valor unit.", "subtotal": "Subtotal"})
        k1, k2 = st.columns([3, 1])
        k1.metric("Total", moeda(t.subtotal.sum()))
        if k2.button("Limpar", key=chave + "l", width="stretch"): limpar(chave); st.rerun()
    return cart
