class Solucao {
    int trechoComTrocas(String texto, int k) {
        int[] contagem = new int[26];
        int inicio = 0, frequente = 0;
        for (int fim = 0; fim < texto.length(); fim++) {
            frequente = Math.max(frequente, ++contagem[texto.charAt(fim) - 'A']);
            if (fim - inicio + 1 - frequente > k) contagem[texto.charAt(inicio++) - 'A']--;
        }
        return texto.length() - inicio;
    }
}
