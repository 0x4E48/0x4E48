import hashlib
import json
import os

import pytest

import fim


@pytest.fixture
def entorno(tmp_path):
    carpeta = tmp_path / "datos"
    (carpeta / "sub").mkdir(parents=True)
    (carpeta / "a.txt").write_text("hola")
    (carpeta / "sub" / "b.txt").write_text("mundo")
    return carpeta, tmp_path / "baseline.json"


def init(carpeta, base, *extra):
    return fim.main(["init", str(carpeta), "--baseline", str(base), *extra])


def check(base):
    return fim.main(["check", "--baseline", str(base)])


def test_hash_coincide_con_sha256(tmp_path):
    f = tmp_path / "x"
    f.write_bytes(b"abc" * 100_000)
    assert fim.calcular_hash(f) == hashlib.sha256(b"abc" * 100_000).hexdigest()


def test_sin_cambios(entorno, capsys):
    assert init(*entorno) == 0
    assert check(entorno[1]) == 0
    assert "Sin cambios" in capsys.readouterr().out


def test_detecta_modificado_nuevo_y_eliminado(entorno, capsys):
    carpeta, base = entorno
    init(carpeta, base)
    (carpeta / "a.txt").write_text("hola!")
    (carpeta / "nuevo.txt").write_text("x")
    (carpeta / "sub" / "b.txt").unlink()
    assert check(base) == 1
    out = capsys.readouterr().out
    assert "[MODIFICADO] a.txt" in out
    assert "[NUEVO] nuevo.txt" in out
    assert "[ELIMINADO] sub/b.txt" in out


def test_detecta_cambio_con_misma_fecha_y_longitud(entorno):
    carpeta, base = entorno
    init(carpeta, base)
    f = carpeta / "a.txt"
    st = f.stat()
    f.write_text("HOLA")
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert check(base) == 1


def test_init_no_sobrescribe_sin_force(entorno):
    carpeta, base = entorno
    init(carpeta, base)
    original = base.read_text()
    (carpeta / "a.txt").write_text("alterado")
    assert init(carpeta, base) == 2
    assert base.read_text() == original
    assert init(carpeta, base, "--force") == 0
    assert check(base) == 0


def test_ignora_su_propia_baseline(entorno):
    carpeta, _ = entorno
    base = carpeta / "baseline.json"
    init(carpeta, base)
    assert check(base) == 0


def test_exclusiones_se_recuerdan_en_check(entorno):
    carpeta, base = entorno
    init(carpeta, base, "--exclude", "*.log")
    (carpeta / "sub" / "app.log").write_text("ruido")
    assert check(base) == 0


def test_enlace_simbolico_nuevo(entorno, capsys):
    carpeta, base = entorno
    init(carpeta, base)
    (carpeta / "enlace").symlink_to("/etc/passwd")
    assert check(base) == 1
    assert "[NUEVO] enlace" in capsys.readouterr().out


def test_archivo_ilegible_no_se_reporta_como_eliminado(entorno, capsys, monkeypatch):
    carpeta, base = entorno
    init(carpeta, base)
    real = fim.calcular_hash

    def falla(ruta):
        if ruta.name == "a.txt":
            raise PermissionError("denegado")
        return real(ruta)

    monkeypatch.setattr(fim, "calcular_hash", falla)
    assert check(base) == 2
    captura = capsys.readouterr()
    assert "ELIMINADO" not in captura.out
    assert "Sin cambios" not in captura.out
    assert "a.txt" in captura.err


def test_escapa_caracteres_de_control_en_nombres(entorno, capsys):
    carpeta, base = entorno
    init(carpeta, base)
    (carpeta / "x\x1b[2J").write_text("")
    check(base)
    assert "\x1b" not in capsys.readouterr().out


@pytest.mark.parametrize("contenido", [None, "no es json", "[]", json.dumps({"raiz": 1})])
def test_baseline_ausente_o_invalida(tmp_path, contenido):
    base = tmp_path / "b.json"
    if contenido is not None:
        base.write_text(contenido)
    assert check(base) == 2


def test_carpeta_inexistente(tmp_path):
    assert init(tmp_path / "nada", tmp_path / "b.json") == 2
