import json

from calificador.cli import ERROR_CLAVE, ERROR_IMAGEN, OK, main


def _clave(tmp_path, letras):
    ruta = tmp_path / "clave.json"
    ruta.write_text(json.dumps(list(letras)))
    return ruta


def test_cli_texto(tmp_path, carpeta_imagenes, capsys):
    clave = _clave(tmp_path, "BCDEBCXACDECCAEBCADXBDAECA".replace("X", "A"))
    codigo = main([str(carpeta_imagenes / "hoja_b_foto1.jpg"), "--clave", str(clave)])
    salida = capsys.readouterr().out
    assert codigo == OK
    assert "Correctas: 24/26" in salida
    assert "En blanco: 2" in salida
    assert "Nota: 9.23" in salida


def test_cli_json_varias_imagenes(tmp_path, carpeta_imagenes, capsys):
    clave = _clave(tmp_path, "ABACEABBEDCDBDACBEDACBEDEA")
    imagenes = [str(carpeta_imagenes / n) for n in ("hoja_a.jpg", "hoja_b_foto2.jpg")]
    codigo = main([*imagenes, "--clave", str(clave), "--json"])
    datos = json.loads(capsys.readouterr().out)
    assert codigo == OK
    assert [d["nota"] for d in datos][0] == 10
    assert datos[1]["en_blanco"] == 2


def test_cli_sigue_si_una_imagen_falla(tmp_path, carpeta_imagenes, capsys):
    clave = _clave(tmp_path, "ABC")
    codigo = main([str(tmp_path / "no_existe.jpg"), str(carpeta_imagenes / "hoja_a.jpg"), "-c", str(clave)])
    captura = capsys.readouterr()
    assert codigo == ERROR_IMAGEN
    assert "no_existe.jpg" in captura.err
    assert "hoja_a.jpg" in captura.out


def test_cli_clave_inexistente(tmp_path, carpeta_imagenes, capsys):
    codigo = main([str(carpeta_imagenes / "hoja_a.jpg"), "-c", str(tmp_path / "nada.json")])
    assert codigo == ERROR_CLAVE
    assert "no se encontró la clave" in capsys.readouterr().err


def test_cli_clave_mas_larga_que_la_hoja(tmp_path, carpeta_imagenes, capsys):
    clave = _clave(tmp_path, "A" * 30)
    assert main([str(carpeta_imagenes / "hoja_a.jpg"), "-c", str(clave)]) == ERROR_CLAVE
