import java.util.*;

class Solucao {
    boolean ordemDasMaterias(int n, int[][] pares) {
        List<List<Integer>> seguintes = new ArrayList<>();
        for (int i = 0; i < n; i++) seguintes.add(new ArrayList<>());
        int[] pendentes = new int[n];
        for (int[] par : pares) {
            seguintes.get(par[1]).add(par[0]);
            pendentes[par[0]]++;
        }
        Deque<Integer> fila = new ArrayDeque<>();
        for (int i = 0; i < n; i++) if (pendentes[i] == 0) fila.add(i);
        int feitas = 0;
        while (!fila.isEmpty()) {
            feitas++;
            for (int m : seguintes.get(fila.poll())) if (--pendentes[m] == 0) fila.add(m);
        }
        return feitas == n;
    }
}
