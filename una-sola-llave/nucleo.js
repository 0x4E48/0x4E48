// Lógica de Una Sola Llave. No usa la red ni la pantalla, para poder probarla aparte.
const Nucleo = (() => {
  const M = typeof require === "function" ? require("../medidor/nucleo.js") : Medidor;
  const ALIAS = {
    url: ["url", "login_uri", "website", "web site", "sitio", "uri"],
    nombre: ["name", "title", "nombre", "título"],
    usuario: ["username", "login_username", "user", "usuario", "email", "login name"],
    clave: ["password", "login_password", "contraseña", "clave"],
  };
  // El orden de los grupos es el orden del plan: desde el correo se recuperan las demás cuentas.
  const GRUPOS = [
    ["Correo", { gmail: "Gmail", google: "Google", outlook: "Outlook", live: "Microsoft", hotmail: "Hotmail", microsoft: "Microsoft", yahoo: "Yahoo", icloud: "iCloud", apple: "Apple", proton: "Proton", protonmail: "Proton" }],
    ["Dinero", { mercadopago: "Mercado Pago", paypal: "PayPal", uala: "Ualá", brubank: "Brubank", naranjax: "Naranja X", bbva: "BBVA", santander: "Santander", binance: "Binance", nubank: "Nubank", wise: "Wise" }],
    ["Redes", { facebook: "Facebook", instagram: "Instagram", twitter: "X", tiktok: "TikTok", linkedin: "LinkedIn", whatsapp: "WhatsApp", telegram: "Telegram", discord: "Discord", reddit: "Reddit" }],
    ["Compras", { mercadolibre: "Mercado Libre", amazon: "Amazon", ebay: "eBay", aliexpress: "AliExpress", temu: "Temu" }],
    ["Otros", {}],
  ];

  function leerCSV(texto) {
    texto = texto.replace(/^\ufeff/, "");
    const linea = texto.split(/\r?\n/, 1)[0];
    const sep = linea.split(";").length > linea.split(",").length ? ";" : ",";
    const filas = []; let fila = [], campo = "", comillas = false;
    const cerrar = () => { fila.push(campo); campo = ""; };
    for (let i = 0; i < texto.length; i++) {
      const c = texto[i];
      if (comillas) {
        if (c !== '"') campo += c;
        else if (texto[i + 1] === '"') { campo += '"'; i++; }
        else comillas = false;
      } else if (c === '"' && campo === "") comillas = true;
      else if (c === sep) cerrar();
      else if (c === "\n" || c === "\r") { if (c === "\r" && texto[i + 1] === "\n") i++; cerrar(); filas.push(fila); fila = []; }
      else campo += c;
    }
    if (campo || fila.length) { cerrar(); filas.push(fila); }
    return filas.filter(f => f.some(x => x !== ""));
  }

  function sitioDe(url, nombre = "") {
    let host = "", enlace = null;
    const app = /^android:\/\/[^@]*@([\w.]+)/.exec(url);
    if (app) { const p = app[1].split("."); host = [p[1], p[0]].filter(Boolean).join("."); }
    else {
      try {
        const u = new URL(/^[a-z][a-z\d+.-]*:/i.test(url) ? url : "https://" + url);
        if (/^https?:$/.test(u.protocol)) {
          host = u.hostname.toLowerCase();
          if (/\.[a-z][a-z\d-]+$/.test(host) && !/\.(local|lan|home|internal|example|test)$/.test(host)) enlace = `https://${host}/.well-known/change-password`;
        }
      } catch { /* sin dirección válida: se usa el nombre */ }
    }
    const partes = host.split(".");
    for (const [grupo, marcas] of GRUPOS)
      for (const p of partes) if (Object.hasOwn(marcas, p)) return { sitio: marcas[p], grupo, enlace };
    if (/(^|\.)x\.com$/.test(host)) return { sitio: "X", grupo: "Redes", enlace };
    const grupo = partes.some(p => /banc|bank/.test(p)) ? "Dinero" : "Otros";
    const largo = /^(com|co|gob|gov|org|net|edu|ac)$/.test(partes.at(-2)) && partes.at(-1).length === 2 ? 3 : 2;
    const dominio = /^[\d.]+$/.test(host) ? host : partes.slice(-largo).join(".");
    return { sitio: dominio || nombre || "Sitio sin nombre", grupo, enlace };
  }

  function leerCuentas(texto) {
    const [cab, ...filas] = leerCSV(texto);
    if (!cab) throw new Error("El archivo está vacío.");
    const titulos = cab.map(t => t.trim().toLowerCase()), col = {};
    for (const [k, nombres] of Object.entries(ALIAS)) col[k] = nombres.map(n => titulos.indexOf(n)).find(i => i >= 0) ?? -1;
    if (col.clave < 0) throw new Error("No encuentro la columna de contraseña. ¿Es el archivo CSV que exportó tu navegador o gestor?");
    const vistas = new Set(), cuentas = []; let omitidas = 0;
    for (const f of filas) {
      const dato = k => f[col[k]] ?? "";
      if (!dato("clave")) { omitidas++; continue; }
      const c = { ...sitioDe(dato("url").trim(), dato("nombre").trim()), usuario: dato("usuario"), clave: dato("clave") };
      const id = JSON.stringify([c.sitio, c.usuario, c.clave]);
      if (!vistas.has(id)) { vistas.add(id); cuentas.push(c); }
    }
    if (!cuentas.length) throw new Error("No hay contraseñas en este archivo.");
    return { cuentas, omitidas };
  }

  const raiz = clave => clave.toLowerCase().replace(/[\d\W_]+$/u, "");

  // Devuelve solo conclusiones: las contraseñas no pasan de aquí.
  function analizar(cuentas) {
    const agrupar = f => { const m = new Map(); for (const c of cuentas) { const k = f(c.clave); if (!m.has(k)) m.set(k, new Set()); m.get(k).add(c.sitio); } return m; };
    const iguales = agrupar(c => c), raices = agrupar(raiz);
    return cuentas.map(({ clave, ...c }, id) => {
      const n = iguales.get(clave).size, r = raiz(clave), m = M.medir([...clave].slice(0, M.MAXIMO).join(""));
      // Con palabras elegidas por una persona el cálculo es optimista: "Aceptable" (escalón 2) no alcanza.
      const pocasPalabras = m.escalon === 2 && m.problemas.includes(M.MOTIVO_PALABRAS);
      return { ...c, id, repetida: n > 1 ? n : 0, parecida: r.length >= 4 && raices.get(r).size > n, debil: m.escalon < 2 || pocasPalabras, pocasPalabras, filtrada: null };
    });
  }

  const gravedad = c => (c.filtrada > 0 ? 8 : 0) + (c.repetida ? 4 : 0) + (c.debil ? 2 : 0) + (c.parecida ? 1 : 0);
  const orden = c => GRUPOS.findIndex(g => g[0] === c.grupo);
  const plan = r => r.filter(c => gravedad(c) > 0).sort((a, b) => orden(a) - orden(b) || gravedad(b) - gravedad(a) || a.sitio.localeCompare(b.sitio));

  function buscarHuella(respuesta, sufijo) {
    const lineas = respuesta.trim().split(/\r?\n/);
    if (!lineas.every(l => /^[0-9A-Z]+:\d+$/i.test(l))) throw new Error("Respuesta inesperada del servicio de filtraciones.");
    const l = lineas.find(x => x.split(":")[0].toUpperCase() === sufijo);
    return l ? Number(l.split(":")[1]) : 0;
  }

  const clases = r => [r.minus && "abcdefghijkmnopqrstuvwxyz", r.mayus && "ABCDEFGHJKLMNPQRSTUVWXYZ", r.nums && (r.minus || r.mayus ? "23456789" : "0123456789"), [...new Set(r.simbolos || "")].join("")].filter(Boolean);

  function alAzar(n) { // sin sesgo: descarta los valores que harían más probables a unos caracteres
    const tope = 2 ** 32 - 2 ** 32 % n, b = new Uint32Array(1);
    do globalThis.crypto.getRandomValues(b); while (b[0] >= tope);
    return b[0] % n;
  }

  function generar(reglas) {
    const cs = clases(reglas), abc = [...cs.join("")], n = reglas.largo;
    if (!cs.length) throw new Error("Elegí al menos un tipo de carácter.");
    if (!(n >= 4 && n <= 128)) throw new Error("El largo tiene que estar entre 4 y 128.");
    for (;;) {
      const s = Array.from({ length: n }, () => abc[alAzar(abc.length)]).join("");
      const pinObvio = cs.length === 1 && reglas.nums && (/^(19|20)\d\d$/.test(s) || /^(\d)\1+$/.test(s) || "0123456789 9876543210".includes(s));
      if (cs.every(c => [...s].some(x => c.includes(x))) && !pinObvio) return s;
    }
  }
  const bits = r => r.largo * Math.log2(clases(r).join("").length || 1);

  return { leerCSV, leerCuentas, sitioDe, analizar, plan, buscarHuella, generar, bits };
})();
if (typeof module !== "undefined") module.exports = Nucleo;
