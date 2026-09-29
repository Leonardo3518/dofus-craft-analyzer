# ⚔️ Dofus Craft Analyzer & Stuff Creator

Ferramenta desktop profissional desenvolvida em Python para simulação de confecção de itens, cálculo de custos, análise de lucratividade de artesanato no HDV e simulação completa de builds (**Stuff Creator**) para o **Dofus**.

O sistema desmembra automaticamente todos os ingredientes de uma receita, decompõe a compra de recursos na escala exata de lotes de mercado (**1, 10, 100 e 1.000 unidades**), cruza dados com cotações dinâmicas de HDV sincronizadas diretamente de planilhas online (Google Sheets / Excel) por servidor e analisa a viabilidade econômica de montar sets completos.

---

## 🚀 Funcionalidades Principais

### 1. Catálogo Completo & Banco de Dados de Alta Performance
* Mais de **21.776 itens** cadastrados em banco local ultrarrápido (**SQLite em modo WAL com cache de 64 MB em RAM**).
* Mais de **4.858 receitas de artesanato** com mais de 24.500 relações de ingredientes.
* Busca instantânea com debounce por Nome ou ID numérico oficial do item.

### 2. Decomposição Realista de Aquisição no Mercado
* O algoritmo decompõe cada ingrediente na escala exata de compra do jogo:
  * Quantidades $< 10$: compras unitárias no **Lote 1**.
  * Quantidades $< 100$: lotes de **10** $+$ unidades residuais no **Lote 1**.
  * Quantidades $< 1.000$: lotes de **100** $+$ lotes de **10** $+$ unidades no **Lote 1**.
  * Quantidades $\ge 1.000$: lotes de **1.000** $+$ sobras decompostas nas escalas acima.
* **Fallback Inteligente:** Caso algum lote parcial específico esteja com estoque zerado no HDV, o algoritmo utiliza o custo unitário do lote disponível mais próximo apenas para aquela parcela.

### 3. 🛡️ Stuff Creator Completo com Análise Econômica
* **Montador de Equipamentos:** Equipamento interativo de todos os slots (Arma, Chapéu, Capa, Amuleto, Anéis, Cinto, Botas, Escudo, Dofus/Troféus e Mascote).
* **Cálculo de Características e Resistências:** Soma automática de atributos base, pergaminhos, itens e bônus de panóplias com teto de 50% de resistência elemental.
* **Comparativo Econômico (Craft vs Loja HDV):**
  * 🔨 **Custo de Fabricação:** Total gasto em insumos para forjar o set.
  * 🏷️ **Preço na Loja (HDV):** Preço de compra pronta dos equipamentos no mercado.
  * ⚖️ **Economia ao Fabricar:** Diferencial em Kamas e porcentagem (`+X K (+Y%)`) para saber se vale a pena forjar ou comprar pronto.
* **Lista de Compras Consolidada:** Copia em 1 clique a lista de todos os recursos necessários agrupados por categoria para comprar no mercado.

### 4. 📈 Ranking de Melhores Lucros & Margens
* Modal dedicado com listagem completa de itens lucrativos ou deficitários.
* Ordenação por **Margem Líquida (Kamas)**, **ROI (%)**, **Custo de Craft** e **Nível**.
* **Carregamento Incremental Suave:** Paginação dinâmica sem reconstrução de tela, permitindo carregar centenas de itens sem travamentos.

### 5. 🌐 Sincronização Online por Servidor
* Suporte nativo a múltiplos servidores (**Draconiros, Tal Kasha, Imagiro, Orukam, Tylezia, Hell Mina, Ombre**).
* Importação automática de links públicos do **Google Sheets** e planilhas Excel online com cache offline local.

### 6. 🔐 Licenciamento Remoto Integrado
* Validação de chave com verificação periódica em nuvem via Google Apps Script.

---

## 🛠️ Como Executar

### Opção 1: Executável Direto para Windows (Sem Instalação)
Basta dar um duplo clique no arquivo:
* **`DofusCraftAnalyzer.exe`** ou no atalho **`Executar_Craft_Analyzer.bat`**.

### Opção 2: A Partir do Código Fonte (Python 3.10+)

1. Clone o repositório:
```bash
git clone https://github.com/seu-usuario/dofus-craft-analyzer.git
cd dofus-craft-analyzer
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Execute a aplicação:
```bash
python run_app.py
```

---

## 📂 Arquitetura do Projeto

```text
├── craft_analyzer/
│   ├── config.py                 # Configurações globais, servidores e constantes
│   ├── main.py                   # Ponto de entrada e auto-inicialização
│   │
│   ├── database/                 # Persistência relacional SQLite (crafting_database.db)
│   │   ├── schema.sql            # DDL normalizado com suporte a múltiplos servidores
│   │   ├── ingestion.py          # Ingestor ultrarrápido dos arquivos da enciclopédia
│   │   └── repository.py         # Consultas SQL, índices cobridores e PRAGMAs WAL
│   │
│   ├── market/                   # Camada de Mercado e Cotações
│   │   ├── hdv_parser.py         # Leitor robusto (CSV e Excel) com suporte multi-encoding
│   │   ├── online_sync.py        # Sincronizador de Google Sheets e planilhas online
│   │   └── pricing_strategy.py   # Algoritmo de decomposição exata de lotes de mercado
│   │
│   ├── engine/                   # Motor Analítico de Custos de Artesanato
│   │   ├── models.py             # Dataclasses de domínio (CraftAnalysis, IngredientAnalysis, etc.)
│   │   └── craft_engine.py       # Cálculo de custos, margens e agrupamentos por servidor
│   │
│   ├── stuff/                    # Motor do Stuff Creator
│   │   ├── models.py             # Modelos de builds, slots e atributos
│   │   └── engine.py             # Cálculo de atributos, bônus de conjunto e preços HDV
│   │
│   ├── license/                  # Módulo de Validação e Ativação de Licenças
│   │
│   └── ui/                       # Interface Gráfica Moderna (CustomTkinter)
│       ├── app.py                # Janela principal com tema Dark
│       ├── image_manager.py      # Cache e busca otimizada de imagens
│       ├── components/           # Componentes de Craft, Busca e Modal de Lucros
│       └── stuff/                # Visualizações do Stuff Creator, Picker e Painéis
│
├── tests/                        # Suíte com 20 testes unitários automatizados
├── servers_config.json           # Cadastro de links online de cada servidor
├── requirements.txt              # Dependências Python
├── .gitignore                    # Regras de exclusão para o Git
└── README.md                     # Documentação oficial
```

---

## 🧪 Testes Automatizados & CI

Para rodar a suíte completa de testes:

```bash
python -m unittest discover tests
```

O repositório conta com pipeline de **Integração Contínua (GitHub Actions)** em `.github/workflows/tests.yml` que valida automaticamente todos os testes a cada `push` e `pull_request`.

---

## 📄 Licença

Este projeto está sob a licença [MIT](LICENSE).
