class Solucao {
    int subsequenciaComum(String a, String b) {
        int[] linha = new int[b.length() + 1];
        for (char letra : a.toCharArray()) {
            int diagonal = 0;
            for (int j = 1; j <= b.length(); j++) {
                int acima = linha[j];
                linha[j] = letra == b.charAt(j - 1) ? diagonal + 1 : Math.max(acima, linha[j - 1]);
                diagonal = acima;
            }
        }
        return linha[b.length()];
    }
}
