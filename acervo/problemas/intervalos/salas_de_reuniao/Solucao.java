import java.util.*;

class Solucao {
    int salasDeReuniao(int[][] reunioes) {
        Arrays.sort(reunioes, Comparator.comparingInt(r -> r[0]));
        Queue<Integer> fins = new PriorityQueue<>();
        for (int[] r : reunioes) {
            if (!fins.isEmpty() && fins.peek() <= r[0]) fins.poll();
            fins.add(r[1]);
        }
        return fins.size();
    }
}
