const { rides } = await (await fetch("/rides.json")).json();
document.querySelector("ul").replaceChildren(...rides.map((ride) => {
  const line = document.createElement("li");
  line.textContent = `${ride.from} to ${ride.to}, ${(ride.cents / 100).toFixed(2)} €`;
  return line;
}));
