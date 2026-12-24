import java.util.*;

class Solucao {
    int menorCaminho(int[][] grade) {
        int n = grade.length, m = grade[0].length;
        if (grade[0][0] == 1) return -1;
        grade[0][0] = 1;
        Deque<int[]> fila = new ArrayDeque<>();
        fila.add(new int[] {0, 0, 1});
        while (!fila.isEmpty()) {
            int[] p = fila.poll();
            if (p[0] == n - 1 && p[1] == m - 1) return p[2];
            for (int[] d : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
                int x = p[0] + d[0], y = p[1] + d[1];
                if (x < 0 || y < 0 || x >= n || y >= m || grade[x][y] == 1) continue;
                grade[x][y] = 1;
                fila.add(new int[] {x, y, p[2] + 1});
            }
        }
        return -1;
    }
}
