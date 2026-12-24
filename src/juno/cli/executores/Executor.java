import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;

/** Roda Solucao.java: java Executor casos.json saida.json. Lê JSON sem biblioteca externa. */
public final class Executor {
    private final String texto;
    private int i;

    private Executor(String texto) { this.texto = texto; }

    public static void main(String[] args) throws Exception {
        var dados = (Map<?, ?>) new Executor(Files.readString(Path.of(args[0]))).ler();
        var nome = (String) dados.get("funcao");
        var casos = (List<?>) dados.get("casos");
        int parametros = ((List<?>) ((Map<?, ?>) casos.get(0)).get("entrada")).size();
        // Pelo número de parâmetros também: a solução pode ter um método auxiliar com o mesmo nome.
        var metodo = Arrays.stream(Solucao.class.getDeclaredMethods())
            .filter(m -> m.getParameterCount() == parametros)
            .filter(m -> m.getName().equals(nome) || m.getName().equals(camelo(nome)))
            .findFirst().orElseThrow(() -> new NoSuchMethodException("Falta o método " + camelo(nome)));
        metodo.setAccessible(true);
        var construtor = Solucao.class.getDeclaredConstructor();
        construtor.setAccessible(true);
        var saidas = new ArrayList<String>();
        long inicio = System.nanoTime();
        for (var caso : casos) {
            var entrada = (List<?>) ((Map<?, ?>) caso).get("entrada");
            var tipos = metodo.getGenericParameterTypes();
            var valores = new Object[tipos.length];
            try {
                for (int p = 0; p < tipos.length; p++) valores[p] = converter(entrada.get(p), tipos[p]);
                saidas.add("{\"valor\":" + escrever(metodo.invoke(construtor.newInstance(), valores)) + "}");
            } catch (InvocationTargetException erro) {
                saidas.add("{\"erro\":" + escrever(erro.getCause().toString()) + "}");
            }
        }
        double ms = (System.nanoTime() - inicio) / 1e6;
        Files.writeString(Path.of(args[1]), "{\"ms\":" + ms + ",\"resultados\":[" + String.join(",", saidas) + "]}");
    }

    private static String camelo(String nome) {
        var partes = nome.split("_");
        var s = new StringBuilder(partes[0]);
        for (int p = 1; p < partes.length; p++) s.append(Character.toUpperCase(partes[p].charAt(0))).append(partes[p].substring(1));
        return s.toString();
    }

    private static Object converter(Object v, Type tipo) {
        if (tipo instanceof ParameterizedType p) {
            var argumentos = p.getActualTypeArguments();
            if (v instanceof Map<?, ?> mapa) {
                var novo = new LinkedHashMap<Object, Object>();
                mapa.forEach((c, x) -> novo.put(converter(c, argumentos[0]), converter(x, argumentos[1])));
                return novo;
            }
            var lista = new ArrayList<Object>();
            for (var x : (List<?>) v) lista.add(converter(x, argumentos[0]));
            return lista;
        }
        var classe = (Class<?>) tipo;
        if (classe.isArray()) {
            var lista = (List<?>) v;
            var vetor = Array.newInstance(classe.getComponentType(), lista.size());
            for (int p = 0; p < lista.size(); p++) Array.set(vetor, p, converter(lista.get(p), classe.getComponentType()));
            return vetor;
        }
        if (v instanceof Double n) {
            if (classe == int.class || classe == Integer.class) return Math.toIntExact(n.longValue());
            if (classe == long.class || classe == Long.class) return n.longValue();
        }
        return classe == char.class ? (Object) ((String) v).charAt(0) : v;
    }

    private static String escrever(Object v) {
        if (v == null || v instanceof Number || v instanceof Boolean) return String.valueOf(v);
        var partes = new ArrayList<String>();
        if (v instanceof Map<?, ?> mapa) {
            mapa.forEach((c, x) -> partes.add(escrever(String.valueOf(c)) + ":" + escrever(x)));
            return "{" + String.join(",", partes) + "}";
        }
        if (v.getClass().isArray()) {
            for (int p = 0; p < Array.getLength(v); p++) partes.add(escrever(Array.get(v, p)));
            return "[" + String.join(",", partes) + "]";
        }
        if (v instanceof Iterable<?> lista) {
            lista.forEach(x -> partes.add(escrever(x)));
            return "[" + String.join(",", partes) + "]";
        }
        var s = new StringBuilder("\"");
        for (char c : v.toString().toCharArray()) s.append(c < 32 || c == '"' || c == '\\' ? String.format("\\u%04x", (int) c) : c);
        return s.append('"').toString();
    }

    private Object ler() {
        char c = proximo();
        if (c == '{') {
            i++;
            var mapa = new LinkedHashMap<String, Object>();
            while (proximo() != '}') {
                if (texto.charAt(i) == ',') i++;
                var chave = (String) ler();
                proximo();
                i++; // dois-pontos
                mapa.put(chave, ler());
            }
            i++;
            return mapa;
        }
        if (c == '[') {
            i++;
            var lista = new ArrayList<Object>();
            while (proximo() != ']') {
                if (texto.charAt(i) == ',') i++;
                lista.add(ler());
            }
            i++;
            return lista;
        }
        if (c == '"') return lerTexto();
        int de = i;
        while (i < texto.length() && ",]} \n\r\t".indexOf(texto.charAt(i)) < 0) i++;
        var s = texto.substring(de, i);
        return switch (s) { case "true" -> true; case "false" -> false; case "null" -> null; default -> Double.valueOf(s); };
    }

    private String lerTexto() {
        var s = new StringBuilder();
        for (i++; texto.charAt(i) != '"'; i++) {
            char c = texto.charAt(i);
            if (c == '\\') {
                c = texto.charAt(++i);
                if (c == 'u') { c = (char) Integer.parseInt(texto.substring(i + 1, i + 5), 16); i += 4; }
                else c = switch (c) { case 'n' -> '\n'; case 't' -> '\t'; case 'r' -> '\r'; case 'b' -> '\b'; case 'f' -> '\f'; default -> c; };
            }
            s.append(c);
        }
        i++;
        return s.toString();
    }

    /** Pula espaços e devolve o próximo caractere, sem consumi-lo. */
    private char proximo() {
        while (Character.isWhitespace(texto.charAt(i))) i++;
        return texto.charAt(i);
    }
}
