#!/usr/bin/env python3
"""Carga inicial do banco: simula meses de operação da doceria Alfajor da Dimi.

O script NÃO insere linhas direto nas tabelas. Ele executa, dia após dia, as mesmas operações do sistema
(cadastros, compras, produção, vendas e baixas financeiras) pela camada de serviços (`servicos/`), com as
mesmas regras de negócio, validações e transações. A única diferença é que cada operação é registrada com
data e hora retroativas (parâmetro `quando`). Assim, o banco fica com histórico suficiente para a análise
temporal e comparativa da 2ª VA. Os dados são FICTÍCIOS (clientes, fornecedores, volumes e preços simulados).

A simulação é determinística: com a mesma semente, o mesmo período e o banco vazio, o resultado é idêntico.

Uso (a variável DATABASE_URL deve conter a connection string do banco):
    python scripts/popular_banco.py --limpar            # apaga os dados do ERP e popula (pede confirmação)
    python scripts/popular_banco.py                     # popula (só se o banco estiver vazio)
    python scripts/popular_banco.py --verificar         # só confere a consistência e mostra o resumo
"""
import argparse, logging, math, os, random, sys
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
logging.disable(logging.WARNING)   # silencia os avisos do Streamlit ao rodar fora do navegador

from core.db import tx                                              # noqa: E402
from servicos import cadastros, compras, estoque, financeiro, producao, vendas   # noqa: E402

TZ = ZoneInfo("America/Recife")

# ----------------------------------------------------------------------------------------------
# Catálogo fictício
# ----------------------------------------------------------------------------------------------
FORNECEDORES = [  # nome, contato, prazo de pagamento (dias)
    ("Distribuidora Agreste Alimentos", "(87) 3761-0101", 28),
    ("Casa do Chocolate Atacado", "(81) 3030-2200", 14),
    ("Laticínios Serra Verde", "(87) 3761-0202", 7),
    ("Embalagens Nordeste", "(81) 3030-3300", 14),
    ("Granja Santa Luzia", "(87) 3761-0303", 0),
]
INSUMOS = [  # nome, unidade, preço de referência (R$), estoque mínimo, fornecedor (índice), lote de compra
    ("Farinha de trigo", "kg", 5.20, 10, 0, 25), ("Amido de milho", "kg", 8.50, 5, 0, 10),
    ("Açúcar refinado", "kg", 4.80, 8, 0, 20), ("Coco ralado", "kg", 22.00, 2, 0, 5),
    ("Cacau em pó", "kg", 38.00, 2, 1, 5), ("Chocolate meio amargo", "kg", 42.00, 3, 1, 8),
    ("Chocolate ao leite", "kg", 39.00, 3, 1, 8), ("Manteiga", "kg", 36.00, 4, 2, 10),
    ("Doce de leite", "kg", 18.50, 6, 2, 15), ("Leite condensado", "kg", 14.00, 5, 2, 15),
    ("Creme de leite", "kg", 16.00, 3, 2, 8), ("Ovos", "un", 0.75, 60, 4, 180),
    ("Embalagem individual", "un", 0.45, 100, 3, 500),
]
QTD_UN = ([1, 2, 3, 4, 6], [35, 30, 15, 12, 8])
PRODUTOS = [  # nome, preço (R$), lote de produção, peso de demanda, opções de quantidade por venda, receita (por unidade)
    ("Alfajor tradicional", 6.50, 60, 5.0, QTD_UN,
     {"Farinha de trigo": .025, "Amido de milho": .020, "Manteiga": .020, "Açúcar refinado": .010, "Ovos": .5,
      "Doce de leite": .035, "Embalagem individual": 1}),
    ("Alfajor de chocolate", 7.50, 48, 3.5, QTD_UN,
     {"Farinha de trigo": .025, "Amido de milho": .020, "Manteiga": .020, "Açúcar refinado": .010, "Cacau em pó": .005,
      "Ovos": .5, "Doce de leite": .030, "Chocolate meio amargo": .015, "Embalagem individual": 1}),
    ("Alfajor de coco", 7.00, 36, 2.0, QTD_UN,
     {"Farinha de trigo": .025, "Amido de milho": .020, "Manteiga": .020, "Açúcar refinado": .010, "Ovos": .5,
      "Doce de leite": .030, "Coco ralado": .020, "Embalagem individual": 1}),
    ("Brigadeiro gourmet", 3.50, 80, 4.5, ([2, 4, 6, 10, 12], [35, 30, 15, 12, 8]),
     {"Leite condensado": .030, "Cacau em pó": .008, "Manteiga": .003, "Chocolate ao leite": .010, "Embalagem individual": 1}),
    ("Brownie", 8.00, 30, 2.0, QTD_UN,
     {"Farinha de trigo": .030, "Açúcar refinado": .040, "Manteiga": .030, "Cacau em pó": .010,
      "Chocolate meio amargo": .030, "Ovos": .5, "Embalagem individual": 1}),
    ("Trufa de chocolate", 5.00, 40, 2.5, QTD_UN,
     {"Creme de leite": .020, "Chocolate ao leite": .020, "Chocolate meio amargo": .010, "Embalagem individual": 1}),
    ("Bolo de pote", 12.00, 24, 1.5, ([1, 1, 2, 3, 4], [35, 30, 15, 12, 8]),
     {"Farinha de trigo": .040, "Açúcar refinado": .030, "Manteiga": .025, "Ovos": 1, "Leite condensado": .040,
      "Creme de leite": .030, "Chocolate ao leite": .020, "Embalagem individual": 1}),
]
ESTOQUE_MIN_PRODUTO = 12
CLIENTES = ["Maria Eduarda Lima", "João Pedro Souza", "Ana Clara Ferreira", "Carlos Henrique Alves", "Fernanda Oliveira",
            "Rafael Santos", "Juliana Costa", "Marcos Vinícius Rocha", "Patrícia Gomes", "Lucas Almeida", "Camila Ribeiro",
            "Bruno Carvalho", "Aline Martins", "Thiago Barbosa", "Larissa Nunes", "Diego Moreira", "Beatriz Araújo",
            "Felipe Cardoso", "Renata Teixeira", "Gustavo Pinto", "Tatiane Mendes", "Rodrigo Freitas", "Vanessa Lopes",
            "Eduardo Batista"]
CLIENTES_EMPRESA = ["Escritório Contábil Agreste", "Buffet Sabor & Festa", "Escola Pequeno Aprendiz"]

# ----------------------------------------------------------------------------------------------
# Parâmetros do modelo de demanda
# ----------------------------------------------------------------------------------------------
VENDAS_DIA_BASE = 11.0          # vendas por dia no início do período
CRESCIMENTO = 0.30              # crescimento linear da demanda ao longo do período
DIA_SEMANA = {0: .70, 1: .80, 2: .85, 3: .95, 4: 1.25, 5: 1.45, 6: 1.00}   # segunda..domingo
REAJUSTE_PRECO = (date(2026, 9, 1), 1.05)                                    # +5% nos produtos
INFLACAO_INSUMOS_MES = 0.004
EVENTOS = [  # nome, início, fim, fator geral, fatores por produto
    ("Dia dos Namorados", date(2026, 6, 9), date(2026, 6, 12), 1.70,
     {"Brigadeiro gourmet": 1.5, "Trufa de chocolate": 1.8, "Bolo de pote": 1.4, "Alfajor de chocolate": 1.3}),
    ("São João", date(2026, 6, 19), date(2026, 6, 24), 1.40, {"Bolo de pote": 1.5, "Alfajor de coco": 1.6}),
    ("Dia dos Pais", date(2026, 8, 6), date(2026, 8, 9), 1.35, {"Brownie": 1.6, "Alfajor de chocolate": 1.4}),
    ("Dia das Crianças", date(2026, 10, 8), date(2026, 10, 12), 1.50, {"Brigadeiro gourmet": 1.5, "Brownie": 1.3}),
    ("Black Friday", date(2026, 11, 25), date(2026, 11, 27), 1.25, {}),
]
PERFIL_PAGAR = [(.85, (0, 0)), (.12, (1, 5)), (.03, (6, 15))]                # (prob., faixa de atraso em dias)
PERFIL_RECEBER = [(.55, (0, 0)), (.25, (1, 10)), (.12, (11, 40)), (.08, None)]   # None = nunca paga (inadimplente)

def fator_geral(d):
    f = 1.0
    for _, ini, fim, fg, _ in EVENTOS:
        if ini <= d <= fim: f *= fg
    return f

def fator_produto(d, nome):
    f = 1.0
    for _, ini, fim, _, fp in EVENTOS:
        if ini <= d <= fim: f *= fp.get(nome, 1.0)
    return f

def poisson(rng, lam):
    limite, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limite: return k
        k += 1

def dh(dia, horas):
    """data/hora no fuso de Recife: `dia` às `horas` (decimal) horas."""
    base = datetime(dia.year, dia.month, dia.day, tzinfo=TZ)
    return base + timedelta(minutes=int(horas * 60))

def dinheiro(x):
    return D(str(round(x, 2)))

# ----------------------------------------------------------------------------------------------
# Preparação do banco e catálogo
# ----------------------------------------------------------------------------------------------
TABELAS_ERP = ["cliente", "fornecedor", "item", "receita", "compra", "item_compra", "venda", "item_venda",
               "producao", "mov_estoque", "conta_pagar", "conta_receber"]

def consultar(sql, params=()):
    with tx() as cur:
        cur.execute(sql, params)
        return cur.fetchall()

def preparar(args):
    existe = consultar("select (select count(*) from item) + (select count(*) from venda) n")[0]["n"]
    if existe and not args.limpar:
        sys.exit("O banco já contém dados. Use --limpar para apagar os dados do ERP e popular novamente.")
    if args.limpar:
        if not args.sim:
            if input("Isto APAGA todos os dados do ERP (clientes, itens, vendas, compras, estoque, financeiro).\n"
                     "Digite APAGAR para confirmar: ").strip() != "APAGAR":
                sys.exit("Cancelado.")
        with tx() as cur:
            cur.execute("truncate " + ", ".join(TABELAS_ERP) + " restart identity cascade")
        print("Dados do ERP apagados.")

def ids_por_nome(tabela):
    return {r["nome"]: r["id"] for r in consultar(f"select id, nome from {tabela}")}

def criar_catalogo(rng, inicio, fim):
    for nome, contato, _ in FORNECEDORES:
        cadastros.criar("fornecedor", {"nome": nome, "contato": contato})
    for nome, un, _, minimo, _, _ in INSUMOS:
        cadastros.criar("item", {"nome": nome, "tipo": "insumo", "unidade": un, "preco_venda": 0, "estoque_minimo": minimo})
    for nome, preco, *_ in PRODUTOS:
        cadastros.criar("item", {"nome": nome, "tipo": "produto", "unidade": "un", "preco_venda": preco,
                                 "estoque_minimo": ESTOQUE_MIN_PRODUTO})
    dias = (fim - inicio).days
    entradas = {}
    for i, nome in enumerate(CLIENTES + CLIENTES_EMPRESA):
        tel = f"(87) 9{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}"
        cadastros.criar("cliente", {"nome": nome, "telefone": tel, "email": ""})
        empresa = nome in CLIENTES_EMPRESA
        entradas[nome] = inicio + timedelta(days=int(dias * (0.12 + 0.55 * rng.random())) if empresa
                                            else int(150 * rng.random() ** 1.6))
    forn, itens, clientes = ids_por_nome("fornecedor"), ids_por_nome("item"), ids_por_nome("cliente")
    for nome, preco, lote, peso, qtds, rec in PRODUTOS:
        for ins, q in rec.items():
            cadastros.salvar_receita(itens[nome], itens[ins], q)
    # as datas de criação dos cadastros acompanham a entrada em operação (os demais dados usam datas retroativas)
    with tx() as cur:
        cur.execute("update fornecedor set criado_em=%s", (dh(inicio, 7),))
        cur.execute("update item set criado_em=%s", (dh(inicio, 7),))
        for nome, ent in entradas.items():
            cur.execute("update cliente set criado_em=%s where id=%s", (dh(ent, 8), clientes[nome]))
    return forn, itens, clientes, entradas

def ler_estoque():
    return {r["id"]: float(r["saldo"]) for r in consultar("select id, saldo from v_saldo")}

# ----------------------------------------------------------------------------------------------
# Simulação
# ----------------------------------------------------------------------------------------------
def decidir_baixa(rng, vencimento, perfil):
    x, acum = rng.random(), 0.0
    for prob, faixa in perfil:
        acum += prob
        if x <= acum:
            return None if faixa is None else vencimento + timedelta(days=rng.randint(*faixa))
    return vencimento

def simular(args, rng, inicio, fim, forn, itens, clientes, entradas):
    U = args.usuario
    total_dias = (fim - inicio).days + 1
    peso_total = sum(p[3] for p in PRODUTOS)
    ma7 = {p[0]: 40.0 * p[3] / peso_total for p in PRODUTOS}          # média móvel de unidades vendidas por dia
    preco = {p[0]: p[1] for p in PRODUTOS}
    agenda, n = {}, dict(vendas=0, itens=0, compras=0, producoes=0, baixas=0, ajustes=0, rupturas=0, bloqueios=0)
    ins_info = {i[0]: dict(un=i[1], ref=i[2], min=i[3], forn=i[4], lote=i[5]) for i in INSUMOS}
    id_ins = {itens[nome]: nome for nome in ins_info}
    peso_cli = {nome: 1.0 / (k + 1) ** 0.8 for k, nome in enumerate(CLIENTES)}
    d = inicio
    while d <= fim:
        est = ler_estoque()
        # --- reajuste de preço (cadastro editado pelo serviço, como faria o usuário) ---
        if d == REAJUSTE_PRECO[0]:
            for nome, *_ in PRODUTOS:
                preco[nome] = round(preco[nome] * REAJUSTE_PRECO[1], 2)
                cadastros.editar("item", itens[nome], {"nome": nome, "tipo": "produto", "unidade": "un",
                                                       "preco_venda": preco[nome], "estoque_minimo": ESTOQUE_MIN_PRODUTO})
        # --- planejamento da produção ---
        plano = []
        for nome, _, lote, _, _, rec in PRODUTOS:
            futuro = max(fator_produto(d + timedelta(days=k), nome) * fator_geral(d + timedelta(days=k)) for k in range(4))
            base = ma7[nome] * max(1.0, futuro)
            if est[itens[nome]] < 1.2 * base:
                lotes = min(3, max(1, math.ceil((2.5 * base - est[itens[nome]]) / lote)))
                plano.append((nome, lotes * lote, rec))
        necessidade = {}
        for nome, qtd, rec in plano:
            for ins, q in rec.items(): necessidade[ins] = necessidade.get(ins, 0.0) + q * qtd
        # --- compras de insumos (agrupadas por fornecedor) ---
        meses = (d.year - inicio.year) * 12 + d.month - inicio.month
        por_forn = {}
        for ins, info in ins_info.items():
            falta = info["min"] * 2 + necessidade.get(ins, 0.0) - est[itens[ins]]
            if est[itens[ins]] - necessidade.get(ins, 0.0) < info["min"]:
                qtd = math.ceil(falta / info["lote"]) * info["lote"]
                custo = dinheiro(info["ref"] * (1 + INFLACAO_INSUMOS_MES * meses) * (1 + rng.uniform(-0.06, 0.06)))
                por_forn.setdefault(info["forn"], []).append((itens[ins], qtd, custo))
        hora = 7.0
        for k, linhas in sorted(por_forn.items()):
            nome_f, _, prazo = FORNECEDORES[k]
            try:
                compras.registrar_compra(forn[nome_f], linhas, d + timedelta(days=prazo), U, dh(d, hora))
                n["compras"] += 1
            except ValueError as e:
                n["bloqueios"] += 1; print("  compra bloqueada:", e)
            hora += rng.uniform(0.1, 0.3)
        est = ler_estoque()
        # --- produção ---
        hora = 8.0
        for nome, qtd, rec in plano:
            try:
                producao.registrar_producao(itens[nome], qtd, U, dh(d, hora)); n["producoes"] += 1
            except ValueError as e:
                n["bloqueios"] += 1; print("  produção bloqueada:", e)
            hora += rng.uniform(0.2, 0.5)
        est = ler_estoque()
        # --- vendas ---
        prog = (d - inicio).days / max(1, total_dias - 1)
        lam = VENDAS_DIA_BASE * (1 + CRESCIMENTO * prog) * DIA_SEMANA[d.weekday()] * fator_geral(d)
        ativos = [c for c in CLIENTES if entradas[c] <= d]
        pedidos = []
        for _ in range(poisson(rng, lam)):
            quando = dh(d, rng.triangular(9.0, 20.0, 16.5))
            cli = rng.choices(ativos, [peso_cli[c] for c in ativos])[0] if ativos and rng.random() < 0.35 else None
            k = rng.choices([1, 2, 3, 4], [40, 30, 20, 10])[0]
            escolha = []
            while len(escolha) < k:
                pr = rng.choices(PRODUTOS, [p[3] * fator_produto(d, p[0]) for p in PRODUTOS])[0]
                if pr[0] not in [e[0] for e in escolha]:
                    escolha.append((pr[0], rng.choices(pr[4][0], pr[4][1])[0]))
            forma = (rng.choices(["Pix", "Cartão", "Dinheiro", "Fiado"], [40, 30, 10, 20])[0] if cli
                     else rng.choices(["Pix", "Dinheiro", "Cartão"], [50, 25, 25])[0])
            pedidos.append((quando, cli, escolha, forma))
        empresas = [c for c in CLIENTES_EMPRESA if entradas[c] <= d]
        if empresas and rng.random() < 0.04 * fator_geral(d):
            escolha = [(pr[0], rng.randint(20, 48)) for pr in rng.sample(PRODUTOS, rng.randint(1, 3))]
            pedidos.append((dh(d, rng.uniform(9, 16)), rng.choice(empresas), escolha, rng.choices(["Fiado", "Pix"], [70, 30])[0]))
        vendido = {p[0]: 0 for p in PRODUTOS}
        for quando, cli, escolha, forma in sorted(pedidos, key=lambda x: x[0]):
            linhas = []
            for nome, qtd in escolha:
                q = min(qtd, int(est[itens[nome]]))
                if q < qtd: n["rupturas"] += 1
                if q > 0:
                    linhas.append((itens[nome], q, preco[nome])); est[itens[nome]] -= q; vendido[nome] += q
            if not linhas: continue
            try:
                vendas.registrar_venda(clientes[cli] if cli else None, linhas, forma, U, quando)
                n["vendas"] += 1; n["itens"] += len(linhas)
            except ValueError as e:
                n["bloqueios"] += 1; print("  venda bloqueada:", e)
        for nome, q in vendido.items(): ma7[nome] = ma7[nome] * 6 / 7 + q / 7
        # --- financeiro: baixas de contas a pagar e a receber ---
        for tabela, perfil in (("conta_pagar", PERFIL_PAGAR), ("conta_receber", PERFIL_RECEBER)):
            for r in consultar(f"select id, vencimento from {tabela} where status='pendente' order by id"):
                chave = (tabela, r["id"])
                if chave not in agenda: agenda[chave] = decidir_baixa(rng, r["vencimento"], perfil)
                if agenda[chave] is not None and agenda[chave] <= d:
                    financeiro.dar_baixa(tabela, r["id"], dh(d, rng.uniform(9, 17))); n["baixas"] += 1
        # --- inventário de fim de mês: pequenas perdas de insumos (quebra, validade), lançadas como ajuste ---
        if (d + timedelta(days=1)).day == 1:
            saldos = ler_estoque()
            for ins in rng.sample(sorted(ins_info), 3):
                atual = saldos[itens[ins]]
                if atual > 0:
                    estoque.ajustar_estoque(itens[ins], round(atual * (1 - rng.uniform(0.005, 0.03)), 3), U, dh(d, 21))
                    n["ajustes"] += 1
        if d.day == 1 or d == fim:
            print(f"  {d:%Y-%m-%d}: {n['vendas']} vendas, {n['compras']} compras, {n['producoes']} produções, {n['baixas']} baixas")
        d += timedelta(days=1)
    return n

# ----------------------------------------------------------------------------------------------
# Verificação e resumo
# ----------------------------------------------------------------------------------------------
VERIFICACOES = [
    ("Toda venda tem conta a receber", "select count(*) from venda v where not exists (select 1 from conta_receber c where c.venda_id=v.id)"),
    ("Total da venda = soma dos itens", "select count(*) from venda v where v.total <> (select sum(qtd*preco_unit) from item_venda i where i.venda_id=v.id)"),
    ("Conta a receber = total da venda", "select count(*) from conta_receber c join venda v on v.id=c.venda_id where c.valor <> v.total"),
    ("Total da compra = soma dos itens", "select count(*) from compra c where c.total <> (select sum(qtd*custo_unit) from item_compra i where i.compra_id=c.id)"),
    ("Conta a pagar = total da compra", "select count(*) from conta_pagar p join compra c on c.id=p.compra_id where p.valor <> c.total"),
    ("Nenhum item com saldo negativo", "select count(*) from v_saldo where saldo < 0"),
    ("Entradas de compra = itens comprados", "select (select coalesce(sum(qtd),0) from mov_estoque where origem='compra' and tipo='entrada') - (select coalesce(sum(qtd),0) from item_compra)"),
    ("Entradas de produção = unidades produzidas", "select (select coalesce(sum(qtd),0) from mov_estoque m join item i on i.id=m.item_id where m.origem='producao' and m.tipo='entrada' and i.tipo='produto') - (select coalesce(sum(qtd),0) from producao)"),
    ("Saídas de venda = itens vendidos", "select (select coalesce(sum(qtd),0) from mov_estoque where origem='venda' and tipo='saida') - (select coalesce(sum(qtd),0) from item_venda)"),
    ("Movimentação de venda tem a data da venda", "select count(*) from mov_estoque m join venda v on v.id=m.origem_id where m.origem='venda' and m.data <> v.data"),
    ("Ajustes de inventário não têm documento de origem", "select count(*) from mov_estoque where origem='ajuste' and origem_id is not null"),
    ("Baixas pagas/recebidas têm data", "select (select count(*) from conta_pagar where status='pago' and pago_em is null) + (select count(*) from conta_receber where status='recebido' and recebido_em is null)"),
]
TABELAS_CONTAGEM = ["cliente", "fornecedor", "item", "receita", "compra", "item_compra", "producao", "venda", "item_venda",
                    "mov_estoque", "conta_pagar", "conta_receber"]

def verificar():
    print("\n=== Contagem de registros ===")
    for t in TABELAS_CONTAGEM:
        print(f"  {t:15s} {consultar(f'select count(*) n from {t}')[0]['n']:>7}")
    per = consultar("select min(data) a, max(data) b from venda")[0]
    if per["a"]:
        print(f"\nPeríodo das vendas: {per['a'].astimezone(TZ):%d/%m/%Y} a {per['b'].astimezone(TZ):%d/%m/%Y}")
    print("\n=== Vendas por mês ===")
    for r in consultar("select to_char(data at time zone 'America/Recife','YYYY-MM') mes, count(*) n, sum(total) fat "
                       "from venda group by 1 order by 1"):
        print(f"  {r['mes']}  {r['n']:>5} vendas  R$ {r['fat']:>10,.2f}  ticket médio R$ {r['fat'] / r['n']:.2f}")
    print("\n=== Compras por mês ===")
    for r in consultar("select to_char(data at time zone 'America/Recife','YYYY-MM') mes, count(*) n, sum(total) tot "
                       "from compra group by 1 order by 1"):
        print(f"  {r['mes']}  {r['n']:>5} compras  R$ {r['tot']:>10,.2f}")
    fin = consultar("select (select coalesce(sum(valor),0) from conta_receber where status='recebido') rec, "
                    "(select coalesce(sum(valor),0) from conta_receber where status='pendente') a_rec, "
                    "(select coalesce(sum(valor),0) from conta_receber where status='pendente' and vencimento < current_date) venc, "
                    "(select coalesce(sum(valor),0) from conta_pagar where status='pago') pag, "
                    "(select coalesce(sum(valor),0) from conta_pagar where status='pendente') a_pag")[0]
    print(f"\n=== Financeiro ===\n  Recebido R$ {fin['rec']:,.2f} | Pago R$ {fin['pag']:,.2f} | Saldo de caixa R$ {fin['rec'] - fin['pag']:,.2f}"
          f"\n  A receber R$ {fin['a_rec']:,.2f} (vencido R$ {fin['venc']:,.2f}) | A pagar R$ {fin['a_pag']:,.2f}")
    print("\n=== Verificações de consistência ===")
    falhas = 0
    for desc, sql in VERIFICACOES:
        v = list(consultar(sql)[0].values())[0]
        ok = (v == 0)
        falhas += 0 if ok else 1
        print(f"  [{'OK' if ok else 'FALHA'}] {desc}" + ("" if ok else f" (diferença: {v})"))
    return falhas

def main():
    ap = argparse.ArgumentParser(description="Povoa o banco do ERP simulando a operação da doceria.")
    ap.add_argument("--inicio", default="2026-06-01"); ap.add_argument("--fim", default="2026-11-27")
    ap.add_argument("--semente", type=int, default=2026, help="semente do gerador aleatório (reprodutibilidade)")
    ap.add_argument("--usuario", default="carga-inicial", help="identificação gravada nas operações (rastreabilidade)")
    ap.add_argument("--limpar", action="store_true", help="apaga os dados do ERP antes de popular")
    ap.add_argument("--sim", action="store_true", help="não pede confirmação ao limpar")
    ap.add_argument("--verificar", action="store_true", help="apenas verifica a consistência e mostra o resumo")
    args = ap.parse_args()
    if not os.environ.get("DATABASE_URL"):
        sys.exit("Defina a variável de ambiente DATABASE_URL com a connection string do banco.")
    if args.verificar:
        sys.exit(1 if verificar() else 0)
    inicio, fim = date.fromisoformat(args.inicio), date.fromisoformat(args.fim)
    rng = random.Random(args.semente)
    preparar(args)
    print("Criando o catálogo (fornecedores, insumos, produtos, clientes e receitas)...")
    forn, itens, clientes, entradas = criar_catalogo(rng, inicio, fim)
    print(f"Simulando a operação de {inicio:%d/%m/%Y} a {fim:%d/%m/%Y} (semente {args.semente})...")
    n = simular(args, rng, inicio, fim, forn, itens, clientes, entradas)
    print(f"\nOperações registradas: {n['vendas']} vendas ({n['itens']} itens), {n['compras']} compras, "
          f"{n['producoes']} produções, {n['baixas']} baixas financeiras, {n['ajustes']} ajustes de inventário. "
          f"Itens não atendidos por falta de estoque: {n['rupturas']}. Operações bloqueadas pelas regras: {n['bloqueios']}.")
    sys.exit(1 if verificar() else 0)

if __name__ == "__main__":
    main()
