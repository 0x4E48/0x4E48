"""Conexión con un modelo local (LM Studio u Ollama) por su API compatible con OpenAI."""
import json
import re
import urllib.request
from urllib.parse import urlsplit

URLS = ["http://127.0.0.1:1234", "http://127.0.0.1:11434"]  # LM Studio, Ollama
LOCALES = {"127.0.0.1", "localhost", "::1"}
MAXIMO = 2_000_000


class ErrorModelo(RuntimeError):
    pass


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


# Sin proxy ni redirecciones: los datos del laboratorio no salen del equipo.
_abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinRedireccion)


def _pedir(url, datos=None, espera=5):
    cuerpo = None if datos is None else json.dumps(datos).encode()
    try:
        with _abridor.open(urllib.request.Request(url, cuerpo, {"Content-Type": "application/json"}), timeout=espera) as r:
            return json.loads(r.read(MAXIMO))
    except (OSError, ValueError) as e:
        raise ErrorModelo(f"El modelo no respondió bien: {e}") from None


def _validar(url):
    try:
        u = urlsplit(url)
        if u.scheme == "http" and u.hostname in LOCALES and not u.username:
            return url.rstrip("/")
    except ValueError:
        pass
    raise ErrorModelo("Solo se admite un modelo en este mismo equipo (http://127.0.0.1:puerto).")


def extraer_json(texto):
    """Primer objeto JSON de la respuesta, sin el razonamiento previo del modelo."""
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S)
    for m in re.finditer(r"\{", texto):
        try:
            return json.JSONDecoder().raw_decode(texto, m.start())[0]
        except (ValueError, RecursionError):
            continue
    raise ErrorModelo("El modelo no devolvió JSON.")


class Modelo:
    def __init__(self, url, nombre):
        self.url, self.nombre = _validar(url), nombre

    def preguntar(self, instrucciones, datos):
        r = _pedir(self.url + "/v1/chat/completions", {
            "model": self.nombre, "temperature": 0, "stream": False,
            "messages": [{"role": "system", "content": instrucciones},
                         {"role": "user", "content": json.dumps(datos, ensure_ascii=False)}]}, espera=600)
        try:
            return extraer_json(r["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError):
            raise ErrorModelo("Respuesta inesperada del modelo.") from None


def conectar(urls=None, nombre=None):
    """Usa el primer servidor local que responda. Devuelve None si no hay ninguno."""
    for url in urls or URLS:
        url = _validar(url)
        try:
            ids = [m["id"] for m in _pedir(url + "/v1/models")["data"] if "embed" not in m["id"].lower()]
        except (ErrorModelo, KeyError, TypeError, AttributeError):
            continue
        if nombre or ids:
            return Modelo(url, nombre or ids[0])
    return None
