WITH posicoes AS (
  SELECT area, nome, salario,
    DENSE_RANK() OVER (PARTITION BY area ORDER BY salario DESC) AS posicao
  FROM pessoa
)
SELECT area, nome, salario
FROM posicoes
WHERE posicao <= 2
ORDER BY area, salario DESC, nome;
