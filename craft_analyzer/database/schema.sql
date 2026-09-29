-- database/schema.sql
-- Estrutura relacional otimizada para o Calculador e Analisador de Crafting Dofus com suporte a múltiplos servidores

-- 1. Catálogo de Tipos e Categorias
CREATE TABLE IF NOT EXISTS tipos_itens (
    id INTEGER PRIMARY KEY,
    nome_tipo TEXT NOT NULL,
    super_tipo TEXT NOT NULL,
    categoria_id INTEGER NOT NULL
);

-- 2. Catálogo Geral de Itens
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    nivel INTEGER NOT NULL DEFAULT 1,
    tipo_id INTEGER,
    tipo_nome TEXT,
    peso_pods INTEGER DEFAULT 0,
    preco_base INTEGER DEFAULT 0,
    descricao TEXT,
    FOREIGN KEY (tipo_id) REFERENCES tipos_itens (id)
);

CREATE INDEX IF NOT EXISTS idx_items_nome ON items (nome COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_items_tipo ON items (tipo_id);
CREATE INDEX IF NOT EXISTS idx_items_nivel ON items (nivel);

-- 3. Cabeçalho de Receitas
CREATE TABLE IF NOT EXISTS receitas (
    item_id INTEGER PRIMARY KEY,
    nome_item TEXT NOT NULL,
    nivel INTEGER NOT NULL,
    qtd_ingredientes INTEGER NOT NULL,
    FOREIGN KEY (item_id) REFERENCES items (id)
);

-- 4. Ingredientes de cada Receita
CREATE TABLE IF NOT EXISTS receita_ingredientes (
    item_id INTEGER NOT NULL,
    ingrediente_id INTEGER NOT NULL,
    quantidade INTEGER NOT NULL,
    PRIMARY KEY (item_id, ingrediente_id),
    FOREIGN KEY (item_id) REFERENCES receitas (item_id),
    FOREIGN KEY (ingrediente_id) REFERENCES items (id)
);

CREATE INDEX IF NOT EXISTS idx_receita_ing_item ON receita_ingredientes (item_id);
CREATE INDEX IF NOT EXISTS idx_receita_ing_insumo ON receita_ingredientes (ingrediente_id);

-- 5. Cotações de Mercado HDV por Servidor
CREATE TABLE IF NOT EXISTS hdv_precos (
    item_id INTEGER NOT NULL,
    servidor TEXT NOT NULL DEFAULT 'Draconiros',
    nome_hdv TEXT,
    lote_1 INTEGER DEFAULT 0,
    lote_10 INTEGER DEFAULT 0,
    lote_100 INTEGER DEFAULT 0,
    lote_1000 INTEGER DEFAULT 0,
    data_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (item_id, servidor),
    FOREIGN KEY (item_id) REFERENCES items (id)
);

CREATE INDEX IF NOT EXISTS idx_hdv_item_servidor ON hdv_precos (item_id, servidor);
