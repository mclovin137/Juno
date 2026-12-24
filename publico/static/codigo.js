// Roda a solução num Web Worker, que é encerrado se passar do limite.
const LIMITE = 10000;
const LIMITE_DA_CARGA = 90000;
const [editor, botao, saida, avaliar] = ["codigo", "rodar", "saida", "avaliar"].map((id) => document.getElementById(id));

botao.addEventListener("click", () => {
  botao.disabled = true;
  saida.textContent = "Carregando o Python…";
  const executor = new Worker("/static/executor.js");
  let relogio = setTimeout(() => executor.onerror(), LIMITE_DA_CARGA);
  const terminar = (texto, passou) => {
    clearTimeout(relogio);
    executor.terminate();
    saida.textContent = texto;
    botao.disabled = false;
    avaliar.hidden = false;
    document.getElementById("passou").value = String(passou);
    avaliar.querySelectorAll("button").forEach((b) => (b.disabled = !passou && Number(b.value) > 2));
  };
  executor.onerror = () => {
    terminar("Não deu para carregar o Python. Confira a internet e tente de novo.", false);
    avaliar.hidden = true;
  };
  executor.onmessage = ({ data }) => {
    if (data.semPython) {
      executor.onerror();
    } else if (data.pronto) {
      clearTimeout(relogio);
      saida.textContent = "Rodando…";
      relogio = setTimeout(() => terminar("Passou de 10 segundos. Há um laço infinito?", false), LIMITE);
      executor.postMessage({ codigo: editor.value, casos: editor.dataset.casos });
    } else {
      terminar(data.texto, data.passou);
    }
  };
});
