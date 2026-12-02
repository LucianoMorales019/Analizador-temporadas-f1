# Analizador de Temporadas de F1

Programa en Python, por consola o en el navegador, que descarga datos
reales de Fórmula 1 y analiza una temporada completa: campeonatos,
resultados por carrera, evolución de puntos, duelos entre compañeros de
equipo, posiciones ganadas y estadísticas por piloto. Genera gráficos y
un reporte completo de la temporada en Markdown.

Trabajo Final de **Programación 1** – Ciencia de Datos (ISTEA), 2026.

## Funcionalidades

| Opción | Qué hace | Estado |
|---|---|---|
| Elegir temporada | Cualquier año desde 1950 hasta el actual | ✅ |
| Campeonato de pilotos | Posición, puntos, victorias y equipo de cada piloto | ✅ |
| Campeonato de constructores | Posición, puntos y victorias de cada equipo | ✅ |
| Resultados de una carrera | Llegada, largada, puntos y estado de cada piloto | ✅ |
| Evolución de puntos | Puntos acumulados por ronda (con sprints) y desde cuándo lideró el campeón | ✅ |
| Duelo entre compañeros | Quién terminó delante más veces en cada equipo | ✅ |
| Posiciones ganadas | Puestos ganados entre largada y llegada: total, promedio y mejor remontada | ✅ |
| Estadísticas de un piloto | Victorias, podios, abandonos, mediana y desvío del puesto de llegada | ✅ |
| Gráficos | Evolución de puntos, duelos y largada vs. llegada (PNG) | ✅ |
| Reporte de temporada | Todo lo anterior en un archivo Markdown, con conclusiones redactadas a partir de los datos | ✅ |
| Versión web | Todas las consultas en el navegador, con pestañas y gráfico interactivo | ✅ |

## Instalación

Requiere Python 3.10 o superior.

```bash
git clone https://github.com/LucianoMorales019/analizador-temporadas-f1.git
cd analizador-temporadas-f1

# Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS

# Instalar dependencias
pip install -r requirements.txt
```

`requirements.txt` instala todo lo necesario para las dos versiones,
incluido Streamlit para la web.

## Uso

El programa se puede usar de dos formas. Las dos usan el mismo paquete
`f1`, así que los resultados son idénticos.

### Por consola

```bash
python main.py
```

Primero se elige una temporada (opción 1) y después la consulta. La
primera consulta de una temporada descarga los datos de internet; las
siguientes los leen de la caché local y son instantáneas.

Para obtener todo de una vez: opción 1 → año → opción 10. Se genera
`reportes/reporte_<año>.md` con sus gráficos en `graficos/`.

### En el navegador (Streamlit)

```bash
streamlit run app.py
```

Se abre en el navegador (http://localhost:8501). La temporada se elige
en la barra lateral y cada consulta del menú es una pestaña: Resumen,
Campeonatos, Carreras, Evolución (gráfico interactivo), Duelos,
Posiciones y Piloto. Para cerrarla: Ctrl+C en la terminal.

## Ejemplo: temporada 2023

![Puntos acumulados por ronda](graficos/2023_evolucion.png)

![Duelo entre compañeros](graficos/2023_duelos.png)

![Largada contra llegada](graficos/2023_largada_llegada.png)

Reporte completo: [reportes/reporte_2023.md](reportes/reporte_2023.md)

### Conclusiones

1. Max Verstappen ganó el campeonato con 575 puntos, 290 más que Sergio
   Pérez, y lideró sin interrupción desde la primera ronda hasta la
   última (22). En 12 de sus 22 carreras largó primero y ganó.
2. El duelo más desparejo fue el de Williams: Alexander Albon terminó
   delante de Logan Sargeant en las 15 carreras que ambos terminaron.
3. Sergio Pérez fue quien más puestos ganó por carrera (5,20 en
   promedio), con una remontada máxima de 15 puestos: largó muchas veces
   desde atrás con un auto ganador.
4. La correlación de Spearman entre largada y llegada fue de 0,68
   (moderada): en general quien larga adelante termina adelante, pero hay
   bastantes remontadas y caídas.

## Estructura del proyecto

```
analizador-temporadas-f1/
├── main.py              # Menú: pide datos y delega en el paquete f1
├── app.py               # Versión web con Streamlit (mismo paquete f1)
├── f1/                  # Paquete propio
│   ├── api.py           # Consultas a la API, paginación y caché
│   ├── procesamiento.py # Respuestas JSON → tablas de pandas
│   ├── analisis.py      # Métricas: acumulados, duelos, posiciones
│   ├── graficos.py      # Figuras de matplotlib (devuelven la figura)
│   └── reportes.py      # Reporte de temporada en Markdown
├── tests/               # Pruebas automáticas con pytest
├── data/cache/          # Respuestas guardadas (se generan solas)
├── graficos/            # Gráficos PNG generados
├── reportes/            # Reportes generados
├── pytest.ini
└── requirements.txt
```

## Fuente de datos

[Jolpica-F1](https://github.com/jolpica/jolpica-f1): API abierta y
gratuita, sucesora de Ergast, con datos desde 1950. No requiere clave.
Se respetan sus pautas de uso: User-Agent propio, pausa entre consultas
y caché local.

## Decisiones técnicas

- **Caché en disco:** los datos de una temporada terminada no cambian,
  así que se descargan una sola vez. La temporada en curso se renueva
  cada 12 horas.
- **Reintentos:** si la API tarda más de 30 segundos o se corta la
  conexión, se reintenta hasta 3 veces antes de mostrar el error.
- **Una sola puerta a internet:** solo `f1/api.py` se conecta a la red,
  así que el resto del programa se puede probar sin conexión.
- **Errores controlados:** sin conexión, límite de consultas, temporada
  fuera de rango, opción inválida o un archivo que no se puede guardar
  muestran un mensaje y vuelven al menú. Si un archivo de caché quedó
  dañado, se vuelve a descargar.
- **Gráficos reutilizables:** cada función de `graficos.py` devuelve la
  figura en lugar de guardarla; quien la llama decide si la guarda como
  PNG o la muestra en otra interfaz.

## Reglas del análisis

- **Sprints incluidos:** los puntos acumulados suman carreras y sprints
  (desde 2021), así el total coincide con el campeonato oficial. Hasta
  1990 no contaban todos los resultados, por eso en esos años la suma
  puede superar los puntos oficiales.
- **Duelos justos:** solo se comparan las carreras que los dos compañeros
  terminaron, para que una rotura no cuente como derrota del piloto.
- **Posiciones ganadas:** se calculan como largada − llegada, solo en
  carreras terminadas; las largadas desde boxes (largada 0) se descartan.
- **Mediana además del promedio:** un abandono o un mal resultado aislado
  mueve mucho el promedio; la mediana muestra el resultado típico.
- **Correlación de Spearman:** mide si el orden de largada se parece al
  de llegada. Se calcula como la correlación entre los rankings, y no
  exige que la relación sea lineal.
- **Conclusiones automáticas:** el reporte redacta las conclusiones con
  los datos. El campeón se toma del campeonato oficial, porque hasta 1990
  el que más sumó no siempre fue campeón (por ejemplo, en 1988). El duelo más desparejo y la mayor remontada solo consideran
  pilotos con al menos 5 carreras, para que un 2 a 0 no le gane a un 15
  a 0.

## Pruebas automáticas

```bash
pytest
```

Las 20 pruebas usan respuestas falsas de la API con valores calculados a
mano, así que corren sin internet. Verifican la conversión de datos, cada
métrica del análisis (incluidos los casos de abandonos y largadas desde
boxes), que la caché evite consultas repetidas o se vuelva a
descargar si está dañada, que una API lenta se reintente y que el reporte
funcione en años sin campeonato de constructores.

## Librerías externas

| Librería | Uso |
|---|---|
| requests | Consultas HTTP a la API |
| pandas | Tablas, filtros y cálculos |
| tabulate | Tablas en la terminal y en el reporte Markdown |
| matplotlib | Gráficos PNG |
| streamlit | Versión web con pestañas y gráficos interactivos |
| pytest | Pruebas automáticas |

## Autor

Luciano Morales
