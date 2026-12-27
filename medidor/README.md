# 💪 ¿Cuánto aguanta tu contraseña?

Una página para cualquier persona: escribís una contraseña y te dice cuánto resistiría, por qué y cómo mejorarla. También crea frases de seis palabras al azar, fáciles de recordar.

**Usarla:** https://0x4e48.github.io/0x4E48/medidor/

Es la versión web del [Password Strength Checker](../02-password-strength-checker/).

## Privacidad

- Todo se calcula en tu dispositivo. La política de seguridad de la página (CSP) le prohíbe conectarse a otros sitios.
- No guarda nada, y borra lo escrito al volver a entrar.
- Aun así, probá una contraseña parecida y no la verdadera. Es un buen hábito en cualquier página.

## Cómo calcula

1. Usa el mismo evaluador que [Una Sola Llave](../una-sola-llave/): palabras comunes, secuencias, repeticiones, años y fechas.
2. Si reconoce palabras, las cuenta enteras (11 bits cada una) y no letra por letra. Gana siempre el cálculo más pesimista.
3. Muestra dos tiempos: 10.000 millones de intentos por segundo si el sitio guardó mal las contraseñas, y 100.000 si las guardó bien.

Las frases salen de 2048 palabras con el generador aleatorio seguro del navegador: 6 × 11 = 66 bits.

## Limitaciones

- **El resultado es un máximo, no una garantía.** Una canción, un refrán, tu nombre o tu mascota valen mucho menos de lo que muestra.
- No reconoce todas las palabras del español y no comprueba si la contraseña se filtró.
- Las velocidades son supuestos; un atacante real puede ser más lento o más rápido.

## Pruebas

```bash
node --test
```

Las palabras son la lista en español de [BIP-39](https://github.com/bitcoin/bips/blob/master/bip-0039/spanish.txt) (licencia MIT), sin tildes.
