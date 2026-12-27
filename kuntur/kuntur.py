#!/usr/bin/env python3
"""Kuntur: agente de reconocimiento para laboratorio, con IA local. No explota nada.

Códigos de salida: 0 = completo, 2 = error o recorrido incompleto.
"""
import argparse
import json
import os
import shlex
import shutil
import sys
from datetime import datetime

import agentes
import escaner
import informe
import modelo
import reparador
from alcance import Alcance, ErrorAlcance
from informe import legible


def ahora():
    return datetime.now().astimezone()


def abrir_privado(ruta, modo):
    """Solo el dueño puede leer los resultados."""
    banderas = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if modo == "a" else os.O_EXCL)
    return os.fdopen(os.open(ruta, banderas, 0o600), modo, encoding="utf-8")


def registrar(objetivo, evento, **datos):
    with abrir_privado("registro.jsonl", "a") as f:
        f.write(json.dumps({"fecha": ahora().isoformat(timespec="seconds"), "objetivo": objetivo, "evento": evento, **datos}, ensure_ascii=False) + "\n")


def autorizar():
    try:
        return input("¿Ejecutar? [s/N] ").strip().lower() in ("s", "si", "sí")
    except EOFError:
        return False


def explorar(ia, objetivo, alcance, hechos, acciones):
    """Devuelve True si no hubo errores."""
    hechas, bien = set(), True
    while opciones := escaner.disponibles(hechos, hechas):
        accion, motivo, origen = agentes.explorador(ia, hechos, opciones)
        if accion is None:
            break
        hechas.add(accion)
        orden = shlex.join(escaner.comando(accion, objetivo, hechos))
        print(f"\n[Explorador] Propone: {escaner.MENU[accion][0]}")
        print(f"  Motivo: {legible(motivo) or 'no lo explicó'}\n  {orden}")
        if not autorizar():
            registrar(objetivo, "rechazada", accion=accion, comando=orden, origen=origen)
            acciones.append(f"Rechazada: {orden}")
            continue
        registrar(objetivo, "autorizada", accion=accion, comando=orden, origen=origen)
        try:
            nuevos = escaner.ejecutar(accion, objetivo, hechos, alcance)
        except escaner.ErrorEscaneo as e:
            print(f"  Error: {legible(e)}", file=sys.stderr)
            registrar(objetivo, "error", accion=accion, detalle=str(e))
            acciones.append(f"Con error: {orden} ({e})")
            bien = False
            continue
        escaner.sumar(hechos, nuevos)
        registrar(objetivo, "resultado", accion=accion, hechos=nuevos)
        acciones.append(f"Ejecutada: {orden}")
        for k, h in nuevos.items():
            print(f"  {k} abierto: {legible(' '.join(x for x in (h['servicio'], h['producto'], h['version']) if x))}")
        if not nuevos:
            print("  No se encontraron puertos abiertos.")
    return bien


def analizar(ia, objetivo, hechos):
    print("\n[Analista] Pensando con el modelo local, puede tardar unos minutos...")
    try:
        buenas, malas = agentes.verificador(agentes.analista(ia, hechos), hechos)
    except modelo.ErrorModelo as e:
        print(f"  Sin hipótesis: {legible(e)}", file=sys.stderr)
        registrar(objetivo, "error", accion="analista", detalle=str(e))
        return [], []
    for h in buenas:
        print(f"  Hipótesis sin confirmar: {legible(h['titulo'])} ({', '.join(h['evidencia'])})")
    print(f"[Verificador] {len(buenas)} con evidencia, {len(malas)} descartadas.")
    registrar(objetivo, "analisis", hipotesis=buenas, descartadas=malas)
    return buenas, malas


def main(argv=None):
    p = argparse.ArgumentParser(description="Reconoce, analiza e informa sobre un equipo de tu laboratorio.")
    p.add_argument("objetivo", help="IP de un equipo incluido en el archivo de alcance")
    p.add_argument("--alcance", default="alcance.json")
    p.add_argument("--sin-ia", action="store_true", help="solo hechos de nmap")
    p.add_argument("--url", help="dirección del modelo local; por defecto busca LM Studio y Ollama")
    p.add_argument("--modelo", help="nombre del modelo; por defecto usa el primero disponible")
    a = p.parse_args(argv)
    try:
        alcance = Alcance.desde_archivo(a.alcance)
        objetivo = alcance.validar(a.objetivo)
        ia = None if a.sin_ia else modelo.conectar([a.url] if a.url else None, a.modelo)
    except (ErrorAlcance, modelo.ErrorModelo) as e:
        print(f"Error: {legible(e)}", file=sys.stderr)
        return 2
    if not shutil.which("nmap"):
        print("Error: falta nmap. En Kali, Parrot o Debian: sudo apt install nmap", file=sys.stderr)
        return 2

    print(f"Kuntur sobre {objetivo}\nAutorización declarada: {legible(alcance.autorizacion)}")
    print(f"Modelo: {legible(ia.nombre)} en {ia.url}" if ia else "Sin IA: se informan solo los hechos.")
    hechos, acciones, hipotesis, descartadas = {}, [], [], []
    try:
        try:
            bien = explorar(ia, objetivo, alcance, hechos, acciones)
            if ia and hechos:
                hipotesis, descartadas = analizar(ia, objetivo, hechos)
        except KeyboardInterrupt:
            print("\nInterrumpido. Se guarda lo que hay.")
            acciones.append("Interrumpido por la persona a cargo")
            bien = False
        os.makedirs("informes", mode=0o700, exist_ok=True)
        ruta = os.path.join("informes", f"{objetivo.replace(':', '-')}-{ahora():%Y%m%d-%H%M%S-%f}.md")
        guion = None
        if texto := reparador.script(hechos):
            guion = ruta.removesuffix(".md") + "-hardening.sh"
            with abrir_privado(guion, "w") as f:
                f.write(texto)
        with abrir_privado(ruta, "w") as f:
            f.write(informe.redactar(objetivo, alcance.autorizacion, hechos, hipotesis, descartadas, acciones, ia and ia.nombre, guion and os.path.basename(guion)))
    except OSError as e:
        print(f"Error: no se pudo guardar el resultado: {legible(e)}", file=sys.stderr)
        return 2
    if guion:
        print(f"\n[Reparador] Script de hardening para revisar: {guion}")
    print(f"\n[Redactor] Informe guardado en {ruta}")
    return 0 if bien else 2


if __name__ == "__main__":
    sys.exit(main())
