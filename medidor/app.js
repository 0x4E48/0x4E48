const $ = id => document.getElementById(id);
const GUARDADA_MAL = 1e10, GUARDADA_BIEN = 1e5; // intentos por segundo: hash rápido y bcrypt o similar
const FRASES = [
  "Es de las primeras que probaría un atacante. No la uses.",
  "Aguanta poco. Cambiala por una más larga y al azar.",
  "No alcanza para el correo ni el banco: hacela más larga.",
  "Buena, siempre que la uses en un solo lugar.",
  "Excelente, siempre que la uses en un solo lugar.",
];
const VACIO = [$("nivel").textContent, $("frase").textContent];
let espera;

function mostrar() {
  const clave = $("clave").value, hay = clave !== "";
  const r = hay ? Medidor.medir(clave) : null;
  [...$("barra").children].forEach((t, i) => t.classList.toggle("llena", hay && i <= r.escalon));
  $("detalle").hidden = !hay;
  if (hay) {
    $("t-mal").textContent = Medidor.tiempo(r.bits, GUARDADA_MAL);
    $("t-bien").textContent = Medidor.tiempo(r.bits, GUARDADA_BIEN);
    const motivos = r.problemas.length ? r.problemas
      : [r.escalon < 3 ? "No se ven patrones conocidos, pero es corta." : "Es larga y no se ven patrones conocidos."];
    $("motivos").replaceChildren(...motivos.map(m => Object.assign(document.createElement("li"), { textContent: m })));
  }
  // El veredicto espera un instante para que el lector de pantalla no lea cada letra.
  clearTimeout(espera);
  espera = setTimeout(() => {
    $("nivel").textContent = hay ? r.nivel : VACIO[0];
    $("frase").textContent = hay ? FRASES[r.escalon] : VACIO[1];
  }, 250);
}

$("clave").addEventListener("input", mostrar);
$("ver").addEventListener("click", () => {
  const ver = $("clave").type === "password";
  $("clave").type = ver ? "text" : "password";
  $("ver").textContent = ver ? "Ocultar" : "Mostrar";
});
const crear = () => { $("nueva").textContent = Medidor.crearFrase(); $("aviso").textContent = ""; };
$("otra").addEventListener("click", crear);
$("copiar").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("nueva").textContent);
    $("aviso").textContent = "Copiada. Guardala en tu gestor o en un papel seguro.";
  } catch { $("aviso").textContent = "No se pudo copiar. Seleccionala con el dedo o el mouse."; }
});
// Al volver atrás, el navegador puede restaurar lo escrito.
addEventListener("pageshow", () => { $("clave").value = ""; mostrar(); });
crear();
