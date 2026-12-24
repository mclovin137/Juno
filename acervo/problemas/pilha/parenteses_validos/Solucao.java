import java.util.*;

class Solucao {
    boolean parentesesValidos(String texto) {
        Deque<Character> pilha = new ArrayDeque<>();
        for (char c : texto.toCharArray()) {
            if (c == '(') pilha.push(')');
            else if (c == '[') pilha.push(']');
            else if (c == '{') pilha.push('}');
            else if (pilha.isEmpty() || pilha.pop() != c) return false;
        }
        return pilha.isEmpty();
    }
}
