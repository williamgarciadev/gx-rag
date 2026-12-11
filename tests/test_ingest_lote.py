"""ingest_lote parte la lista en tandas cuya línea de comando cabe en Windows.

CreateProcess acepta hasta 32.767 caracteres. El lote V2.3 de CAP_BT (201 PDF de Mercado de Capitales, 33.282
caracteres de rutas) falló con WinError 206 y no cargó nada (DevGeo, 2026-12-11).
"""
from scripts.ingest_lote import tandas


def _largo(cmd_base, tanda):
    return len(" ".join(cmd_base + tanda))


def test_una_lista_larga_se_parte_y_cada_tanda_cabe():
    rutas = ["F:/docs/CAP_BT/ORG.INTEGRAL/WEB/modulo/%03d documento con nombre largo (PCC%05d).pdf" % (i, i)
             for i in range(400)]
    base = ["python.exe", "-m", "scripts.ingest_local", "--collection", "bt_docs_v2"]
    partes = tandas(rutas, base, limite=8000)
    assert len(partes) > 1
    assert all(_largo(base, t) <= 8000 for t in partes)
    assert [r for t in partes for r in t] == rutas


def test_una_lista_corta_va_en_una_sola_tanda():
    rutas = ["a.pdf", "b.pdf"]
    assert tandas(rutas, ["python.exe"], limite=8000) == [rutas]


def test_una_lista_vacia_no_da_tandas():
    assert tandas([], ["python.exe"], limite=8000) == []


def test_una_ruta_que_sola_no_cabe_falla_fuerte():
    import pytest
    with pytest.raises(ValueError):
        tandas(["x" * 9000], ["python.exe"], limite=8000)
