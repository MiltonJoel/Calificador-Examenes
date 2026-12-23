"""Calificador automático de exámenes multiple choice a partir de fotos."""

from .calificacion import ClaveInvalidaError, Resultado, calificar, cargar_clave, guardar_clave
from .omr import HojaNoDetectadaError, leer_imagen, leer_respuestas, obtenerRespuesta

__version__ = "1.0.0"

__all__ = [
    "ClaveInvalidaError",
    "HojaNoDetectadaError",
    "Resultado",
    "calificar",
    "cargar_clave",
    "guardar_clave",
    "leer_imagen",
    "leer_respuestas",
    "obtenerRespuesta",
]
