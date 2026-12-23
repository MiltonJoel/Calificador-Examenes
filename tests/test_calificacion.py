import json

import pytest

from calificador.calificacion import (
    ClaveInvalidaError,
    calificar,
    calificar_imagen,
    cargar_clave,
    guardar_clave,
    validar_clave,
)


def test_todas_correctas():
    r = calificar(list("ABCDE"), list("ABCDE"))
    assert (r.correctas, r.incorrectas, r.en_blanco, r.multiples) == (5, 0, 0, 0)
    assert r.nota == 10


def test_cuenta_blancos_y_multiples_aparte():
    r = calificar(["A", "X", "M", "D", "A"], list("ABCDE"))
    assert r.correctas == 2
    assert r.en_blanco == 1
    assert r.multiples == 1
    assert r.incorrectas == 1
    assert r.nota == pytest.approx(4.0)
    assert any("3" in a for a in r.advertencias)


def test_clave_mas_corta_que_la_hoja():
    # La hoja tiene 26 filas pero el examen solo 3 preguntas.
    r = calificar(list("ABC") + ["X"] * 23, list("ABC"))
    assert r.total == 3
    assert r.nota == 10


def test_clave_mas_larga_que_la_hoja_no_rompe():
    r = calificar(list("AB"), list("ABCD"))
    assert r.correctas == 2
    assert r.en_blanco == 2
    assert r.advertencias


def test_escala():
    assert calificar(list("AB"), list("AC"), escala=100).nota == 50


@pytest.mark.parametrize("datos", [[], "ABC", ["A", "F"], ["A", 3], {"1": "A"}])
def test_validar_clave_invalida(datos):
    with pytest.raises(ClaveInvalidaError):
        validar_clave(datos)


def test_validar_clave_normaliza():
    assert validar_clave([" a", "b ", "C"]) == ["A", "B", "C"]


def test_guardar_y_cargar_clave(tmp_path):
    ruta = tmp_path / "clave.json"
    guardar_clave(["a", "b", "e"], ruta)
    assert json.loads(ruta.read_text()) == ["A", "B", "E"]
    assert cargar_clave(ruta) == ["A", "B", "E"]


def test_cargar_clave_errores(tmp_path):
    with pytest.raises(FileNotFoundError):
        cargar_clave(tmp_path / "no.json")
    roto = tmp_path / "roto.json"
    roto.write_text("[A, B")
    with pytest.raises(ClaveInvalidaError):
        cargar_clave(roto)


def test_clave_de_ejemplo_del_repo_es_valida():
    from calificador.rutas import carpeta_programa

    assert len(cargar_clave(carpeta_programa() / "respuestas_correctas.json")) == 26


def test_calificar_imagen(carpeta_imagenes):
    clave = list("ABACEABBEDCDBDACBEDACBEDEA")
    r = calificar_imagen(carpeta_imagenes / "hoja_a.jpg", clave)
    assert r.correctas == 26
    assert r.nota == 10
