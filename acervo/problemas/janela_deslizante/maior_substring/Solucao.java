import java.util.*;

class Solucao {
    int maiorSubstring(String texto) {
        Map<Character, Integer> ultima = new HashMap<>();
        int inicio = 0, maior = 0;
        for (int i = 0; i < texto.length(); i++) {
            Integer antes = ultima.put(texto.charAt(i), i);
            if (antes != null && antes >= inicio) inicio = antes + 1;
            maior = Math.max(maior, i - inicio + 1);
        }
        return maior;
    }
}
