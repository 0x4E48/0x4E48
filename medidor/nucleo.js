// Cálculos del medidor. No toca la página ni la red.
(function (raiz) {
  const enNode = typeof module !== "undefined";
  const base = enNode ? require("../una-sola-llave/evaluador.js").evaluar : evaluar;
  const lista = enNode ? require("./palabras.js") : PALABRAS;
  const conocidas = new Set(lista);
  const BITS_PALABRA = 11, PALABRAS_FRASE = 6, MAXIMO = 256;
  const NIVELES = [[28, "Muy débil"], [40, "Débil"], [60, "Aceptable"], [80, "Fuerte"], [Infinity, "Muy fuerte"]];
  const MOTIVO_PALABRAS = "Usa palabras del diccionario: se prueban enteras, no letra por letra.";

  const sinTildes = s => s.replace(/[áéíóúü]/g, c => "aeiouu"["áéíóúü".indexOf(c)]);

  // Cuenta las palabras como unidades. Devuelve null si no parece hecha con palabras.
  function bitsPorPalabras(clave) {
    const trozos = clave.match(/\p{L}+|[^\p{L}]/gu) || [];
    const letras = trozos.filter(t => /\p{L}/u.test(t));
    // Una frase tiene mayúsculas normales, vocales y pocos signos distintos; así no se confunde con letras al azar.
    const natural = t => /^\p{Lu}?\p{Ll}*$|^\p{Lu}+$/u.test(t);
    const signos = new Set(clave.match(/[^\p{L}\p{N}\s]/gu));
    const esFrase = signos.size <= 2 && letras.every(natural)
      && letras.join("").length / letras.length >= 3 && !/\p{Nd}\p{L}/u.test(clave)
      && letras.filter(t => t.length > 1 && /[aeiouáéíóúü]/i.test(t)).length >= 3;
    let bits = 0, palabras = 0;
    const separadores = new Set();
    for (const t of trozos) {
      if (/\p{L}/u.test(t)) {
        const minus = t.toLowerCase();
        const comoLetras = [...t].length * Math.log2(t === minus || t === t.toUpperCase() ? 26 : 52);
        if (esFrase || (t.length > 3 && natural(t) && conocidas.has(sinTildes(minus)))) {
          palabras++;
          bits += Math.min(comoLetras, BITS_PALABRA + (t === minus ? 0 : 1));
        } else bits += comoLetras;
      } else if (/\p{Nd}/u.test(t)) bits += Math.log2(10);
      else if (!separadores.has(t)) { separadores.add(t); bits += t === " " ? 0 : 5; } // repetir el separador no suma
    }
    return palabras ? bits : null;
  }

  function medir(clave) {
    if ([...clave].length > MAXIMO) throw new RangeError(`Escribí hasta ${MAXIMO} caracteres.`);
    const r = base(clave), porPalabras = bitsPorPalabras(clave), problemas = [...r.problemas];
    let bits = r.bits;
    if (porPalabras !== null && porPalabras < bits) {
      bits = porPalabras;
      problemas.push(MOTIVO_PALABRAS);
    }
    const escalon = NIVELES.findIndex(([l]) => bits < l);
    return { bits, escalon, nivel: NIVELES[escalon][1], problemas };
  }

  const UNIDADES = [["siglo", 3155760000], ["año", 31557600], ["día", 86400], ["hora", 3600], ["minuto", 60], ["segundo", 1]];
  function tiempo(bits, porSegundo) {
    const s = 2 ** (bits - 1) / porSegundo;
    if (s < 1) return "menos de un segundo";
    const [nombre, tamano] = UNIDADES.find(([, t]) => s >= t);
    const n = Math.round(s / tamano);
    if (nombre === "siglo" && n > 1e4) return "más de un millón de años";
    return `${n.toLocaleString("es-AR")} ${nombre}${n === 1 ? "" : "s"}`;
  }

  function alAzar(tope, llenar = b => globalThis.crypto.getRandomValues(b)) {
    const b = new Uint32Array(1), limite = 2 ** 32 - 2 ** 32 % tope;
    do llenar(b); while (b[0] >= limite);
    return b[0] % tope;
  }
  const crearFrase = () => Array.from({ length: PALABRAS_FRASE }, () => lista[alAzar(lista.length)]).join(" ");

  const api = { medir, tiempo, crearFrase, alAzar, PALABRAS_FRASE, BITS_PALABRA, MAXIMO, MOTIVO_PALABRAS };
  if (enNode) module.exports = api; else raiz.Medidor = api;
})(globalThis);
