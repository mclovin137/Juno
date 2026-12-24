import java.util.*;

class Solucao {
    int[] somaDeDois(int[] numeros, int alvo) {
        Map<Integer, Integer> vistos = new HashMap<>();
        for (int i = 0; i < numeros.length; i++) {
            Integer outro = vistos.get(alvo - numeros[i]);
            if (outro != null) return new int[] {outro, i};
            vistos.put(numeros[i], i);
        }
        return new int[0];
    }
}
