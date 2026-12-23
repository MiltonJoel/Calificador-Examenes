"""Línea de comandos: califica una o varias fotos de hojas de respuestas."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .calificacion import ClaveInvalidaError, calificar_imagen, cargar_clave
from .omr import CANTIDAD_PREGUNTAS
from .rutas import clave_por_defecto

# Códigos de salida
OK = 0
ERROR_CLAVE = 2
ERROR_IMAGEN = 3


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="calificador",
        description="Califica fotos de hojas de respuestas multiple choice contra una clave JSON.",
    )
    parser.add_argument("imagenes", nargs="+", type=Path, help="fotos de las hojas (jpg, png)")
    parser.add_argument(
        "-c",
        "--clave",
        type=Path,
        default=None,
        help="JSON con las respuestas correctas (por defecto respuestas_correctas.json)",
    )
    parser.add_argument(
        "-p",
        "--preguntas",
        type=int,
        default=CANTIDAD_PREGUNTAS,
        help=f"cantidad de filas de la hoja (por defecto {CANTIDAD_PREGUNTAS})",
    )
    parser.add_argument("--escala", type=float, default=10.0, help="nota máxima (por defecto 10)")
    parser.add_argument("--json", action="store_true", help="imprime el resultado en JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    ruta_clave = args.clave or clave_por_defecto()
    try:
        clave = cargar_clave(ruta_clave)
    except FileNotFoundError:
        print(f"Error: no se encontró la clave {ruta_clave}", file=sys.stderr)
        return ERROR_CLAVE
    except ClaveInvalidaError as exc:
        print(f"Error en la clave: {exc}", file=sys.stderr)
        return ERROR_CLAVE

    if len(clave) > args.preguntas:
        print(
            f"Error: la clave tiene {len(clave)} respuestas pero la hoja tiene {args.preguntas} filas.",
            file=sys.stderr,
        )
        return ERROR_CLAVE

    codigo = OK
    salida = []
    for ruta in args.imagenes:
        try:
            resultado = calificar_imagen(ruta, clave, cantidad_preguntas=args.preguntas, escala=args.escala)
        except (FileNotFoundError, ValueError) as exc:  # HojaNoDetectadaError es ValueError
            print(f"Error en {ruta}: {exc}", file=sys.stderr)
            salida.append({"imagen": str(ruta), "error": str(exc)})
            codigo = ERROR_IMAGEN
            continue

        if args.json:
            salida.append({"imagen": str(ruta), **resultado.como_dict()})
        else:
            print(f"{ruta}")
            print(f"  Respuestas: {' '.join(resultado.respuestas)}")
            print(
                f"  Correctas: {resultado.correctas}/{resultado.total}"
                f"  Incorrectas: {resultado.incorrectas}"
                f"  En blanco: {resultado.en_blanco}"
                f"  Múltiples: {resultado.multiples}"
            )
            print(f"  Nota: {resultado.nota:.2f} / {resultado.escala:g}")
            for advertencia in resultado.advertencias:
                print(f"  Aviso: {advertencia}")

    if args.json:
        print(json.dumps(salida, ensure_ascii=False, indent=2))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
