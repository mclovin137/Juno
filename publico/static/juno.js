// Preenche os minutos gastos na atividade, com teto de 60 para aba esquecida aberta.
const inicio = Date.now();
document.addEventListener("submit", (evento) => {
  const minutos = evento.target.querySelector("[data-cronometro]");
  if (minutos) minutos.value = Math.min(60, (Date.now() - inicio) / 60000).toFixed(1);
});

// Tempo de fala: vai da abertura da pergunta até abrir a resposta.
document.querySelector("details")?.addEventListener("toggle", () => {
  const fala = document.querySelector("[data-fala]");
  if (!fala || fala.textContent) return;
  const segundos = Math.round((Date.now() - inicio) / 1000);
  fala.textContent = `Você levou ${Math.floor(segundos / 60)} min ${segundos % 60} s. A meta é até ${fala.dataset.fala} min.`;
});

// Os pontos marcados sugerem a nota; quem decide é você.
const pontos = [...document.querySelectorAll("[data-ponto]")];
document.querySelector(".pontos")?.addEventListener("change", () => {
  const ditos = pontos.filter((p) => p.checked).length;
  const nota = Math.round((ditos / pontos.length) * 5);
  document.getElementById("sugestao").textContent = `${ditos} de ${pontos.length} pontos. Nota sugerida: ${nota}.`;
});
