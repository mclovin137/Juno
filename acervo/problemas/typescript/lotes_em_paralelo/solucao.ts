const esperar = (ms: number) => new Promise((fim) => setTimeout(fim, ms));

export async function lotesEmParalelo(tempos: number[], limite: number): Promise<[number[], number]> {
  const resultados: number[] = new Array(tempos.length);
  let [proxima, ativas, maximo] = [0, 0, 0];
  const trabalhar = async () => {
    while (proxima < tempos.length) {
      const i = proxima++;
      maximo = Math.max(maximo, ++ativas);
      await esperar(tempos[i]);
      resultados[i] = tempos[i] * 2;
      ativas--;
    }
  };
  await Promise.all(Array.from({ length: limite }, trabalhar));
  return [resultados, maximo];
}
