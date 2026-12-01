from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from . import datos, geo, graficos
from . import indicadores as ind

FMT_FECHA = "%d-%m-%Y"
COLUMNAS_CSV = {
    "fecha": "fecha",
    "precip": "precipitacion_mm",
    "tmed": "temperatura_media_c",
    "tmin": "temperatura_minima_c",
    "tmax": "temperatura_maxima_c",
    "et0": "evapotranspiracion_et0_mm",
    "balance": "balance_hidrico_mm",
}
VARIABLE_POR_DEFECTO = "precip"
PROPUESTA_VALOR = ("Sepa en un minuto si su zona viene más seca o con más heladas que lo normal para ella, "
                   "y en qué otras zonas agrícolas del país está pasando lo mismo, para decidir a tiempo "
                   "riego y protección contra heladas.")
PREGUNTA_MAPA = ("¿En qué zonas agrícolas el año viene más seco, con menos agua disponible "
                 "o con más heladas que lo normal para esa misma zona?")


def _filtros(request):
    """Lee y valida los filtros de la URL (?zona=...&anio=...&variable=...)."""
    anios = datos.anios_disponibles()
    zona = request.GET.get("zona", datos.ZONA_POR_DEFECTO)
    if zona not in datos.ZONAS:
        zona = datos.ZONA_POR_DEFECTO
    try:
        anio = int(request.GET.get("anio", anios[0]))
    except (TypeError, ValueError):
        anio = anios[0]
    if anio not in anios:
        anio = anios[0]
    variable = request.GET.get("variable", VARIABLE_POR_DEFECTO)
    if variable not in ind.VARIABLES_MAPA:
        variable = VARIABLE_POR_DEFECTO
    return zona, anio, anios, variable


def _contexto_base(request, vista):
    zona, anio, anios, variable = _filtros(request)
    df, url_zona = datos.serie_zona(zona, anio)
    dfc, corte = ind.periodo_comparable(df, anio)
    if corte is None:
        raise datos.ErrorAPI(f"Open-Meteo no devolvió datos para {anio}.")
    resumen = ind.resumen_anual(dfc)
    parcial = not (corte.month == 12 and corte.day == 31)
    ctx = {
        "vista": vista,
        "propuesta_valor": PROPUESTA_VALOR,
        "zonas": datos.ZONAS,
        "zona": zona,
        "zona_info": datos.ZONAS[zona],
        "anio": anio,
        "anios": anios,
        "variable": variable,
        "variables_mapa": ind.VARIABLES_MAPA,
        "parcial": parcial,
        "periodo_txt": f"01-01 al {corte.strftime('%d-%m')} de cada año",
        "datos_desde": df["fecha"].min().strftime(FMT_FECHA),
        "datos_hasta": df["fecha"].max().strftime(FMT_FECHA),
        "anio_ref_desde": anio - datos.ANIOS_HISTORIA,
        "anio_ref_hasta": anio - 1,
        "fuentes": [url_zona],
        "api_docs": datos.API_DOCS,
        "consultado": timezone.localtime().strftime("%d-%m-%Y %H:%M"),
    }
    return ctx, dfc, resumen


def _error(request, vista, exc):
    return render(request, "tablero/error.html", {"vista": vista, "mensaje": str(exc),
                                                  "propuesta_valor": PROPUESTA_VALOR,
                                                  "api_docs": datos.API_DOCS}, status=503)


def vista_general(request):
    """Nivel 1 · ¿Cómo está? KPI + gráficos de síntesis."""
    try:
        ctx, dfc, resumen = _contexto_base(request, "general")
    except datos.ErrorAPI as exc:
        return _error(request, "general", exc)
    anio = ctx["anio"]
    tabla = ind.mensual(dfc)
    ctx["kpis"] = ind.calcular_kpis(resumen, anio)
    ctx["graficos"] = [
        {"id": "G1", "pregunta": "¿En qué meses llovió más o menos de lo habitual?",
         "lectura": "Barra azul = lluvia del mes en el año elegido; marca negra = promedio de ese mismo mes en los 10 años previos.",
         "img": graficos.precip_mensual(tabla, anio)},
        {"id": "G2", "pregunta": "¿El año elegido es seco o lluvioso comparado con los 10 anteriores?",
         "lectura": "Cada barra es la lluvia acumulada en el mismo tramo del año; la línea punteada es el promedio de los 10 años previos.",
         "img": graficos.precip_por_anio(resumen, anio)},
        {"id": "G3", "pregunta": "¿El déficit de agua se está acumulando más rápido que lo habitual?",
         "lectura": "Balance = precipitación − evapotranspiración de referencia, acumulado día a día. Bajo la mediana gris = temporada más exigente en riego.",
         "img": graficos.balance_acumulado(dfc, anio)},
    ]
    return render(request, "tablero/general.html", ctx)


def _tabla_mapa(anom, variable, zona_sel):
    """Filas de la tabla que acompaña al mapa: valor del año, referencia y diferencia por zona."""
    info = ind.VARIABLES_MAPA[variable]
    dec_ref = 1 if variable == "heladas" else 0
    filas = []
    for zid in anom.index:
        filas.append({
            "nombre": datos.ZONAS[zid]["nombre"],
            "region": datos.ZONAS[zid]["region"],
            "valor": ind.formato_numero(anom.loc[zid, f"{variable}_valor"]),
            "referencia": ind.formato_numero(anom.loc[zid, f"{variable}_ref"], dec_ref),
            "diferencia": ind.formato_numero(anom.loc[zid, variable], dec_ref, signo=True),
            "seleccionada": zid == zona_sel,
        })
    return {"unidad": info["unidad"], "unidad_valor": info["unidad_valor"], "filas": filas}


def vista_detalle(request):
    """Nivel 2 · ¿Dónde o cuándo ocurre? Mapa de zonas y cortes por mes y año."""
    try:
        ctx, dfc, resumen = _contexto_base(request, "detalle")
        df_zonas, url_zonas = datos.serie_todas_las_zonas(ctx["anio"])
    except datos.ErrorAPI as exc:
        return _error(request, "detalle", exc)
    anio, zona, variable = ctx["anio"], ctx["zona"], ctx["variable"]
    info = ind.VARIABLES_MAPA[variable]
    ctx["fuentes"].append(url_zonas)
    anom = ind.anomalias_zonas(df_zonas, anio)
    contorno = geo.contorno()
    ctx["sin_contorno"] = contorno is None
    ctx["mapa"] = {
        "id": "M1", "pregunta": PREGUNTA_MAPA,
        "lectura": (f"{info['explica']} Cada zona se compara solo con su propia historia, en el mismo tramo del año. "
                    "Rojo = desfavorable; azul = favorable; la zona elegida va con borde negro."),
        "img": graficos.mapa_zonas(anom, variable, zona, contorno, info),
    }
    ctx["tabla_mapa"] = _tabla_mapa(anom, variable, zona)
    tabla = ind.mensual(dfc)
    ctx["graficos"] = [
        {"id": "G4", "pregunta": "¿En qué meses y años se concentraron los déficits y excesos de lluvia?",
         "lectura": "Rojo = llovió menos que el promedio del mes; azul = más. El año elegido va recuadrado.",
         "img": graficos.heatmap_anomalias(tabla, anio)},
        {"id": "G6", "pregunta": "¿En qué meses se concentra el riesgo de helada?",
         "lectura": "Cada caja muestra cómo se repartieron las mínimas diarias del mes; el número de arriba cuenta los días bajo 0 °C.",
         "img": graficos.distribucion_tmin(dfc, anio)},
    ]
    return render(request, "tablero/detalle.html", ctx)


def descargar_csv(request):
    """Datos diarios del período comparable de la zona y año elegidos, en CSV.

    Usa separador ";" y coma decimal para que Excel en configuración regional chilena lo abra
    en columnas, y BOM UTF-8 para que respete las tildes. Las dos primeras líneas indican
    la fuente y el período, de modo que el archivo conserve su trazabilidad fuera del tablero.
    """
    zona, anio, _, _ = _filtros(request)
    try:
        df, url_zona = datos.serie_zona(zona, anio)
    except datos.ErrorAPI as exc:
        return _error(request, "general", exc)
    dfc, corte = ind.periodo_comparable(df, anio)
    if corte is None:
        return _error(request, "general", datos.ErrorAPI(f"Open-Meteo no devolvió datos para {anio}."))
    z = datos.ZONAS[zona]
    encabezado = (
        f"Fuente: Open-Meteo Historical Weather API (reanálisis ERA5 / ERA5-Land), licencia CC BY 4.0. "
        f"URL consultada: {url_zona}\n"
        f"Período: 01-01 al {corte.strftime('%d-%m')} de cada año, {anio - datos.ANIOS_HISTORIA} a {anio}. "
        f"Zona: {z['nombre']} ({z['region']}), lat {z['lat']}, lon {z['lon']}.\n"
    )
    tabla = dfc[list(COLUMNAS_CSV)].rename(columns=COLUMNAS_CSV)
    cuerpo = tabla.to_csv(sep=";", decimal=",", index=False, date_format="%Y-%m-%d",
                          float_format="%.2f", lineterminator="\n")
    respuesta = HttpResponse((encabezado + cuerpo).encode("utf-8-sig"), content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="clima_agro_{zona}_{anio}.csv"'
    return respuesta
