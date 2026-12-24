const esperar = (ms: number) => new Promise((fim) => setTimeout(fim, ms));

export async function lotesEmParalelo(tempos: number[], limite: number): Promise<[number[], number[]]> {
  const resultados: number[] = new Array(tempos.length);
  const terminaram: number[] = [];
  let proxima = 0;
  const trabalhar = async () => {
    while (proxima < tempos.length) {
      const i = proxima++;
      await esperar(tempos[i]);
      resultados[i] = tempos[i] * 2;
      terminaram.push(i);
    }
  };
  await Promise.all(Array.from({ length: limite }, trabalhar));
  return [resultados, terminaram];
}
