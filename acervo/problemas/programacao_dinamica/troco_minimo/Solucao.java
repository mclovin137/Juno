import java.util.*;

class Solucao {
    int trocoMinimo(int[] moedas, int total) {
        int impossivel = total + 1;
        int[] menor = new int[total + 1];
        Arrays.fill(menor, 1, total + 1, impossivel);
        for (int v = 1; v <= total; v++)
            for (int m : moedas)
                if (m <= v) menor[v] = Math.min(menor[v], menor[v - m] + 1);
        return menor[total] == impossivel ? -1 : menor[total];
    }
}
