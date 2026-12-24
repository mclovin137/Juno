import java.util.*;

class Solucao {
    int[][] juntarIntervalos(int[][] intervalos) {
        Arrays.sort(intervalos, Comparator.comparingInt(x -> x[0]));
        List<int[]> juntos = new ArrayList<>();
        for (int[] atual : intervalos) {
            int[] ultimo = juntos.isEmpty() ? null : juntos.get(juntos.size() - 1);
            if (ultimo != null && atual[0] <= ultimo[1]) ultimo[1] = Math.max(ultimo[1], atual[1]);
            else juntos.add(atual.clone());
        }
        return juntos.toArray(new int[0][]);
    }
}
