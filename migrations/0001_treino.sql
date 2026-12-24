CREATE TABLE item_perfil (
  id TEXT PRIMARY KEY, nome TEXT NOT NULL, trilha TEXT NOT NULL,
  ordem INTEGER NOT NULL, nivel_prova TEXT NOT NULL
) STRICT;
CREATE TABLE cartao (
  id TEXT PRIMARY KEY, tipo TEXT NOT NULL CHECK (tipo IN ('pergunta', 'problema', 'comportamental')),
  item_id TEXT REFERENCES item_perfil (id), posicao INTEGER NOT NULL,
  versao TEXT NOT NULL, conteudo TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1
) STRICT;
CREATE TABLE tentativa (
  id TEXT PRIMARY KEY, cartao_id TEXT NOT NULL REFERENCES cartao (id),
  tipo TEXT NOT NULL CHECK (tipo IN ('pergunta', 'relembrar', 'resolver', 'comportamental')),
  linguagem TEXT, minutos REAL NOT NULL CHECK (minutos >= 0), passou INTEGER,
  nota INTEGER NOT NULL CHECK (nota BETWEEN 0 AND 5), dia TEXT NOT NULL,
  criada_em TEXT NOT NULL, moveu INTEGER NOT NULL DEFAULT 0, simulado_id TEXT
) STRICT;
CREATE INDEX tentativa_cartao ON tentativa (cartao_id, dia, criada_em);
CREATE INDEX tentativa_dia ON tentativa (dia);
CREATE TABLE agenda (
  cartao_id TEXT PRIMARY KEY REFERENCES cartao (id), repeticoes INTEGER NOT NULL,
  intervalo INTEGER NOT NULL, facilidade REAL NOT NULL, proxima TEXT NOT NULL,
  proxima_linguagem TEXT
) STRICT;
