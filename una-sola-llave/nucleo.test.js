const test = require("node:test"), assert = require("node:assert");
const N = require("./nucleo.js");
const cuentas = filas => N.leerCuentas("url,username,password\n" + filas.join("\n")).cuentas;

test("CSV con comillas, comas, saltos de línea y BOM", () => {
  assert.deepEqual(N.leerCSV('\ufeffa,b\r\n"x, ""y""","l1\nl2"\r\n'), [["a", "b"], ['x, "y"', "l1\nl2"]]);
});
test("reconoce los formatos habituales", () => {
  for (const [cab, fila] of [
    ["name,url,username,password,note", "G,https://a.com,ana,Zk1,"],
    ['"url","username","password","httpRealm"', '"https://a.com","ana","Zk1",""'],
    ["Title,URL,Username,Password,Notes,OTPAuth", "G,https://a.com,ana,Zk1,,"],
    ["folder,favorite,type,name,notes,fields,reprompt,login_uri,login_username,login_password,login_totp", ",,login,G,,,0,https://a.com,ana,Zk1,"],
    ["name;url;username;password", "G;https://a.com;ana;Zk1"],
  ]) {
    const [c] = N.leerCuentas(cab + "\n" + fila).cuentas;
    assert.deepEqual([c.sitio, c.usuario, c.clave], ["a.com", "ana", "Zk1"]);
  }
});
test("rechaza un archivo sin columna de contraseña", () => {
  assert.throws(() => N.leerCuentas("nombre,edad\nana,3"), /contraseña/);
  assert.throws(() => N.leerCuentas(""), /vacío/);
});
test("cuenta las filas sin contraseña en vez de ocultarlas", () => {
  assert.equal(N.leerCuentas("url,password\nhttps://a.com,\nhttps://b.com,x").omitidas, 1);
});
test("identifica el sitio aunque cambie el subdominio o sea una app", () => {
  assert.equal(N.sitioDe("https://login.tienda.com.ar/x").sitio, "tienda.com.ar");
  assert.equal(N.sitioDe("android://abc==@com.facebook.katana/").sitio, N.sitioDe("https://www.facebook.com").sitio);
});
test("no crea enlaces peligrosos", () => {
  assert.equal(N.sitioDe("javascript:alert(1)").enlace, null);
  assert.equal(N.sitioDe("http://192.168.0.1/").enlace, null);
  assert.equal(N.sitioDe("http://a.com/x").enlace, "https://a.com/.well-known/change-password");
});
test("repetida solo cuenta entre sitios distintos", () => {
  const r = N.analizar(cuentas(["https://a.com,u,vT9#kLq2!xRw7$Zp", "https://www.a.com,v,vT9#kLq2!xRw7$Zp"]));
  assert.ok(r.every(c => c.repetida === 0));
  const s = N.analizar(cuentas(["https://a.com,u,vT9#kLq2!xRw7$Zp", "https://b.com,v,vT9#kLq2!xRw7$Zp"]));
  assert.ok(s.every(c => c.repetida === 2));
});
test("detecta variantes de la misma clave", () => {
  const r = N.analizar(cuentas(["https://a.com,u,Girasol2023", "https://b.com,u,girasol2024!"]));
  assert.ok(r.every(c => c.parecida && !c.repetida));
});
test("el análisis no conserva las contraseñas", () => {
  assert.ok(!JSON.stringify(N.analizar(cuentas(["https://a.com,u,Girasol2023"]))).includes("Girasol"));
});
test("el plan empieza por correo y banco, y deja afuera lo que está bien", () => {
  const p = N.plan(N.analizar(cuentas(["https://foro.com,u,123456", "https://bancoejemplo.com,u,123456", "https://gmail.com,u,123456", "https://ok.com,u,vT9#kLq2!xRw7$Zp"])));
  assert.deepEqual(p.map(c => c.sitio), ["Gmail", "bancoejemplo.com", "foro.com"]);
});
test("respuesta de filtraciones", () => {
  assert.equal(N.buscarHuella("AAA:3\r\nBBB:12\r\nCCC:0", "BBB"), 12);
  assert.equal(N.buscarHuella("AAA:3", "ZZZ"), 0);
  assert.throws(() => N.buscarHuella("<html>error</html>", "ZZZ"));
});
test("el generador cumple las reglas", () => {
  for (let i = 0; i < 300; i++) {
    const c = N.generar({ largo: 8, minus: true, mayus: true, nums: true, simbolos: "!-" });
    assert.match(c, /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!-])[A-Za-z\d!-]{8}$/);
    const pin = N.generar({ largo: 4, nums: true });
    assert.match(pin, /^\d{4}$/);
    assert.doesNotMatch(pin, /^(19|20)|^(.)\1+$|1234|4321/);
  }
  assert.throws(() => N.generar({ largo: 8 }));
  assert.throws(() => N.generar({ largo: 3, nums: true }));
});

test("avisa de las frases con pocas palabras y no de las largas ni las aleatorias", () => {
  const debil = clave => N.analizar(cuentas([`https://a.com,ana,${clave}`]))[0];
  assert.deepEqual([debil("mi perro come pan").debil, debil("mi perro come pan").pocasPalabras], [true, true]);
  assert.deepEqual([debil("abogado77").debil, debil("abogado77").pocasPalabras], [true, false]);
  assert.equal(debil("tornillo oveja lampara cisne bosque pluma").debil, false);
  assert.equal(debil("vT9#kLq2!xRw7$Zp").debil, false);
});
