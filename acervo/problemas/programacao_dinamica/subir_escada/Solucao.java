class Solucao {
    int subirEscada(int degraus) {
        int anterior = 1, atual = 1;
        for (int i = 1; i < degraus; i++) {
            int proximo = anterior + atual;
            anterior = atual;
            atual = proximo;
        }
        return atual;
    }
}
