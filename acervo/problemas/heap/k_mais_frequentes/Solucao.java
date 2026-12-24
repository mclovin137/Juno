import java.util.*;

class Solucao {
    List<Integer> kMaisFrequentes(int[] numeros, int k) {
        Map<Integer, Integer> contagem = new HashMap<>();
        for (int n : numeros) contagem.merge(n, 1, Integer::sum);
        Queue<Integer> menores = new PriorityQueue<>(Comparator.comparing(contagem::get));
        for (int n : contagem.keySet()) {
            menores.add(n);
            if (menores.size() > k) menores.poll();
        }
        return new ArrayList<>(menores);
    }
}
