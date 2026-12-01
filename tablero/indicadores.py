"""Período comparable, cálculo de los tres KPI y anomalías por zona."""
import pandas as pd

from .datos import ANIOS_HISTORIA

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

# Variables que puede mostrar el mapa de zonas. "unidad" corresponde a la anomalía y
# "unidad_valor" al valor del año y su referencia; "mayor_es_mejor" define el sentido del color.
VARIABLES_MAPA = {
    "precip": {
        "etiqueta": "Lluvia",
        "unidad": "%",
        "unidad_valor": "mm",
        "mayor_es_mejor": True,
        "titulo": "Lluvia acumulada frente al promedio de cada zona",
        "explica": "Porcentaje sobre (+) o bajo (−) la lluvia promedio de la misma zona en los 10 años previos.",
    },
    "balance": {
        "etiqueta": "Balance hídrico",
        "unidad": "mm",
        "unidad_valor": "mm",
        "mayor_es_mejor": True,
        "titulo": "Balance hídrico (P − ET0) frente al promedio de cada zona",
        "explica": "Milímetros de agua disponible sobre (+) o bajo (−) el balance promedio de la misma zona en los 10 años previos.",
    },
    "heladas": {
        "etiqueta": "Heladas",
        "unidad": "días",
        "unidad_valor": "días",
        "mayor_es_mejor": False,
        "titulo": "Días con helada frente al promedio de cada zona",
        "explica": "Días con helada más (+) o menos (−) que el promedio de la misma zona en los 10 años previos.",
    },
}


def periodo_comparable(df, anio):
    """Recorta todos los años al mismo tramo 01-ene -> (último mes-día con datos del año elegido).

    Así un año en curso (parcial) se compara contra el mismo tramo de los años anteriores
    y no contra años completos, lo que inflaría artificialmente el déficit.
    """
    actual = df[df["anio"] == anio]
    if actual.empty:
        return df.iloc[0:0], None
    corte = actual["fecha"].max()
    clave_corte = corte.month * 100 + corte.day
    md = df["fecha"].dt.month * 100 + df["fecha"].dt.day
    return df[md <= clave_corte].copy(), corte


def resumen_anual(dfc):
    """Una fila por año con los agregados del período comparable."""
    g = dfc.groupby("anio")
    return pd.DataFrame({
        "precip": g["precip"].sum(min_count=1),
        "et0": g["et0"].sum(min_count=1),
        "balance": g["balance"].sum(min_count=1),
        "tmed": g["tmed"].mean(),
        "heladas": g["tmin"].apply(lambda s: int((s <= 0).sum())),
        "dias": g.size(),
    })


def _kpi(nombre, valor, ref, unidad, mayor_es_mejor, decimales=0, ref_txt="promedio 10 años previos"):
    dif = valor - ref
    # El porcentaje solo se informa con referencia positiva: sobre una referencia nula o negativa
    # (por ejemplo, un balance en déficit) el cociente cambia de signo y no tiene lectura.
    pct = (dif / ref * 100) if ref is not None and ref > 0 else None
    favorable = (dif >= 0) if mayor_es_mejor else (dif <= 0)
    if abs(dif) < 10 ** (-decimales) / 2:
        estado, flecha = "neutro", "="
    else:
        estado = "favorable" if favorable else "desfavorable"
        flecha = "▲" if dif > 0 else "▼"
    fmt = f"{{:,.{decimales}f}}"
    return {
        "nombre": nombre,
        "valor": fmt.format(valor).replace(",", "."),
        "unidad": unidad,
        "referencia": fmt.format(ref).replace(",", "."),
        "ref_txt": ref_txt,
        "diferencia": (("+" if dif > 0 else "") + fmt.format(dif)).replace(",", "."),
        "pct": None if pct is None else f"{pct:+.0f} %",
        "estado": estado,
        "flecha": flecha,
    }


def calcular_kpis(resumen, anio):
    """KPI del año elegido contra el promedio de los 10 años anteriores (mismo período)."""
    actual = resumen.loc[anio]
    hist = resumen.drop(index=anio, errors="ignore")
    return [
        _kpi("Precipitación acumulada", actual["precip"], hist["precip"].mean(), "mm", True),
        _kpi("Balance hídrico climático (P − ET0)", actual["balance"], hist["balance"].mean(), "mm", True),
        _kpi("Días con helada (T mín ≤ 0 °C)", actual["heladas"], hist["heladas"].mean(), "días", False,
             decimales=0),
    ]


def formato_numero(x, decimales=0, signo=False):
    """Número con punto de miles y coma decimal; 's/d' si no hay dato."""
    if x is None or pd.isna(x):
        return "s/d"
    if round(x, decimales) == 0:
        x, signo = 0.0, False
    txt = f"{x:{'+' if signo else ''},.{decimales}f}"
    return txt.replace(",", "_").replace(".", ",").replace("_", ".")


def anomalias_zonas(df_zonas, anio):
    """Anomalía del año elegido en cada zona respecto del promedio de sus propios 10 años previos.

    Cada zona se compara solo con su historia y en su período comparable, de modo que
    el resultado indica si el año es inusual para esa zona y no cuál zona es más seca que otra.
    Lluvia se expresa en % sobre o bajo el promedio; balance y heladas, como diferencia absoluta.
    """
    filas = {}
    for zona, df in df_zonas.groupby("zona", sort=False):
        dfc, corte = periodo_comparable(df, anio)
        if corte is None:
            continue
        g = dfc.groupby("anio")
        anual = pd.DataFrame({
            "precip": g["precip"].sum(min_count=1),
            "balance": g["balance"].sum(min_count=1),
            "heladas": g["tmin"].apply(lambda s: int((s <= 0).sum())),
        })
        hist = anual.loc[(anual.index >= anio - ANIOS_HISTORIA) & (anual.index < anio)]
        fila = {}
        for var in VARIABLES_MAPA:
            valor = anual.loc[anio, var]
            ref = hist[var].mean()
            if var == "precip":
                anom = (valor - ref) / ref * 100 if ref > 0 else float("nan")
            else:
                anom = valor - ref
            fila[var] = anom
            fila[f"{var}_valor"] = valor
            fila[f"{var}_ref"] = ref
        filas[zona] = fila
    resultado = pd.DataFrame.from_dict(filas, orient="index").astype(float)
    resultado.index.name = "zona"
    return resultado


def mensual(dfc):
    """Precipitación mensual por año (período comparable)."""
    return dfc.groupby(["anio", "mes"])["precip"].sum(min_count=1).unstack("mes")
