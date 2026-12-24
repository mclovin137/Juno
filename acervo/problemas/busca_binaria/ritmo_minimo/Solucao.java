class Solucao {
    int ritmoMinimo(int[] pilhas, int h) {
        int inicio = 1, fim = 1;
        for (int p : pilhas) fim = Math.max(fim, p);
        while (inicio < fim) {
            int ritmo = inicio + (fim - inicio) / 2;
            long horas = 0;
            for (int p : pilhas) horas += (p + ritmo - 1L) / ritmo;
            if (horas <= h) fim = ritmo;
            else inicio = ritmo + 1;
        }
        return inicio;
    }
}
