import numpy as np
import pytest

from calificador.omr import EN_BLANCO, MULTIPLE, HojaNoDetectadaError, leer_imagen, leer_respuestas, obtenerRespuesta

from .conftest import hoja_sintetica

# Respuestas marcadas en las fotos de ejemplo, leídas a ojo.
ESPERADAS = {
    "hoja_a.jpg": "ABACEABBEDCDBDACBEDACBEDEA",
    # Las preguntas 7 y 20 están en blanco.
    "hoja_b_foto1.jpg": "BCDEBCXACDECCAEBCADXBDAECA",
    "hoja_b_foto2.jpg": "BCDEBCXACDECCAEBCADXBDAECA",
}


@pytest.mark.parametrize("nombre", sorted(ESPERADAS))
def test_fotos_reales(carpeta_imagenes, nombre):
    img = leer_imagen(carpeta_imagenes / nombre)
    assert "".join(leer_respuestas(img)) == ESPERADAS[nombre]


def test_alias_compatible(carpeta_imagenes):
    img = leer_imagen(carpeta_imagenes / "hoja_a.jpg")
    assert obtenerRespuesta(img) == leer_respuestas(img)


def test_acepta_imagen_color(carpeta_imagenes):
    import cv2

    gris = leer_imagen(carpeta_imagenes / "hoja_a.jpg")
    color = cv2.cvtColor(gris, cv2.COLOR_GRAY2BGR)
    assert leer_respuestas(color) == leer_respuestas(gris)


MARCAS = ["A", "B", "C", "D", "E", "", "B", "AC", "D", "E"]


@pytest.mark.parametrize("inclinacion", [0.0, 0.04])
def test_hoja_sintetica(inclinacion):
    img = hoja_sintetica(MARCAS, inclinacion=inclinacion)
    leidas = leer_respuestas(img, cantidad_preguntas=len(MARCAS))
    esperadas = [m if len(m) == 1 else (EN_BLANCO if not m else MULTIPLE) for m in MARCAS]
    assert leidas == esperadas


def test_cantidad_de_preguntas_distinta_de_26():
    marcas = list("ABCDEABCDEABCDE")
    img = hoja_sintetica(marcas)
    assert leer_respuestas(img, cantidad_preguntas=15) == marcas


def test_imagen_sin_tabla():
    with pytest.raises(HojaNoDetectadaError):
        leer_respuestas(np.full((800, 600), 255, np.uint8))


def test_imagen_none():
    with pytest.raises(ValueError):
        leer_respuestas(None)


def test_parametros_invalidos():
    img = hoja_sintetica(["A"] * 5)
    with pytest.raises(ValueError):
        leer_respuestas(img, cantidad_preguntas=0)
    with pytest.raises(ValueError):
        leer_respuestas(img, cantidad_opciones=6)


def test_leer_imagen_errores(tmp_path):
    with pytest.raises(FileNotFoundError):
        leer_imagen(tmp_path / "no_existe.jpg")
    roto = tmp_path / "roto.jpg"
    roto.write_bytes(b"esto no es una imagen")
    with pytest.raises(ValueError):
        leer_imagen(roto)


def test_leer_imagen_ruta_con_tildes(tmp_path, carpeta_imagenes):
    destino = tmp_path / "exámenes ñandú" / "hoja.jpg"
    destino.parent.mkdir()
    destino.write_bytes((carpeta_imagenes / "hoja_a.jpg").read_bytes())
    assert leer_imagen(destino).shape == leer_imagen(carpeta_imagenes / "hoja_a.jpg").shape
