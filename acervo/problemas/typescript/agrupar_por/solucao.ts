export function agruparPor<T>(itens: T[], chave: keyof T): Record<string, T[]> {
  const grupos: Record<string, T[]> = {};
  for (const item of itens) {
    (grupos[String(item[chave])] ??= []).push(item);
  }
  return grupos;
}
