CREATE TABLE historia (
  id TEXT PRIMARY KEY, titulo TEXT NOT NULL, situacao TEXT NOT NULL, tarefa TEXT NOT NULL,
  acao TEXT NOT NULL, resultado TEXT NOT NULL, evidencia TEXT NOT NULL,
  competencias TEXT NOT NULL, estado TEXT NOT NULL CHECK (estado IN ('rascunho', 'pronta'))
) STRICT;
CREATE TABLE pergunta_real (
  id TEXT PRIMARY KEY, texto TEXT NOT NULL, item_id TEXT REFERENCES item_perfil (id),
  dia TEXT NOT NULL, resposta TEXT NOT NULL, melhorada TEXT NOT NULL
) STRICT;
CREATE TABLE vaga (
  id TEXT PRIMARY KEY, nome TEXT NOT NULL, itens TEXT NOT NULL, ate TEXT NOT NULL
) STRICT;
CREATE TABLE simulado (
  id TEXT PRIMARY KEY, dia TEXT NOT NULL, inicio TEXT NOT NULL, fim TEXT,
  vaga_id TEXT REFERENCES vaga (id), cartoes TEXT NOT NULL
) STRICT;
