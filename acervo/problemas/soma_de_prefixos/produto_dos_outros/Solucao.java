class Solucao {
    int[] produtoDosOutros(int[] numeros) {
        int[] produto = new int[numeros.length];
        int acumulado = 1;
        for (int i = 0; i < numeros.length; i++) {
            produto[i] = acumulado;
            acumulado *= numeros[i];
        }
        acumulado = 1;
        for (int i = numeros.length - 1; i >= 0; i--) {
            produto[i] *= acumulado;
            acumulado *= numeros[i];
        }
        return produto;
    }
}
