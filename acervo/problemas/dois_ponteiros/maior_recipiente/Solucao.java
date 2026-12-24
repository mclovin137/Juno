class Solucao {
    int maiorRecipiente(int[] alturas) {
        int i = 0, j = alturas.length - 1, maior = 0;
        while (i < j) {
            maior = Math.max(maior, (j - i) * Math.min(alturas[i], alturas[j]));
            if (alturas[i] < alturas[j]) i++;
            else j--;
        }
        return maior;
    }
}
