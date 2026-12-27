import json
import os
import stat
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import agentes
import escaner
import informe
import kuntur
import modelo
import reparador
from alcance import Alcance, ErrorAlcance

IP = "192.168.56.101"
XML = """<?xml version="1.0"?><nmaprun><host><address addr="{ip}" addrtype="ipv4"/><ports>
<port protocol="tcp" portid="21"><state state="open"/><service name="ftp" product="vsftpd" version="2.3.4"/></port>
<port protocol="tcp" portid="80"><state state="open"/><service name="http" product="Apache httpd" version="2.2.8"/>
<script id="http-title" output="Hola"/></port>
<port protocol="tcp" portid="99"><state state="closed"/><service name="x"/></port>
</ports></host><runstats><finished exit="success"/></runstats></nmaprun>"""


def alcance(*objetivos, autorizacion="Laboratorio propio"):
    return Alcance({"autorizacion": autorizacion, "objetivos": list(objetivos)})


class ModeloFalso:
    nombre, url = "falso", "http://127.0.0.1"

    def __init__(self, *respuestas):
        self.respuestas, self.pedidos = list(respuestas), []

    def preguntar(self, instrucciones, datos):
        self.pedidos.append((instrucciones, datos))
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


# --- Alcance ---
@pytest.mark.parametrize("objetivo", ["8.8.8.8", "ejemplo.com", "192.168.56.102", "192.168.56.0/24", "-iL", "",
                                      "169.254.169.254", "0.0.0.0", "::ffff:8.8.8.8", "192.168.56.101 8.8.8.8"])
def test_rechaza_objetivos_fuera_de_alcance(objetivo):
    with pytest.raises(ErrorAlcance):
        alcance(IP).validar(objetivo)


def test_acepta_ip_y_red_chica():
    assert alcance(IP).validar(IP) == IP
    assert alcance("192.168.56.0/24").validar(IP) == IP


@pytest.mark.parametrize("entrada", ["8.8.8.8", "0.0.0.0/0", "10.0.0.0/8", "ejemplo.com", "169.254.0.0/24", 5])
def test_el_archivo_no_puede_ampliar_los_limites(entrada):
    with pytest.raises(ErrorAlcance):
        alcance(entrada)


@pytest.mark.parametrize("datos", [[], {}, {"objetivos": [IP]}, {"objetivos": [], "autorizacion": "x"},
                                   {"objetivos": [IP], "autorizacion": "  "}, {"objetivos": IP, "autorizacion": "x"}])
def test_alcance_incompleto(datos):
    with pytest.raises(ErrorAlcance):
        Alcance(datos)


# --- Escáner ---
def test_lee_solo_puertos_abiertos():
    h = escaner.leer_xml(XML.format(ip=IP), IP)
    assert set(h) == {"tcp/21", "tcp/80"}
    assert h["tcp/21"]["version"] == "2.3.4"
    assert h["tcp/80"]["scripts"] == {"http-title": "Hola"}


@pytest.mark.parametrize("xml", ["", "<nmaprun/>", "no xml", XML.format(ip="10.0.0.1"),
                                 XML.format(ip=IP).replace("success", "error")])
def test_salida_inesperada_es_un_error(xml):
    with pytest.raises(escaner.ErrorEscaneo):
        escaner.leer_xml(xml, IP)


def test_comando_fijo_y_puertos_descubiertos():
    hechos = escaner.leer_xml(XML.format(ip=IP), IP)
    c = escaner.comando("servicios", IP, hechos)
    assert c[0] == "nmap" and c[-1] == IP and "21,80" in c
    assert "80" in escaner.comando("web", IP, hechos)
    with pytest.raises(KeyError):
        escaner.comando("rm -rf /", IP, hechos)


def test_ejecutar_vuelve_a_validar_el_alcance(monkeypatch):
    monkeypatch.setattr(escaner.subprocess, "run", lambda *a, **k: pytest.fail("no debía ejecutarse"))
    with pytest.raises(ErrorAlcance):
        escaner.ejecutar("puertos", "8.8.8.8", {}, alcance(IP))


def test_menu_segun_lo_descubierto():
    assert escaner.disponibles({}, set()) == ["puertos", "todos"]
    hechos = escaner.leer_xml(XML.format(ip=IP), IP)
    assert escaner.disponibles(hechos, {"puertos"}) == ["servicios", "web", "todos"]


# --- Agentes ---
def test_explorador_ignora_acciones_inventadas():
    for malo in ({"accion": "nmap 8.8.8.8; rm -rf /"}, {"accion": ["puertos"]}, [], modelo.ErrorModelo("x")):
        accion, _, origen = agentes.explorador(ModeloFalso(malo), {}, ["puertos", "todos"])
        assert (accion, origen) == ("puertos", "regla")


def test_explorador_puede_elegir_o_terminar():
    assert agentes.explorador(ModeloFalso({"accion": "todos", "motivo": "m"}), {}, ["puertos", "todos"]) == ("todos", "m", "ia")
    assert agentes.explorador(ModeloFalso({"accion": "terminar"}), {}, ["todos"])[0] is None


def test_sin_modelo_no_hace_el_escaneo_largo():
    assert agentes.explorador(None, {}, ["todos"])[0] is None


def hipotesis(**cambios):
    base = {"titulo": "FTP antiguo", "evidencia": ["tcp/21"], "cita": "vsftpd 2.3.4", "explicacion": "e",
            "comprobacion": "c", "deteccion": "d", "correccion": "k"}
    return {**base, **cambios}


def test_verificador_exige_evidencia_real():
    hechos = escaner.leer_xml(XML.format(ip=IP), IP)
    buenas, malas = agentes.verificador([
        hipotesis(), hipotesis(evidencia=["tcp/445"]), hipotesis(evidencia=[]), hipotesis(cita="OpenSSH 4.7"),
        hipotesis(cita=""), hipotesis(titulo=None), "texto", hipotesis(evidencia=[{}]),
    ], hechos)
    assert len(buenas) == 1 and len(malas) == 7
    assert all(m["motivo"] for m in malas)


def test_verificador_marca_cve():
    hechos = escaner.leer_xml(XML.format(ip=IP), IP)
    buenas, _ = agentes.verificador([hipotesis(explicacion="Ver cve-2011-2523")], hechos)
    assert buenas[0]["cve"] == ["CVE-2011-2523"]


# --- Modelo ---
@pytest.mark.parametrize("url", ["http://8.8.8.8:1234", "https://api.ejemplo.com", "http://localhost.evil.com",
                                 "http://localhost@evil.com", "file:///etc/passwd"])
def test_modelo_solo_local(url):
    with pytest.raises(modelo.ErrorModelo):
        modelo.Modelo(url, "m")


@pytest.mark.parametrize("texto", ['{"a": 1}', '<think>{"a": 9}</think>\n{"a": 1}', '```json\n{"a": 1}\n```', 'Claro {x}: {"a": 1} listo'])
def test_extrae_json(texto):
    assert modelo.extraer_json(texto) == {"a": 1}


def test_sin_json_es_error():
    with pytest.raises(modelo.ErrorModelo):
        modelo.extraer_json("no sé")


def test_habla_con_un_servidor_compatible():
    class S(BaseHTTPRequestHandler):
        def responder(self, d):
            b = json.dumps(d).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            self.responder({"data": [{"id": "text-embed-x"}, {"id": "qwen"}]})

        def do_POST(self):
            pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.responder({"choices": [{"message": {"content": json.dumps({"visto": pedido["model"]})}}]})

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), S)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    m = modelo.conectar([f"http://127.0.0.1:{s.server_port}"])
    assert m.nombre == "qwen" and m.preguntar("i", {}) == {"visto": "qwen"}
    s.shutdown()


# --- Informe ---
def test_informe_separa_hechos_e_hipotesis_y_neutraliza_texto():
    hechos = {"tcp/80": {"servicio": "http", "producto": "<script>|[x](http://e)\n# T\x1b[2J", "version": "", "extra": "", "scripts": {}}}
    t = informe.redactar(IP, "Lab", hechos, [], [], [], None)
    assert "<script>" not in t and "\x1b" not in t and "\n# T" not in t and "[x](" not in t
    assert t.index("## Hechos") < t.index("## Hipótesis")


# --- Reparador ---
def test_script_solo_con_lo_encontrado_y_sin_texto_del_objetivo(tmp_path):
    hechos = escaner.leer_xml(XML.format(ip=IP), IP)
    hechos["tcp/21"]["producto"] = 'vsftpd"; touch /tmp/mal #'
    s = reparador.script(hechos)
    assert "vsftpd.conf" in s and "zz-kuntur.conf" in s and "sshd_config inicio" not in s
    assert "touch" not in s
    (tmp_path / "h.sh").write_text(s)
    assert subprocess.run(["bash", "-n", tmp_path / "h.sh"]).returncode == 0
    r = subprocess.run(["bash", tmp_path / "h.sh"], capture_output=True, text=True)
    assert r.returncode == 0 and "no se cambió nada" in r.stdout
    assert subprocess.run(["bash", tmp_path / "h.sh", "--otra"], capture_output=True).returncode == 2


def test_sin_servicios_conocidos_no_hay_script():
    assert reparador.script({}) is None


# --- Recorrido completo ---
@pytest.fixture
def lab(tmp_path, monkeypatch):
    (tmp_path / "alcance.json").write_text(json.dumps({"autorizacion": "Laboratorio propio", "objetivos": [IP]}))
    monkeypatch.chdir(tmp_path)
    ejecutados = []

    def ejecutar(accion, objetivo, hechos, alc):
        ejecutados.append(accion)
        return escaner.leer_xml(XML.format(ip=IP), IP)

    monkeypatch.setattr(escaner, "ejecutar", ejecutar)
    monkeypatch.setattr(kuntur.shutil, "which", lambda x: "/usr/bin/nmap")
    return tmp_path, ejecutados


def responder(monkeypatch, *r):
    r = list(r)
    monkeypatch.setattr("builtins.input", lambda *a: r.pop(0) if r else "")


def test_enter_no_ejecuta_nada(lab, monkeypatch):
    responder(monkeypatch)
    assert kuntur.main([IP, "--sin-ia"]) == 0
    assert lab[1] == []
    assert '"rechazada"' in (lab[0] / "registro.jsonl").read_text()


def test_recorrido_con_ia(lab, monkeypatch, capsys):
    m = ModeloFalso({"accion": "puertos"}, {"accion": "terminar"}, {"hipotesis": [hipotesis(), hipotesis(evidencia=["tcp/1"])]})
    monkeypatch.setattr(modelo, "conectar", lambda *a, **k: m)
    responder(monkeypatch, "s")
    assert kuntur.main([IP]) == 0
    assert lab[1] == ["puertos"]
    archivo, = (lab[0] / "informes").glob("*.md")
    texto = archivo.read_text()
    assert "Plan de hardening" in texto and list((lab[0] / "informes").glob("*.sh"))
    assert "FTP antiguo" in texto and "sin confirmar" in texto and "Descartadas" in texto
    assert stat.S_IMODE(os.stat(archivo).st_mode) == 0o600
    assert "nmap" in capsys.readouterr().out


def test_si_falla_el_modelo_quedan_los_hechos(lab, monkeypatch):
    m = ModeloFalso(*[modelo.ErrorModelo("caído")] * 9)
    monkeypatch.setattr(modelo, "conectar", lambda *a, **k: m)
    responder(monkeypatch, "s", "s", "s")
    assert kuntur.main([IP]) == 0
    assert lab[1] == ["puertos", "servicios", "web"]
    assert "vsftpd" in next((lab[0] / "informes").glob("*.md")).read_text()


def test_fuera_de_alcance_no_pregunta(lab, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("no debía preguntar"))
    assert kuntur.main(["8.8.8.8", "--sin-ia"]) == 2
    assert lab[1] == []


def test_error_de_escaneo_se_informa(lab, monkeypatch):
    def falla(*a):
        raise escaner.ErrorEscaneo("se cortó")
    monkeypatch.setattr(escaner, "ejecutar", falla)
    responder(monkeypatch, "s")
    assert kuntur.main([IP, "--sin-ia"]) == 2
    assert "se cortó" in next((lab[0] / "informes").glob("*.md")).read_text()
