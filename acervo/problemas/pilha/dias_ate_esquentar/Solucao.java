import java.util.*;

class Solucao {
    int[] diasAteEsquentar(int[] temperaturas) {
        int[] espera = new int[temperaturas.length];
        Deque<Integer> pilha = new ArrayDeque<>();
        for (int dia = 0; dia < temperaturas.length; dia++) {
            while (!pilha.isEmpty() && temperaturas[pilha.peek()] < temperaturas[dia]) {
                int anterior = pilha.pop();
                espera[anterior] = dia - anterior;
            }
            pilha.push(dia);
        }
        return espera;
    }
}
