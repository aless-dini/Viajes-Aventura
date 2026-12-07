document.querySelectorAll(".quote").forEach((form) => {
  const price = Number(form.dataset.price);
  const select = form.querySelector("select");
  const output = form.querySelector(".quote-amount");
  if (!price || !select || !output) return;
  const money = new Intl.NumberFormat("es-CL");
  const update = () => { output.textContent = "$" + money.format(price * Number(select.value)); };
  select.addEventListener("change", update);
  update();
});
