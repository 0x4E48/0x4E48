# 02 · Password Strength Checker

Estima la fortaleza de una contraseña y **explica en español qué la hace débil**. Funciona sin conexión: no guarda, envía ni muestra la contraseña.

Python 3.9 o superior, sin dependencias externas.

## Uso

```bash
python3 password_checker.py
```

La contraseña se pide de forma oculta. No se acepta como argumento, porque quedaría en el historial de la terminal y en la lista de procesos.

| Código de salida | Significado |
|---|---|
| 0 | Fuerte o muy fuerte |
| 1 | Mejorable |
| 2 | Error |

## Cómo funciona

1. Busca tramos predecibles: palabras comunes (también con trucos como `P@ssw0rd`), secuencias, repeticiones, años y fechas.
2. A cada tramo le asigna pocos bits, porque un atacante lo prueba pronto.
3. Trata los demás caracteres como aleatorios y suma `log2(alfabeto)` por cada uno.
4. Convierte el total en un nivel. Con menos de 8 caracteres nunca pasa de "Débil".

Por eso `Password2024!` sale mal aunque tenga mayúscula, números y símbolo.

## Limitaciones

- **El resultado es un máximo, no una garantía.** Tu nombre, tu mascota o una frase conocida pueden parecer más fuertes de lo que son.
- La lista de palabras es una muestra pequeña, y no comprueba si la contraseña se ha filtrado.
- Los bits por patrón y los límites de cada nivel son aproximaciones elegidas para este proyecto.
- El tiempo supone un ataque sin conexión contra un hash rápido. Con bcrypt o Argon2 sería mucho mayor.

## Pruebas

```bash
python3 -m pytest
```
