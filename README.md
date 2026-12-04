# 🧁 Alfajor da Dimi — ERP simplificado

Sistema de gestão (ERP) em escala reduzida para uma pequena doceria, desenvolvido como **1ª VA** do projeto prático da disciplina *Sistemas de Informação e Tecnologias* (UFAPE, Ciência da Computação, 2026.2).

O sistema registra o dia a dia da doceria: compra de ingredientes, produção dos doces, vendas, estoque, financeiro e guarda tudo em um banco relacional com histórico e data/hora. Esses dados serão a base do dashboard de Business Intelligence da **2ª VA**.

---

## Sumário
1. [O que é o projeto](#1-o-que-é-o-projeto)
2. [A empresa](#2-a-empresa)
3. [Como o sistema foi pensado](#3-como-o-sistema-foi-pensado)
4. [Módulos](#4-módulos)
5. [Como os módulos se integram](#5-como-os-módulos-se-integram)
6. [Modelo de dados](#6-modelo-de-dados)
7. [Regras de negócio](#7-regras-de-negócio)
8. [Arquitetura e estrutura de arquivos](#8-arquitetura-e-estrutura-de-arquivos)
9. [Tecnologias](#9-tecnologias)
10. [Como rodar](#10-como-rodar)
11. [Roteiro de demonstração](#11-roteiro-de-demonstração)
12. [Limitações e próximos passos](#12-limitações-e-próximos-passos)
13. [Rotina anti-suspensão do banco (GitHub Actions)](#13-rotina-anti-suspensão-do-banco-github-actions)
14. [População do banco de dados (carga inicial)](#14-população-do-banco-de-dados-carga-inicial)
15. [Publicação: GitHub, Streamlit e GitHub Actions](#15-publicação-github-streamlit-e-github-actions)

---

## 1. O que é o projeto

A disciplina propõe simular, em pequena escala, um Sistema de Informação real em duas camadas:

- **Camada operacional (1ª VA, este repositório):** um ERP simplificado que gera os dados por meio de módulos integrados.
- **Camada analítica (2ª VA):** dashboards e indicadores (BI) construídos *exclusivamente* sobre os dados gerados pelo ERP.

A ideia central é a relação **operações → dados → decisão**. Por isso, a prioridade deste projeto não é ter muitas telas, e sim garantir que cada operação registrada seja **consistente, rastreável e útil para análise depois**.

## 2. A empresa

O **Alfajor da Dimi** é uma doceria que produz e vende doces artesanais, com destaque para alfajores. O processo de negócio modelado é:

1. A doceria **compra insumos** (farinha, manteiga, doce de leite, chocolate, embalagens) de fornecedores.
2. Ela **produz** os doces seguindo receitas (fichas técnicas) padronizadas.
3. Ela **vende** os produtos a clientes cadastrados ou de balcão, à vista ou fiado.
4. O dono precisa saber **quanto tem em estoque**, **quanto custa cada produto**, **quanto deve** e **quanto tem a receber**.

Sem um sistema, essas informações ficam espalhadas e não se conversam. O ERP junta tudo em um só fluxo.

## 3. Como o sistema foi pensado

As principais decisões de projeto e o motivo de cada uma:

**Um fluxo único, não módulos soltos.** O PDF da disciplina proíbe módulos isolados. O sistema foi desenhado em torno de um fluxo contínuo: *comprar → estocar → produzir → vender → receber*. Cada etapa dispara efeitos nas outras.

**Produção como módulo "Operacional".** O PDF pede um módulo que represente a atividade principal da organização. Em uma doceria, essa atividade é produzir. A produção consome insumos pela receita e gera produto acabado, ligando Compras a Vendas através do Estoque.

**Itens de dois tipos em uma só tabela.** Insumos e produtos acabados ficam na mesma tabela `item`, diferenciados pelo campo `tipo`. Assim o estoque tem uma única estrutura de movimentação.

**Estoque como livro-razão.** O saldo não é um número editável. Ele é calculado somando entradas e subtraindo saídas da tabela `mov_estoque` (view `v_saldo`). Nada é sobrescrito, e correções entram como *ajuste de inventário*. Isso atende à exigência de manter o histórico das transações e é o que permite análises temporais na 2ª VA.

**Custo médio ponderado.** A cada compra e a cada produção, o custo médio do item é recalculado. Com isso, dá para saber o custo real de cada doce e, depois, a margem por produto.

**Regras no código de negócio, integridade no banco.** As regras do domínio ficam em `servicos.py`; a integridade básica (chaves estrangeiras, valores não negativos, status válidos) é garantida pelo PostgreSQL com `CHECK` e `FOREIGN KEY`. Assim, mesmo um acesso direto ao banco não consegue gravar dados absurdos.

**Transações atômicas.** Cada operação integrada (compra, produção, venda) roda em uma única transação. Se qualquer etapa falhar, nada é gravado, evitando dados pela metade.

**Rastreabilidade.** Toda operação transacional guarda data/hora e o e-mail do usuário que a executou.

**Código modularizado em camadas.** O código foi dividido para que cada arquivo tenha uma responsabilidade só: as páginas cuidam da tela, os serviços das regras de negócio, os repositórios do SQL e o núcleo da conexão e do login. Assim, um módulo novo (como o dashboard da 2ª VA) entra sem alterar os existentes.

## 4. Módulos

| Módulo | O que faz |
|---|---|
| **Início** | Painel operacional do dia: vendas de hoje, saldo de caixa, contas a pagar/receber, alertas de contas vencidas e itens abaixo do mínimo. Não é o BI da 2ª VA. |
| **Cadastros** | CRUD de clientes, fornecedores, itens (insumos/produtos) e receitas (ficha técnica). |
| **Compras** | Registra compras de insumos com vários itens, custo unitário e vencimento do pagamento. |
| **Produção** | Transforma insumos em doces, usando a ficha técnica, e calcula o custo do lote. |
| **Vendas** | Registra vendas com vários produtos, cliente (opcional) e forma de pagamento. |
| **Estoque** | Mostra saldo e alerta de estoque mínimo; permite ajuste de inventário; lista todas as movimentações. |
| **Financeiro** | Contas a pagar e a receber, baixas e saldo de caixa. |
| **Autenticação** | Login com conta Google e lista de e-mails autorizados. |
| **BI (2ª VA)** | A aba já existe no menu e exibe o aviso de que será implementada na 2ª VA. Usará só os dados gerados pelos módulos acima. |

## 5. Como os módulos se integram

```
Fornecedor ─► COMPRA ──► ESTOQUE (entrada de insumos, custo médio)
                 └─────► FINANCEIRO (conta a pagar)

Insumos ─► PRODUÇÃO (receita) ──► ESTOQUE (saída de insumos, entrada do produto)

Cliente ─► VENDA ──► ESTOQUE (saída do produto)
               └───► FINANCEIRO (conta a receber ou recebimento imediato)
```

- **Compra:** grava a compra, dá entrada nos insumos, atualiza o custo médio e cria uma conta a pagar.
- **Produção:** confere o saldo dos insumos pela receita, dá saída neles, dá entrada no produto acabado e grava o custo do lote.
- **Venda:** confere o saldo do produto, dá saída e cria a conta a receber (já recebida se for à vista; pendente por 15 dias se for fiado).

## 6. Modelo de dados

12 entidades, definidas em `schema.sql`:

| Entidade | Papel |
|---|---|
| `cliente`, `fornecedor` | Cadastros de pessoas/empresas |
| `item` | Insumo ou produto (custo médio, preço de venda, estoque mínimo) |
| `receita` | Ficha técnica: quanto de cada insumo vai em 1 unidade do produto (N:N entre itens) |
| `compra` + `item_compra` | Cabeçalho e itens de uma compra |
| `venda` + `item_venda` | Cabeçalho e itens de uma venda |
| `producao` | Lotes produzidos, com custo total |
| `mov_estoque` | Livro-razão do estoque (entrada/saída, origem, data, usuário) |
| `conta_pagar`, `conta_receber` | Financeiro gerado por compras e vendas |

Há ainda a view `v_saldo`, que calcula o saldo atual de cada item. O diagrama MER completo está no documento técnico da 1ª VA.

## 7. Regras de negócio

- Não é possível **vender** mais do que o saldo em estoque.
- Não é possível **produzir** sem insumos suficientes, nem sem receita cadastrada.
- **Venda fiada** exige cliente identificado e vence em 15 dias.
- **Venda à vista** (Pix, Dinheiro, Cartão) já nasce como recebida.
- Toda **compra** gera uma conta a pagar com o valor total.
- O **custo médio** é recalculado em compras e produções.
- Quantidades devem ser maiores que zero e valores não podem ser negativos.
- O histórico de movimentações **nunca é apagado**; correções são feitas por ajuste de inventário.
- Só e-mails autorizados acessam o sistema.

## 8. Arquitetura e estrutura de arquivos

O código segue uma arquitetura em camadas. Cada camada só conversa com a camada logo abaixo:

```
   paginas/ ──► servicos/ ──► repositorios/ ──► core/db.py ──► PostgreSQL
 (interface)   (regras)         (somente SQL)     (conexão)
       └──────────────────────────────► repositorios/   (consultas de leitura)
```

| Camada | Responsabilidade | Não deve conter |
|---|---|---|
| `paginas/` | Telas Streamlit, uma por módulo | Regras de negócio e SQL |
| `componentes/` | Peças de interface reutilizáveis (carrinho, CRUD genérico, mensagens) | Regras de negócio e SQL |
| `servicos/` | Regras de negócio e operações integradas entre módulos, cada uma em uma transação | Código de tela |
| `repositorios/` | Todo o SQL do sistema (consultas e comandos) | Regras de negócio |
| `core/` | Conexão/transações (`db.py`) e login Google (`auth.py`) | Regras de negócio |

As **escritas** sempre passam pelo serviço, que valida as regras antes de chamar o repositório. As **leituras simples** (listagens e históricos) vão da página direto ao repositório, para não criar funções repetidas só de repasse.

```
alfajor_da_dimi_erp/
├── app.py                      # Ponto de entrada: login, menu lateral e roteamento
├── schema.sql                  # Tabelas, restrições, índices e view de saldo
├── requirements.txt
├── .streamlit/config.toml      # Tema (paleta caramelo, fonte) e opções do cliente
├── assets/
│   ├── logo.png                # Logo da doceria (barra lateral e tela de login)
│   └── icones/                 # 23 ícones ilustrados (menu, abas e cartões do BI), um PNG transparente por nome
├── scripts/
│   ├── keepalive.py            # Rotina anti-suspensão do Supabase
│   ├── popular_banco.py        # Carga inicial: simula meses de operação pelas regras do sistema
│   └── acordar_app.py          # Visita o app para evitar a hibernação do Streamlit Community Cloud
├── .github/workflows/keepalive.yml   # Mantém o banco do Supabase ativo (diário)
├── .github/workflows/acordar-app.yml # Mantém o app do Streamlit acordado (a cada 8 horas)
├── core/
│   ├── db.py                   # Pool de conexões reutilizadas, transações, cache de leituras e DataFrame
│   └── auth.py                 # Login com Google e lista de e-mails autorizados
├── repositorios/               # SQL
│   ├── cadastros.py            # CRUD de cliente/fornecedor/item e receitas (lista branca de campos)
│   ├── compras.py   vendas.py   producao.py
│   ├── estoque.py              # Livro-razão, saldos e custo médio
│   └── financeiro.py           # Contas a pagar/receber e totais
├── servicos/                   # Regras de negócio
│   ├── cadastros.py            # Validações e mensagens de erro amigáveis
│   ├── compras.py              # Compra → estoque → conta a pagar
│   ├── producao.py             # Receita → consome insumos → gera produto
│   ├── vendas.py               # Venda → estoque → conta a receber
│   ├── estoque.py              # Entrada com custo médio, saída sem saldo negativo, ajuste
│   └── financeiro.py           # Baixas e resumo de caixa
├── paginas/                    # Telas (uma por módulo)
│   ├── inicio.py               # Painel operacional do dia
│   ├── cadastros.py  compras.py  producao.py  vendas.py  estoque.py  financeiro.py
│   └── bi.py                   # Aviso: será implementado na 2ª VA
├── componentes/
│   ├── tema.py                 # Identidade visual: CSS, ícones ilustrados, cabeçalho, KPIs, fluxo, moeda
│   └── ui.py                   # Carrinho, CRUD genérico, tabelas formatadas, mensagens
└── .streamlit/secrets.toml.example
```

### Interface visual
- **Identidade da doceria:** logo na barra lateral e no login, e ícones ilustrados (pasta `assets/icones/`) no menu, nos cabeçalhos das páginas, no fluxo do negócio, nas abas (Cadastros, Estoque e Financeiro) e nos indicadores previstos do BI. A paleta caramelo/creme está em `.streamlit/config.toml` e no CSS de `componentes/tema.py`.
- **Menu lateral com botões** agrupados em *Visão geral*, *Operação* e *Análise*. A tela atual fica no endereço (`?p=estoque`), então atualizar o navegador mantém a página.
- **Cartões de indicadores (KPIs)** nas telas Início, Estoque e Financeiro, e cabeçalho de página com ícone, título e descrição.
- **Tabelas em pt-BR:** valores em reais (R$ 1.234,56), datas no fuso de Recife e títulos de coluna legíveis. Status com ícones (🟡 pendente, 🟢 pago/recebido, 🔴 vencida, ⚠️ repor).
- **Formulários em cartões** e alertas no Início (contas vencidas e itens abaixo do mínimo).

**Trocar um ícone ou a logo:** substitua o arquivo PNG (com fundo transparente) em `assets/icones/<nome>.png` ou `assets/logo.png`, mantendo o nome. Para mudar as cores, edite `primaryColor`, `backgroundColor` e `secondaryBackgroundColor` no `config.toml` e os tons `#BD7D33`, `#D49049` e `#F6E7D3` em `componentes/tema.py`.

### Desempenho
O sistema foi otimizado para ficar fluido mesmo com o banco na nuvem, onde cada ida e volta de rede custa tempo:
- **Pool de conexões** (`core/db.py`): as conexões com o Supabase são abertas uma vez e reutilizadas. Antes, cada consulta abria uma conexão nova (TCP, TLS e autenticação). Conexões ociosas são testadas antes do uso, e se o servidor derrubar uma, a leitura é refeita sozinha em outra conexão.
- **Cache de leituras** (`@leitura`): listagens e totais ficam guardados por até 60 segundos, e o cache é **limpo após qualquer escrita** feita pela interface. As regras críticas (saldo antes de vender, por exemplo) sempre consultam o banco dentro da transação, então o cache nunca causa venda sem estoque.
- **Menos consultas por tela:** os totais do financeiro e as contas vencidas agora saem em uma única consulta cada.
- **Menu sem recarregar a página:** a troca de telas é feita por botões, sem o menu multipágina do Streamlit.

Em um teste local com latência de banco simulada (0,6 s para abrir conexão e 0,15 s por consulta), uma sequência de 8 telas caiu de cerca de 27 s para 5 s, e as telas já visitadas passaram a abrir em menos de 0,1 s.

### Como adicionar uma funcionalidade
1. Se precisar de dados novos, altere o `schema.sql`.
2. Escreva o SQL em `repositorios/`.
3. Escreva a regra em `servicos/` (usando `core.db.tx()` se envolver vários passos).
4. Crie ou edite a tela em `paginas/` e registre-a em `PAGINAS`, no `app.py`.

### Como a 2ª VA se encaixa
Basta criar `repositorios/indicadores.py` (consultas agregadas) e preencher `paginas/bi.py` com os gráficos. Nenhum módulo operacional precisa ser alterado, e o dashboard lê o mesmo banco.

## 9. Tecnologias

Conforme exigido pela disciplina:

- **Python + Streamlit** — interface web
- **PostgreSQL** hospedado no **Supabase** — banco de dados
- **Login com Google** (OIDC nativo do Streamlit)
- **GitHub** — versionamento
- **Streamlit Community Cloud** — publicação

## 10. Como rodar

> **Windows, macOS e Linux:** os comandos abaixo estão em formato Windows. No **macOS/Linux**, use `python3 -m venv venv` e `source venv/bin/activate` para o ambiente virtual, `cp .streamlit/secrets.toml.example .streamlit/secrets.toml` para copiar o modelo e `export DATABASE_URL="..."` no lugar de `set DATABASE_URL=...`. Os demais comandos (`pip install -r requirements.txt`, `streamlit run app.py`, `python scripts/...`) são iguais; nos scripts, troque `\` por `/` nos caminhos.

### 10.1 Banco de dados (Supabase)
1. Crie um projeto no [Supabase](https://supabase.com).
2. Abra o **SQL Editor**, cole o conteúdo de `schema.sql` e execute.
3. Em *Project Settings → Database*, copie a **connection string do pooler** (modo Session). Use o pooler, e não a conexão direta, porque a direta costuma falhar a partir da nuvem do Streamlit.

### 10.2 Login com Google
1. No [Google Cloud Console](https://console.cloud.google.com), crie uma credencial **OAuth (aplicativo Web)**.
2. Em *URIs de redirecionamento autorizados*, adicione:
   - local: `http://localhost:8501/oauth2callback`
   - publicado: `https://SEU-APP.streamlit.app/oauth2callback`
3. Anote o `client_id` e o `client_secret`.

### 10.3 Configurar as credenciais
Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha:
- `[db] url` — connection string do Supabase;
- `[auth]` — `redirect_uri` e um `cookie_secret` aleatório e longo;
- `[auth.google]` — `client_id` e `client_secret`;
- `[acesso] emails` — e-mails autorizados (inclua o do professor). Lista vazia libera qualquer conta Google.

> ⚠️ **Nunca suba o `secrets.toml` para o GitHub.** Ele já está no `.gitignore`.

### 10.4 Rodar localmente
```bash
pip install -r requirements.txt
streamlit run app.py
```

### 10.5 Publicar
1. Suba o código para um repositório no GitHub (sem o `secrets.toml`).
2. No [Streamlit Community Cloud](https://streamlit.io/cloud), crie um app apontando para `app.py`.
3. Em *Settings → Secrets*, cole o conteúdo do seu `secrets.toml`.
4. Confirme que o `redirect_uri` do Google usa a URL final do app.

## 11. Roteiro de demonstração

Para mostrar um fluxo completo passando por todos os módulos:

1. **Cadastros:** crie um fornecedor, um cliente, os insumos (ex.: farinha, manteiga, doce de leite) e um produto (ex.: Alfajor, com preço de venda).
2. **Receitas:** monte a ficha técnica do alfajor (quanto de cada insumo vai em 1 unidade).
3. **Compras:** registre uma compra dos insumos. Veja o estoque e o custo médio atualizados e a conta a pagar criada.
4. **Produção:** produza um lote de alfajores. Veja os insumos baixarem e o produto entrar no estoque.
5. **Vendas:** venda alguns alfajores, uma vez à vista e outra fiado.
6. **Financeiro:** dê baixa nas contas e confira o saldo de caixa.
7. **Estoque:** consulte as movimentações e perceba que cada operação deixou seu rastro.

## 12. Limitações e próximos passos

**Ainda não implementado (1ª VA):**
- orçamentos e emissão de comprovante de venda;
- cancelamento de venda com estorno;
- script de carga de dados de teste de vários meses (necessário para a análise temporal).

**Testes realizados:** as operações de serviço (compra, produção, venda, ajuste de estoque, baixas, validações e mensagens de erro) foram executadas contra um PostgreSQL local usando o `schema.sql`. As telas foram executadas com o framework de testes do Streamlit e também num navegador (Chromium) controlado por script: todas as páginas abrem sem erro, e uma escrita feita pela interface atualiza a tabela. A carga inicial (`scripts/popular_banco.py`) foi executada duas vezes contra um PostgreSQL local, com resultado idêntico e as 12 verificações OK. A rotina anti-suspensão (`scripts/keepalive.py`) também foi executada contra um PostgreSQL local (gravação, limpeza e erro sem variável de ambiente). O visual no navegador, o login Google e o agendamento no GitHub devem ser conferidos no seu ambiente.

**2ª VA (BI):** a aba **BI (2ª VA)** já está no menu, com o aviso de que será implementada na 2ª VA. O módulo de dashboard será conectado diretamente ao banco, com indicadores como faturamento por período, ticket médio, margem por produto, giro de insumos, produtos mais vendidos, inadimplência de fiado e fluxo de caixa, mais a análise e as recomendações exigidas.

---

## 13. Rotina anti-suspensão do banco (GitHub Actions)

No plano gratuito, o Supabase pode **pausar o projeto após cerca de 7 dias sem atividade**, o que deixaria o sistema fora do ar durante as avaliações. Para evitar isso, o próprio projeto traz uma rotina automatizada que acessa o banco todos os dias, sem intervenção manual.

### Como funciona
- **Agendamento:** `.github/workflows/keepalive.yml` roda **todos os dias às 08:00 UTC** (05:00 em Recife). Também pode ser disparado manualmente (*Actions → Manter banco Supabase ativo → Run workflow*) e roda sozinho quando o próprio workflow ou o script são alterados.
- **Ação no banco:** `scripts/keepalive.py` conecta ao PostgreSQL e grava um registro na tabela `keepalive_log` (atividade real de escrita), apaga registros com mais de 30 dias e lê o total. A tabela é criada automaticamente se não existir, e também está no `schema.sql`.
- **Resiliência:** são feitas 3 tentativas de conexão. Se todas falharem, o script termina com erro e o GitHub marca a execução como **falha** (com aviso por e-mail), em vez de fingir que deu certo.
- **Evidência na tela:** o painel **Início** do sistema mostra a data e a hora da última execução da rotina.

### Configuração (uma única vez)
1. No repositório do GitHub, abra **Settings → Secrets and variables → Actions → New repository secret**.
2. Crie o segredo **`DATABASE_URL`** com a *connection string do pooler* do Supabase (a mesma usada em `[db] url` do `secrets.toml`). Use o pooler: os servidores do GitHub usam IPv4 e a conexão direta do Supabase costuma ser apenas IPv6.
3. Envie o código para o GitHub (incluindo a pasta `.github`). O workflow roda automaticamente no push; confirme na aba **Actions** que a execução ficou verde e que o log mostra `OK: banco ativo`.
4. Opcional: no Supabase, abra **Table Editor → `keepalive_log`** para ver os registros diários.

> ⚠️ A senha do banco fica **somente** no segredo do GitHub. Ela nunca deve aparecer no código nem no repositório.

### Limitações
- O GitHub **desativa workflows agendados em repositórios públicos sem nenhuma atividade por 60 dias**. Como o semestre é mais curto e o projeto recebe commits, isso é improvável; se acontecer, basta clicar em *Enable workflow* na aba Actions.
- O horário do agendamento pode atrasar alguns minutos em horários de pico. A execução diária deixa grande folga em relação ao limite de 7 dias do Supabase.
- Esta rotina mantém o **banco** ativo. O aplicativo no Streamlit Community Cloud hiberna após 12 horas sem acessos; a seção 15 explica a rotina que o mantém acordado.

---

## 14. População do banco de dados (carga inicial)

A disciplina exige que o dashboard da 2ª VA use **dados gerados pelo próprio sistema**, em volume suficiente para análise temporal e comparativa. Como a doceria é fictícia, o banco foi povoado por um script que **simula meses de operação** e registra cada operação pelo próprio sistema.

> ⚠️ **Transparência:** clientes, fornecedores, preços, quantidades e datas são **fictícios**, gerados por simulação. O que é "real" é o caminho percorrido: cada registro nasceu de uma operação executada pelas regras de negócio do sistema, e não de um `INSERT` direto nas tabelas.

### Como foi feito
- **Script:** `scripts/popular_banco.py`. Ele usa a **camada de serviços** (`servicos/`), a mesma que a interface usa: cadastros, compras, produção, vendas, baixas financeiras e ajustes de inventário. Portanto valem as mesmas validações (estoque insuficiente, fiado sem cliente etc.), as mesmas transações atômicas e os mesmos cálculos (custo médio, contas a pagar/receber).
- **Datas retroativas:** os serviços aceitam um parâmetro opcional `quando`. Sem ele, usam o momento atual (uso normal da interface); com ele, registram a operação na data e hora informadas. É assim que o histórico de 6 meses é criado sem alterar nenhuma regra.
- **Período:** 01/06/2026 a 27/11/2026 (180 dias).
- **Rastreabilidade:** todas as operações da carga têm o usuário `carga-inicial`, o que permite distingui-las de operações feitas depois pela interface (que gravam o e-mail do usuário).
- **Reprodutível:** a simulação usa semente fixa (`--semente 2026`). Com o mesmo período, a mesma semente e o banco vazio, o resultado é idêntico (confirmado em duas execuções).
- **Datas de cadastro:** as datas de criação de itens e fornecedores foram ajustadas para o início do período, e a dos clientes para o dia em que passam a comprar. É o único `UPDATE` direto feito pelo script.

### Como executar (Windows; no macOS/Linux, veja abaixo)
1. Confirme que o `schema.sql` já foi executado no Supabase e que o ambiente virtual está ativo (`venv\Scripts\activate`).
2. Defina a connection string do **Session pooler** (a mesma do `secrets.toml`) e rode:
```
set DATABASE_URL=postgresql://postgres.xxxx:SENHA@aws-0-sa-east-1.pooler.supabase.com:5432/postgres
python scripts\popular_banco.py --limpar
```
No **macOS/Linux** (terminal com o ambiente virtual ativo):
```
export DATABASE_URL="postgresql://postgres.xxxx:SENHA@aws-0-sa-east-1.pooler.supabase.com:5432/postgres"
python scripts/popular_banco.py --limpar
```
3. O script pede a confirmação `APAGAR` (apaga **todos** os dados do ERP, sem tocar em `keepalive_log`) e mostra o andamento por mês. Em um banco vazio, `--limpar` é opcional.
4. No final ele imprime o resumo e **12 verificações de consistência**. Para repetir só essa conferência: `python scripts\popular_banco.py --verificar`.

O tempo depende da distância até o banco: a execução local leva segundos, e contra o Supabase leva de alguns minutos a cerca de uma hora (são milhares de operações, cada uma em uma transação). Opções úteis: `--inicio`, `--fim`, `--semente`, `--usuario`, `--sim` (não pede confirmação).

> ⚠️ Rode `--limpar` **apenas antes da entrega**. Depois que houver dados reais de uso, ele apagaria tudo. Após a carga, feche o Prompt de Comando (ou use `set DATABASE_URL=` no Windows e `unset DATABASE_URL` no macOS/Linux), porque o aplicativo dá prioridade à variável `DATABASE_URL` quando ela existe.

### Modelo da simulação
| Aspecto | Como foi modelado |
|---|---|
| Catálogo | 5 fornecedores, 13 insumos, 7 produtos com receita (48 itens de ficha técnica), 24 clientes pessoa física e 3 empresas |
| Demanda | Processo de Poisson: 11 vendas/dia no início, com crescimento linear de 30% até o fim |
| Dia da semana | Segunda 0,70, terça 0,80, quarta 0,85, quinta 0,95, sexta 1,25, sábado 1,45, domingo 1,00 |
| Datas sazonais | Namorados, São João, Dia dos Pais, Dia das Crianças e Black Friday, com aumento geral e por produto |
| Pedidos | 35% das vendas identificam o cliente; 1 a 4 produtos por venda; pedidos de empresas (20 a 48 unidades) em cerca de 4% dos dias |
| Pagamento | Balcão: Pix, dinheiro e cartão. Cliente cadastrado: também fiado (20%). Empresas: 70% fiado |
| Inadimplência | Fiado vence em 15 dias: 55% paga em dia, 25% até 10 dias de atraso, 12% de 11 a 40 dias, 8% nunca paga |
| Produção | Reposição por média móvel de 7 dias de vendas, antecipando as datas sazonais; até 3 lotes por produto por dia |
| Compras | Quando o estoque de insumo cai abaixo do mínimo; lotes por insumo, agrupadas por fornecedor, prazo de 0 a 28 dias; preço com inflação de 0,4% ao mês e variação de ±6% |
| Preços | Reajuste de 5% nos produtos em 01/09/2026 (feito pelo cadastro) |
| Inventário | No fim de cada mês, perdas de 0,5% a 3% em 3 insumos, lançadas como ajuste |

### Resultado da carga de referência (semente 2026)
| Tabela | Registros | | Tabela | Registros |
|---|---:|---|---|---:|
| `cliente` | 27 | | `venda` | 2.460 |
| `fornecedor` | 5 | | `item_venda` | 4.772 |
| `item` | 20 | | `mov_estoque` | 6.951 |
| `receita` | 48 | | `conta_pagar` | 142 |
| `compra` / `item_compra` | 142 / 164 | | `conta_receber` | 2.460 |
| `producao` | 258 | | | |

| Mês | Vendas | Faturamento | Ticket médio | Compras | Gasto com insumos |
|---|---:|---:|---:|---:|---:|
| 2026-06 | 405 | R$ 12.652,50 | R$ 31,24 | 21 | R$ 8.524,70 |
| 2026-07 | 383 | R$ 12.677,50 | R$ 33,10 | 23 | R$ 5.279,00 |
| 2026-08 | 379 | R$ 11.910,50 | R$ 31,43 | 23 | R$ 4.872,73 |
| 2026-09 | 396 | R$ 12.820,98 | R$ 32,38 | 24 | R$ 5.543,52 |
| 2026-10 | 496 | R$ 17.022,10 | R$ 34,32 | 27 | R$ 7.517,22 |
| 2026-11 (até o dia 27) | 401 | R$ 14.528,07 | R$ 36,23 | 24 | R$ 5.874,26 |
| **Total** | **2.460** | **R$ 81.611,65** | | **142** | **R$ 37.611,43** |

Também foram registradas 258 produções (13.866 unidades), 15 ajustes de inventário e 276 baixas financeiras. Financeiro ao final: recebido R$ 80.012,77, pago R$ 34.299,77, saldo de caixa R$ 45.713,00, a receber R$ 1.598,88 (31 contas) e a pagar R$ 3.311,66 (13 contas). Nenhuma operação foi bloqueada pelas regras, e 112 itens de pedidos não foram atendidos por falta de estoque (parte da demanda simulada, e não erro). A quantidade de contas vencidas depende da data em que o sistema for aberto.

### Verificações de consistência (todas OK)
Toda venda tem conta a receber; total da venda = soma dos itens; conta a receber = total da venda; total da compra = soma dos itens; conta a pagar = total da compra; nenhum item com saldo negativo; entradas de compra = itens comprados; entradas de produção = unidades produzidas; saídas de venda = itens vendidos; a movimentação de venda tem a data da venda; ajustes de inventário não têm documento de origem; baixas têm data.

### Limitações
Os padrões de demanda, sazonalidade e inadimplência são hipóteses do modelo, e não dados observados. Os resultados da 2ª VA devem ser lidos como análise de um negócio simulado. Os dados de uso real só aparecerão depois da entrega.

---

## 15. Publicação: GitHub, Streamlit e GitHub Actions

Há **duas hibernações diferentes**, e cada uma tem a sua rotina:

| O que hiberna | Quando | Rotina que resolve |
|---|---|---|
| **Banco** (Supabase, plano gratuito) | Após cerca de 7 dias sem atividade | `keepalive.yml`: grava no banco todos os dias |
| **Aplicativo** (Streamlit Community Cloud) | Após 12 horas sem nenhum acesso | `acordar-app.yml`: visita o app a cada 8 horas |

### 15.1 Enviar o código para o GitHub
1. Instale o Git: no **macOS**, rode `git --version` (se faltar, ele oferece instalar as ferramentas de linha de comando); no **Windows**, baixe em git-scm.com.
2. Crie um repositório **vazio** em github.com (*New repository*, sem README). Pode ser público ou privado.
3. Na pasta do projeto:
```
git config --global user.name "Seu Nome"
git config --global user.email "seu@email.com"
git init
git add .
git status
```
No `git status`, confirme que **`secrets.toml` não aparece** (ele está no `.gitignore`).
```
git commit -m "ERP Alfajor da Dimi - 1a VA"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/NOME-DO-REPO.git
git push -u origin main
```
O GitHub abre uma janela de login no navegador (ou pede um *Personal Access Token* no lugar da senha). Para atualizar depois: `git add .`, `git commit -m "mensagem"` e `git push`; o Streamlit atualiza o app sozinho.

### 15.2 Publicar no Streamlit Community Cloud
1. Acesse share.streamlit.io, entre com o GitHub e clique em **Create app**.
2. Escolha o repositório, o branch `main` e o arquivo principal `app.py`. Em *Advanced settings*, escolha o Python 3.12 e defina o endereço (subdomínio) do app.
3. No campo **Secrets**, cole o conteúdo do seu `secrets.toml` (`[db]`, `[auth]`, `[auth.google]` e `[acesso]`), trocando `redirect_uri` por `https://SEU-APP.streamlit.app/oauth2callback`.
4. No Google Cloud, adicione essa mesma URI aos redirecionamentos do cliente OAuth e cadastre os e-mails autorizados (inclusive o do professor) como usuários de teste, ou publique o app.
5. Clique em **Deploy** e aguarde a instalação das dependências.

### 15.3 Ativar o GitHub Actions
Os dois fluxos já estão na pasta `.github/workflows/` e passam a valer assim que o código chega ao GitHub.
1. **Banco:** em *Settings → Secrets and variables → Actions → aba Secrets → New repository secret*, crie `DATABASE_URL` com a connection string do **Session pooler** do Supabase.
2. **App:** na mesma tela, abra a aba **Variables → New repository variable** e crie `APP_URL` com o endereço do app (ex.: `https://meu-app.streamlit.app`). É uma variável, e não um segredo, porque o endereço é público.
3. Abra a aba **Actions**. Se o GitHub pedir, clique em *I understand my workflows, enable them*.
4. Rode cada fluxo uma vez, em *Manter banco Supabase ativo → Run workflow* e em *Manter app Streamlit acordado → Run workflow*. Os dois devem terminar em verde: o primeiro mostra `OK: banco ativo` e o segundo `O app já estava acordado` (ou `botão de reativação clicado`, se ele estava dormindo).
5. A partir daí, os fluxos rodam sozinhos: o do banco todos os dias, e o do app a cada 8 horas.

### 15.4 Limitações
- O GitHub **desativa fluxos agendados em repositórios públicos sem atividade por 60 dias**. Se acontecer, clique em *Enable workflow* na aba Actions.
- O horário dos agendamentos pode atrasar alguns minutos. Um app que dormir por algum motivo volta a qualquer momento com *"Yes, get this app back up!"*, e qualquer pessoa com acesso ao app pode clicar.
- A rotina do app só visita a tela de login, o que já conta como acesso, mas não faz login nem altera dados.
- Se o fluxo do app falhar, o GitHub avisa por e-mail. Para desativá-lo, remova a variável `APP_URL` (o fluxo passa a não fazer nada).

---

*Projeto acadêmico — UFAPE, Bacharelado em Ciência da Computação, disciplina Sistemas de Informação e Tecnologias, 2026.2.*
