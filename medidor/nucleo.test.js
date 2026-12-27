const test = require("node:test"), assert = require("node:assert");
const M = require("./nucleo.js"), palabras = require("./palabras.js");
const { evaluar } = require("../una-sola-llave/evaluador.js");

test("detecta contraseñas típicas y explica por qué", () => {
  for (const c of ["123456", "Password2024!", "P@ssw0rd", "aaaaaaaa"]) {
    const r = M.medir(c);
    assert.ok(r.escalon <= 1, c + " " + r.nivel);
    assert.ok(r.problemas.length, c);
  }
});
test("una clave aleatoria larga es muy fuerte y sin problemas", () => {
  const r = M.medir("k7#Vq9!zR2&mXw4T");
  assert.equal(r.nivel, "Muy fuerte");
  assert.deepEqual(r.problemas, []);
});
test("nunca da más que el evaluador original", () => {
  for (const c of ["abogado", "abogado77", "mi perro come pan", "x", "Zk1", "ñandú", "🔑🔑🔑", " ", "a-b-c-d", "Árbol Verde Azul Mesa"])
    assert.ok(M.medir(c).bits <= evaluar(c).bits, c);
});
test("las claves al azar no se confunden con frases", () => {
  const abc = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%&*-_+?";
  let confundidas = 0;
  for (let i = 0; i < 5000; i++) {
    const c = Array.from({ length: 16 }, () => abc[M.alAzar(abc.length)]).join("");
    if (M.medir(c).problemas.includes(M.MOTIVO_PALABRAS)) confundidas++;
  }
  assert.ok(confundidas <= 5, String(confundidas));
});
test("las palabras cuentan enteras, no letra por letra", () => {
  assert.equal(M.medir("abogado").nivel, "Muy débil");
  const r = M.medir("mi perro come pan");
  assert.ok(r.bits <= 44 && r.problemas.includes(M.MOTIVO_PALABRAS));
  assert.equal(M.medir("Ábaco77").problemas.includes(M.MOTIVO_PALABRAS), true);
});
test("la frase propuesta tiene 6 palabras de la lista y sale fuerte", () => {
  for (let i = 0; i < 300; i++) {
    const f = M.crearFrase(), r = M.medir(f);
    assert.equal(f.split(" ").length, 6);
    assert.ok(f.split(" ").every(p => palabras.includes(p)));
    assert.ok(r.bits <= 66 + 1e-9, f);
  }
  assert.equal(M.medir("tornillo oveja lampara cisne bosque pluma").nivel, "Fuerte");
});
test("la lista tiene 2048 palabras distintas y sin tildes", () => {
  assert.equal(new Set(palabras).size, 2048);
  assert.ok(palabras.every(p => /^[a-zñ]+$/.test(p)));
});
test("el sorteo descarta el sobrante para no favorecer a nadie", () => {
  const valores = [2 ** 32 - 1, 7];
  assert.equal(M.alAzar(10, b => { b[0] = valores.shift(); }), 7);
});
test("tiempos legibles, con singular y plural", () => {
  assert.equal(M.tiempo(10, 1e10), "menos de un segundo");
  assert.equal(M.tiempo(1, 1), "1 segundo");
  assert.equal(M.tiempo(3, 1), "4 segundos");
  assert.equal(M.tiempo(200, 1e10), "más de un millón de años");
});
test("rechaza textos larguísimos", () => assert.throws(() => M.medir("a".repeat(257)), RangeError));
