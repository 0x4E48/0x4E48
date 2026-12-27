"""Alcance: decide contra qué se puede trabajar. Ante la duda, dice que no."""
import json
from ipaddress import ip_address, ip_network

# Límites fijos: el archivo de alcance puede achicarlos, nunca ampliarlos.
REDES_DE_LABORATORIO = [ip_network(r) for r in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "fd00::/8", "::1/128")]
MAXIMO_DE_EQUIPOS = 256


class ErrorAlcance(ValueError):
    pass


class Alcance:
    def __init__(self, datos):
        if not isinstance(datos, dict):
            raise ErrorAlcance("El archivo de alcance no tiene el formato esperado.")
        autorizacion, objetivos = datos.get("autorizacion"), datos.get("objetivos")
        if not isinstance(autorizacion, str) or not autorizacion.strip():
            raise ErrorAlcance("Falta 'autorizacion': explicá por qué podés trabajar sobre estos equipos.")
        if not isinstance(objetivos, list) or not objetivos:
            raise ErrorAlcance("Falta 'objetivos': una lista con las IP de tu laboratorio.")
        self.autorizacion = autorizacion.strip()
        self.redes = [self._red(o) for o in objetivos]

    @classmethod
    def desde_archivo(cls, ruta):
        try:
            with open(ruta, encoding="utf-8") as f:
                return cls(json.load(f))
        except FileNotFoundError:
            raise ErrorAlcance(f"No existe {ruta}. Copiá alcance.ejemplo.json y anotá tu laboratorio.") from None
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            raise ErrorAlcance(f"No se pudo leer {ruta}: {e}") from None

    @staticmethod
    def _red(texto):
        try:
            if not isinstance(texto, str):
                raise ValueError
            red = ip_network(texto)
        except ValueError:
            raise ErrorAlcance(f"Objetivo no válido en el alcance: {texto!r}. Usá una IP o una red, no un nombre.") from None
        if red.num_addresses > MAXIMO_DE_EQUIPOS:
            raise ErrorAlcance(f"{texto} es demasiado grande: el máximo es {MAXIMO_DE_EQUIPOS} direcciones.")
        if not any(red.version == r.version and red.subnet_of(r) for r in REDES_DE_LABORATORIO):
            raise ErrorAlcance(f"{texto} no es una dirección privada de laboratorio.")
        return red

    def validar(self, objetivo):
        """Devuelve la IP normalizada o lanza ErrorAlcance."""
        try:
            ip = ip_address(objetivo)
        except ValueError:
            raise ErrorAlcance(f"{objetivo!r} no es una IP. No se aceptan nombres ni redes completas.") from None
        if not any(ip in red for red in self.redes):
            raise ErrorAlcance(f"{ip} no está en tu alcance autorizado.")
        return str(ip)
