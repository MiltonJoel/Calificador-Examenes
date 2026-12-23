from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

CARPETA_IMAGENES = Path(__file__).parent / "imagenes"
OPCIONES = "ABCDE"


def hoja_sintetica(
    marcas: list[str],
    ancho: int = 1200,
    alto: int = 2600,
    inclinacion: float = 0.0,
) -> np.ndarray:
    """Dibuja una hoja de respuestas en gris.

    ``marcas`` tiene un elemento por fila: una letra, ``""`` para dejarla en
    blanco o varias letras (por ejemplo ``"AC"``) para una marca múltiple.
    ``inclinacion`` deforma la perspectiva (fracción del ancho).
    """
    img = np.full((alto, ancho), 235, np.uint8)
    x0, y0, x1, y1 = 100, 300, ancho - 100, alto - 200
    cv2.rectangle(img, (x0, y0), (x1, y1), 0, 6)

    filas = len(marcas)
    ancho_tabla, alto_tabla = x1 - x0, y1 - y0
    bx0 = x0 + 0.23 * ancho_tabla
    ancho_burbujas = 0.63 * ancho_tabla
    alto_fila = alto_tabla / filas
    radio = int(min(alto_fila, ancho_burbujas / 5) * 0.35)
    for i, marca in enumerate(marcas):
        cy = int(y0 + (i + 0.5) * alto_fila)
        for j, letra in enumerate(OPCIONES):
            cx = int(bx0 + (j + 0.5) * ancho_burbujas / 5)
            relleno = -1 if letra in marca else 2
            cv2.circle(img, (cx, cy), radio, 60, relleno)

    if inclinacion:
        d = inclinacion * ancho
        origen = np.float32([[0, 0], [ancho, 0], [ancho, alto], [0, alto]])
        destino = np.float32([[d, d], [ancho - d / 2, 0], [ancho, alto - d], [d / 2, alto]])
        h = cv2.getPerspectiveTransform(origen, destino)
        img = cv2.warpPerspective(img, h, (ancho, alto), borderValue=235)
    return img


@pytest.fixture
def carpeta_imagenes() -> Path:
    return CARPETA_IMAGENES
