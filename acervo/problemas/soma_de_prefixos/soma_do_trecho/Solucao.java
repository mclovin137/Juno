import java.util.*;

class Solucao {
    int somaDoTrecho(int[] numeros, int k) {
        Map<Integer, Integer> vistas = new HashMap<>(Map.of(0, 1));
        int soma = 0, trechos = 0;
        for (int n : numeros) {
            soma += n;
            trechos += vistas.getOrDefault(soma - k, 0);
            vistas.merge(soma, 1, Integer::sum);
        }
        return trechos;
    }
}
