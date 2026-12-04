"""Rotina anti-suspensão do banco (Supabase plano gratuito).

Executada periodicamente pelo GitHub Actions (.github/workflows/keepalive.yml).
A cada execução ela abre uma conexão com o PostgreSQL, grava um registro em `keepalive_log`
(gera atividade real no banco), remove registros com mais de 30 dias e confirma a leitura.
Se não conseguir acessar o banco, termina com erro para que o GitHub marque a execução como falha.

Variável de ambiente obrigatória: DATABASE_URL (connection string do pooler do Supabase).
"""
import os, sys, time
import psycopg2

TENTATIVAS = 3

def conectar(url):
    for n in range(1, TENTATIVAS + 1):
        try:
            return psycopg2.connect(url, connect_timeout=15)
        except psycopg2.OperationalError as e:
            print(f"Tentativa {n}/{TENTATIVAS} falhou: {e}".strip())
            if n == TENTATIVAS: sys.exit("Não foi possível conectar ao banco.")
            time.sleep(10 * n)

def main():
    url = os.environ.get("DATABASE_URL")
    if not url: sys.exit("Variável DATABASE_URL não definida.")
    con = conectar(url)
    with con, con.cursor() as cur:   # o 'with' confirma (commit) ao sair sem erro
        cur.execute("create table if not exists keepalive_log("
                    "id serial primary key, executado_em timestamptz not null default now(), "
                    "origem text not null default 'github-actions')")
        cur.execute("select 1")
        cur.execute("insert into keepalive_log(origem) values(%s)", (os.environ.get("GITHUB_EVENT_NAME", "manual"),))
        cur.execute("delete from keepalive_log where executado_em < now() - interval '30 days'")
        cur.execute("select count(*), max(executado_em) from keepalive_log")
        total, ultimo = cur.fetchone()
    con.close()
    print(f"OK: banco ativo. Registros no log: {total}. Última execução: {ultimo:%Y-%m-%d %H:%M:%S %Z}.")

if __name__ == "__main__":
    main()
