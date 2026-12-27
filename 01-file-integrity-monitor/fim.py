#!/usr/bin/env python3
"""File Integrity Monitor: detecta cambios en una carpeta usando SHA-256.

Códigos de salida: 0 = sin cambios, 1 = hay cambios, 2 = error.
"""
import argparse
import hashlib
import json
import os
import stat
import sys
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path

TAMANO_BLOQUE = 65536


def calcular_hash(ruta):
    """SHA-256 leyendo por bloques, para no cargar archivos grandes en memoria."""
    sha = hashlib.sha256()
    with open(ruta, "rb") as f:
        while bloque := f.read(TAMANO_BLOQUE):
            sha.update(bloque)
    return sha.hexdigest()


def legible(texto):
    """Escapa caracteres de control: un nombre malicioso podría alterar la terminal."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(texto))


def escanear(raiz, baseline, excluir):
    """Devuelve ({ruta relativa: huella}, {ruta relativa: error})."""
    huellas, errores = {}, {}

    def relativa(ruta):
        return Path(ruta).relative_to(raiz).as_posix()

    def excluida(rel):
        return any(fnmatch(rel, p) or fnmatch(Path(rel).name, p) for p in excluir)

    def error_carpeta(e):
        errores[relativa(e.filename)] = str(e)

    for actual, carpetas, archivos in os.walk(raiz, onerror=error_carpeta):
        actual = Path(actual)
        carpetas[:] = [c for c in carpetas if not excluida(relativa(actual / c))]
        # os.walk no entra en enlaces a carpetas; los registramos como entradas.
        enlaces = [c for c in carpetas if (actual / c).is_symlink()]
        for nombre in archivos + enlaces:
            ruta = actual / nombre
            rel = relativa(ruta)
            if ruta == baseline or excluida(rel):
                continue
            try:
                modo = ruta.lstat().st_mode
                if stat.S_ISLNK(modo):
                    huellas[rel] = "enlace:" + os.readlink(ruta)
                elif stat.S_ISREG(modo):
                    huellas[rel] = calcular_hash(ruta)
                # Sockets, tuberías y dispositivos se omiten: leerlos podría bloquear.
            except OSError as e:
                errores[rel] = str(e)
    return huellas, errores


def comparar(antes, ahora, errores):
    """Lo que no se pudo leer es desconocido, no eliminado."""
    def ilegible(rel):
        return any(rel == e or e == "." or rel.startswith(e + "/") for e in errores)

    cambios = [("MODIFICADO", r) for r in antes.keys() & ahora.keys() if antes[r] != ahora[r]]
    cambios += [("NUEVO", r) for r in ahora.keys() - antes.keys()]
    cambios += [("ELIMINADO", r) for r in antes.keys() - ahora.keys() if not ilegible(r)]
    return sorted(cambios)


def mostrar_errores(errores):
    for rel, e in sorted(errores.items()):
        print(f"[ERROR] {legible(rel)}: {legible(e)}", file=sys.stderr)


def cmd_init(args):
    raiz, baseline = Path(args.carpeta).resolve(), Path(args.baseline).resolve()
    if not raiz.is_dir():
        raise ValueError(f"No es una carpeta: {raiz}")
    if baseline.exists() and not args.force:
        raise ValueError(f"Ya existe {baseline}. Usa --force para reemplazarla.")
    huellas, errores = escanear(raiz, baseline, args.exclude)
    datos = {
        "raiz": str(raiz),
        "creada": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "excluir": args.exclude,
        "archivos": huellas,
    }
    baseline.write_text(json.dumps(datos, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Baseline creada: {len(huellas)} archivos en {legible(baseline)}")
    mostrar_errores(errores)
    return 2 if errores else 0


def cargar_baseline(ruta):
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if not (
        isinstance(datos, dict)
        and isinstance(datos.get("raiz"), str)
        and isinstance(datos.get("excluir"), list)
        and isinstance(datos.get("archivos"), dict)
    ):
        raise ValueError(f"Formato de baseline no válido: {ruta}")
    return datos


def cmd_check(args):
    baseline = Path(args.baseline).resolve()
    datos = cargar_baseline(baseline)
    raiz = Path(datos["raiz"])
    if not raiz.is_dir():
        raise ValueError(f"La carpeta vigilada ya no existe: {raiz}")
    ahora, errores = escanear(raiz, baseline, datos["excluir"])
    cambios = comparar(datos["archivos"], ahora, errores)
    for tipo, rel in cambios:
        print(f"[{tipo}] {legible(rel)}")
    mostrar_errores(errores)
    if cambios:
        print(f"\n{len(cambios)} cambio(s) detectado(s).")
    elif not errores:
        print(f"Sin cambios: {len(ahora)} archivos verificados.")
    return 2 if errores else int(bool(cambios))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Detecta cambios en archivos con SHA-256.")
    sub = parser.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("init", help="guarda el estado actual de una carpeta")
    p.add_argument("carpeta")
    p.add_argument("--exclude", action="append", default=[], metavar="PATRON",
                   help="patrón a ignorar, p. ej. '*.log' (repetible)")
    p.add_argument("--force", action="store_true", help="reemplaza una baseline existente")
    p.set_defaults(func=cmd_init)
    c = sub.add_parser("check", help="compara la carpeta con la baseline")
    c.set_defaults(func=cmd_check)
    for s in (p, c):
        s.add_argument("--baseline", default="baseline.json", help="archivo de baseline")
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError) as e:
        print(f"Error: {legible(e)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
