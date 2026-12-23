"""``python -m calificador``: sin argumentos abre la ventana; con argumentos usa la línea de comandos."""

import sys


def main() -> int:
    if len(sys.argv) > 1:
        from .cli import main as cli_main

        return cli_main()
    from .gui import main as gui_main

    return gui_main()


if __name__ == "__main__":
    sys.exit(main())
