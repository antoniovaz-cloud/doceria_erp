-- Alfajor da Dimi ERP | rode no SQL Editor do Supabase
create table cliente(
  id serial primary key, nome text not null, telefone text, email text,
  criado_em timestamptz not null default now());
create table fornecedor(
  id serial primary key, nome text not null, contato text,
  criado_em timestamptz not null default now());
-- item = insumo (ingrediente/embalagem) OU produto (doce vendido)
create table item(
  id serial primary key, nome text not null unique,
  tipo text not null check (tipo in ('insumo','produto')),
  unidade text not null, custo_medio numeric(12,4) not null default 0 check (custo_medio>=0),
  preco_venda numeric(12,2) check (preco_venda is null or preco_venda>=0),
  estoque_minimo numeric(12,3) not null default 0,
  criado_em timestamptz not null default now());
-- ficha técnica: quanto de cada insumo vai em 1 unidade do produto
create table receita(
  produto_id int not null references item(id), insumo_id int not null references item(id),
  qtd numeric(12,3) not null check (qtd>0), primary key(produto_id,insumo_id));
create table compra(
  id serial primary key, fornecedor_id int not null references fornecedor(id),
  data timestamptz not null default now(), total numeric(12,2) not null check (total>=0), usuario text not null);
create table item_compra(
  compra_id int not null references compra(id), item_id int not null references item(id),
  qtd numeric(12,3) not null check (qtd>0), custo_unit numeric(12,4) not null check (custo_unit>=0));
create table venda(
  id serial primary key, cliente_id int references cliente(id),
  data timestamptz not null default now(), total numeric(12,2) not null check (total>=0),
  forma_pgto text not null check (forma_pgto in ('Pix','Dinheiro','Cartão','Fiado')), usuario text not null);
create table item_venda(
  venda_id int not null references venda(id), item_id int not null references item(id),
  qtd numeric(12,3) not null check (qtd>0), preco_unit numeric(12,2) not null check (preco_unit>=0));
create table producao(
  id serial primary key, produto_id int not null references item(id),
  qtd numeric(12,3) not null check (qtd>0), custo_total numeric(12,2) not null,
  data timestamptz not null default now(), usuario text not null);
-- livro-razão do estoque: nunca se sobrescreve, só se lança
create table mov_estoque(
  id serial primary key, item_id int not null references item(id),
  tipo text not null check (tipo in ('entrada','saida')), qtd numeric(12,3) not null check (qtd>0),
  origem text not null check (origem in ('compra','venda','producao','ajuste')), origem_id int,
  data timestamptz not null default now(), usuario text not null);
create table conta_pagar(
  id serial primary key, compra_id int not null references compra(id),
  valor numeric(12,2) not null, vencimento date not null,
  status text not null default 'pendente' check (status in ('pendente','pago')), pago_em timestamptz);
create table conta_receber(
  id serial primary key, venda_id int not null references venda(id),
  valor numeric(12,2) not null, vencimento date not null,
  status text not null default 'pendente' check (status in ('pendente','recebido')), recebido_em timestamptz);

create view v_saldo as
select i.*, coalesce(sum(case when m.tipo='entrada' then m.qtd else -m.qtd end),0) as saldo
from item i left join mov_estoque m on m.item_id=i.id group by i.id;
create index on mov_estoque(item_id); create index on venda(data); create index on compra(data);

-- rotina anti-suspensão (escrita pelo scripts/keepalive.py via GitHub Actions)
create table if not exists keepalive_log(
  id serial primary key, executado_em timestamptz not null default now(),
  origem text not null default 'github-actions');
