"""Descarga el contorno de Chile y sus vecinos desde Natural Earth y lo guarda en el repositorio.

Uso, desde la carpeta raíz del proyecto:
    python scripts/preparar_contorno.py

Genera tablero/datos_geo/contorno.json, que la aplicación lee sin depender de la descarga.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from tablero.geo import ARCHIVO_CONTORNO, descargar  # noqa: E402


def main():
    paises = descargar()
    ARCHIVO_CONTORNO.parent.mkdir(parents=True, exist_ok=True)
    with ARCHIVO_CONTORNO.open("w", encoding="utf-8") as f:
        json.dump(paises, f, separators=(",", ":"))
    resumen = ", ".join(f"{codigo}: {len(anillos)} polígonos" for codigo, anillos in paises.items())
    print(f"Contorno guardado en {ARCHIVO_CONTORNO.relative_to(RAIZ)} ({resumen}).")


if __name__ == "__main__":
    main()
