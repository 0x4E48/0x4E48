import io

import pytest

import password_checker as pc


@pytest.mark.parametrize("clave", ["123456", "password", "P@ssw0rd", "qwerty", "contraseña", "aaaaaaaaaaaaaaaa"])
def test_claves_tipicas_son_muy_debiles(clave):
    assert pc.evaluar(clave).nivel == "Muy débil"


@pytest.mark.parametrize("clave", ["Password2024!", "Qwerty123456!", "Mendoza1990"])
def test_mayusculas_y_simbolos_no_salvan_un_patron(clave):
    assert pc.evaluar(clave).nivel in ("Muy débil", "Débil", "Aceptable")
    assert pc.evaluar(clave).problemas


def test_clave_aleatoria_larga_es_muy_fuerte():
    r = pc.evaluar("vT9#kLq2!xRw7$Zp")
    assert r.nivel == "Muy fuerte"
    assert r.problemas == []


def test_corta_nunca_supera_debil():
    assert pc.evaluar("x#9K!q").nivel in ("Muy débil", "Débil")


@pytest.mark.parametrize("clave,texto", [
    ("zkabcdefw", "secuencia"),
    ("zk9876w", "secuencia"),
    ("zkkkkkw", "repetidos"),
    ("Xk9#Xk9#", "bloque"),
    ("zk1987w", "año"),
    ("zk14/02/1990w", "fecha"),
    ("zkdr4g0nw", "palabra"),
])
def test_explica_el_problema(clave, texto):
    assert any(texto in p for p in pc.evaluar(clave).problemas)


def test_repetir_un_bloque_apenas_suma():
    una, dos = pc.evaluar("Xk9#vQ"), pc.evaluar("Xk9#vQXk9#vQ")
    assert dos.bits - una.bits < 5


def test_alargar_con_caracteres_aleatorios_suma():
    assert pc.evaluar("vT9#kLq2!xRw").bits > pc.evaluar("vT9#kLq2").bits


def test_admite_unicode_que_cambia_de_longitud():
    assert pc.evaluar("İİx password İ").problemas


def test_no_muestra_la_clave(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("dragon1987zk\n"))
    assert pc.main([]) == 1
    salida = capsys.readouterr()
    for secreto in ("dragon", "1987", "zk"):
        assert secreto not in salida.out + salida.err


def test_codigo_cero_si_es_fuerte(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO("vT9#kLq2!xRw7$Zp\n"))
    assert pc.main([]) == 0


@pytest.mark.parametrize("entrada", ["", "\n", "x" * 257])
def test_entrada_invalida(monkeypatch, entrada):
    monkeypatch.setattr("sys.stdin", io.StringIO(entrada))
    assert pc.main([]) == 2


def test_rechaza_la_clave_como_argumento():
    with pytest.raises(SystemExit) as e:
        pc.main(["miclave"])
    assert e.value.code == 2
