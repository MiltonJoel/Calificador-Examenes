# Calificador de exámenes con OpenCV

Lee hojas de opción múltiple desde una foto, compara las marcas con una clave JSON
y calcula la nota. Funciona localmente con Python y NumPy. Podés corregir un lote
desde la terminal, usar la ventana de Tkinter o integrar el lector en otro programa.

[![Pruebas en Ubuntu y Windows](https://github.com/MiltonJoel/Calificador-Examenes/actions/workflows/tests.yml/badge.svg)](https://github.com/MiltonJoel/Calificador-Examenes/actions/workflows/tests.yml)

## Probalo con una hoja real

Después de la [instalación](#instalación), ejecutá este comando desde la raíz del repositorio.

```bash
calificador tests/imagenes/hoja_b_foto1.jpg --clave respuestas_correctas.json
```

![Hoja B corregida pregunta por pregunta. 10 aciertos, 14 errores y 2 respuestas en blanco. Nota de 3,85 sobre 10.](docs/hoja-b.svg)

La tabla compara la lectura de la [primera foto](tests/imagenes/hoja_b_foto1.jpg)
con la [clave de ejemplo](respuestas_correctas.json). Las preguntas **7 y 20**
quedaron en blanco (`X`). La [segunda foto](tests/imagenes/hoja_b_foto2.jpg)
muestra la misma hoja desde otro ángulo y devuelve las mismas 26 respuestas.
El puntaje corresponde a la hoja corregida. Para comprobar la precisión de la
lectura, los [tests](tests/test_omr.py) comparan cada marca con una transcripción manual.

## Cómo funciona

1. Bordes con Canny y dilatación.
2. El contorno más grande se toma como la tabla de respuestas.
3. Se limpia con componentes conexas y convex hull.
4. Se detectan las 4 esquinas y se corrige la perspectiva con una homografía.
5. Se recorta la franja de las burbujas (del 23 % al 86 % del ancho de la tabla) y
   se divide en una grilla de 26 filas x 5 opciones.
6. En cada fila gana la celda más oscura, si se diferencia lo suficiente de las
   demás. Si ninguna se diferencia, la fila queda **en blanco** (`X`); si hay dos
   casi igual de oscuras, se marca como **múltiple** (`M`). Ambas cuentan como
   incorrectas.

La hoja tiene que tener el formato de las fotos de `tests/imagenes/`: una tabla
con borde, número de pregunta a la izquierda y 5 burbujas (A a E) por fila.

## Requisitos

- Python 3.12 o más nuevo.
- Para la ventana: Tkinter (viene con Python en Windows y macOS; en Ubuntu/Debian
  `sudo apt install python3-tk`).

## Instalación

```bash
git clone https://github.com/MiltonJoel/Calificador-Examenes.git
cd Calificador-Examenes
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-deps
```

`requirements.txt` tiene las versiones exactas con las que se probó. Si preferís
rangos flexibles, alcanza con `pip install -e .`.

## La clave de respuestas

Es un JSON con una letra por pregunta, en orden:

```json
["B", "C", "D", "E", "B", "C"]
```

- Puede tener menos preguntas que la hoja (se califican solo las primeras); no
  puede superar la cantidad de filas indicada (26 por defecto).
- Las letras se aceptan en mayúscula o minúscula.
- Por defecto se busca `respuestas_correctas.json` en la carpeta actual y, si no
  está, junto al programa. Hay uno de ejemplo en la raíz del repo.

## Uso

### Con ventana

```bash
calificador-gui
# o
python -m calificador
```

**Calificar** abre el selector de archivos (se pueden elegir varias fotos) y
muestra para cada una las respuestas leídas, correctas, incorrectas, en blanco,
múltiples y la nota sobre 10. **Cambiar clave** permite elegir otro JSON.

### Desde la línea de comandos

```bash
calificador tests/imagenes/hoja_b_foto1.jpg
```

```
tests/imagenes/hoja_b_foto1.jpg
  Respuestas: B C D E B C X A C D E C C A E B C A D X B D A E C A
  Correctas: 10/26  Incorrectas: 14  En blanco: 2  Múltiples: 0
  Nota: 3.85 / 10
```

Este comando procesa dos fotos y guarda los resultados en un único archivo JSON.

```bash
calificador tests/imagenes/hoja_a.jpg tests/imagenes/hoja_b_foto1.jpg --json > resultados.json
```

| Opción | Para qué |
|---|---|
| `-c`, `--clave` | JSON con las respuestas correctas |
| `-p`, `--preguntas` | filas que tiene la hoja (por defecto 26) |
| `--escala` | nota máxima (por defecto 10) |
| `--json` | salida en JSON, útil para pasarla a una planilla |

Códigos de salida: `0` todo bien, `2` problema con la clave, `3` alguna imagen no
se pudo leer (las demás se califican igual).

### Desde Python

```python
from calificador import calificar_imagen, cargar_clave

clave = cargar_clave("respuestas_correctas.json")
resultado = calificar_imagen("tests/imagenes/hoja_b_foto1.jpg", clave)
print(resultado.nota, resultado.respuestas)
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

Los tests corren el lector sobre las tres fotos reales de `tests/imagenes/` (con
las respuestas verificadas a ojo) y sobre hojas sintéticas dibujadas con OpenCV
para cubrir filas en blanco, marcas dobles, perspectiva inclinada y otras
cantidades de preguntas. También cubren la clave, la nota y la línea de comandos.
GitHub Actions los corre en Ubuntu y Windows con Python 3.12 y 3.13 en cada
push a `main` y en cada pull request.

## Armar el ejecutable (.exe)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name Calificador app.py
```

El ejecutable queda en `dist/Calificador.exe`. Copiá `respuestas_correctas.json`
en la misma carpeta y editalo con las respuestas del examen.

## Estructura

```
calificador/
  omr.py           lectura de la hoja (OpenCV)
  calificacion.py  clave, validación y nota
  cli.py           línea de comandos
  gui.py           ventana Tkinter
  rutas.py         dónde buscar la clave
tests/             tests y fotos de ejemplo
app.py             entrada para PyInstaller
```

## Limitaciones conocidas

- Las tres fotos de prueba corresponden a dos hojas distintas. Si vas a usar otro formulario, verificá primero las lecturas a mano, en especial las marcas tenues y dobles.

- La foto tiene que mostrar la tabla entera, con sus 4 esquinas, y con buena luz.
- La posición de las burbujas está fija en `omr.py` (`ROI_X_INICIO`, `ROI_X_FIN`).
