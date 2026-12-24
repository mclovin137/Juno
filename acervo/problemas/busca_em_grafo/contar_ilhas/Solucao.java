import java.util.*;

class Solucao {
    int contarIlhas(int[][] grade) {
        int ilhas = 0;
        Deque<int[]> pilha = new ArrayDeque<>();
        for (int i = 0; i < grade.length; i++) {
            for (int j = 0; j < grade[0].length; j++) {
                if (grade[i][j] != 1) continue;
                ilhas++;
                grade[i][j] = 0;
                pilha.push(new int[] {i, j});
                while (!pilha.isEmpty()) {
                    int[] p = pilha.pop();
                    for (int[] d : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
                        int x = p[0] + d[0], y = p[1] + d[1];
                        if (x < 0 || y < 0 || x >= grade.length || y >= grade[0].length || grade[x][y] != 1) continue;
                        grade[x][y] = 0;
                        pilha.push(new int[] {x, y});
                    }
                }
            }
        }
        return ilhas;
    }
}
