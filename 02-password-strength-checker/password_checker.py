#!/usr/bin/env python3
"""Password Strength Checker: estima la fortaleza de una contraseña sin guardarla.

Códigos de salida: 0 = fuerte, 1 = mejorable, 2 = error.
"""
import argparse
import getpass
import math
import re
import sys
from dataclasses import dataclass

LONGITUD_MAXIMA = 256
INTENTOS_POR_SEGUNDO = 1e10  # supuesto: ataque sin conexión contra un hash rápido

# Muestra breve de palabras habituales; no sustituye a una lista de filtraciones.
COMUNES = """
password passw0rd contraseña contrasena clave secreto admin administrador root
welcome bienvenido letmein login usuario user guest test hola amor teamo familia
dragon monkey master shadow sunshine princess princesa football futbol baseball
superman batman pokemon iloveyou estrella corazon mariposa jesus dios argentina
mexico mendoza colombia españa boca river messi maradona barcelona madrid
""".split()

SECUENCIAS = ["abcdefghijklmnopqrstuvwxyz", "01234567890", "qwertyuiop", "asdfghjklñ", "zxcvbnm"]
SECUENCIAS += [s[::-1] for s in SECUENCIAS]

LEET = str.maketrans("@431!05$7", "aaeiiosst")

NIVELES = [(28, "Muy débil"), (40, "Débil"), (60, "Aceptable"), (80, "Fuerte"), (math.inf, "Muy fuerte")]


@dataclass
class Resultado:
    bits: float
    nivel: str
    problemas: list


def minusculas(texto):
    """Minúsculas sin cambiar la longitud, para que las posiciones coincidan."""
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in texto)


def buscar_patrones(clave):
    """Devuelve tramos predecibles: (inicio, fin, bits, explicación)."""
    minus = minusculas(clave)
    sin_leet = minus.translate(LEET)
    tramos = []

    for palabra in COMUNES:
        for texto in {minus, sin_leet}:
            for m in re.finditer(re.escape(palabra), texto):
                original = clave[m.start():m.end()]
                bits = 10 + (original != palabra) * 2
                tramos.append((*m.span(), bits, "Contiene una palabra muy común (cambiar letras por números no ayuda)."))

    for sec in SECUENCIAS:
        i = 0
        while i < len(minus):
            fin = i + 1
            while fin < len(minus) and minus[i:fin + 1] in sec:
                fin += 1
            if fin - i >= 4:
                tramos.append((i, fin, 5 + math.log2(fin - i), "Contiene una secuencia del teclado, del abecedario o de números."))
            i = fin

    for m in re.finditer(r"(.)\1{2,}", minus):
        tramos.append((*m.span(), 6 + math.log2(len(m[0])), "Contiene caracteres repetidos."))
    for m in re.finditer(r"(.{2,}?)\1+", clave):
        # El primer bloque cuenta normal; las copias apenas añaden dificultad.
        tramos.append((m.end(1), m.end(), 2, "Repite un mismo bloque."))
    for m in re.finditer(r"(?<!\d)\d{1,2}[-/. ]?\d{1,2}[-/. ]?(?:19|20)\d\d(?!\d)", clave):
        tramos.append((*m.span(), 16, "Contiene una fecha."))
    for m in re.finditer(r"(?<!\d)(?:19|20)\d\d(?!\d)", clave):
        tramos.append((*m.span(), 7, "Contiene un año."))
    return tramos


def tamano_alfabeto(texto):
    clases = [(str.islower, 26), (str.isupper, 26), (str.isdigit, 10)]
    total = sum(n for es, n in clases if any(es(c) for c in texto))
    return total + (33 if any(not c.isalnum() for c in texto) else 0) or 26


def evaluar(clave):
    # Se eligen los tramos más largos que no se solapen; el resto se trata como aleatorio.
    ocupadas, bits, problemas = set(), 0.0, []
    for ini, fin, coste, motivo in sorted(buscar_patrones(clave), key=lambda t: (t[0] - t[1], t[2])):
        posiciones = set(range(ini, fin))
        if posiciones & ocupadas:
            continue
        ocupadas |= posiciones
        bits += coste
        if motivo not in problemas:
            problemas.append(motivo)
    libres = [c for i, c in enumerate(clave) if i not in ocupadas]
    bits += len(libres) * math.log2(tamano_alfabeto(libres))

    if len(clave) < 8:
        bits = min(bits, 39)
        problemas.insert(0, "Tiene menos de 8 caracteres.")
    nivel = next(nombre for limite, nombre in NIVELES if bits < limite)
    return Resultado(bits, nivel, problemas)


def tiempo_legible(bits):
    segundos = 2 ** (bits - 1) / INTENTOS_POR_SEGUNDO
    if segundos < 1:
        return "menos de un segundo"
    unidades = [("siglos", 3_155_760_000), ("años", 31_557_600), ("días", 86400), ("horas", 3600), ("minutos", 60), ("segundos", 1)]
    for nombre, tamano in unidades:
        if segundos >= tamano:
            cantidad = segundos / tamano
            return "más de un millón de siglos" if cantidad > 1e6 else f"unos {cantidad:,.0f} {nombre}"


def leer_clave():
    if sys.stdin.isatty():
        return getpass.getpass("Contraseña (no se verá al escribir): ")
    return sys.stdin.readline().rstrip("\r\n")


def main(argv=None):
    # Sin argumento para la clave: quedaría en el historial y en la lista de procesos.
    argparse.ArgumentParser(description="Estima la fortaleza de una contraseña. La pide de forma oculta.").parse_args(argv)
    try:
        clave = leer_clave()
    except (EOFError, KeyboardInterrupt):
        clave = ""
    if not 0 < len(clave) <= LONGITUD_MAXIMA:
        print(f"Error: escribe entre 1 y {LONGITUD_MAXIMA} caracteres.", file=sys.stderr)
        return 2

    r = evaluar(clave)
    print(f"Nivel: {r.nivel} (como máximo {r.bits:.0f} bits estimados)")
    print(f"Tiempo medio para adivinarla: {tiempo_legible(r.bits)} a 10.000 millones de intentos por segundo")
    for p in r.problemas:
        print(f"  - {p}")
    fuerte = r.nivel in ("Fuerte", "Muy fuerte")
    if not fuerte:
        print("Consejo: usa un gestor de contraseñas y genera una aleatoria de 16 caracteres o más.")
    print("Recuerda: no la reutilices y activa la verificación en dos pasos.")
    return 0 if fuerte else 1


if __name__ == "__main__":
    sys.exit(main())
