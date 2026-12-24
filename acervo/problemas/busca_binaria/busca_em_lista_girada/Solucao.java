import java.util.*;

class Solucao {
    int buscaEmListaGirada(int[] numeros, int alvo) {
        int inicio = 0, fim = numeros.length - 1;
        while (inicio <= fim) {
            int meio = inicio + (fim - inicio) / 2;
            if (numeros[meio] == alvo) return meio;
            boolean naEsquerda = numeros[inicio] <= numeros[meio]
                ? numeros[inicio] <= alvo && alvo < numeros[meio]
                : !(numeros[meio] < alvo && alvo <= numeros[fim]);
            if (naEsquerda) fim = meio - 1;
            else inicio = meio + 1;
        }
        return -1;
    }
}
