import pytest

pytest.importorskip("tkinter")


def test_gui_importa():
    from calificador import gui

    assert callable(gui.main)
