import java.util.*;

class Solucao {
    List<Integer> juntarListas(int[][] listas) {
        Queue<int[]> proximos = new PriorityQueue<>(Comparator.comparingInt(p -> listas[p[0]][p[1]]));
        for (int i = 0; i < listas.length; i++) if (listas[i].length > 0) proximos.add(new int[] {i, 0});
        List<Integer> juntas = new ArrayList<>();
        while (!proximos.isEmpty()) {
            int[] p = proximos.poll();
            juntas.add(listas[p[0]][p[1]]);
            if (++p[1] < listas[p[0]].length) proximos.add(p);
        }
        return juntas;
    }
}
