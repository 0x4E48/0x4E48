// Versión en JavaScript de 02-password-strength-checker/password_checker.py
const COMUNES = `password passw0rd contraseña contrasena clave secreto admin administrador root
welcome bienvenido letmein login usuario user guest test hola amor teamo familia
dragon monkey master shadow sunshine princess princesa football futbol baseball
superman batman pokemon iloveyou estrella corazon mariposa jesus dios argentina
mexico mendoza colombia españa boca river messi maradona barcelona madrid`.split(/\s+/);
let SECUENCIAS = ["abcdefghijklmnopqrstuvwxyz", "01234567890", "qwertyuiop", "asdfghjklñ", "zxcvbnm"];
SECUENCIAS = SECUENCIAS.concat(SECUENCIAS.map(s => [...s].reverse().join("")));
const LEET = Object.fromEntries([..."@431!05$7"].map((c, i) => [c, "aaeiiosst"[i]]));
const NIVELES = [[28, "Muy débil"], [40, "Débil"], [60, "Aceptable"], [80, "Fuerte"], [Infinity, "Muy fuerte"]];
const largo = s => [...s].length;

function buscarPatrones(clave) {
  const letras = [...clave];
  const minusArr = letras.map(c => largo(c.toLowerCase()) === 1 ? c.toLowerCase() : c);
  const minus = minusArr.join(""), sinLeet = minusArr.map(c => LEET[c] ?? c).join("");
  const tramos = [];
  // Las posiciones se cuentan en caracteres, como en Python.
  const buscar = (texto, re, f) => {
    for (const m of texto.matchAll(re)) {
      const ini = largo(texto.slice(0, m.index));
      f(ini, ini + largo(m[0]), m);
    }
  };
  for (const palabra of COMUNES)
    for (const texto of new Set([minus, sinLeet]))
      buscar(texto, new RegExp(palabra, "gu"), (i, f) =>
        tramos.push([i, f, letras.slice(i, f).join("") !== palabra ? 12 : 10, "Contiene una palabra muy común (cambiar letras por números no ayuda)."]));
  for (const sec of SECUENCIAS) {
    let i = 0;
    while (i < minusArr.length) {
      let fin = i + 1;
      while (fin < minusArr.length && sec.includes(minusArr.slice(i, fin + 1).join(""))) fin++;
      if (fin - i >= 4) tramos.push([i, fin, 5 + Math.log2(fin - i), "Contiene una secuencia del teclado, del abecedario o de números."]);
      i = fin;
    }
  }
  buscar(minus, /([^\n])\1{2,}/gu, (i, f) => tramos.push([i, f, 6 + Math.log2(f - i), "Contiene caracteres repetidos."]));
  buscar(clave, /([^\n]{2,}?)\1+/gu, (i, f, m) => tramos.push([i + largo(m[1]), f, 2, "Repite un mismo bloque."]));
  buscar(clave, /(?<!\p{Nd})\p{Nd}{1,2}[-/. ]?\p{Nd}{1,2}[-/. ]?(?:19|20)\p{Nd}{2}(?!\p{Nd})/gu, (i, f) => tramos.push([i, f, 16, "Contiene una fecha."]));
  buscar(clave, /(?<!\p{Nd})(?:19|20)\p{Nd}{2}(?!\p{Nd})/gu, (i, f) => tramos.push([i, f, 7, "Contiene un año."]));
  return tramos;
}

function tamanoAlfabeto(letras) {
  const hay = re => letras.some(c => re.test(c));
  return (hay(/\p{Ll}/u) ? 26 : 0) + (hay(/\p{Lu}/u) ? 26 : 0) + (hay(/\p{Nd}/u) ? 10 : 0) + (hay(/[^\p{L}\p{N}]/u) ? 33 : 0) || 26;
}

function evaluar(clave) {
  const letras = [...clave], ocupadas = new Set(), problemas = [];
  let bits = 0;
  const orden = buscarPatrones(clave).sort((a, b) => (a[0] - a[1]) - (b[0] - b[1]) || a[2] - b[2]);
  for (const [ini, fin, coste, motivo] of orden) {
    const pos = Array.from({ length: fin - ini }, (_, k) => ini + k);
    if (pos.some(p => ocupadas.has(p))) continue;
    pos.forEach(p => ocupadas.add(p));
    bits += coste;
    if (!problemas.includes(motivo)) problemas.push(motivo);
  }
  const libres = letras.filter((_, i) => !ocupadas.has(i));
  bits += libres.length * Math.log2(tamanoAlfabeto(libres));
  if (letras.length < 8) { bits = Math.min(bits, 39); problemas.unshift("Tiene menos de 8 caracteres."); }
  return { bits, nivel: NIVELES.find(([l]) => bits < l)[1], problemas, ocupadas };
}

function tiempoLegible(bits) {
  const s = 2 ** (bits - 1) / 1e10;
  if (s < 1) return "menos de un segundo";
  for (const [n, t] of [["siglos", 3155760000], ["años", 31557600], ["días", 86400], ["horas", 3600], ["minutos", 60], ["segundos", 1]])
    if (s >= t) return s / t > 1e6 ? "más de un millón de siglos" : `unos ${Math.round(s / t).toLocaleString("es")} ${n}`;
}
if (typeof module !== "undefined") module.exports = { evaluar };
