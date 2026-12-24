import java.util.*;

class Solucao {
    List<List<String>> agruparAnagramas(String[] palavras) {
        Map<String, List<String>> grupos = new HashMap<>();
        for (String palavra : palavras) {
            char[] letras = palavra.toCharArray();
            Arrays.sort(letras);
            grupos.computeIfAbsent(new String(letras), c -> new ArrayList<>()).add(palavra);
        }
        return new ArrayList<>(grupos.values());
    }
}
