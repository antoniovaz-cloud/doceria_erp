"""Núcleo de acesso ao PostgreSQL: pool de conexões reutilizadas, transações, cache de leituras e DataFrame.

Abrir uma conexão nova com o Supabase (TCP + TLS + autenticação) custa várias idas e voltas à rede.
Por isso as conexões ficam num pool compartilhado e são reutilizadas entre as consultas.
"""
import os, time
from contextlib import contextmanager
import pandas as pd, psycopg2, psycopg2.extras, streamlit as st
from psycopg2 import pool as _pool

MAX_CONEXOES = 5
OCIOSO_MAX = 20          # segundos sem uso; acima disso a conexão é testada antes de ser reutilizada
_ultimo_uso = {}

# Decorador para consultas de leitura: guarda o resultado por 60 s. O cache é limpo após qualquer escrita.
leitura = st.cache_data(ttl=60, show_spinner=False)

def limpar_cache():
    st.cache_data.clear()

@st.cache_resource(show_spinner=False)
def _pool_conexoes():
    return _pool.ThreadedConnectionPool(
        1, MAX_CONEXOES, os.environ.get("DATABASE_URL") or st.secrets["db"]["url"], connect_timeout=15,
        keepalives=1, keepalives_idle=30, keepalives_interval=10, keepalives_count=3)

def _obter():
    p = _pool_conexoes()
    for _ in range(200):                      # espera até ~10 s por uma conexão livre
        try: con = p.getconn(); break
        except _pool.PoolError: time.sleep(0.05)
    else:
        raise RuntimeError("Sem conexões livres com o banco; tente novamente.")
    if con.closed or time.time() - _ultimo_uso.get(id(con), 0) > OCIOSO_MAX:
        try:
            if con.closed: raise psycopg2.InterfaceError("fechada")
            with con.cursor() as c: c.execute("select 1")
            con.rollback()
        except psycopg2.Error:                # conexão morta (o servidor fechou): descarta e abre outra
            p.putconn(con, close=True)
            con = p.getconn()
    return con

@contextmanager
def tx():
    """Transação: confirma (commit) se tudo der certo, desfaz (rollback) se algo falhar."""
    con = _obter()
    cur = con.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        yield cur
        con.commit()
    except Exception:
        try: con.rollback()
        except Exception: pass
        raise
    finally:
        cur.close()
        _ultimo_uso[id(con)] = time.time()
        _pool_conexoes().putconn(con)

def df(sql, params=()):
    """Executa uma consulta e devolve um DataFrame (vazio, sem colunas, se não houver linhas).

    Se a conexão do pool tiver sido derrubada pelo servidor, tenta uma vez de novo com outra conexão.
    """
    for tentativa in (1, 2):
        try:
            with tx() as cur:
                cur.execute(sql, params)
                return pd.DataFrame(cur.fetchall())
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            if tentativa == 2: raise
