"""SQL do financeiro: contas a pagar e a receber."""
from core.db import df, leitura

_BAIXA = {"conta_pagar": ("pago_em", "pago"), "conta_receber": ("recebido_em", "recebido")}

def inserir_conta_pagar(cur, compra_id, valor, vencimento):
    cur.execute("insert into conta_pagar(compra_id,valor,vencimento) values(%s,%s,%s)", (compra_id, valor, vencimento))

def inserir_conta_receber(cur, venda_id, valor, vencimento, ja_recebida, quando=None):
    if ja_recebida:
        cur.execute("insert into conta_receber(venda_id,valor,vencimento,status,recebido_em) "
                    "values(%s,%s,%s,'recebido',coalesce(%s, now()))", (venda_id, valor, vencimento, quando))
    else:
        cur.execute("insert into conta_receber(venda_id,valor,vencimento) values(%s,%s,%s)", (venda_id, valor, vencimento))

@leitura
def listar(tabela):
    if tabela not in _BAIXA: raise ValueError("Tabela inválida.")
    # pendentes primeiro (do vencimento mais antigo ao mais novo), depois as baixadas (mais recentes primeiro)
    return df(f"select * from {tabela} order by (status = 'pendente') desc, "
              "case when status = 'pendente' then vencimento end asc nulls last, vencimento desc limit 300")

def baixar(cur, tabela, id_, quando=None):
    if tabela not in _BAIXA: raise ValueError("Tabela inválida.")
    coluna, status = _BAIXA[tabela]
    cur.execute(f"update {tabela} set status=%s, {coluna}=coalesce(%s, now()) where id=%s and status='pendente'",
                (status, quando, id_))
    return cur.rowcount

@leitura
def totais():
    d = df("select "
           "(select coalesce(sum(valor),0) from conta_receber where status='recebido') rec, "
           "(select coalesce(sum(valor),0) from conta_receber where status='pendente') a_rec, "
           "(select coalesce(sum(valor),0) from conta_pagar where status='pago') pag, "
           "(select coalesce(sum(valor),0) from conta_pagar where status='pendente') a_pag").iloc[0]
    return {"recebido": float(d.rec), "a_receber": float(d.a_rec), "pago": float(d.pag), "a_pagar": float(d.a_pag)}

@leitura
def vencidas():
    """Contas pendentes com vencimento anterior a hoje (fuso de Recife)."""
    h = "(now() at time zone 'America/Recife')::date"
    d = df("select "
           f"(select count(*) from conta_receber where status='pendente' and vencimento < {h}) rn, "
           f"(select coalesce(sum(valor),0) from conta_receber where status='pendente' and vencimento < {h}) rv, "
           f"(select count(*) from conta_pagar where status='pendente' and vencimento < {h}) pn, "
           f"(select coalesce(sum(valor),0) from conta_pagar where status='pendente' and vencimento < {h}) pv").iloc[0]
    return {"receber_n": int(d.rn), "receber_v": float(d.rv), "pagar_n": int(d.pn), "pagar_v": float(d.pv)}
