// Preenche os minutos gastos na atividade, com teto de 60 para aba esquecida aberta.
const inicio = Date.now();
document.addEventListener("submit", (evento) => {
  const minutos = evento.target.querySelector("[data-cronometro]");
  if (minutos) minutos.value = Math.min(60, (Date.now() - inicio) / 60000).toFixed(1);
});
