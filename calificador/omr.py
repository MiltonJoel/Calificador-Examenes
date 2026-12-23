"""Lectura de una hoja de respuestas multiple choice a partir de una foto.

Pipeline:

1. Bordes con Canny y dilatación.
2. El contorno más grande se toma como la tabla de respuestas y se rellena.
3. Componente conexa más grande -> máscara de la tabla, suavizada con convex hull.
4. Se detectan las 4 esquinas y se corrige la perspectiva (homografía).
5. Se recorta la franja de las burbujas y se divide en una grilla
   ``cantidad_preguntas`` x ``cantidad_opciones``.
6. En cada fila, la celda más oscura es la respuesta marcada, siempre que la
   diferencia con las demás supere un umbral (si no, la fila queda en blanco).
"""

from __future__ import annotations

from os import PathLike

import cv2
import numpy as np

OPCIONES = ("A", "B", "C", "D", "E")
EN_BLANCO = "X"
MULTIPLE = "M"

CANTIDAD_PREGUNTAS = 26
CANTIDAD_OPCIONES = 5

# Franja horizontal de la tabla (ya corregida) donde están las burbujas.
ROI_X_INICIO = 0.23
ROI_X_FIN = 0.86

# Umbral para decidir si una fila tiene alguna marca. Es la norma de la
# diferencia entre las sumas de intensidad de cada celda y la mínima, dividida
# por el área de una celda. Equivale al umbral original 0.17 * ancho_roi * alto
# para 26 preguntas x 5 opciones (0.17 * 26 * 5 = 22.1), pero no depende de la
# cantidad de preguntas.
UMBRAL_MARCA = 22.1

# Si la segunda celda más oscura está casi tan oscura como la primera, la fila
# tiene dos marcas. Es la distancia entre las dos más oscuras relativa al rango
# de la fila; en las fotos de prueba, con una sola marca, nunca baja de 0.3.
UMBRAL_MULTIPLE = 0.15


class HojaNoDetectadaError(ValueError):
    """No se pudo encontrar la tabla de respuestas en la imagen."""


def leer_imagen(ruta: str | PathLike[str]) -> np.ndarray:
    """Lee una imagen en escala de grises.

    Usa ``np.fromfile`` + ``cv2.imdecode`` para que funcione con rutas con
    tildes o eñes en Windows, donde ``cv2.imread`` falla en silencio.
    """
    try:
        datos = np.fromfile(str(ruta), dtype=np.uint8)
    except OSError as exc:
        raise FileNotFoundError(f"No se pudo abrir la imagen: {ruta}") from exc
    img = cv2.imdecode(datos, cv2.IMREAD_GRAYSCALE) if datos.size else None
    if img is None:
        raise ValueError(f"El archivo no es una imagen válida: {ruta}")
    return img


def _a_gris(img: np.ndarray) -> np.ndarray:
    if img is None:
        raise ValueError("La imagen está vacía (None).")
    img = np.asarray(img)
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if img.ndim != 2 or img.size == 0:
        raise ValueError("Se esperaba una imagen 2D (gris) o BGR.")
    if img.dtype != np.uint8:
        img = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    return img


def _ordenar_esquinas(puntos: np.ndarray) -> np.ndarray:
    """Ordena 4 puntos como arriba-izq, arriba-der, abajo-der, abajo-izq."""
    suma = puntos.sum(axis=1)
    resta = puntos[:, 1] - puntos[:, 0]
    ordenados = np.array(
        [
            puntos[np.argmin(suma)],
            puntos[np.argmin(resta)],
            puntos[np.argmax(suma)],
            puntos[np.argmax(resta)],
        ],
        dtype=np.float32,
    )
    if len({tuple(p) for p in ordenados.tolist()}) != 4:
        raise HojaNoDetectadaError("Las esquinas de la tabla no son válidas.")
    return ordenados


def mascara_tabla(img: np.ndarray) -> np.ndarray:
    """Devuelve una máscara (0/1) convexa con la tabla de respuestas."""
    canny = cv2.Canny(img, 20, 150)
    bordes = cv2.dilate(canny, np.ones((5, 5), np.uint8))

    contornos, _ = cv2.findContours(bordes, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        raise HojaNoDetectadaError("No se encontraron bordes en la imagen.")
    objetos = bordes.copy()
    cv2.drawContours(objetos, [max(contornos, key=cv2.contourArea)], -1, 255, thickness=-1)

    cantidad, etiquetas, stats, _ = cv2.connectedComponentsWithStats(objetos, 4, cv2.CV_32S)
    if cantidad < 2:
        raise HojaNoDetectadaError("No se encontró la tabla de respuestas.")
    mayor = int(np.argmax(stats[1:, cv2.CC_STAT_AREA])) + 1
    mascara = np.uint8(255 * (etiquetas == mayor))

    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hull = cv2.convexHull(max(contornos, key=cv2.contourArea))
    convexa = np.zeros(mascara.shape, np.uint8)
    cv2.fillConvexPoly(convexa, hull[:, 0, :], 1)
    return convexa


def corregir_perspectiva(img: np.ndarray) -> np.ndarray:
    """Recorta la tabla y la lleva a un rectángulo del tamaño de la imagen."""
    m, n = img.shape
    convexa = mascara_tabla(img)

    vertices = cv2.goodFeaturesToTrack(convexa, 4, 0.01, 20)
    if vertices is None or len(vertices) < 4:
        raise HojaNoDetectadaError("No se pudieron detectar las 4 esquinas de la tabla.")
    origen = _ordenar_esquinas(vertices[:, 0, :])
    destino = np.array([[0, 0], [n - 1, 0], [n - 1, m - 1], [0, m - 1]], dtype=np.float32)

    h = cv2.getPerspectiveTransform(origen, destino)
    return cv2.warpPerspective(img, h, (n, m))


def _leer_fila(fila: np.ndarray, cantidad_opciones: int, area_celda: float) -> str:
    ancho = fila.shape[1]
    limites = [int(j * ancho / cantidad_opciones) for j in range(cantidad_opciones + 1)]
    sumas = np.array(
        [np.sum(fila[:, limites[j] : limites[j + 1]], dtype=np.float64) for j in range(cantidad_opciones)]
    )
    minimo = sumas.min()
    if np.linalg.norm(sumas - minimo) <= UMBRAL_MARCA * area_celda:
        return EN_BLANCO

    orden = np.sort(sumas)
    rango = orden[-1] - orden[0]
    if (orden[1] - orden[0]) / rango < UMBRAL_MULTIPLE:
        return MULTIPLE
    return OPCIONES[int(np.argmin(sumas))]


def leer_respuestas(
    img: np.ndarray,
    cantidad_preguntas: int = CANTIDAD_PREGUNTAS,
    cantidad_opciones: int = CANTIDAD_OPCIONES,
) -> list[str]:
    """Lee las respuestas marcadas en la foto de una hoja.

    Devuelve una lista con una letra por pregunta: ``A``..``E`` para la opción
    marcada, ``X`` si la fila está en blanco y ``M`` si tiene más de una marca.

    Lanza :class:`HojaNoDetectadaError` si no encuentra la tabla.
    """
    if not 2 <= cantidad_opciones <= len(OPCIONES):
        raise ValueError(f"cantidad_opciones debe estar entre 2 y {len(OPCIONES)}.")
    if cantidad_preguntas < 1:
        raise ValueError("cantidad_preguntas debe ser al menos 1.")

    img = _a_gris(img)
    tabla = corregir_perspectiva(img)
    m, n = tabla.shape
    roi = tabla[:, int(ROI_X_INICIO * n) : int(ROI_X_FIN * n)]
    area_celda = (m / cantidad_preguntas) * (roi.shape[1] / cantidad_opciones)

    respuestas = []
    for i in range(cantidad_preguntas):
        fila = roi[int(i * m / cantidad_preguntas) : int((i + 1) * m / cantidad_preguntas), :]
        respuestas.append(_leer_fila(fila, cantidad_opciones, area_celda))
    return respuestas


def obtenerRespuesta(img: np.ndarray) -> list[str]:  # noqa: N802 (nombre original)
    """Alias de :func:`leer_respuestas`, por compatibilidad con la versión anterior."""
    return leer_respuestas(img)
