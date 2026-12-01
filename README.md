# Clima para el agro chileno · Ficha técnica

**Autor:** Leonardo Palacios - Marcos Muñoz

**Asignatura:** Visualización de Datos · INACAP · Evaluación N°4 (segunda iteración)

**Aplicación desplegada:** https://clima-agro1.vercel.app

---

## 1. El tema

**Qué se analiza.** La disponibilidad de agua (lluvia y balance hídrico) y el riesgo de heladas en nueve zonas agrícolas de Chile, de Copiapó a Osorno, comparando el año elegido con los 10 años anteriores.

**A quién le sirve.** A agricultores y asesores técnicos que planifican riego, protección contra heladas o fechas de siembra; también a quien analiza la situación hídrica de una región (municipios, cooperativas, oficinas de INDAP).

**Propuesta de valor** (visible bajo el título de cada vista):

> Sepa en un minuto si su zona viene más seca o con más heladas que lo normal para ella, y en qué otras zonas agrícolas del país está pasando lo mismo, para decidir a tiempo riego y protección contra heladas.

**Preguntas que responde el tablero.**

| Nivel | Pregunta |
|---|---|
| Vista general — *¿cómo está?* | ¿El año viene más seco o más lluvioso que lo habitual en mi zona? ¿El déficit de agua se acumula más rápido que en otros años? ¿Hay más o menos heladas que lo normal? |
| Vista de detalle — *¿dónde o cuándo ocurre?* | **¿En qué zonas agrícolas el año viene más seco, con menos agua disponible o con más heladas que lo normal para esa misma zona?** ¿En qué meses se concentraron los déficits? ¿En qué meses se concentra el riesgo de helada? |

## 2. La API

| | |
|---|---|
| **API** | [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) — endpoint `https://archive-api.open-meteo.com/v1/archive` |
| **Qué entrega** | Series diarias derivadas de reanálisis ERA5 (0,25°, ~25 km) y ERA5-Land (0,1°, ~11 km) de Copernicus/ECMWF, desde 1940. Variables usadas: `precipitation_sum` (mm), `temperature_2m_mean`, `temperature_2m_min`, `temperature_2m_max` (°C) y `et0_fao_evapotranspiration` (mm, evapotranspiración de referencia FAO-56). |
| **Acceso** | Abierta, sin registro ni clave. Petición GET con `latitude`, `longitude`, `start_date`, `end_date`, `daily` y `timezone`. Acepta varias coordenadas separadas por coma y en ese caso devuelve una lista JSON (una estructura por ubicación). |
| **Licencia** | Datos bajo CC BY 4.0: la fuente se atribuye en el pie de cada vista y en las dos primeras líneas del CSV descargable. |
| **Limitaciones** | (1) Uso gratuito solo no comercial: menos de 10.000 llamadas/día, 5.000/hora y 600/minuto, contadas por IP; en Vercel la IP es compartida, así que el límite puede alcanzarse antes. (2) Los datos llegan con ~5 días de retraso. (3) Es un **reanálisis** (modelo + observaciones), no la medición de una estación: representa una celda de 11–25 km y suaviza fenómenos locales como heladas de fondo de valle. (4) El tablero usa año calendario y no año hidrológico (abr–mar). (5) Open-Meteo pondera cada consulta según el número de ubicaciones y de semanas pedidas. La consulta del mapa (9 zonas × 11 años) equivale a varios miles de llamadas: tras ella, una consulta distinta dentro del mismo minuto puede recibir el error 429 y la vista muestra el aviso de datos no disponibles. Por la misma razón, la primera respuesta puede tardar más de 20 s, así que esa consulta tiene un plazo de 60 s. |

Cada vista muestra en el pie las URL exactas consultadas, de modo que un tercero puede abrirlas y verificar las cifras.

## 3. Decisiones de visualización

Todos los gráficos se generan en el servidor con **matplotlib** (`tablero/graficos.py`) y se incrustan como PNG. Color: azul = año elegido, gris = años de referencia. En el mapa de calor y en el mapa de zonas se usa una escala divergente centrada en cero: rojo = desfavorable, azul = favorable y gris neutro en cero.

| # | Vista | Pregunta que responde | Tipo elegido y por qué | Variables |
|---|---|---|---|---|
| G1 | General | ¿En qué meses llovió más o menos de lo habitual? | **Barras + marca de promedio.** La lluvia mensual es una magnitud que parte de cero y la longitud de la barra se compara con precisión contra una marca fija. Es más preciso que dos series de barras agrupadas porque deja una sola barra por mes. | mes, lluvia año, lluvia promedio |
| G2 | General | ¿El año es seco o lluvioso frente a los 10 anteriores? | **Barras con el año destacado y línea de promedio.** Comparar 11 totales entre sí es una tarea de magnitud: las barras alineadas a una base común son la codificación más precisa. | año, lluvia acumulada |
| G3 | General | ¿El déficit se acumula más rápido que lo habitual? | **Línea acumulada contra banda mín–máx y mediana histórica.** La pregunta trata de una trayectoria en el tiempo; la banda muestra la variabilidad normal sin dibujar 10 líneas encimadas. | día del año, balance acumulado, año (actual vs. históricos) → **3 variables** |
| M1 | Detalle | ¿En qué zonas agrícolas el año viene más seco, con menos agua disponible o con más heladas que lo normal para esa misma zona? | **Mapa de puntos + barras de detalle.** Cada zona es un punto en su latitud y longitud real sobre el contorno de Chile, coloreado con una escala divergente centrada en 0 (invertida para heladas, donde más es peor). Se eligió un mapa de puntos y no un coroplético por región porque: (a) el dato es una celda de reanálisis en la coordenada de una ciudad, no un promedio de la región, y pintar la región entera sugeriría que la cordillera, el valle y la costa están igual; (b) las regiones chilenas tienen tamaños muy distintos y en un coroplético las grandes dominan la vista sin tener más peso; (c) varias regiones no tienen zona en el tablero y quedarían como manchas vacías. Como el color por sí solo es poco preciso, a la derecha van barras horizontales de norte a sur, en el mismo orden que el mapa, con el valor escrito, y una tabla desplegable con valor del año, promedio y diferencia. | zona (latitud, longitud), anomalía, variable elegida (lluvia, balance o heladas) → **3 variables** |
| G4 | Detalle | ¿En qué meses y años se concentraron déficits y excesos? | **Mapa de calor año × mes con escala divergente.** Con 11 × 12 celdas, la posición indica *cuándo* y el color el signo y la magnitud de la anomalía. Cada celda va rotulada con su valor, así que la lectura no depende solo del color. | año, mes, anomalía → **3 variables** |
| G6 | Detalle | ¿En qué meses se concentra el riesgo de helada? | **Diagrama de caja por mes con línea de 0 °C** y conteo de heladas sobre cada caja. Muestra la *distribución* de la mínima diaria (la métrica crítica para heladas), no solo su promedio, que ocultaría las noches extremas. | mes, distribución T mín, n.º de heladas → **3 variables** |

**Gráfico retirado: G5, dispersión de zonas** (lluvia en X, temperatura media en Y, tamaño = días con helada). Comparaba los totales de las nueve zonas entre sí, y en esa comparación Copiapó siempre aparece "seca" y Osorno siempre "lluviosa": el gráfico mostraba geografía, no si el año era anormal. Además, el tamaño del punto codificaba las heladas con poca precisión. M1 responde la pregunta correcta, porque cada zona se compara con su propio promedio.

**Gráfico descartado: climograma de doble eje** (barras de lluvia y línea de temperatura sobre dos escalas verticales). Es el formato clásico en climatología, pero lo descartamos por dos razones. Primero, el cruce visual entre barras y línea depende de cómo se fije cada escala, así que sugiere relaciones que no existen. Segundo, impide comparar el año elegido con su referencia, que es la pregunta central del tablero. Lo reemplazamos por G1 (lluvia contra su promedio); la temperatura se lee a través de las heladas en G6 y en M1, sin doble escala. También descartamos la **serie diaria de precipitación**: con cientos de días en cero y algunos picos aislados, el gráfico resultaba ilegible.

## 4. Preparación de los datos

**Consumo** (`tablero/datos.py`). Se hacen dos consultas por página como máximo:

1. **Zona elegida:** año elegido más los 10 anteriores, con las cinco variables.
2. **Nueve zonas** (solo en la vista de detalle): una sola llamada con las coordenadas separadas por coma, desde el 1 de enero de (año − 10) hasta el fin del año elegido o la última fecha disponible, y solo con las tres variables que usa el mapa: `precipitation_sum`, `temperature_2m_min` y `et0_fao_evapotranspiration`. Pedir menos variables aligera una consulta que ya es pesada (ver limitación 5).

Las respuestas quedan en caché en memoria durante 3 horas para respetar los límites de la API, con un tope de 60 respuestas para acotar la memoria del proceso: al llegar al tope se descarta la más antigua. Si la API falla, la vista muestra un mensaje (HTTP 503) en vez de caerse:

```python
def _consultar(params, timeout=TIMEOUT_S):
    clave = tuple(sorted(params.items()))
    guardado = _cache.get(clave)
    if guardado and time.time() - guardado[0] < TTL_CACHE_S:
        return guardado[1]
    try:
        r = requests.get(API_URL, params=params, timeout=timeout)
        r.raise_for_status()
        js = r.json()
    except (requests.RequestException, ValueError) as exc:
        raise ErrorAPI(f"No fue posible consultar Open-Meteo ({exc.__class__.__name__}).") from exc
    if isinstance(js, dict) and js.get("error"):
        raise ErrorAPI(f"Open-Meteo respondió con error: {js.get('reason', 'sin detalle')}")
    if clave not in _cache and len(_cache) >= MAX_CACHE:
        mas_antigua = min(_cache, key=lambda k: _cache[k][0])
        del _cache[mas_antigua]
    _cache[clave] = (time.time(), js)
    return js
```

**Limpieza.** Como las dos consultas piden variables distintas, `limpiar()` procesa solo las columnas presentes:

```python
df = df.dropna(subset=presentes, how="all")     # días aún no publicados
for c in ["precip", "et0"]:
    if c in df.columns:
        df.loc[df[c] < 0, c] = pd.NA            # valores físicamente imposibles
for c in ["tmed", "tmin", "tmax"]:
    if c in df.columns:
        df[c] = df[c].interpolate(limit=2)      # solo huecos de 1–2 días; la lluvia NO se interpola
if "precip" in df.columns and "et0" in df.columns:
    df["balance"] = df["precip"] - df["et0"]    # balance hídrico climático diario
```

**Período comparable** (`tablero/indicadores.py`). Si el año elegido está en curso, todos los años se recortan al mismo tramo (1 de enero hasta el último día con datos). Comparar medio año contra años completos mostraría un déficit que no existe:

```python
corte = df[df["anio"] == anio]["fecha"].max()
md = df["fecha"].dt.month * 100 + df["fecha"].dt.day
dfc = df[md <= corte.month * 100 + corte.day]
```

**Anomalía por zona** (`anomalias_zonas`). Para cada una de las nueve zonas se aplica el período comparable y se calculan por año la lluvia acumulada, el balance (P − ET0) y los días con T mín ≤ 0 °C. El año elegido se compara con el promedio de los 10 años previos **de la misma zona**: la lluvia como porcentaje sobre o bajo ese promedio y el balance y las heladas como diferencia absoluta (mm y días).

**Contorno del mapa** (`tablero/geo.py`). El contorno de Chile y de los países vecinos (Argentina, Bolivia y Perú) proviene de [Natural Earth](https://www.naturalearthdata.com/) (escala 1:50 m, **dominio público**). `scripts/preparar_contorno.py` lo descarga una vez, deja solo esos cuatro países y sus anillos exteriores, descarta los polígonos fuera de la ventana lon −82 a −60 y lat −57 a −16 (por ejemplo, Rapa Nui) y lo guarda en `tablero/datos_geo/contorno.json`. La aplicación lee ese archivo; si no existe, intenta descargarlo y, si eso también falla, dibuja los puntos sobre ejes de latitud y longitud con un aviso.

**Filtros.** Viajan en la URL (`?zona=talca&anio=2025&variable=balance`) y se validan contra listas cerradas antes de consultar la API:

| Filtro | Valores | Dónde se usa |
|---|---|---|
| `zona` | las 9 zonas agrícolas | ambas vistas y el CSV |
| `anio` | 2016 al último año con datos | ambas vistas y el CSV |
| `variable` | `precip` (lluvia), `balance` (balance hídrico), `heladas`; por defecto `precip` | variable que colorea el mapa M1 en la vista de detalle |

**Descarga.** `/descargar.csv?zona=…&anio=…` entrega los datos diarios del período comparable de la zona y año elegidos, con separador `;`, coma decimal y BOM UTF-8 para que Excel lo abra en columnas y con tildes. Las dos primeras líneas indican la fuente (Open-Meteo, CC BY 4.0, URL consultada) y el período.

## 5. Los indicadores

Los tres KPI se calculan sobre el período comparable de la zona elegida. Todos usan como referencia el **promedio de los 10 años anteriores en el mismo tramo del año**, y se muestran con su diferencia absoluta y porcentual.

| KPI | Fórmula | Unidad | Valor de referencia | Lectura favorable |
|---|---|---|---|---|
| Precipitación acumulada | Σ `precipitation_sum` diario del período | mm | Promedio de la misma suma en los 10 años previos | Mayor que la referencia |
| Balance hídrico climático | Σ (`precipitation_sum` − `et0_fao_evapotranspiration`) | mm (negativo = déficit) | Promedio del mismo balance en los 10 años previos | Mayor (menos negativo) que la referencia |
| Días con helada | N.º de días con `temperature_2m_min` ≤ 0 °C | días | Promedio de días con helada en los 10 años previos | Menor que la referencia |

**Nota sobre el porcentaje.** La diferencia porcentual se muestra solo cuando la referencia es mayor que 0. Con una referencia negativa, como un balance hídrico en déficit, el cociente cambia de signo y pierde sentido: un balance de 85 mm contra una referencia de −483 mm aparecería como "+118 %". Lo mismo ocurre con una referencia de 0 días con helada. En esos casos el KPI muestra solo la diferencia absoluta.

## 6. Propuesta de valor y ética

**Qué decisión permite tomar.** Saber si conviene adelantar o reforzar el riego, contratar o activar protección contra heladas, o ajustar fechas de siembra y cosecha. Hoy esa información está repartida entre boletines regionales en PDF. El tablero la reúne en una sola pantalla, con la zona propia frente a su historia y frente a lo que ocurre en las otras zonas, cada una medida contra su propia normalidad.

**A quién sirve y a quién afecta.** Sirve a agricultores (sobre todo pequeños productores sin estación meteorológica propia), asesores técnicos y analistas regionales. También afecta a quien no lo usa directamente: aseguradoras y bancos podrían usar un "año desfavorable" para encarecer seguros o créditos agrícolas, y una lectura apresurada podría influir en la petición de una declaración de emergencia agrícola.

**Dilema ético 1: ¿contra qué "normal" comparamos?** La referencia decide el mensaje. Chile central vive una megasequía desde 2010, así que el promedio de los últimos 10 años ya es un período seco. Contra esa base, un año muy seco puede aparecer como "normal" o incluso "favorable". Una normal climatológica larga (1991–2020) mostraría déficits mucho mayores. La API sí entrega esos años, pero pedir 30 años por zona multiplica el peso de cada consulta y, en una IP compartida de Vercel, arriesgaba el bloqueo del servicio para todos los usuarios.

**Qué decidimos.** Usar el promedio de los 10 años previos, pero sin esconderlo:

1. La referencia y sus años exactos aparecen junto a cada KPI y en el pie de página.
2. G2 y G4 muestran cada uno de los 10 años de referencia, no solo su promedio, para que el usuario vea que la base es variable y mayormente seca.
3. Las etiquetas "favorable/desfavorable" se refieren siempre a esta referencia, nunca a un juicio absoluto.
4. Declaramos que los datos son de reanálisis y no de estación, para que nadie tome una decisión de alto costo (un seguro, un crédito, un reclamo) como si fueran medición oficial.
5. No interpolamos lluvia faltante ni mostramos datos guardados cuando la API falla: un tablero con cifras inventadas o desactualizadas sin aviso no es evidencia.

**Dilema ético 2: un mapa con zonas en rojo puede usarse contra quienes viven en ellas.** Un mapa que pinta zonas de rojo es fácil de capturar y circular, y podría usarse para justificar primas de seguro o tasas de crédito más altas en esos territorios, aunque el dato sea de un solo año y de una celda de reanálisis. Para reducir ese riesgo:

1. Cada zona se compara con **su propio promedio** y no con las otras: el rojo indica que el año es inusual para esa zona, no que la zona sea "peor" que otra.
2. Se dibujan **puntos y no regiones completas**, para no extender el dato de una coordenada a todo un territorio.
3. Se muestran **los valores además del color**: barras con su cifra y una tabla con el valor del año, el promedio y la diferencia, para que la lectura no dependa de un color fuera de contexto.

## 7. Cambios de la segunda iteración

**Qué se mejoró**

| Cambio | Por qué |
|---|---|
| El porcentaje de los KPI se calcula solo con referencia mayor que 0. | Con referencia negativa o nula el porcentaje no tenía lectura (por ejemplo, "+118 %" para un balance de 85 mm contra −483 mm). |
| La caché de la API tiene un tope de 60 respuestas y descarta la más antigua. | Sin tope, cada combinación de zona y año agregaba memoria al proceso sin límite. |
| `limpiar()` procesa solo las columnas presentes. | La consulta de las nueve zonas pide tres variables en vez de cinco para aligerar la llamada. |
| La consulta de las nueve zonas abarca los 10 años previos y tiene un plazo de 60 s. | El mapa compara cada zona con su propio promedio, lo que requiere su historia; esa consulta es más pesada y tarda más. |

**Qué se agregó**

| Cambio | Por qué |
|---|---|
| Mapa M1 de anomalías por zona, con barras de detalle y tabla de valores. | Responde dónde el año viene peor que lo normal para cada zona, que G5 no respondía. |
| Filtro `variable` (lluvia, balance hídrico, heladas) para el mapa. | Las tres preguntas del tablero (sequía, agua disponible y heladas) se pueden ver en el mismo mapa. |
| Propuesta de valor visible bajo el título. | Deja claro desde la primera pantalla para qué sirve el tablero y qué decisión apoya. |
| Descarga CSV con fuente y período. | Permite verificar las cifras y usarlas fuera del tablero sin perder la atribución de la licencia CC BY 4.0. |
| Contorno de Chile desde Natural Earth (`tablero/geo.py` y `scripts/preparar_contorno.py`). | Ubica las zonas en el territorio sin depender de una descarga en cada visita. |

**Qué se quitó**

| Cambio | Por qué |
|---|---|
| G5, dispersión de zonas (lluvia × temperatura × heladas). | Comparaba totales entre zonas, lo que muestra la geografía y no si el año es anormal; M1 compara cada zona con su propio promedio. |

---

### Ejecución local y despliegue

```bash
python -m venv .venv && source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/preparar_contorno.py   # descarga el contorno del mapa (una sola vez)
python manage.py runserver            # http://127.0.0.1:8000
```

Despliegue en Vercel:

1. Ejecutar `python scripts/preparar_contorno.py` y subir al repositorio el archivo generado `tablero/datos_geo/contorno.json`, para que el mapa no dependa de una descarga en el servidor.
2. Importar el repositorio de GitHub en Vercel (la configuración está en `vercel.json`, que apunta a `config/wsgi.py`).
3. Definir la variable de entorno `DJANGO_SECRET_KEY`. No se requiere base de datos.

```
├── config/              settings.py · urls.py · wsgi.py
├── scripts/
│   └── preparar_contorno.py   descarga y filtra el contorno de Natural Earth
├── tablero/
│   ├── datos.py          consumo de Open-Meteo, caché y limpieza
│   ├── indicadores.py    período comparable, KPI y anomalías por zona
│   ├── graficos.py       5 gráficos y el mapa M1 con matplotlib
│   ├── geo.py            contorno de Chile y países vecinos
│   ├── views.py          vista general, vista de detalle y descarga CSV
│   ├── datos_geo/        contorno.json
│   └── templates/tablero/
├── requirements.txt
└── vercel.json
```
