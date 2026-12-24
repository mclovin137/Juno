import java.util.*;

class Solucao {
    List<List<Integer>> subconjuntos(int[] numeros) {
        List<List<Integer>> todos = new ArrayList<>();
        todos.add(new ArrayList<>());
        for (int n : numeros) {
            int tamanho = todos.size();
            for (int i = 0; i < tamanho; i++) {
                List<Integer> novo = new ArrayList<>(todos.get(i));
                novo.add(n);
                todos.add(novo);
            }
        }
        return todos;
    }
}
