{
const $ = i => document.getElementById(i);
const el = (t, txt, cls) => { const e = document.createElement(t); if (txt != null) e.textContent = txt; if (cls) e.className = cls; return e; };
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
// Todo son datos inventados.
const EJEMPLO = `name,url,username,password
Gmail,https://accounts.google.com,sofia.ejemplo,Girasol2023
Banco,https://bancoejemplo.example,sofia,Girasol2023
Instagram,https://www.instagram.com,sofi.ejemplo,Girasol2024!
Facebook,https://www.facebook.com,sofia.ejemplo,Girasol2023
Mercado Libre,https://www.mercadolibre.com.ar,sofia.ejemplo,qwerty123
Biblioteca,https://biblioteca.example,sofia,123456
Foro de plantas,https://plantas.example,sofi,hola1234
Streaming,https://peliculas.example,sofia,vT9#kLq2!xRw7$Zp`;

let cuentas = [], huellas = [], hechas = new Set(), tanda = 0;

async function sha1(texto) {
  const b = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(texto));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("").toUpperCase();
}

async function cargar(texto, deEjemplo) {
  const mia = ++tanda;
  $("aviso").textContent = "";
  try {
    const { cuentas: leidas, omitidas } = Nucleo.leerCuentas(texto);
    const h = await Promise.all(leidas.map(c => sha1(c.clave)));
    if (mia !== tanda) return;
    // Desde aquí quedan en memoria las conclusiones y las huellas, no las contraseñas.
    cuentas = Nucleo.analizar(leidas); huellas = h; hechas = new Set();
    $("nota").textContent = (deEjemplo ? "Son datos inventados, para que veas cómo funciona. " : "") + (omitidas ? `${plural(omitidas, "entrada no tenía", "entradas no tenían")} contraseña y no se revisó. ` : "");
    $("estado").textContent = ""; $("revisar").disabled = false;
    $("resultado").hidden = false; mostrar();
    $("resultado").scrollIntoView(); $("titular").focus({ preventScroll: true });
  } catch (e) { if (mia === tanda) $("aviso").textContent = e.message; }
}

function motivos(c) {
  const m = [];
  if (c.filtrada > 0) m.push(["Ya se filtró: puede estar en listas de atacantes.", true]);
  if (c.repetida) m.push([`Usás la misma en ${c.repetida} sitios.`]);
  else if (c.parecida) m.push(["Se parece mucho a otra tuya."]);
  if (c.debil) m.push([c.pocasPalabras ? "Tiene pocas palabras: se pueden adivinar enteras." : "Es fácil de adivinar."]);
  return m;
}

function mostrar() {
  const p = Nucleo.plan(cuentas), n = f => cuentas.filter(f).length, sinRevisar = n(c => c.filtrada === null);
  $("titular").textContent = p.length ? `${p.length} de tus ${plural(cuentas.length, "cuenta necesita", "cuentas necesitan")} otra contraseña` : `No encontramos problemas en ${plural(cuentas.length, "cuenta", "cuentas")}`;
  $("cifras").replaceChildren(...[["repetidas", n(c => c.repetida)], ["parecidas", n(c => c.parecida)], ["débiles", n(c => c.debil)], ["filtradas", sinRevisar === cuentas.length ? "?" : n(c => c.filtrada > 0)]].map(([t, v]) => { const d = el("div"); d.append(el("b", v), t); return d; }));
  const dias = [];
  p.forEach((c, i) => {
    if (i % 3 === 0) dias.push(el("h4", `Día ${i / 3 + 1}`));
    const d = el("div", null, "cuenta"), k = el("input"), l = el("label");
    k.type = "checkbox"; k.id = "c" + c.id; k.checked = hechas.has(c.id); l.htmlFor = k.id; d.classList.toggle("hecha", k.checked);
    l.append(c.sitio, el("span", c.usuario ? ` · ${c.usuario}` : ""));
    k.onchange = () => { k.checked ? hechas.add(c.id) : hechas.delete(c.id); d.classList.toggle("hecha", k.checked); avance(p); };
    d.append(k, l);
    if (c.enlace) { const a = el("a", "Ir a cambiarla"); a.href = c.enlace; a.target = "_blank"; a.rel = "noopener noreferrer"; a.setAttribute("aria-label", "Ir a cambiar la de " + c.sitio); d.append(a); }
    const q = el("p"); motivos(c).forEach(([t, grave]) => q.append(el("span", t + " ", grave ? "grave" : ""))); d.append(q);
    dias.push(d);
  });
  if (p.some(c => c.enlace)) dias.push(el("p", "Si un enlace da error, entrá al sitio como siempre y buscá Seguridad o Contraseña.", "nota"));
  $("dias").replaceChildren(...dias); avance(p);
}
const avance = p => { const h = p.filter(c => hechas.has(c.id)).length; $("avance").textContent = p.length ? (h === p.length ? "¡Terminaste! Ya podés recordar una sola." : `Llevás ${h} de ${p.length}.`) : "No hay nada que cambiar."; };

async function revisar() {
  const mia = tanda, grupos = new Map();
  huellas.forEach((h, i) => { const k = h.slice(0, 5); if (!grupos.has(k)) grupos.set(k, []); grupos.get(k).push(i); });
  const cola = [...grupos], total = cola.length; let listas = 0;
  $("revisar").disabled = true;
  const obrero = async () => {
    for (let t; (t = cola.shift()) && mia === tanda;) {
      try {
        const r = await fetch("https://api.pwnedpasswords.com/range/" + t[0], { signal: AbortSignal.timeout(15000), credentials: "omit" });
        if (!r.ok) throw new Error(r.status);
        const cuerpo = await r.text();
        if (mia !== tanda) return;
        for (const i of t[1]) cuentas[i].filtrada = Nucleo.buscarHuella(cuerpo, huellas[i].slice(5));
      } catch { /* queda en null: sin comprobar */ }
      if (mia === tanda) $("estado").textContent = `Revisando ${++listas} de ${total}…`;
    }
  };
  await Promise.all(Array.from({ length: 4 }, obrero));
  if (mia !== tanda) return;
  const malas = cuentas.filter(c => c.filtrada > 0).length, sin = cuentas.filter(c => c.filtrada === null).length;
  $("estado").textContent = sin === cuentas.length ? "No se pudo consultar el servicio, así que no sabemos si alguna se filtró. Revisá tu conexión y probá de nuevo."
    : (malas ? `${plural(malas, "cuenta usa una contraseña filtrada", "cuentas usan contraseñas filtradas")}. ` : "Ninguna de las comprobadas aparece en filtraciones conocidas. ") + (sin ? `${plural(sin, "quedó", "quedaron")} sin comprobar.` : "");
  $("revisar").disabled = sin === 0; mostrar();
}

function borrar() {
  tanda++; cuentas = []; huellas = []; hechas = new Set();
  $("resultado").hidden = true; for (const i of ["dias", "cifras"]) $(i).replaceChildren();
  for (const i of ["titular", "nota", "estado", "avance"]) $(i).textContent = "";
  $("archivo").value = ""; scrollTo(0, 0);
}
async function copiar(boton, texto) {
  const antes = boton.dataset.t ??= boton.textContent;
  try { await navigator.clipboard.writeText(texto); boton.textContent = "Copiado"; } catch { boton.textContent = "No se pudo copiar"; }
  setTimeout(() => boton.textContent = antes, 1800);
}

const leer = async f => {
  if (!f) return;
  if (f.size > 5e6) { $("aviso").textContent = "El archivo pesa más de 5 MB. ¿Seguro que es el de contraseñas?"; return; }
  try { await cargar(await f.text()); } catch { $("aviso").textContent = "No se pudo leer el archivo."; }
  $("archivo").value = "";
};
$("archivo").onchange = e => leer(e.target.files[0]);
addEventListener("dragover", e => e.preventDefault());
addEventListener("drop", e => { e.preventDefault(); leer(e.dataTransfer.files[0]); });
$("ejemplo").onclick = () => cargar(EJEMPLO, true);
$("revisar").onclick = revisar; $("borrar").onclick = borrar;
$("copiar").onclick = e => copiar(e.currentTarget, Nucleo.plan(cuentas).map((c, i) => `${i % 3 ? "" : `Día ${i / 3 + 1}\n`}[${hechas.has(c.id) ? "x" : " "}] ${c.sitio}: ${motivos(c).map(m => m[0]).join(" ")}`).join("\n"));

// Generador
const SIMB = "!@#$%&*-_+?";
const MOLDES = [["Recomendada", 20, 1, 1, 1, SIMB], ["PIN de 6 números", 6, 0, 0, 1, ""], ["Sin símbolos", 16, 1, 1, 1, ""], ["Máximo 8", 8, 1, 1, 1, "!-_"]];
function crear() {
  const r = { largo: +$("largo").value, minus: $("minus").checked, mayus: $("mayus").checked, nums: $("nums").checked, simbolos: $("simbolos").value.replace(/[\s\p{L}\p{N}]/gu, "") };
  $("verlargo").textContent = r.largo;
  try {
    $("nueva").textContent = Nucleo.generar(r); $("copiarclave").disabled = false;
    const b = Math.floor(Nucleo.bits(r));
    $("fuerza").textContent = `Unos ${b} bits de azar. ` + (b < 40 ? "Es corta: úsala solo si el sitio te obliga y bloquea tras pocos intentos fallidos." : `En teoría, frente a una computadora cuántica rendiría como ${Math.floor(b / 2)} bits (algoritmo de Grover). Hoy ninguna puede hacer ese ataque.`);
  } catch (e) { $("nueva").textContent = ""; $("fuerza").textContent = e.message; $("copiarclave").disabled = true; }
}
for (const [t, n, a, b, c, s] of MOLDES) { const k = el("button", t); k.onclick = () => { $("largo").value = n; $("minus").checked = a; $("mayus").checked = b; $("nums").checked = c; $("simbolos").value = s; crear(); }; $("moldes").append(k); }
for (const i of ["largo", "minus", "mayus", "nums", "simbolos"]) $(i).addEventListener("input", crear);
$("otra").onclick = crear; $("copiarclave").onclick = e => copiar(e.currentTarget, $("nueva").textContent); crear();
}
