"""Rutas por defecto, que funcionan igual desde el código y desde el .exe."""

from __future__ import annotations

import sys
from pathlib import Path

NOMBRE_CLAVE = "respuestas_correctas.json"


def carpeta_programa() -> Path:
    """Carpeta del ejecutable (PyInstaller) o raíz del repositorio."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def clave_por_defecto() -> Path:
    """Busca la clave en la carpeta actual y, si no está, junto al programa."""
    actual = Path.cwd() / NOMBRE_CLAVE
    if actual.is_file():
        return actual
    return carpeta_programa() / NOMBRE_CLAVE
