"""Ingiere un lote de docs/PLAN-INGESTA-SGR.md sin ahogar el PC.

Usage:
    python -m scripts.ingest_lote <lista.txt> [--threads 4] [--collection bt_docs] [--dry-run]

Lanza `scripts.ingest_local` sobre las rutas de una lista UTF-8 (una por línea) con:

- **Menos hilos** (`OMP_NUM_THREADS`/`MKL_NUM_THREADS`, por defecto 4 de los 8 de esta
  máquina): torch usa todos los núcleos si no se le dice nada, y la máquina deja de
  responder durante el lote.
- **Prioridad por debajo de lo normal** en Windows: si el usuario abre otra cosa, gana él.

Las rutas viajan desde un archivo y no desde la consola a propósito: impresas en
cp1252, las tildes de "NÚCLEO" llegaban rotas y el script recibía rutas que "no
existen" (2026-10-07).
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from scripts._path_list import read_path_list
from src.collection_policy import add_collection_argument

#: Medido: 8 núcleos lógicos. La mitad deja la máquina usable a costa de ~1,5x de tiempo.
DEFAULT_THREADS = 4

#: CreateProcess acepta hasta 32.767 caracteres; el margen cubre las comillas que agrega list2cmdline. Con 201 rutas
#: (33.282 caracteres, lote V2.3 de CAP_BT) falló con WinError 206 y no cargó nada (DevGeo, 2026-12-11).
COMMAND_LIMIT = 30_000


def tandas(paths: list[str], cmd_base: list[str], limite: int = COMMAND_LIMIT) -> list[list[str]]:
    """Parte paths en tandas, en orden, cuya línea de comando (cmd_base + tanda) cabe en limite.
    Una ruta que sola no cabe corta con ValueError: partirla no la arregla."""
    base = len(" ".join(cmd_base))
    partes: list[list[str]] = []
    actual: list[str] = []
    largo = base
    for path in paths:
        extra = len(path) + 3  # espacio y las comillas de una ruta con espacios
        if base + extra > limite:
            raise ValueError(f"la ruta no cabe sola en una línea de comando de {limite} caracteres: {path[:80]}…")
        if actual and largo + extra > limite:
            partes.append(actual)
            actual, largo = [], base
        actual.append(path)
        largo += extra
    if actual:
        partes.append(actual)
    return partes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("lista", type=Path)
    parser.add_argument("--threads", type=int, default=DEFAULT_THREADS)
    add_collection_argument(parser, default="bt_docs")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    paths = [str(p) for p in read_path_list(args.lista)]
    hilos = str(args.threads)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "OMP_NUM_THREADS": hilos, "MKL_NUM_THREADS": hilos}
    base = [sys.executable, "-m", "scripts.ingest_local", "--collection", args.collection]
    if args.dry_run:
        base.append("--dry-run")
    flags = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)  # 0 fuera de Windows
    partes = tandas(paths, base)
    for n, tanda in enumerate(partes, 1):
        if len(partes) > 1:
            print(f"tanda {n} de {len(partes)}: {len(tanda)} documento(s)", flush=True)
        rc = subprocess.call(base[:3] + tanda + base[3:], env=env, creationflags=flags)
        if rc:  # una tanda que falla corta el lote: la siguiente no oculta el error
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
