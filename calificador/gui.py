"""Interfaz gráfica (Tkinter) para calificar fotos de hojas de respuestas."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .calificacion import ClaveInvalidaError, calificar_imagen, cargar_clave
from .omr import CANTIDAD_PREGUNTAS
from .rutas import clave_por_defecto

TIPOS_IMAGEN = [("Imágenes", ("*.png", "*.jpg", "*.jpeg", "*.PNG", "*.JPG", "*.JPEG")), ("Todos", "*")]
TIPOS_JSON = [("JSON", "*.json"), ("Todos", "*")]


class CalculadoraCalificacion:
    def __init__(self, ventana: tk.Tk):
        self.ventana = ventana
        self.ventana.title("Calculadora de Calificación")
        self.ventana.geometry("700x500")
        self.ventana.minsize(500, 400)
        self.ventana.config(bg="#f2f2f2")

        self.ruta_clave: Path | None = None
        self.clave: list[str] = []
        self.texto_clave = tk.StringVar()

        self.crear_ui()
        self.cargar_clave(clave_por_defecto(), avisar=False)

    # --- clave -----------------------------------------------------------
    def cargar_clave(self, ruta: Path, avisar: bool = True) -> bool:
        try:
            clave = cargar_clave(ruta)
        except FileNotFoundError:
            self.texto_clave.set("Sin clave cargada: elegí un archivo JSON con las respuestas correctas.")
            if avisar:
                messagebox.showerror("Error", f"No se encontró el archivo {ruta}.")
            return False
        except ClaveInvalidaError as exc:
            self.texto_clave.set("Sin clave cargada: el archivo de respuestas tiene errores.")
            messagebox.showerror("Clave inválida", str(exc))
            return False
        if len(clave) > CANTIDAD_PREGUNTAS:
            messagebox.showerror(
                "Clave inválida",
                f"La clave tiene {len(clave)} respuestas y la hoja solo {CANTIDAD_PREGUNTAS} filas.",
            )
            return False
        self.ruta_clave, self.clave = Path(ruta), clave
        self.texto_clave.set(f"Clave: {self.ruta_clave.name} ({len(clave)} preguntas)")
        return True

    def elegir_clave(self) -> None:
        ruta = filedialog.askopenfilename(title="Elegir clave de respuestas", filetypes=TIPOS_JSON)
        if ruta:
            self.cargar_clave(Path(ruta))

    # --- interfaz --------------------------------------------------------
    def crear_ui(self) -> None:
        style = ttk.Style()
        style.configure("TButton", font=("Arial", 12), padding=8)

        ttk.Label(
            self.ventana,
            text="Calculadora de Calificación",
            font=("Helvetica", 18, "bold"),
            background="#f2f2f2",
            foreground="#4CAF50",
        ).pack(pady=(20, 5))

        ttk.Label(
            self.ventana,
            text="Hacé clic en 'Calificar' y elegí una o varias fotos de hojas de respuestas",
            font=("Arial", 12),
            background="#f2f2f2",
            foreground="#555",
        ).pack(pady=5)

        ttk.Label(
            self.ventana, textvariable=self.texto_clave, font=("Arial", 10), background="#f2f2f2", foreground="#333"
        ).pack(pady=5)

        botones = tk.Frame(self.ventana, bg="#f2f2f2")
        botones.pack(pady=10)
        ttk.Button(botones, text="Calificar", command=self.calcular_calificacion).pack(side=tk.LEFT, padx=5)
        ttk.Button(botones, text="Cambiar clave", command=self.elegir_clave).pack(side=tk.LEFT, padx=5)

        marco = tk.Frame(self.ventana, bg="#f2f2f2")
        marco.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        barra = ttk.Scrollbar(marco)
        barra.pack(side=tk.RIGHT, fill=tk.Y)
        self.salida = tk.Text(marco, wrap=tk.WORD, font=("Consolas", 11), yscrollcommand=barra.set, state=tk.DISABLED)
        self.salida.pack(fill=tk.BOTH, expand=True)
        barra.config(command=self.salida.yview)

    def escribir(self, texto: str) -> None:
        self.salida.config(state=tk.NORMAL)
        self.salida.insert(tk.END, texto + "\n")
        self.salida.see(tk.END)
        self.salida.config(state=tk.DISABLED)

    # --- calificar -------------------------------------------------------
    def calcular_calificacion(self) -> None:
        if not self.clave:
            messagebox.showwarning("Falta la clave", "Primero cargá el archivo con las respuestas correctas.")
            return
        archivos = filedialog.askopenfilenames(title="Seleccionar imágenes", filetypes=TIPOS_IMAGEN)
        if not archivos:
            messagebox.showwarning("Advertencia", "No se seleccionó ninguna imagen.")
            return

        self.ventana.config(cursor="watch")
        self.ventana.update_idletasks()
        try:
            for archivo in archivos:
                nombre = Path(archivo).name
                try:
                    r = calificar_imagen(archivo, self.clave)
                except (OSError, ValueError) as exc:
                    self.escribir(f"{nombre}: ERROR - {exc}\n")
                    continue
                self.escribir(f"{nombre}")
                self.escribir(f"  Respuestas: {', '.join(r.respuestas)}")
                self.escribir(
                    f"  Correctas {r.correctas}/{r.total} | Incorrectas {r.incorrectas}"
                    f" | En blanco {r.en_blanco} | Múltiples {r.multiples}"
                )
                self.escribir(f"  Nota: {r.nota:.2f}")
                for aviso in r.advertencias:
                    self.escribir(f"  Aviso: {aviso}")
                self.escribir("")
        finally:
            self.ventana.config(cursor="")


def main() -> int:
    ventana = tk.Tk()
    CalculadoraCalificacion(ventana)
    ventana.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
