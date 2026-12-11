"""El gate de COLECCION del transporte público.

POR QUE HACE FALTA UN GATE APARTE DEL DE TOOLS: PUBLIC_TOOL_NAMES cubre la dimensión
tool, y test_server_write_tools.py verifica que ninguna write tool llegue a internet.
Pero `search_docs` ES pública y recibe `collection` como PARAMETRO, validado solo
contra KNOWN_COLLECTIONS. Sin este gate, sumar un nombre a esa tupla alcanzaba para
publicar una colección entera en el endpoint de internet — sin tocar http_server.py y
sin que ningún test se pusiera rojo.

El caso concreto que lo motiva: indexar los objetos de una Knowledge Base GeneXus de
banca. Eso no es documentación pública, y la diferencia no puede depender de que
alguien se acuerde.
"""

from __future__ import annotations

import pytest

import src.server as srv

pytestmark = pytest.mark.unit


def test_the_kb_collection_is_not_public():
    """La colección de objetos de KB nunca se sirve en internet."""
    assert "gx_kb_objects" in srv.NON_PUBLIC_COLLECTIONS
    assert "gx_kb_objects" not in srv.PUBLIC_COLLECTIONS


def test_the_bantotal_v2_collection_exists_and_is_not_public():
    """bt_docs_v2 guarda la documentación Bantotal V2.x de CAP_BT (2026-12-11): va aparte de bt_docs (V3R1) para
    que el top-k no mezcle versiones, y no se publica porque trae manuales con credenciales de ejemplo."""
    assert "bt_docs_v2" in srv.KNOWN_COLLECTIONS
    assert "bt_docs_v2" in srv.NON_PUBLIC_COLLECTIONS
    assert srv.reject_non_public_collection("bt_docs_v2") is not None


def test_bt_docs_stays_public():
    """Caso negativo: separar la V2 no cambia la colección V3R1 que ya se publica."""
    assert "bt_docs" in srv.PUBLIC_COLLECTIONS


def test_public_collections_is_declared_by_subtraction():
    """El default seguro es "no se publica", y eso exige restar, no enumerar.

    Con una lista blanca, agregar una colección y olvidarse de actualizarla la deja
    PUBLICA. Con sustracción, la deja privada. La diferencia importa el día que
    alguien agregue una colección apurado.
    """
    assert srv.PUBLIC_COLLECTIONS == frozenset(srv.KNOWN_COLLECTIONS) - srv.NON_PUBLIC_COLLECTIONS
    assert srv.PUBLIC_COLLECTIONS <= frozenset(srv.KNOWN_COLLECTIONS)


def test_a_non_public_collection_is_rejected():
    mensaje = srv.reject_non_public_collection("gx_kb_objects")

    assert mensaje is not None
    assert "gx_kb_objects" in mensaje


def test_a_public_collection_passes_through():
    for coleccion in srv.PUBLIC_COLLECTIONS:
        assert srv.reject_non_public_collection(coleccion) is None


def test_an_absent_collection_argument_is_not_rejected():
    """No pasar `collection` cae en el default del schema, que es documentación."""
    assert srv.reject_non_public_collection(None) is None


def test_a_policy_rejection_does_not_read_as_an_empty_corpus():
    """El modo de falla que importa: que el agente concluya sobre el CORPUS.

    Un rechazo de acceso que se lee como "no hay nada" hace que el agente propague
    aguas abajo una afirmación sobre el contenido, cuando el store nunca se consultó.
    Es la misma clase de mentira silenciosa que el resto de este repo previene.
    """
    mensaje = srv.reject_non_public_collection("gx_kb_objects")

    assert "Sin resultados" not in mensaje
    assert "vacía" not in mensaje.replace("está vacía", "")
    # Y tiene que decir explícitamente que no se leyó el store.
    assert "ANTES de consultar" in mensaje


def test_the_rejection_names_the_collections_that_are_available():
    """Como list_methods: informar lo que SI existe, para no invitar a otro intento
    que garantiza vacío."""
    mensaje = srv.reject_non_public_collection("gx_kb_objects")

    for coleccion in srv.PUBLIC_COLLECTIONS:
        assert coleccion in mensaje


def test_the_public_transport_wires_the_collection_gate():
    """Que la función exista no sirve si http_server no la llama."""
    import inspect

    import src.http_server as http_srv

    fuente = inspect.getsource(http_srv.build_public_server)
    assert "reject_non_public_collection" in fuente


def test_el_schema_publico_no_ofrece_colecciones_privadas():
    """El enum de `collection` es el prompt del agente: ofrecer gx_kb_objects en
    internet y después rechazarlo le enseña una opción que no tiene."""
    for tool in srv.PUBLIC_READ_TOOLS:
        enum = tool.input_schema.get("properties", {}).get("collection", {}).get("enum")
        if enum is not None:
            assert set(enum) <= srv.PUBLIC_COLLECTIONS, tool.name
            assert "gx_kb_objects" not in enum, tool.name


def test_las_tools_publicas_son_las_de_lectura_con_otro_enum():
    assert [t.name for t in srv.PUBLIC_READ_TOOLS] == [t.name for t in srv.READ_TOOLS]
    # El stdio sigue ofreciendo todas las conocidas: la copia no muta el original.
    search = next(t for t in srv.READ_TOOLS if t.name == "search_docs")
    assert "gx_kb_objects" in search.input_schema["properties"]["collection"]["enum"]


def test_el_transporte_publico_registra_las_tools_publicas():
    import inspect

    import src.http_server as http_srv

    fuente = inspect.getsource(http_srv.build_public_server)
    assert "PUBLIC_READ_TOOLS" in fuente
