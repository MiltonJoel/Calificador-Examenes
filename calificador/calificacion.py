"""Clave de respuestas y cálculo de la nota."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from os import PathLike

from .omr import CANTIDAD_PREGUNTAS, EN_BLANCO, MULTIPLE, OPCIONES, leer_imagen, leer_respuestas


class ClaveInvalidaError(ValueError):
    """El archivo de respuestas correctas no tiene el formato esperado."""


def validar_clave(datos: object) -> list[str]:
    """Valida una clave (lista de letras ``A``..``E``) y la normaliza a mayúsculas."""
    if not isinstance(datos, list) or not datos:
        raise ClaveInvalidaError('La clave debe ser una lista no vacía, por ejemplo ["A", "C", "B"].')
    clave = []
    for i, letra in enumerate(datos, start=1):
        if not isinstance(letra, str) or letra.strip().upper() not in OPCIONES:
            raise ClaveInvalidaError(
                f"La respuesta {i} de la clave ({letra!r}) no es una opción válida ({', '.join(OPCIONES)})."
            )
        clave.append(letra.strip().upper())
    return clave


def cargar_clave(ruta: str | PathLike[str]) -> list[str]:
    """Lee y valida un archivo JSON con las respuestas correctas."""
    try:
        with open(ruta, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        raise
    except json.JSONDecodeError as exc:
        raise ClaveInvalidaError(f"El archivo {ruta} no es un JSON válido: {exc}") from exc
    return validar_clave(datos)


def guardar_clave(clave: Sequence[str], ruta: str | PathLike[str]) -> None:
    """Valida y guarda una clave en JSON."""
    clave = validar_clave(list(clave))
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(clave, archivo)
        archivo.write("\n")


@dataclass
class Resultado:
    respuestas: list[str]
    clave: list[str]
    correctas: int
    incorrectas: int
    en_blanco: int
    multiples: int
    nota: float
    escala: float = 10.0
    advertencias: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.clave)

    def como_dict(self) -> dict:
        return {
            "respuestas": self.respuestas,
            "correctas": self.correctas,
            "incorrectas": self.incorrectas,
            "en_blanco": self.en_blanco,
            "multiples": self.multiples,
            "total": self.total,
            "nota": round(self.nota, 2),
            "escala": self.escala,
            "advertencias": self.advertencias,
        }


def calificar(respuestas: Sequence[str], clave: Sequence[str], escala: float = 10.0) -> Resultado:
    """Compara las respuestas leídas con la clave y calcula la nota.

    Solo se califican las primeras ``len(clave)`` preguntas. Las preguntas en
    blanco (``X``) o con marca múltiple (``M``) cuentan como incorrectas pero se
    informan aparte.
    """
    clave = validar_clave(list(clave))
    respuestas = list(respuestas)
    advertencias = []
    if len(respuestas) < len(clave):
        advertencias.append(
            f"La clave tiene {len(clave)} preguntas y la hoja solo {len(respuestas)}; "
            "las que faltan cuentan como en blanco."
        )
        respuestas = respuestas + [EN_BLANCO] * (len(clave) - len(respuestas))
    evaluadas = respuestas[: len(clave)]

    correctas = sum(r == c for r, c in zip(evaluadas, clave, strict=True))
    en_blanco = evaluadas.count(EN_BLANCO)
    multiples = evaluadas.count(MULTIPLE)
    if multiples:
        preguntas = [str(i) for i, r in enumerate(evaluadas, start=1) if r == MULTIPLE]
        advertencias.append(f"Pregunta(s) con más de una marca: {', '.join(preguntas)}.")

    return Resultado(
        respuestas=evaluadas,
        clave=clave,
        correctas=correctas,
        incorrectas=len(clave) - correctas - en_blanco - multiples,
        en_blanco=en_blanco,
        multiples=multiples,
        nota=correctas / len(clave) * escala,
        escala=escala,
        advertencias=advertencias,
    )


def calificar_imagen(
    ruta: str | PathLike[str],
    clave: Sequence[str],
    cantidad_preguntas: int | None = None,
    escala: float = 10.0,
) -> Resultado:
    """Lee la foto de una hoja y la califica contra ``clave``.

    Lanza ``FileNotFoundError``, ``ValueError`` o ``HojaNoDetectadaError`` si la
    imagen no se puede leer o no tiene una tabla reconocible.
    """
    preguntas = cantidad_preguntas or CANTIDAD_PREGUNTAS
    respuestas = leer_respuestas(leer_imagen(ruta), cantidad_preguntas=preguntas)
    return calificar(respuestas, clave, escala=escala)
