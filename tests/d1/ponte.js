// Ponte de teste: executa no D1 local (wrangler) o SQL que o Juno prepara.
export default {
  async fetch(pedido, env) {
    const { ler, lote } = await pedido.json();
    const preparar = ([sql, dados]) => (dados === null ? env.DB.prepare(sql) : env.DB.prepare(sql).bind(dados));
    try {
      if (lote) return Response.json((await env.DB.batch(lote.map(preparar))).map((r) => r.results));
      return Response.json((await preparar(ler).all()).results);
    } catch (erro) {
      return new Response(String(erro), { status: 500 });
    }
  },
};
