// Roda a solução em TypeScript (o Node remove os tipos): node executor.mjs solucao.ts casos.json saida.json
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const [solucao, casos, saida] = process.argv.slice(2);
const dados = JSON.parse(readFileSync(casos, "utf8"));
const funcao = (await import(pathToFileURL(solucao)))[dados.funcao];
const inicio = performance.now();
const resultados = [];
for (const caso of dados.casos) {
  try {
    resultados.push({ valor: (await funcao(...structuredClone(caso.entrada))) ?? null });
  } catch (erro) {
    resultados.push({ erro: String(erro) });
  }
}
writeFileSync(saida, JSON.stringify({ ms: performance.now() - inicio, resultados }));
