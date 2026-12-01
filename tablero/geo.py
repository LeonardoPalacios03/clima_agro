"""Contorno de Chile y países vecinos para el mapa de zonas (Natural Earth, dominio público)."""
import json
from pathlib import Path

import requests

URL_NATURAL_EARTH = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/"
                     "geojson/ne_50m_admin_0_countries.geojson")
ARCHIVO_CONTORNO = Path(__file__).resolve().parent / "datos_geo" / "contorno.json"
PAISES = ("CHL", "ARG", "BOL", "PER")
# Ventana de interés: deja fuera territorios insulares lejanos, como Rapa Nui.
LON_MIN, LON_MAX = -82.0, -60.0
LAT_MIN, LAT_MAX = -57.0, -16.0
TIMEOUT_S = 8

_memoria = {}


def _en_ventana(anillo):
    """True si la caja que contiene al anillo se cruza con la ventana de interés."""
    lons = [p[0] for p in anillo]
    lats = [p[1] for p in anillo]
    return (max(lons) >= LON_MIN and min(lons) <= LON_MAX
            and max(lats) >= LAT_MIN and min(lats) <= LAT_MAX)


def filtrar(geojson):
    """Reduce el GeoJSON de Natural Earth a {código de país: [anillos exteriores]}.

    Solo se conservan los anillos exteriores porque el mapa dibuja el relleno de cada país
    y los huecos interiores no aportan a la lectura a esta escala.
    """
    paises = {}
    for feature in geojson.get("features", []):
        codigo = feature.get("properties", {}).get("ADM0_A3")
        if codigo not in PAISES:
            continue
        geom = feature.get("geometry") or {}
        if geom.get("type") == "Polygon":
            poligonos = [geom["coordinates"]]
        elif geom.get("type") == "MultiPolygon":
            poligonos = geom["coordinates"]
        else:
            continue
        anillos = [[[round(x, 3), round(y, 3)] for x, y, *_ in pol[0]]
                   for pol in poligonos if pol and _en_ventana(pol[0])]
        if anillos:
            paises[codigo] = anillos
    if "CHL" not in paises:
        raise ValueError("El archivo de Natural Earth no contiene el contorno de Chile.")
    return paises


def descargar():
    """Descarga el archivo de países de Natural Earth y lo reduce con filtrar()."""
    r = requests.get(URL_NATURAL_EARTH, timeout=TIMEOUT_S)
    r.raise_for_status()
    return filtrar(r.json())


def contorno():
    """Contorno listo para dibujar o None si no está disponible.

    Se usa primero el archivo incluido en el repositorio; la descarga es solo un respaldo.
    El resultado, incluido None, se guarda en memoria para no repetir la lectura ni una
    descarga fallida en cada visita.
    """
    if "contorno" in _memoria:
        return _memoria["contorno"]
    try:
        with ARCHIVO_CONTORNO.open(encoding="utf-8") as f:
            resultado = json.load(f)
    except (OSError, ValueError):
        try:
            resultado = descargar()
        except (requests.RequestException, ValueError, KeyError, TypeError, IndexError):
            resultado = None
    _memoria["contorno"] = resultado
    return resultado
