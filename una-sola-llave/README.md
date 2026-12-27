# 🔑 Una Sola Llave

**Recordá una sola llave. Olvidate del resto.**

Página gratuita y en español que lee las contraseñas exportadas de tu navegador, encuentra las peligrosas y arma un plan de tres cuentas por día. No es un gestor: te ayuda a pasarte a uno.

## Probarla en tu equipo

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Ejecutalo en la carpeta principal del repositorio, abrí `http://localhost:8000/una-sola-llave/` y tocá **Probar con un ejemplo**.

## Qué revisa

- **Repetidas:** la misma contraseña en sitios distintos.
- **Parecidas:** variantes como `Girasol2023` y `girasol2024!`.
- **Débiles:** según el [medidor](../medidor/). También avisa de las frases con pocas palabras, como `mi perro come pan`.
- **Filtradas:** solo si lo pedís, con [Have I Been Pwned](https://haveibeenpwned.com/Passwords).

El plan ordena primero correo, después dinero, redes, compras y otros.

## Privacidad

- Todo se procesa en el navegador. No hay servidor propio, cuentas, cookies ni estadísticas.
- Después del análisis, la página conserva en memoria las conclusiones y una huella SHA-1 de cada contraseña. Se borran al cerrar la página o con **Borrar todo**.
- Al revisar filtraciones se envían los primeros 5 caracteres de cada huella, nunca la contraseña. El servicio ve también tu dirección IP.
- La política de seguridad de la página (CSP) solo permite conexiones a `api.pwnedpasswords.com`.

## Limitaciones

- El archivo CSV que exporta el navegador **no está protegido**. Hay que borrarlo al terminar.
- Si tu equipo tiene malware, esta página no puede protegerte.
- No aparecer en filtraciones conocidas no garantiza que una contraseña sea segura.
- No reconoce nombres, mascotas ni fechas personales escritas de otra forma.
- Los enlaces usan la dirección estándar `/.well-known/change-password`, que no todos los sitios admiten.
- El rendimiento frente a una computadora cuántica es un cálculo teórico.

## Sumarse

No hace falta programar: probala con alguien de tu familia y [contanos qué no se entendió](https://github.com/0x4E48/0x4E48/issues). **Nunca adjuntes contraseñas ni un CSV real.**

## Pruebas

```bash
node --test
```
