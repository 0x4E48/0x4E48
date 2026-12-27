"""Escáner: un menú cerrado de comandos de nmap. Nada de lo que diga la IA llega a la línea de comandos."""
import subprocess
import xml.etree.ElementTree as ET

# accion: (descripción, argumentos, límite en segundos). El orden es el que se sigue sin IA.
MENU = {
    "puertos": ("buscar puertos abiertos entre los 1000 más comunes", ["--top-ports", "1000"], 600),
    "servicios": ("identificar programa y versión en los puertos abiertos", ["-sV"], 900),
    "web": ("leer título y cabeceras de los servicios web", ["-sV", "--script", "http-title,http-server-header"], 600),
    "todos": ("revisar los 65535 puertos (puede tardar bastante)", ["-p-"], 3600),
}


class ErrorEscaneo(RuntimeError):
    pass


def puertos(hechos, solo_web=False):
    return sorted(int(k.split("/")[1]) for k, h in hechos.items() if not solo_web or "http" in h["servicio"])


def disponibles(hechos, hechas):
    def sirve(accion):
        if accion in hechas:
            return False
        if accion == "servicios":
            return bool(puertos(hechos))
        return accion != "web" or bool(puertos(hechos, solo_web=True))
    return [a for a in MENU if sirve(a)]


def comando(accion, objetivo, hechos):
    args = list(MENU[accion][1])
    if accion in ("servicios", "web"):
        args += ["-p", ",".join(map(str, puertos(hechos, solo_web=accion == "web")))]
    # -sT no necesita permisos de administrador; -n evita consultas DNS hacia afuera.
    return ["nmap", "-sT", "-Pn", "-n", *(["-6"] if ":" in objetivo else []), *args, "-oX", "-", objetivo]


def ejecutar(accion, objetivo, hechos, alcance):
    objetivo = alcance.validar(objetivo)  # segunda barrera, justo antes de tocar la red
    try:
        r = subprocess.run(comando(accion, objetivo, hechos), stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, errors="replace", timeout=MENU[accion][2])
    except subprocess.TimeoutExpired:
        raise ErrorEscaneo("nmap superó el tiempo máximo.") from None
    except OSError as e:
        raise ErrorEscaneo(f"No se pudo ejecutar nmap: {e}") from None
    if r.returncode:
        raise ErrorEscaneo(f"nmap terminó con error: {r.stderr.strip()[:300]}")
    return leer_xml(r.stdout, objetivo)


def leer_xml(texto, objetivo):
    try:
        raiz = ET.fromstring(texto)
    except ET.ParseError as e:
        raise ErrorEscaneo(f"No se entendió la salida de nmap: {e}") from None
    fin = raiz.find("runstats/finished")
    if fin is None or fin.get("exit") != "success":
        raise ErrorEscaneo("nmap no terminó el escaneo.")
    hechos = {}
    for host in raiz.findall("host"):
        if objetivo not in [a.get("addr") for a in host.findall("address")]:
            raise ErrorEscaneo("La salida de nmap habla de otro equipo.")
        for p in host.findall("ports/port"):
            estado = p.find("state")
            if estado is None or estado.get("state") != "open":
                continue
            s = p.find("service")
            dato = (lambda k: s.get(k, "")) if s is not None else (lambda k: "")
            hechos[f"{p.get('protocol')}/{p.get('portid')}"] = {
                "servicio": dato("name"), "producto": dato("product"), "version": dato("version"),
                "extra": dato("extrainfo"), "scripts": {x.get("id"): x.get("output", "") for x in p.findall("script")}}
    return hechos


def sumar(hechos, nuevos):
    """Agrega lo nuevo sin perder detalles que ya se conocían."""
    for k, n in nuevos.items():
        v = hechos.setdefault(k, n)
        if v is not n:
            v["scripts"].update(n["scripts"])
            v.update({c: n[c] for c in ("servicio", "producto", "version", "extra") if n[c]})
