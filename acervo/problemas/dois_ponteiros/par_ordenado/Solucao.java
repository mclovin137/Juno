class Solucao {
    int[] parOrdenado(int[] numeros, int alvo) {
        int i = 0, j = numeros.length - 1;
        while (i < j) {
            int soma = numeros[i] + numeros[j];
            if (soma == alvo) return new int[] {i + 1, j + 1};
            if (soma < alvo) i++;
            else j--;
        }
        return new int[0];
    }
}
